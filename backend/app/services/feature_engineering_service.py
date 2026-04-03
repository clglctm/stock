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

# 【E2 方案】使用 scipy 向量化加速滚动计算（macOS 兼容）
try:
    from scipy.ndimage import uniform_filter1d
    SCIPY_AVAILABLE = True
    logger.info("SciPy 加载成功，将使用向量化滚动计算（提速 5-10 倍）")
except ImportError:
    SCIPY_AVAILABLE = False
    logger.warning("SciPy 不可用，将使用 pandas 默认滚动计算")

# 【阶段三修复】macOS 13 环境下 Bottleneck 与 PyTorch MPS 存在兼容性冲突
# 暂时禁用 Bottleneck，使用 pandas 原生滚动计算
BOTTLENECK_AVAILABLE = False
try:
    import bottleneck as bn
    # 检查是否导致段错误，如果是则禁用
    import sys
    if sys.platform == 'darwin':
        BOTTLENECK_AVAILABLE = False
        logger.info("Bottleneck 库已加载，但在 macOS 上已禁用以避免兼容性问题")
    else:
        BOTTLENECK_AVAILABLE = True
        logger.info("Bottleneck 库加载成功，滚动计算性能提升 50-70%")
except ImportError:
    BOTTLENECK_AVAILABLE = False
    logger.warning("Bottleneck 库不可用，将使用 pandas 默认滚动计算")

# 【阶段三修复】Numba 在 macOS 上与 PyTorch 存在兼容性冲突
# 暂时禁用 Numba，使用纯 Python 实现
NUMBA_AVAILABLE = False
try:
    from numba import njit
    import numba
    import sys
    if sys.platform == 'darwin':
        NUMBA_AVAILABLE = False
        logger.info("Numba 库已加载，但在 macOS 上已禁用以避免兼容性问题")
    else:
        NUMBA_AVAILABLE = True
        logger.info(f"Numba 库加载成功 (版本：{numba.__version__})，自定义指标性能提升 5-10 倍")
except ImportError:
    NUMBA_AVAILABLE = False
    logger.warning("Numba 库不可用，将使用纯 Python 实现")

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


# ==================== 【E4 方案】恢复 pandas rolling（2026-04-02） ====================
# 性能测试结果：E2 向量化实现（stride_tricks + Python 循环）比 pandas rolling 慢 53%
# 原因：Python 循环处理 NaN 值的开销超过了 numpy 向量化的收益
# 决策：回滚到 pandas rolling，专注于 E4 统计模型替代 LSTM
# ============================================================================

def rolling_mean(x: np.ndarray, window: int) -> np.ndarray:
    """
    使用 pandas rolling 计算滚动均值
    注：E2 向量化版本因性能回退已回滚（2026-04-02）
    """
    return pd.Series(x).rolling(window=window).mean().values

def rolling_std(x: np.ndarray, window: int) -> np.ndarray:
    """
    使用 pandas rolling 计算滚动标准差
    注：E2 向量化版本因性能回退已回滚（2026-04-02）
    """
    return pd.Series(x).rolling(window=window).std().values

def rolling_min(x: np.ndarray, window: int) -> np.ndarray:
    """
    使用 pandas rolling 计算滚动最小值
    """
    return pd.Series(x).rolling(window=window).min().values

def rolling_max(x: np.ndarray, window: int) -> np.ndarray:
    """
    使用 pandas rolling 计算滚动最大值
    """
    return pd.Series(x).rolling(window=window).max().values

