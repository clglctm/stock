"""
特征工程服务
============

为KNN预测提供特征提取和预处理功能：
- 价格特征（收益率、波动率等）
- 技术指标特征（MA、RSI、MACD等）
- 成交量特征
- 特征标准化

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-14
"""

import pandas as pd
import numpy as np
import logging
import os
import concurrent.futures
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from sklearn.preprocessing import StandardScaler
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.services.kline_cache_service import kline_cache_service  # 导入K线缓存服务

logger = logging.getLogger(__name__)

# 指数代码映射 - 用于识别和转换指数代码
MARKET_INDEX_CODES = {
    '1A0001': '上证指数',
    '399001': '深证成指', 
    '1B0300': '沪深300',
    '399006': '创业板指'
}

# 指数类型到代码的映射
INDEX_TYPE_TO_CODE = {
    'shanghai': '1A0001',
    'shenzhen': '399001',
    'csi300': '1B0300',
    'gem': '399006'
}


class FeatureEngineeringService:
    """特征工程服务"""

    def __init__(self):
        """初始化特征工程服务"""
        # 性能优化：读取配置中的工作线程数
        try:
            from app.core.performance_config import performance_config
            self.max_workers = performance_config.max_feature_workers or (os.cpu_count() - 1)
            self.enable_parallel = performance_config.enable_parallel_features
        except Exception:
            self.max_workers = os.cpu_count() - 1
            self.enable_parallel = True

        self.default_feature_config = {
            'price_features': True,
            'technical_features': True,
            'volume_features': True,
            'lookback_window': 10,  # 滑动窗口大小
            'ma_periods': [5, 10, 20],
            'rsi_period': 6,
            'macd_params': {'fast': 12, 'slow': 26, 'signal': 9}
        }
        logger.info(f"特征工程服务初始化完成 (并行={self.enable_parallel}, 工作线程={self.max_workers})")
    
    def _identify_data_source(self, code: str) -> str:
        """
        识别数据来源（股票或指数）
        
        Args:
            code: 股票代码或指数代码
            
        Returns:
            'index' 或 'stock'
        """
        # 检查是否为指数代码
        if code in MARKET_INDEX_CODES:
            return 'index'
        
        # 检查是否为指数类型标识
        if code in INDEX_TYPE_TO_CODE:
            return 'index'
        
        # 默认为股票
        return 'stock'
    
    def _normalize_index_code(self, code: str) -> str:
        """
        标准化指数代码
        将指数类型（如'shanghai'）转换为指数代码（如'1A0001'）
        
        Args:
            code: 指数类型或指数代码
            
        Returns:
            标准化的指数代码
        """
        # 如果已经是标准代码格式，直接返回
        if code in MARKET_INDEX_CODES:
            return code
        
        # 如果是指数类型，转换为代码
        if code in INDEX_TYPE_TO_CODE:
            return INDEX_TYPE_TO_CODE[code]
        
        # 否则返回原值
        return code
    
    async def extract_features(
        self,
        stock_code: str,
        lookback_days: int = 60,
        feature_config: Optional[Dict[str, Any]] = None,
        db: Session = None
    ) -> pd.DataFrame:
        """
        提取股票特征（支持智能降级）
        
        Args:
            stock_code: 股票代码
            lookback_days: 回溯天数
            feature_config: 特征配置
            db: 数据库会话
            
        Returns:
            特征DataFrame，每行是一个时间点的特征向量
        """
        try:
            logger.info(f"开始提取股票特征: {stock_code}, 回溯天数: {lookback_days}")
            
            # 使用默认配置
            if feature_config is None:
                feature_config = self.default_feature_config.copy()
            
            # 获取历史K线数据
            kline_data = await self._get_kline_data(stock_code, lookback_days + 50, db)
            
            # 计算最小数据要求（动态调整）
            min_data_requirement = self._calculate_minimum_data_requirement(lookback_days)
            
            if len(kline_data) < min_data_requirement:
                logger.warning(f"数据不足，启用智能降级: 需要{min_data_requirement}天，实际{len(kline_data)}天")
                # 使用智能降级策略
                return await self._extract_features_with_fallback(
                    stock_code, kline_data, lookback_days, feature_config
                )
            
            # 转换为DataFrame
            df = pd.DataFrame(kline_data)
            df['trade_date'] = pd.to_datetime(df['trade_date'])
            df = df.sort_values('trade_date').reset_index(drop=True)
            
            # 过滤掉close价格为0或NaN的数据
            initial_len = len(df)
            df = df[(df['close'] > 0) & (df['close'].notna())].copy()
            filtered_len = len(df)
            if initial_len > filtered_len:
                logger.warning(f"过滤掉{initial_len - filtered_len}条close价格为0的数据")
            
            if len(df) < min_data_requirement:
                logger.warning(f"过滤后数据不足，启用智能降级: 需要{min_data_requirement}天，实际{len(df)}天")
                return await self._extract_features_with_fallback(
                    stock_code, kline_data, lookback_days, feature_config
                )
            
            # 获取自适应特征配置
            adaptive_config = self._get_adaptive_feature_config(len(df), feature_config)
            
            # 提取各类特征
            features_df = df.copy()
            
            if adaptive_config.get('price_features', True):
                features_df = self._calculate_price_features(features_df, adaptive_config)
            
            if adaptive_config.get('technical_features', True):
                features_df = self._calculate_technical_features(features_df, adaptive_config)
            
            if adaptive_config.get('volume_features', True):
                features_df = self._calculate_volume_features(features_df, adaptive_config)
            
            # 智能NaN处理：保留最新数据，只对训练集进行dropna
            # 先保存最新数据（即使有NaN）
            latest_price = float(features_df['close'].iloc[-1])
            latest_date = features_df['trade_date'].iloc[-1]
            
            # 删除关键字段有NaN的行（价格、成交量等）
            critical_columns = ['close', 'high', 'low', 'open', 'volume']
            available_critical = [col for col in critical_columns if col in features_df.columns]
            training_df = features_df.dropna(subset=available_critical)
            
            # 删除滚动特征不足的行，而不是删除所有包含NaN的行
            max_window = 30  # 最大滚动窗口
            if len(training_df) > max_window:
                training_df = training_df.iloc[max_window:].copy()
                logger.info(f"删除前{max_window}行以确保滚动特征有效性")
            
            # 对于剩余的NaN，使用中位数填充
            numeric_columns = training_df.select_dtypes(include=[np.number]).columns
            non_rolling_columns = [col for col in numeric_columns if 'rolling' not in col.lower()]
            if len(non_rolling_columns) > 0:
                training_df[non_rolling_columns] = training_df[non_rolling_columns].fillna(
                    training_df[non_rolling_columns].median()
                )
            
            # 最终清理：删除仍有NaN的行
            training_df = training_df.dropna()
            
            # 如果训练数据太少，使用降级策略
            if len(training_df) < 20:
                logger.warning(f"训练数据不足({len(training_df)}行)，使用降级特征计算")
                features_df = await self._extract_features_with_fallback(
                    stock_code, kline_data, lookback_days, adaptive_config
                )
            else:
                # 只保留最近lookback_days天的训练数据
                features_df = training_df.tail(lookback_days).reset_index(drop=True)
            
            logger.info(f"特征提取完成: {stock_code}, 特征维度: {features_df.shape}")
            return features_df
            
        except Exception as e:
            logger.error(f"提取特征失败 {stock_code}: {e}")
            raise
    
    def _calculate_minimum_data_requirement(self, lookback_days: int) -> int:
        """
        计算最小数据要求（动态调整）
        
        Args:
            lookback_days: 期望的回溯天数
            
        Returns:
            最小数据要求天数
        """
        # 基础要求：至少需要20天数据
        base_requirement = 20
        
        # 根据期望天数动态调整
        if lookback_days <= 30:
            return max(base_requirement, lookback_days)
        elif lookback_days <= 60:
            return max(base_requirement, lookback_days // 2)
        else:
            return max(base_requirement, 50)
    
    def _get_adaptive_feature_config(self, data_count: int, base_config: Dict[str, Any]) -> Dict[str, Any]:
        """
        根据数据量获取自适应特征配置
        
        Args:
            data_count: 可用数据量
            base_config: 基础配置
            
        Returns:
            自适应特征配置
        """
        config = base_config.copy()
        
        if data_count < 30:
            # 数据不足30天，使用基础特征
            config.update({
                'ma_periods': [5],  # 只计算5日均线
                'rsi_period': 6,    # RSI保持6天
                'macd_params': {'fast': 6, 'slow': 12, 'signal': 3},  # 缩短MACD周期
                'lookback_window': 5  # 缩短滑动窗口
            })
            logger.info(f"使用基础特征配置: 数据量={data_count}天")
        elif data_count < 50:
            # 数据30-50天，使用标准特征
            config.update({
                'ma_periods': [5, 10],  # 计算5日和10日均线
                'rsi_period': 6,
                'macd_params': {'fast': 8, 'slow': 16, 'signal': 4},
                'lookback_window': 8
            })
            logger.info(f"使用标准特征配置: 数据量={data_count}天")
        else:
            # 数据充足，使用完整特征
            logger.info(f"使用完整特征配置: 数据量={data_count}天")
        
        return config
    
    async def _extract_features_with_fallback(
        self,
        stock_code: str,
        kline_data: List[Dict[str, Any]],
        lookback_days: int,
        feature_config: Dict[str, Any]
    ) -> pd.DataFrame:
        """
        使用降级策略提取特征
        
        Args:
            stock_code: 股票代码
            kline_data: K线数据
            lookback_days: 期望回溯天数
            feature_config: 特征配置
            
        Returns:
            降级特征DataFrame
        """
        try:
            logger.info(f"使用降级策略提取特征: {stock_code}, 数据量={len(kline_data)}天")
            
            # 转换为DataFrame
            df = pd.DataFrame(kline_data)
            df['trade_date'] = pd.to_datetime(df['trade_date'])
            df = df.sort_values('trade_date').reset_index(drop=True)
            
            # 使用基础特征配置
            fallback_config = self._get_adaptive_feature_config(len(kline_data), feature_config)
            
            # 只计算基础价格特征
            features_df = self._calculate_basic_features(df, fallback_config)
            
            # 删除包含NaN的行
            features_df = features_df.dropna()
            
            # 返回所有可用数据
            logger.info(f"降级特征提取完成: {stock_code}, 特征维度: {features_df.shape}")
            return features_df
            
        except Exception as e:
            logger.error(f"降级特征提取失败 {stock_code}: {e}")
            raise
    
    async def _get_kline_data(
        self,
        stock_code: str,
        days: int,
        db: Session
    ) -> List[Dict[str, Any]]:
        """
        从数据库获取K线数据（支持股票和指数）
        
        Args:
            stock_code: 股票代码或指数代码
            days: 获取的天数
            db: 数据库会话
            
        Returns:
            统一格式的K线数据列表
        """
        try:
            # 标准化指数代码
            normalized_code = self._normalize_index_code(stock_code)
            
            # 识别数据源
            data_source = self._identify_data_source(normalized_code)
            
            logger.info(f"获取K线数据: code={normalized_code}, source={data_source}, days={days}")
            
            # 根据数据源调用不同的获取方法
            if data_source == 'index':
                return await self._get_market_index_data(normalized_code, days, db)
            else:
                # 性能优化：优先从K线缓存读取
                cache_data = await kline_cache_service.get_kline_data(normalized_code, days, db, period='daily')
                if cache_data:
                    logger.info(f"✅ K线缓存命中: {normalized_code}, 数据量: {len(cache_data)}")
                    return cache_data
                else:
                    logger.debug(f"⚠️ K线缓存未命中: {normalized_code}")

                # 缓存未命中，查询数据库
                end_date = datetime.now().date()
                start_date = end_date - timedelta(days=days * 2)
                
                query = text("""
                    SELECT trade_date, open_price, close_price, high_price, low_price, volume, turnover
                    FROM stock_kline_data
                    WHERE stock_code = :stock_code
                    AND period = 'daily'
                    AND trade_date >= :start_date
                    AND trade_date <= :end_date
                    ORDER BY trade_date ASC
                    LIMIT :limit
                """)
                
                result = db.execute(query, {
                    'stock_code': normalized_code,
                    'start_date': start_date,
                    'end_date': end_date,
                    'limit': days * 2
                })
                
                kline_data = []
                for row in result.fetchall():
                    # 处理close_price为0的情况：如果是0或None，跳过该条数据
                    close_price = float(row[2]) if row[2] else 0
                    
                    kline_data.append({
                        'trade_date': row[0].strftime('%Y-%m-%d'),
                        'open': float(row[1]) if row[1] else 0,
                        'close': close_price,
                        'high': float(row[3]) if row[3] else 0,
                        'low': float(row[4]) if row[4] else 0,
                        'volume': int(row[5]) if row[5] else 0,
                        'turnover': float(row[6]) if row[6] else 0
                    })
                
                logger.info(f"获取股票K线数据成功: {normalized_code}, 数据量: {len(kline_data)}")
                return kline_data
            
        except Exception as e:
            logger.error(f"获取K线数据失败 {stock_code}: {e}")
            raise
    
    async def _get_market_index_data(
        self,
        index_code: str,
        days: int,
        db: Session
    ) -> List[Dict[str, Any]]:
        """从stock_kline_data表获取指数数据（指数也存储在同一个表中）"""
        try:
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=days * 2)
            
            query = text("""
                SELECT trade_date, open_price, close_price, high_price, low_price, volume, turnover
                FROM stock_kline_data
                WHERE stock_code = :index_code
                AND period = 'daily'
                AND trade_date >= :start_date
                AND trade_date <= :end_date
                ORDER BY trade_date ASC
                LIMIT :limit
            """)
            
            result = db.execute(query, {
                'index_code': index_code,
                'start_date': start_date,
                'end_date': end_date,
                'limit': days * 2
            })
            
            index_data = []
            for row in result.fetchall():
                # 处理close_price为0的情况：如果是0或None，跳过该条数据
                close_price = float(row[2]) if row[2] else 0
                
                index_data.append({
                    'trade_date': row[0].strftime('%Y-%m-%d'),
                    'open': float(row[1]) if row[1] else 0,
                    'close': close_price,
                    'high': float(row[3]) if row[3] else 0,
                    'low': float(row[4]) if row[4] else 0,
                    'volume': int(row[5]) if row[5] else 0,
                    'turnover': float(row[6]) if row[6] else 0
                })
            
            logger.info(f"获取指数数据成功: {index_code}, 数据量: {len(index_data)}")
            return index_data
            
        except Exception as e:
            logger.error(f"获取指数数据失败 {index_code}: {e}")
            raise
    
    def _calculate_basic_features(
        self,
        df: pd.DataFrame,
        config: Dict[str, Any]
    ) -> pd.DataFrame:
        """计算基础特征（数据不足时的降级方案）"""
        try:
            logger.info("计算基础特征（降级模式）")
            
            # 1. 基础价格特征（不需要历史数据）
            df['amplitude'] = (df['high'] - df['low']) / df['close']
            df['price_change'] = df['close'].pct_change(1)
            
            # 2. 简单的移动平均（使用较短周期）
            ma_period = min(5, len(df) // 4)  # 动态调整MA周期
            if ma_period >= 2:
                df[f'ma_{ma_period}'] = df['close'].rolling(window=ma_period).mean()
                df[f'ma_{ma_period}_ratio'] = df['close'] / df[f'ma_{ma_period}'] - 1
            
            # 3. 基础成交量特征
            if 'volume' in df.columns:
                df['volume_ratio'] = df['volume'] / df['volume'].rolling(window=ma_period).mean()
            
            # 4. 价格位置（使用可用数据）
            window_size = min(10, len(df) // 2)
            if window_size >= 3:
                df['price_position'] = (df['close'] - df['close'].rolling(window=window_size).min()) / \
                                     (df['close'].rolling(window=window_size).max() - df['close'].rolling(window=window_size).min())
            
            logger.info(f"基础特征计算完成，添加特征数: 约{len([col for col in df.columns if col not in ['trade_date', 'open', 'close', 'high', 'low', 'volume', 'turnover']])}")
            return df
            
        except Exception as e:
            logger.error(f"计算基础特征失败: {e}")
            raise
    
    def _calculate_price_features(
        self,
        df: pd.DataFrame,
        config: Dict[str, Any]
    ) -> pd.DataFrame:
        """计算价格相关特征"""
        try:
            # 1. 收益率特征
            df['return_1d'] = df['close'].pct_change(1)
            df['return_3d'] = df['close'].pct_change(3)
            df['return_5d'] = df['close'].pct_change(5)
            df['return_10d'] = df['close'].pct_change(10)
            
            # 2. 价格动量
            df['price_momentum_5'] = df['close'] / df['close'].shift(5) - 1
            df['price_momentum_10'] = df['close'] / df['close'].shift(10) - 1
            
            # 3. 波动率特征（滚动标准差）
            df['volatility_5'] = df['return_1d'].rolling(window=5).std()
            df['volatility_10'] = df['return_1d'].rolling(window=10).std()
            df['volatility_20'] = df['return_1d'].rolling(window=20).std()
            
            # 4. 价格位置（当前价格在区间中的位置）
            df['price_position_10'] = (df['close'] - df['close'].rolling(window=10).min()) / \
                                     (df['close'].rolling(window=10).max() - df['close'].rolling(window=10).min())
            df['price_position_20'] = (df['close'] - df['close'].rolling(window=20).min()) / \
                                     (df['close'].rolling(window=20).max() - df['close'].rolling(window=20).min())
            
            # 5. 振幅
            df['amplitude'] = (df['high'] - df['low']) / df['close']
            df['amplitude_ma5'] = df['amplitude'].rolling(window=5).mean()
            
            logger.debug(f"价格特征计算完成，添加特征数: 13")
            return df
            
        except Exception as e:
            logger.error(f"计算价格特征失败: {e}")
            raise
    
    def _calculate_technical_features(
        self,
        df: pd.DataFrame,
        config: Dict[str, Any]
    ) -> pd.DataFrame:
        """计算技术指标特征"""
        try:
            # 1. 移动平均线
            ma_periods = config.get('ma_periods', [5, 10, 20])
            for period in ma_periods:
                df[f'ma_{period}'] = df['close'].rolling(window=period).mean()
                df[f'ma_{period}_ratio'] = df['close'] / df[f'ma_{period}'] - 1
            
            # 2. RSI指标
            rsi_period = config.get('rsi_period', 6)
            delta = df['close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=rsi_period).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=rsi_period).mean()
            rs = gain / loss
            df['rsi'] = 100 - (100 / (1 + rs))
            
            # 3. MACD指标
            macd_params = config.get('macd_params', {'fast': 12, 'slow': 26, 'signal': 9})
            ema_fast = df['close'].ewm(span=macd_params['fast'], adjust=False).mean()
            ema_slow = df['close'].ewm(span=macd_params['slow'], adjust=False).mean()
            df['macd'] = ema_fast - ema_slow
            df['macd_signal'] = df['macd'].ewm(span=macd_params['signal'], adjust=False).mean()
            df['macd_hist'] = df['macd'] - df['macd_signal']
            
            # 4. 布林带
            df['bb_middle'] = df['close'].rolling(window=20).mean()
            bb_std = df['close'].rolling(window=20).std()
            df['bb_upper'] = df['bb_middle'] + 2 * bb_std
            df['bb_lower'] = df['bb_middle'] - 2 * bb_std
            df['bb_position'] = (df['close'] - df['bb_lower']) / (df['bb_upper'] - df['bb_lower'])
            
            # 5. KDJ指标
            low_9 = df['low'].rolling(window=9).min()
            high_9 = df['high'].rolling(window=9).max()
            rsv = (df['close'] - low_9) / (high_9 - low_9) * 100
            df['kdj_k'] = rsv.ewm(alpha=1/3, adjust=False).mean()
            df['kdj_d'] = df['kdj_k'].ewm(alpha=1/3, adjust=False).mean()
            df['kdj_j'] = 3 * df['kdj_k'] - 2 * df['kdj_d']
            
            logger.debug(f"技术指标特征计算完成")
            return df
            
        except Exception as e:
            logger.error(f"计算技术指标特征失败: {e}")
            raise
    
    def _calculate_volume_features(
        self,
        df: pd.DataFrame,
        config: Dict[str, Any]
    ) -> pd.DataFrame:
        """计算成交量相关特征"""
        try:
            # 1. 成交量变化率
            df['volume_change'] = df['volume'].pct_change(1)
            df['volume_change_3d'] = df['volume'].pct_change(3)
            
            # 2. 成交量移动平均
            df['volume_ma5'] = df['volume'].rolling(window=5).mean()
            df['volume_ma10'] = df['volume'].rolling(window=10).mean()
            df['volume_ratio'] = df['volume'] / df['volume_ma5']
            
            # 3. 量价关系
            df['price_volume_corr'] = df['close'].rolling(window=10).corr(df['volume'])
            
            # 4. 成交额特征
            df['turnover_change'] = df['turnover'].pct_change(1)
            df['turnover_ma5'] = df['turnover'].rolling(window=5).mean()
            
            logger.debug(f"成交量特征计算完成")
            return df
            
        except Exception as e:
            logger.error(f"计算成交量特征失败: {e}")
            raise
    
    def normalize_features(
        self,
        features: pd.DataFrame,
        feature_columns: Optional[List[str]] = None,
        scaler: Optional[StandardScaler] = None
    ) -> Tuple[pd.DataFrame, StandardScaler]:
        """
        特征标准化
        
        Args:
            features: 特征DataFrame
            feature_columns: 要标准化的列名列表，None则自动选择数值列
            scaler: 已有的scaler，None则创建新的
            
        Returns:
            (标准化后的特征DataFrame, scaler对象)
        """
        try:
            if feature_columns is None:
                # 自动选择数值列，排除日期和原始价格列
                exclude_cols = ['trade_date', 'open', 'close', 'high', 'low', 'volume', 'turnover']
                feature_columns = [col for col in features.columns 
                                 if col not in exclude_cols and features[col].dtype in ['float64', 'int64']]
            
            # 创建副本
            normalized_df = features.copy()
            
            # 标准化
            if scaler is None:
                scaler = StandardScaler()
                normalized_df[feature_columns] = scaler.fit_transform(features[feature_columns])
            else:
                normalized_df[feature_columns] = scaler.transform(features[feature_columns])
            
            logger.debug(f"特征标准化完成，标准化列数: {len(feature_columns)}")
            return normalized_df, scaler
            
        except Exception as e:
            logger.error(f"特征标准化失败: {e}")
            raise

    async def extract_features_parallel(
        self,
        stock_code: str,
        lookback_days: int = 60,
        feature_config: Optional[Dict[str, Any]] = None,
        db: Session = None
    ):
        """
        并行提取股票特征（性能优化）

        Args:
            stock_code: 股票代码
            lookback_days: 回溯天数
            feature_config: 特征配置
            db: 数据库会话

        Returns:
            特征DataFrame，每行是一个时间点的特征向量
        """
        if not self.enable_parallel:
            # 降级为串行计算
            return await self.extract_features(stock_code, lookback_days, feature_config, db)

        try:
            logger.info(f"开始并行提取股票特征: {stock_code}, 回溯天数: {lookback_days}")

            # 使用默认配置
            if feature_config is None:
                feature_config = self.default_feature_config.copy()

            # 获取历史K线数据
            kline_data = await self._get_kline_data(stock_code, lookback_days + 50, db)

            # 计算最小数据要求
            min_data_requirement = self._calculate_minimum_data_requirement(lookback_days)

            if len(kline_data) < min_data_requirement:
                logger.warning(f"数据不足，降级为串行计算: 需要{min_data_requirement}天，实际{len(kline_data)}天")
                return await self._extract_features_with_fallback(
                    stock_code, kline_data, lookback_days, feature_config
                )

            # 转换为DataFrame
            df = pd.DataFrame(kline_data)
            df['trade_date'] = pd.to_datetime(df['trade_date'])
            df = df.sort_values('trade_date').reset_index(drop=True)

            # 过滤掉close价格为0或NaN的数据
            initial_len = len(df)
            df = df[(df['close'] > 0) & (df['close'].notna())].copy()
            filtered_len = len(df)
            if initial_len > filtered_len:
                logger.warning(f"过滤掉{initial_len - filtered_len}条close价格为0的数据")

            if len(df) < min_data_requirement:
                logger.warning(f"过滤后数据不足，降级为串行计算: 需要{min_data_requirement}天，实际{len(df)}天")
                return await self._extract_features_with_fallback(
                    stock_code, kline_data, lookback_days, feature_config
                )

            # 获取自适应特征配置
            adaptive_config = self._get_adaptive_feature_config(len(df), feature_config)

            # 使用线程池并行计算各类特征
            with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                # 提交特征计算任务
                future_price = executor.submit(self._calculate_price_features, df.copy(), adaptive_config)
                future_technical = executor.submit(self._calculate_technical_features, df.copy(), adaptive_config)
                future_volume = executor.submit(self._calculate_volume_features, df.copy(), adaptive_config)

                # 合并结果
                df_price = future_price.result()
                df_technical = future_technical.result()
                df_volume = future_volume.result()

            # 合并特征列
            features_df = df.copy()
            price_cols = [col for col in df_price.columns if col not in features_df.columns]
            features_df[price_cols] = df_price[price_cols]

            tech_cols = [col for col in df_technical.columns if col not in features_df.columns]
            features_df[tech_cols] = df_technical[tech_cols]

            vol_cols = [col for col in df_volume.columns if col not in features_df.columns]
            features_df[vol_cols] = df_volume[vol_cols]

            # 智能NaN处理：保留最新数据，只对训练集进行dropna
            latest_price = float(features_df['close'].iloc[-1])
            latest_date = features_df['trade_date'].iloc[-1]

            # 删除关键字段有NaN的行
            critical_columns = ['close', 'high', 'low', 'open', 'volume']
            available_critical = [col for col in critical_columns if col in features_df.columns]
            training_df = features_df.dropna(subset=available_critical)

            # 删除滚动特征不足的行
            max_window = 30
            if len(training_df) > max_window:
                training_df = training_df.iloc[max_window:].copy()
                logger.info(f"删除前{max_window}行以确保滚动特征有效性")

            # 对于剩余的NaN，使用中位数填充
            numeric_columns = training_df.select_dtypes(include=[np.number]).columns
            non_rolling_columns = [col for col in numeric_columns if 'rolling' not in col.lower()]
            if len(non_rolling_columns) > 0:
                training_df[non_rolling_columns] = training_df[non_rolling_columns].fillna(
                    training_df[non_rolling_columns].median()
                )

            # 最终清理：删除仍有NaN的行
            training_df = training_df.dropna()

            # 如果训练数据太少，使用降级策略
            if len(training_df) < 20:
                logger.warning(f"训练数据不足({len(training_df)}行)，使用降级特征计算")
                features_df = await self._extract_features_with_fallback(
                    stock_code, kline_data, lookback_days, adaptive_config
                )
            else:
                # 只保留最近lookback_days天的训练数据
                features_df = training_df.tail(lookback_days).reset_index(drop=True)

            logger.info(f"并行特征提取完成: {stock_code}, 特征维度: {features_df.shape}")
            return features_df

        except Exception as e:
            logger.error(f"并行提取特征失败 {stock_code}: {e}")
            # 降级为串行计算
            return await self.extract_features(stock_code, lookback_days, feature_config, db)

    def get_feature_names(self, df: pd.DataFrame) -> List[str]:
        """获取特征列名"""
        exclude_cols = ['trade_date', 'open', 'close', 'high', 'low', 'volume', 'turnover']
        return [col for col in df.columns if col not in exclude_cols]


# 全局服务实例
feature_engineering_service = FeatureEngineeringService()