def rolling_quantile(x: np.ndarray, window: int, quantile: float) -> np.ndarray:
    """
    使用 pandas 计算滚动分位数
    """
    return pd.Series(x).rolling(window=window).quantile(quantile).values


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
            # 方案 E: 外部特征引入
            'external_features': True,  # 是否引入外部特征（大盘指数、市场情绪等）
            'market_index_codes': ['1A0001', '399001'],  # 大盘指数代码列表
            'lookback_window': 10,  # 滑动窗口大小
            # MA 周期
            'ma_periods': [5, 10, 20, 60],
            # EMA 周期
            'ema_periods': [12, 26, 50],
            # RSI 周期
            'rsi_period': 6,
            # MACD 参数
            'macd_params': {'fast': 12, 'slow': 26, 'signal': 9},
            # 布林带周期
            'bb_period': 20,
            # ATR 周期
            'atr_period': 14,
            # Williams %R 周期
            'williams_period': 14,
            # CCI 周期
            'cci_period': 20,
            # ROC 周期
            'roc_periods': [5, 10, 20],
            # 动量周期
            'momentum_periods': [5, 10, 20],
            # 价格位置周期
            'position_periods': [20, 60, 120],
            # 通道突破周期
            'breakout_periods': [20, 60],
            # 波动率周期
            'vol_periods': [10, 20, 30],
            # 成交量 MA 周期
            'volume_ma_periods': [5, 10, 20],
            # 成交量位置周期
            'volume_position_periods': [20, 60],
            # OBV MA 周期
            'obv_ma_periods': [5, 10],
            # 方案 C: 多尺度特征融合（日线 + 周线 + 月线）
            'multi_scale_features': True,  # 【优化】启用多尺度特征
            'weekly_lookback': 50,  # 周线回溯周期（50 周≈1 年）
            'monthly_lookback': 24,  # 月线回溯周期（24 月≈2 年）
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
        提取股票特征
        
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
            
            
            # 方案 C: 获取多周期数据（如果启用多尺度特征）
            multi_scale_enabled = feature_config.get('multi_scale_features', False)
            weekly_data = []
            monthly_data = []
            
            if multi_scale_enabled and db is not None:
                logger.info("启用多尺度特征：获取周线和月线数据")
                multi_period_data = await self._get_multi_period_kline_data(
                    stock_code, 
                    periods=['weekly', 'monthly'],
                    lookback_days=lookback_days,
                    db=db
                )
                weekly_data = multi_period_data.get('weekly', [])
                monthly_data = multi_period_data.get('monthly', [])

            # 数据不足时直接抛出异常
            # KNN 预测要求：必须使用最新 200 天数据，不允许降级
            if len(kline_data) < 200:
                raise ValueError(f"数据不足：{len(kline_data)}天，需要至少 200 天")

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

            # KNN 预测要求：必须使用最新 200 天数据，不允许降级
            if len(df) < 200:
                raise ValueError(f"数据不足：{len(df)}天，需要至少 200 天")

            # 提取各类特征
            features_df = df.copy()
            
            if feature_config.get('price_features', True):
                features_df = self._calculate_price_features(features_df, feature_config)
            
            if feature_config.get('technical_features', True):
                features_df = self._calculate_technical_features(features_df, feature_config)
            
            if feature_config.get('volume_features', True):
                features_df = self._calculate_volume_features(features_df, feature_config)

            # 方案 C: 计算多尺度特征（日线 + 周线 + 月线融合）
            if multi_scale_enabled and db is not None:
                # 转换为 DataFrame
                weekly_df = pd.DataFrame(weekly_data) if weekly_data else None
                monthly_df = pd.DataFrame(monthly_data) if monthly_data else None
                
                if weekly_df is not None and len(weekly_df) > 0:
                    weekly_df['trade_date'] = pd.to_datetime(weekly_df['trade_date'])
                if monthly_df is not None and len(monthly_df) > 0:
                    monthly_df['trade_date'] = pd.to_datetime(monthly_df['trade_date'])
                
                features_df = self._calculate_multi_scale_features(
                    features_df, weekly_df, monthly_df
                )


            # 方案 E: 外部特征引入（大盘指数、市场情绪等）
            if feature_config.get('external_features', True) and db is not None:
                features_df = await self._calculate_external_features(features_df, feature_config, db)
            
            # 智能NaN处理：保留最新数据，只对训练集进行dropna
            # 先保存最新数据（即使有NaN）
            latest_price = float(features_df['close'].iloc[-1])
            latest_date = features_df['trade_date'].iloc[-1]
            
            # 删除关键字段有NaN的行（价格、成交量等）
            critical_columns = ['close', 'high', 'low', 'open', 'volume']
            available_critical = [col for col in critical_columns if col in features_df.columns]
            training_df = features_df.dropna(subset=available_critical)
            
            # 删除滚动特征不足的行，而不是删除所有包含NaN的行
            min_history = 130  # 120 (最大窗口) + 10 (额外缓冲)
            if len(training_df) > min_history:
                training_df = training_df.iloc[min_history:].copy()
                logger.info(f"删除前{min_history}行以确保滚动特征有效性")
            
            # 对于剩余的NaN，使用中位数填充
            numeric_columns = training_df.select_dtypes(include=[np.number]).columns
            non_rolling_columns = [col for col in numeric_columns if 'rolling' not in col.lower()]
            if len(non_rolling_columns) > 0:
                medians = training_df[non_rolling_columns].median()
                for col in non_rolling_columns:
                    training_df[col] = training_df[col].fillna(medians[col])
            
            # 最终清理：删除仍有NaN的行
            training_df = training_df.dropna()
            
            # 数据不足时抛出异常，不再使用降级策略
            if len(training_df) < 20:
                raise ValueError(f"数据不足：{len(training_df)}天，需要至少 20 天")
            features_df = training_df.reset_index(drop=True)
            
            logger.info(f"特征提取完成: {stock_code}, 特征维度: {features_df.shape}")
            return features_df
            
        except Exception as e:
            # 数据不足等情况直接跳过，不打印错误日志
            logger.debug(f"提取特征跳过 {stock_code}: {e}")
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
    

    async def _get_multi_period_kline_data(
        self,
        stock_code: str,
        periods: List[str],
        lookback_days: int,
        db: Session
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        方案 C: 获取多周期 K 线数据（日线、周线、月线）
        
        Args:
            stock_code: 股票代码
            periods: 周期列表，如 ['daily', 'weekly', 'monthly']
            lookback_days: 回溯天数
            db: 数据库会话
            
        Returns:
            字典：{period: kline_data_list}
        """
        result = {}
        
        for period in periods:
            try:
                if period == 'daily':
                    days = lookback_days
                elif period == 'weekly':
                    days = lookback_days * 7
                elif period == 'monthly':
                    days = lookback_days * 30
                else:
                    logger.warning(f"未知周期：{period}，跳过")
                    continue
                
                cache_data = await kline_cache_service.get_kline_data(stock_code, days, db, period=period)
                
                if cache_data:
                    logger.info(f"✅ {period}缓存命中：{stock_code}, 数据量：{len(cache_data)}")
                    result[period] = cache_data
                else:
                    end_date = datetime.now().date()
                    start_date = end_date - timedelta(days=days)
                    
                    query = text("""
                        SELECT trade_date, open_price, close_price, high_price, low_price, volume, turnover
                        FROM stock_kline_data
                        WHERE stock_code = :stock_code
                        AND period = :period
                        AND trade_date >= :start_date
                        AND trade_date <= :end_date
                        ORDER BY trade_date ASC
                        LIMIT :limit
                    """)
                    
                    result_db = db.execute(query, {
                        'stock_code': stock_code,
                        'period': period,
                        'start_date': start_date,
                        'end_date': end_date,
                        'limit': days * 2
                    })
                    
                    kline_data = []
                    for row in result_db.fetchall():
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
                    
                    logger.info(f"获取{period}K 线数据成功：{stock_code}, 数据量：{len(kline_data)}")
                    result[period] = kline_data
                    
            except Exception as e:
                logger.error(f"获取{period}K 线数据失败 {stock_code}: {e}")
                result[period] = []
        
        return result


    def _calculate_multi_scale_features(
        self,
        daily_df: pd.DataFrame,
        weekly_df: Optional[pd.DataFrame] = None,
        monthly_df: Optional[pd.DataFrame] = None
    ) -> pd.DataFrame:
        """
        方案 C: 计算多尺度特征（日线 + 周线 + 月线融合）
        
        原理：同时使用不同时间粒度的数据，捕捉多周期趋势
        
        Args:
            daily_df: 日线数据 DataFrame
            weekly_df: 周线数据 DataFrame（可选）
            monthly_df: 月线数据 DataFrame（可选）
            
        Returns:
            添加了多尺度特征的 DataFrame
        """
        try:
            if daily_df is None or len(daily_df) == 0:
                logger.warning("日线数据为空，跳过月线特征计算")
                return daily_df
            
            df = daily_df.copy()
            
            # 周线特征
            if weekly_df is not None and len(weekly_df) > 0:
                weekly_df = weekly_df.copy()
                weekly_df['trade_date'] = pd.to_datetime(weekly_df['trade_date'])
                weekly_df = weekly_df.sort_values('trade_date').reset_index(drop=True)
                
                weekly_df['weekly_return_1w'] = weekly_df['close'].pct_change(1)
                weekly_df['weekly_return_2w'] = weekly_df['close'].pct_change(2)
                weekly_df['weekly_return_4w'] = weekly_df['close'].pct_change(4)
                weekly_df['weekly_ma5'] = weekly_df['close'].rolling(window=5).mean()
                weekly_df['weekly_ma10'] = weekly_df['close'].rolling(window=10).mean()
                weekly_df['weekly_momentum'] = weekly_df['close'] / weekly_df['close'].shift(4) - 1
                weekly_df['weekly_volatility'] = weekly_df['close'].pct_change().rolling(window=4).std()
                
                weekly_feature_cols = ['trade_date', 'weekly_return_1w', 'weekly_return_2w', 
                                       'weekly_return_4w', 'weekly_ma5', 'weekly_ma10',
                                       'weekly_momentum', 'weekly_volatility']
                
                weekly_df_merged = weekly_df[weekly_feature_cols].copy()
                for col in weekly_feature_cols:
                    if col != 'trade_date':
                        weekly_df_merged[f'weekly_{col}'] = weekly_df_merged[col]
                
                merge_cols = ['trade_date'] + [f'weekly_{col}' for col in weekly_feature_cols if col != 'trade_date']
                df = df.merge(weekly_df_merged[merge_cols], on='trade_date', how='left')
                
                weekly_cols = [f'weekly_{col}' for col in weekly_feature_cols if col != 'trade_date']
                df[weekly_cols] = df[weekly_cols].ffill().bfill()
                logger.info(f"添加周线特征：{len(weekly_cols)}个指标")
            
            # 月线特征
            if monthly_df is not None and len(monthly_df) > 0:
                monthly_df = monthly_df.copy()
                monthly_df['trade_date'] = pd.to_datetime(monthly_df['trade_date'])
                monthly_df = monthly_df.sort_values('trade_date').reset_index(drop=True)
                
                monthly_df['monthly_return_1m'] = monthly_df['close'].pct_change(1)
                monthly_df['monthly_return_3m'] = monthly_df['close'].pct_change(3)
                monthly_df['monthly_return_6m'] = monthly_df['close'].pct_change(6)
                monthly_df['monthly_ma5'] = monthly_df['close'].rolling(window=5).mean()
                monthly_df['monthly_ma10'] = monthly_df['close'].rolling(window=10).mean()
                monthly_df['monthly_momentum'] = monthly_df['close'] / monthly_df['close'].shift(3) - 1
                monthly_df['monthly_volatility'] = monthly_df['close'].pct_change().rolling(window=3).std()
                
                monthly_feature_cols = ['trade_date', 'monthly_return_1m', 'monthly_return_3m',
                                        'monthly_return_6m', 'monthly_ma5', 'monthly_ma10',
                                        'monthly_momentum', 'monthly_volatility']
                
                monthly_df_merged = monthly_df[monthly_feature_cols].copy()
                for col in monthly_feature_cols:
                    if col != 'trade_date':
                        monthly_df_merged[f'monthly_{col}'] = monthly_df_merged[col]
                
                merge_cols = ['trade_date'] + [f'monthly_{col}' for col in monthly_feature_cols if col != 'trade_date']
                df = df.merge(monthly_df_merged[merge_cols], on='trade_date', how='left')
                
                monthly_cols = [f'monthly_{col}' for col in monthly_feature_cols if col != 'trade_date']
                df[monthly_cols] = df[monthly_cols].ffill().bfill()
                logger.info(f"添加月线特征：{len(monthly_cols)}个指标")
            
            # 跨周期比率特征
            if 'weekly_ma5' in df.columns and 'close' in df.columns:
                df['daily_weekly_ratio'] = df['close'] / (df['weekly_ma5'] + 1e-10)
            
            if 'monthly_ma5' in df.columns and 'weekly_ma5' in df.columns:
                df['weekly_monthly_ratio'] = df['weekly_ma5'] / (df['monthly_ma5'] + 1e-10)
            
            # 填充 NaN 值
            multi_scale_cols = [col for col in df.columns if any(
                prefix in col for prefix in ['weekly_', 'monthly_', 'daily_weekly_', 'weekly_monthly_']
            )]
            
            if multi_scale_cols:
                df[multi_scale_cols] = df[multi_scale_cols].ffill().bfill()
                df[multi_scale_cols] = df[multi_scale_cols].fillna(df[multi_scale_cols].median())
            
            logger.info(f"多尺度特征计算完成，新增 {len(multi_scale_cols)} 个跨周期特征")
            return df
            
        except Exception as e:
            logger.error(f"计算多尺度特征失败：{e}")
            logger.warning("多尺度特征计算失败，降级为仅使用日线特征")
            return daily_df if daily_df is not None else pd.DataFrame()

    def _calculate_price_features(
        self,
        df: pd.DataFrame,
        config: Dict[str, Any]
    ) -> pd.DataFrame:
        """
        计算价格相关特征（增强版）
        【E2 方案】使用向量化滚动计算替代 pandas rolling，提速 5-10 倍
        """
        try:
            close = df['close'].values.astype(np.float64)
            high = df['high'].values.astype(np.float64)
            low = df['low'].values.astype(np.float64)
            open_price = df['open'].values.astype(np.float64)

            # 使用字典收集所有新列，最后一次性 concat 避免 DataFrame 碎片化
            new_columns = {}

            # 1. 收益率特征
            return_periods = [1, 3, 5, 10, 20]
            for period in return_periods:
                if period == 1:
                    # 修复广播问题：close[:-1] 长度减 1，需要在前面补 NaN
                    ret = np.diff(close) / close[:-1]
                    ret = np.insert(ret, 0, np.nan)
                else:
                    ret = np.diff(close, period) / close[:-period]
                    ret = np.insert(ret, np.arange(period), np.nan)
                new_columns[f'return_{period}d'] = ret

            # 对数收益率（更稳定）- 添加边界检查
            new_columns['log_return_1d'] = np.log(close / np.insert(close[:-1], 0, np.nan))
            if len(close) > 5:
                new_columns['log_return_5d'] = np.log(close / np.insert(close[:-5], np.arange(5), np.nan))
            else:
                new_columns['log_return_5d'] = np.full(len(close), np.nan)

            # 2. 价格动量 - 添加边界检查
            momentum_periods = [5, 10, 20, 60]
            for period in momentum_periods:
                if len(close) > period:
                    shifted = np.insert(close[:-period], np.arange(period), np.nan)
                    new_columns[f'price_momentum_{period}'] = close / shifted - 1
                else:
                    new_columns[f'price_momentum_{period}'] = np.full(len(close), np.nan)

            # 3. 波动率特征（滚动标准差）- 【E2 向量化】
            vol_periods = [5, 10, 20, 30]
            vol_results = {}
            # 修复：计算收益率时使用正确的对齐方式
            close_pct = np.insert(np.diff(close) / close[:-1], 0, np.nan)
            for period in vol_periods:
                vol_results[f'volatility_{period}'] = rolling_std(close_pct, period)
            new_columns.update(vol_results)

            # 波动率比率（短期/长期）
            new_columns['volatility_ratio_5_20'] = vol_results['volatility_5'] / (vol_results['volatility_20'] + 1e-10)

            # 4. 价格位置（当前价格在区间中的位置）- 【E2 向量化】- 添加边界检查
            position_periods = [10, 20, 60, 120]
            for period in position_periods:
                if len(close) >= period:
                    highest = rolling_max(close, period)
                    lowest = rolling_min(close, period)
                    new_columns[f'price_position_{period}'] = (close - lowest) / (highest - lowest + 1e-10)
                else:
                    new_columns[f'price_position_{period}'] = np.full(len(close), np.nan)

            # 5. 振幅特征
            amplitude = (high - low) / close
            new_columns['amplitude'] = amplitude
            new_columns['amplitude_ma5'] = rolling_mean(amplitude, 5)
            new_columns['amplitude_ma10'] = rolling_mean(amplitude, 10)

            # 6. 缺口特征
            gap = open_price / np.insert(close[:-1], 0, np.nan) - 1
            new_columns['gap'] = gap
            new_columns['gap_abs'] = np.abs(gap)
            new_columns['gap_direction'] = np.sign(gap)

            # 7. K 线形态特征
            new_columns['body_size'] = np.abs(close - open_price) / close
            new_columns['upper_shadow'] = (high - np.maximum(close, open_price)) / close
            new_columns['lower_shadow'] = (np.minimum(close, open_price) - low) / close
            new_columns['is_bullish'] = (close > open_price).astype(int)

            # 8. 价格相对强度
            new_columns['high_low_ratio'] = (close - low) / (high - low + 1e-10)

            # 9. 累计收益率（直接使用，不再滚动平均）- 添加边界检查
            if len(close) > 5:
                cum_ret_5 = np.diff(close, 5) / close[:-5]
                cum_ret_5 = np.insert(cum_ret_5, np.arange(5), np.nan)
                new_columns['cum_return_5d'] = cum_ret_5
            else:
                new_columns['cum_return_5d'] = np.full(len(close), np.nan)

            if len(close) > 10:
                cum_ret_10 = np.diff(close, 10) / close[:-10]
                cum_ret_10 = np.insert(cum_ret_10, np.arange(10), np.nan)
                new_columns['cum_return_10d'] = cum_ret_10
            else:
                new_columns['cum_return_10d'] = np.full(len(close), np.nan)

            # 一次性添加所有新列（转换为 Series 以保持索引）
            if new_columns:
                df = pd.concat([df, pd.DataFrame(new_columns, index=df.index)], axis=1)

            # 重置索引以确保索引连续
            df = df.reset_index(drop=True)

            logger.debug(f"价格特征计算完成，添加特征数：{len([c for c in df.columns if 'return' in c or 'momentum' in c or 'volatility' in c or 'price' in c or 'amplitude' in c or 'gap' in c or 'body' in c or 'shadow' in c])}")
            return df
            
        except Exception as e:
            logger.error(f"计算价格特征失败：{e}")
            raise

    def _calculate_technical_features(
        self,
        df: pd.DataFrame,
        config: Dict[str, Any]
    ) -> pd.DataFrame:
        """
        计算技术指标特征（增强版）
        【E2 方案】使用向量化滚动计算替代 pandas rolling，提速 5-10 倍
        """
        try:
            close = df['close'].values.astype(np.float64)
            high = df['high'].values.astype(np.float64)
            low = df['low'].values.astype(np.float64)
            volume = df['volume'].values.astype(np.float64)
            n = len(close)

            # 使用字典收集所有新列，最后一次性 concat 避免 DataFrame 碎片化
            new_columns = {}

            # ==================== 趋势指标 ====================
            # 1. 移动平均线 (MA) - 【E2 向量化】
            ma_periods = config.get('ma_periods', [5, 10, 20, 60])
            ma_results = {}
            for period in ma_periods:
                ma_results[period] = rolling_mean(close, period)
                new_columns[f'ma_{period}'] = ma_results[period]
                new_columns[f'ma_{period}_ratio'] = close / (ma_results[period] + 1e-10) - 1

            # 2. 指数移动平均线 (EMA) - 保持 pandas ewm（scipy 不支持指数加权）
            ema_periods = [12, 26, 50]
            ema_results = {}
            for period in ema_periods:
                ema_arr = pd.Series(close).ewm(span=period, adjust=False).mean().values
                ema_results[period] = ema_arr
                new_columns[f'ema_{period}'] = ema_arr

            # EMA 交叉信号
            new_columns['ema_ratio'] = ema_results[12] / (ema_results[26] + 1e-10) - 1

            # 3. MACD 指标 - 保持 pandas ewm
            macd_params = config.get('macd_params', {'fast': 12, 'slow': 26, 'signal': 9})
            ema_fast = pd.Series(close).ewm(span=macd_params['fast'], adjust=False).mean().values
            ema_slow = pd.Series(close).ewm(span=macd_params['slow'], adjust=False).mean().values
            macd = ema_fast - ema_slow
            new_columns['macd'] = macd
            macd_signal = pd.Series(macd).ewm(span=macd_params['signal'], adjust=False).mean().values
            new_columns['macd_signal'] = macd_signal
            new_columns['macd_hist'] = macd - macd_signal
            new_columns['macd_direction'] = np.sign(np.diff(macd, prepend=np.nan))

            # ==================== 动量指标 ====================
            # 4. RSI 指标 - 【E2 向量化】
            rsi_period = config.get('rsi_period', 6)
            delta = np.diff(close, prepend=np.nan)
            gain = np.where(delta > 0, delta, 0)
            loss = np.where(delta < 0, -delta, 0)
            avg_gain = rolling_mean(gain, rsi_period)
            avg_loss = rolling_mean(loss, rsi_period)
            rs = avg_gain / (avg_loss + 1e-10)
            rsi = 100 - (100 / (1 + rs))
            new_columns['rsi'] = rsi
            new_columns['rsi_change'] = np.diff(rsi, prepend=np.nan)

            # 5. KDJ 指标 - 【E2 向量化】
            low_9 = rolling_min(low, 9)
            high_9 = rolling_max(high, 9)
            rsv = (close - low_9) / (high_9 - low_9 + 1e-10) * 100
            kdj_k = pd.Series(rsv).ewm(alpha=1/3, adjust=False).mean().values
            kdj_d = pd.Series(kdj_k).ewm(alpha=1/3, adjust=False).mean().values
            new_columns['kdj_k'] = kdj_k
            new_columns['kdj_d'] = kdj_d
            new_columns['kdj_j'] = 3 * kdj_k - 2 * kdj_d

            # 6. Williams %R 指标 - 【E2 向量化】
            williams_period = 14
            highest_high = rolling_max(high, williams_period)
            lowest_low = rolling_min(low, williams_period)
            new_columns['williams_r'] = -100 * (highest_high - close) / (highest_high - lowest_low + 1e-10)

            # 7. ROC (Rate of Change) 变化率指标 - 【E2 向量化】- 添加边界检查
            roc_periods = [5, 10, 20]
            for period in roc_periods:
                if len(close) > period:
                    shifted = np.insert(close[:-period], np.arange(period), np.nan)
                    new_columns[f'roc_{period}'] = (close - shifted) / (shifted + 1e-10) * 100
                else:
                    new_columns[f'roc_{period}'] = np.full(len(close), np.nan)

            # 8. CCI (Commodity Channel Index) 商品通道指数 - 【E2 向量化 + 优化 2.1】
            cci_period = 20
            tp = (high + low + close) / 3
            ma_tp = rolling_mean(tp, cci_period)
            # 【优化 2.1】向量化 MAD 计算，替代 O(n*window) 循环
            # 使用 pandas rolling 计算平均绝对偏差
            mad_tp = pd.Series(tp).rolling(window=cci_period).apply(
                lambda x: np.mean(np.abs(x - np.mean(x))), raw=True
            ).values
            new_columns['cci'] = (tp - ma_tp) / (0.015 * mad_tp + 1e-10)

            # ==================== 波动率指标 ====================
            # 9. 布林带 - 【E2 向量化】
            bb_period = 20
            bb_middle = rolling_mean(close, bb_period)
            bb_std = rolling_std(close, bb_period)
            bb_upper = bb_middle + 2 * bb_std
            bb_lower = bb_middle - 2 * bb_std
            new_columns['bb_middle'] = bb_middle
            new_columns['bb_upper'] = bb_upper
            new_columns['bb_lower'] = bb_lower
            new_columns['bb_position'] = (close - bb_lower) / (bb_upper - bb_lower + 1e-10)
            bb_width = (bb_upper - bb_lower) / (bb_middle + 1e-10)
            new_columns['bb_width'] = bb_width
            bb_width_quantile = rolling_quantile(bb_width, 20, 0.1)
            new_columns['bb_squeeze'] = (bb_width < bb_width_quantile).astype(int)

            # 10. ATR (Average True Range) 平均真实波幅 - 【E2 向量化】
            atr_period = 14
            tr1 = high - low
            tr2 = np.abs(high - np.insert(close[:-1], 0, np.nan))
            tr3 = np.abs(low - np.insert(close[:-1], 0, np.nan))
            tr = np.maximum.reduce([tr1, tr2, tr3])
            atr = rolling_mean(tr, atr_period)
            new_columns['atr'] = atr
            new_columns['atr_ratio'] = atr / (close + 1e-10)

            # 11. 历史波动率 - 【E2 向量化】
            vol_periods = [10, 20, 30]
            close_pct = np.diff(close, prepend=np.nan) / close
            for period in vol_periods:
                new_columns[f'volatility_{period}'] = rolling_std(close_pct, period)

            # ==================== 压力支撑指标 ====================
            # 12. 价格位置指标 - 【E2 向量化】
            position_periods = [20, 60, 120]
            for period in position_periods:
                highest = rolling_max(high, period)
                lowest = rolling_min(low, period)
                new_columns[f'price_position_{period}'] = (close - lowest) / (highest - lowest + 1e-10)

            # 13. 通道突破信号 - 【E2 向量化】
            breakout_periods = [20, 60]
            for period in breakout_periods:
                highest = rolling_max(high, period)
                lowest = rolling_min(low, period)
                new_columns[f'breakout_{period}'] = (close >= highest).astype(int) - (close <= lowest).astype(int)

            # 14. 价格动量 - 【E2 向量化】- 添加边界检查
            momentum_periods = [5, 10, 20]
            for period in momentum_periods:
                if len(close) > period:
                    shifted = np.insert(close[:-period], np.arange(period), np.nan)
                    new_columns[f'momentum_{period}'] = close - shifted
                    new_columns[f'momentum_ratio_{period}'] = close / (shifted + 1e-10) - 1
                else:
                    new_columns[f'momentum_{period}'] = np.full(len(close), np.nan)
                    new_columns[f'momentum_ratio_{period}'] = np.full(len(close), np.nan)

            # 一次性添加所有新列
            if new_columns:
                df = pd.concat([df, pd.DataFrame(new_columns)], axis=1)

            # 重置索引以确保索引连续
            df = df.reset_index(drop=True)

            logger.debug(f"技术指标特征计算完成，共{len([c for c in df.columns if 'ma' in c or 'ema' in c or 'rsi' in c or 'macd' in c or 'kdj' in c or 'bb' in c or 'atr' in c or 'volatility' in c or 'momentum' in c])}个指标")
            return df

        except Exception as e:
            logger.error(f"计算技术指标特征失败：{e}")
            raise

    def _calculate_volume_features(
        self,
        df: pd.DataFrame,
        config: Dict[str, Any]
    ) -> pd.DataFrame:
        """
        计算成交量相关特征（增强版）

        包含以下指标：
        1. 成交量变化率
        2. 成交量移动平均
        3. 量价关系
        4. 成交额特征
        5. OBV 能量潮
        6. 成交量相对位置
        """
        try:
            close = df['close']
            volume = df['volume']
            turnover = df['turnover']

            # 使用字典收集所有新列，最后一次性 concat 避免 DataFrame 碎片化
            new_columns = {}

            # 1. 成交量变化率
            new_columns['volume_change'] = volume.pct_change(1)
            new_columns['volume_change_3d'] = volume.pct_change(3)
            new_columns['volume_change_5d'] = volume.pct_change(5)

            # 2. 成交量移动平均
            volume_ma_periods = [5, 10, 20]
            volume_ma_results = {}
            for period in volume_ma_periods:
                volume_ma_results[period] = volume.rolling(window=period).mean()
                new_columns[f'volume_ma{period}'] = volume_ma_results[period]

            # 使用已计算的 volume_ma_results，避免依赖未存在的 df 列
            new_columns['volume_ratio'] = volume / volume_ma_results[5]
            new_columns['volume_ratio_ma10'] = volume / volume_ma_results[10]

            # 3. 量价关系
            new_columns['price_volume_corr'] = close.rolling(window=10).corr(volume)

            # 量价配合信号
            price_up = close.diff() > 0
            volume_up = volume.diff() > 0
            new_columns['volume_price_sync'] = (price_up == volume_up).astype(int)

            # 4. 成交额特征
            turnover_ma_results = {}
            new_columns['turnover_change'] = turnover.pct_change(1)
            new_columns['turnover_change_3d'] = turnover.pct_change(3)
            turnover_ma_results[5] = turnover.rolling(window=5).mean()
            turnover_ma_results[10] = turnover.rolling(window=10).mean()
            new_columns['turnover_ma5'] = turnover_ma_results[5]
            new_columns['turnover_ma10'] = turnover_ma_results[10]
            new_columns['turnover_ratio'] = turnover / turnover_ma_results[5]

            # 5. OBV 能量潮 (On-Balance Volume)
            direction = np.sign(close.diff())
            obv = (volume * direction).cumsum()
            new_columns['obv'] = obv
            new_columns['obv_ma5'] = pd.Series(obv).rolling(window=5).mean()
            new_columns['obv_ma10'] = pd.Series(obv).rolling(window=10).mean()
            new_columns['obv_change'] = pd.Series(obv).pct_change(1)

            # 6. 成交量相对位置
            vol_positions = {}
            vol_periods = [20, 60]
            for period in vol_periods:
                vol_max = volume.rolling(window=period).max()
                vol_min = volume.rolling(window=period).min()
                vol_positions[f'volume_position_{period}'] = (volume - vol_min) / (vol_max - vol_min + 1e-10)
            new_columns.update(vol_positions)

            # 7. 成交量突破信号
            volume_breakouts = {}
            for period in [5, 10, 20]:
                vol_max = volume.rolling(window=period).max()
                volume_breakouts[f'volume_breakout_{period}'] = (volume >= vol_max).astype(int)
            new_columns.update(volume_breakouts)

            # 8. 量比指标（使用已计算的 volume_ma_results）
            new_columns['volume_ratio_5d'] = volume / volume_ma_results[5]
            new_columns['volume_ratio_10d'] = volume / volume_ma_results[10]

            # 9. 换手率相关特征
            estimated_volume_shares = turnover / (close + 1e-10)
            new_columns['turnover_velocity'] = estimated_volume_shares.diff()

            # 10. 成交量波动率
            new_columns['volume_volatility'] = volume.pct_change().rolling(window=10).std()

            # 一次性添加所有新列，避免 DataFrame 碎片化
            if new_columns:
                df = pd.concat([df, pd.DataFrame(new_columns)], axis=1)

            # 重置索引以确保索引连续
            df = df.reset_index(drop=True)

            logger.debug(f"成交量特征计算完成，共{len([c for c in df.columns if 'volume' in c or 'turnover' in c or 'obv' in c])}个指标")
            return df

        except Exception as e:
            logger.error(f"计算成交量特征失败：{e}")
            raise

    async def _calculate_external_features(
        self,
        df: pd.DataFrame,
        config: Dict[str, Any],
        db: Session
    ) -> pd.DataFrame:
        """
        计算外部特征（方案 E：外部特征引入）

        包含以下指标：
        1. 大盘指数收益率（上证指数、深证成指等）
        2. 个股相对大盘的超额收益
        3. 市场情绪指标（涨跌家数比、换手率等）
        4. 北向资金流向（如有数据）

        Args:
            df: 股票特征 DataFrame
            config: 特征配置
            db: 数据库会话

        Returns:
            添加了外部特征的 DataFrame
        """
        try:
            if not config.get('external_features', True):
                logger.debug("外部特征已禁用")
                return df

            # 获取配置的大盘指数代码列表
            market_index_codes = config.get('market_index_codes', ['1A0001', '399001'])
            lookback_window = config.get('lookback_window', 10)

            # 获取日期范围用于同步指数数据
            if 'trade_date' not in df.columns or len(df) == 0:
                logger.warning("DataFrame 为空或缺少 trade_date 列，跳过外部特征计算")
                return df

            min_date = df['trade_date'].min()
            max_date = df['trade_date'].max()

            # 为每个大盘指数计算特征
            for index_code in market_index_codes:
                logger.info(f"计算外部特征：获取指数 {index_code} 数据")

                # 获取指数数据
                index_data = await self._get_market_index_data(index_code, lookback_window + 50, db)

                if not index_data or len(index_data) == 0:
                    logger.warning(f"无法获取指数 {index_code} 数据，跳过该指数")
                    continue

                # 转换为 DataFrame
                index_df = pd.DataFrame(index_data)
                index_df['trade_date'] = pd.to_datetime(index_df['trade_date'])
                index_df = index_df.sort_values('trade_date').reset_index(drop=True)

                # 计算指数收益率
                index_df[f'index_return_1d_{index_code}'] = index_df['close'].pct_change(1)
                index_df[f'index_return_3d_{index_code}'] = index_df['close'].pct_change(3)
                index_df[f'index_return_5d_{index_code}'] = index_df['close'].pct_change(5)

                # 指数动量
                index_df[f'index_momentum_{index_code}'] = index_df['close'] / index_df['close'].shift(5) - 1

                # 指数波动率
                index_df[f'index_volatility_{index_code}'] = index_df['close'].pct_change().rolling(window=5).std()

                # 将指数特征合并到股票数据
                # 使用 trade_date 作为键进行左连接
                df = df.merge(
                    index_df[['trade_date', f'index_return_1d_{index_code}',
                              f'index_return_3d_{index_code}', f'index_return_5d_{index_code}',
                              f'index_momentum_{index_code}', f'index_volatility_{index_code}']],
                    on='trade_date',
                    how='left'
                )

                logger.info(f"已添加指数 {index_code} 的特征")

            # 计算相对强弱指标（个股相对于大盘的表现）
            for index_code in market_index_codes:
                return_col = f'index_return_1d_{index_code}'
                if return_col in df.columns:
                    # 超额收益 = 个股收益 - 指数收益
                    if 'return_1d' in df.columns:
                        df[f'excess_return_{index_code}'] = df['return_1d'] - df[return_col]

                    # 相对强度 = 个股价格 / 指数价格
                    if 'close' in df.columns and 'close' in index_df.columns:
                        # 重新获取指数 close 用于计算
                        index_close_map = index_df.set_index('trade_date')['close']
                        df[f'relative_strength_{index_code}'] = df.apply(
                            lambda row: row['close'] / index_close_map.get(row['trade_date'], np.nan)
                            if pd.notna(row['trade_date']) else np.nan,
                            axis=1
                        )

            # 市场情绪代理指标（使用全市场成交量/个股成交量的比率）
            # 这里简化处理，使用指数成交量作为市场情绪代理
            for index_code in market_index_codes:
                if 'volume' in df.columns:
                    # 获取指数成交量
                    index_volume_map = index_df.set_index('trade_date')['volume'] if 'volume' in index_df.columns else None
                    if index_volume_map is not None:
                        df[f'market_volume_{index_code}'] = df.apply(
                            lambda row: index_volume_map.get(row['trade_date'], np.nan)
                            if pd.notna(row['trade_date']) else np.nan,
                            axis=1
                        )
                        # 量比（个股成交量/市场成交量）
                        df[f'volume_ratio_market_{index_code}'] = df['volume'] / (df[f'market_volume_{index_code}'] + 1e-10)

            # 填充 NaN 值（使用向前填充，然后使用中位数）
            external_feature_cols = [col for col in df.columns if any(
                prefix in col for prefix in ['index_', 'excess_', 'relative_', 'market_volume_', 'volume_ratio_market_']
            )]

            if external_feature_cols:
                df[external_feature_cols] = df[external_feature_cols].ffill().bfill()
                # 如果还有 NaN，使用中位数填充
                df[external_feature_cols] = df[external_feature_cols].fillna(df[external_feature_cols].median())

            logger.info(f"外部特征计算完成，新增 {len(external_feature_cols)} 个外部特征")
            return df

        except Exception as e:
            logger.error(f"计算外部特征失败：{e}")
            # 降级处理：返回原始 DataFrame，不添加外部特征
            logger.warning("外部特征计算失败，降级为不使用外部特征")
            return df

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
            # KNN 预测要求：必须使用最新 200 天数据，不允许降级
            if len(kline_data) < 200:
                raise ValueError(f"数据不足：{len(kline_data)}天，需要至少 200 天")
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

            # KNN 预测要求：必须使用最新 200 天数据，不允许降级
            if len(df) < 200:
                raise ValueError(f"数据不足：{len(df)}天，需要至少 200 天")

            # 使用线程池并行计算各类特征
            with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                # 提交特征计算任务
                future_price = executor.submit(self._calculate_price_features, df.copy(), feature_config)
                future_technical = executor.submit(self._calculate_technical_features, df.copy(), feature_config)
                future_volume = executor.submit(self._calculate_volume_features, df.copy(), feature_config)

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

            # 方案 E: 外部特征引入（大盘指数、市场情绪等）
            if feature_config.get('external_features', True) and db is not None:
                features_df = await self._calculate_external_features(features_df, feature_config, db)


            # 智能NaN处理：保留最新数据，只对训练集进行dropna
            latest_price = float(features_df['close'].iloc[-1])
            latest_date = features_df['trade_date'].iloc[-1]

            # 删除关键字段有NaN的行
            critical_columns = ['close', 'high', 'low', 'open', 'volume']
            available_critical = [col for col in critical_columns if col in features_df.columns]
            training_df = features_df.dropna(subset=available_critical)

            # 删除滚动特征不足的行
            min_history = 130  # 120 (最大窗口) + 10 (额外缓冲)
            if len(training_df) > min_history:
                training_df = training_df.iloc[min_history:].copy()
                logger.info(f"删除前{min_history}行以确保滚动特征有效性")
            
            # 对于剩余的NaN，使用中位数填充
            numeric_columns = training_df.select_dtypes(include=[np.number]).columns
            non_rolling_columns = [col for col in numeric_columns if 'rolling' not in col.lower()]
            if len(non_rolling_columns) > 0:
                medians = training_df[non_rolling_columns].median()
                for col in non_rolling_columns:
                    training_df[col] = training_df[col].fillna(medians[col])

            # 最终清理：删除仍有NaN的行
            training_df = training_df.dropna()

            # 数据不足时抛出异常，不再使用降级策略
            if len(training_df) < 20:
                raise ValueError(f"数据不足：{len(training_df)}天，需要至少 20 天")
            features_df = training_df.reset_index(drop=True)

            logger.info(f"并行特征提取完成: {stock_code}, 特征维度: {features_df.shape}")
            return features_df

        except Exception as e:
            # 数据不足等情况直接跳过，不打印错误日志
            logger.debug(f"并行提取特征跳过 {stock_code}: {e}")
            # 降级为串行计算
            return await self.extract_features(stock_code, lookback_days, feature_config, db)

    def get_feature_names(self, df: pd.DataFrame) -> List[str]:
        """获取特征列名"""
        exclude_cols = ['trade_date', 'open', 'close', 'high', 'low', 'volume', 'turnover']
        return [col for col in df.columns if col not in exclude_cols]


# 全局服务实例
feature_engineering_service = FeatureEngineeringService()

