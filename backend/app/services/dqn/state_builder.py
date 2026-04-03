"""
状态构建器
==========
负责构建DQN训练的状态向量
"""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Any, Optional
from datetime import date, datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.services.feature_engineering_service import FeatureEngineeringService
from app.services.technical_service import TechnicalIndicatorService
from app.core.dqn_config import DEFAULT_STATE_FEATURES, ALL_FEATURE_NAMES

logger = logging.getLogger(__name__)


class StateBuilder:
    """状态构建器"""
    
    def __init__(
        self,
        db: Session,
        feature_service: FeatureEngineeringService,
        technical_service: TechnicalIndicatorService,
        selected_feature_names: Optional[List[str]] = None,
    ):
        """
        初始化状态构建器
        
        Args:
            db: 数据库会话
            feature_service: 特征工程服务
            technical_service: 技术指标服务
            selected_feature_names: 选中的特征名列表，None 表示使用全部特征（与 ALL_FEATURE_NAMES 顺序一致）
        """
        self.db = db
        self.feature_service = feature_service
        self.technical_service = technical_service
        self.state_features_config = DEFAULT_STATE_FEATURES
        self.selected_feature_names = selected_feature_names if selected_feature_names is not None else ALL_FEATURE_NAMES
        
        # 阶段一优化：特征预计算缓存（避免重复计算）
        self._feature_cache: Dict[str, Dict[str, Any]] = {}  # {stock_code: {date: features}}
        self._cache_max_size = 50  # 最多缓存 50 只股票
        
        logger.info("状态构建器初始化完成（启用特征缓存）")
    
    def build_state(
        self,
        stock_code: str,
        current_date: date,
        cash: float,
        shares_held: int,
        lookback_days: int = 30
    ) -> np.ndarray:
        """
        构建状态向量
        
        Args:
            stock_code: 股票代码
            current_date: 当前日期
            cash: 当前现金
            shares_held: 当前持股数
            lookback_days: 回看天数
            
        Returns:
            状态向量（numpy数组）
        """
        try:
            state_features = {}
            
            # 1. 获取价格特征
            price_features = self._get_price_features(
                stock_code, current_date, lookback_days
            )
            state_features.update(price_features)
            
            # 2. 获取技术指标
            technical_features = self._get_technical_indicators(
                stock_code, current_date
            )
            state_features.update(technical_features)
            
            # 3. 获取成交量特征
            volume_features = self._get_volume_features(
                stock_code, current_date, lookback_days
            )
            state_features.update(volume_features)
            
            # 阶段一优化：保存特征到缓存
            if stock_code not in self._feature_cache:
                self._feature_cache[stock_code] = {}
            self._feature_cache[stock_code][current_date] = state_features.copy()
            
            # 限制缓存大小
            if len(self._feature_cache) > self._cache_max_size:
                # 删除最旧的缓存
                oldest_stock = next(iter(self._feature_cache))
                del self._feature_cache[oldest_stock]
            
            # 4. 获取持仓特征
            portfolio_features = self._get_portfolio_features(
                stock_code, current_date, cash, shares_held
            )
            state_features.update(portfolio_features)
            
            # 5. 获取市场特征（简化版，使用价格数据的统计特征）
            market_features = self._get_market_features(
                stock_code, current_date, lookback_days
            )
            state_features.update(market_features)
            
            # 6. 获取方向特征
            direction_features = self._get_direction_features(
                stock_code, current_date, lookback_days
            )
            state_features.update(direction_features)
            
            # 7. 归一化特征
            normalized_state = self._normalize_features(state_features)
            
            return normalized_state
            
        except Exception as e:
            logger.error(f"构建状态失败: {e}", exc_info=True)
            # 返回零向量作为fallback
            return np.zeros(self._get_state_dimension())
    
    def get_state_dimension(self) -> int:
        """获取状态维度（公开方法，供环境等使用）"""
        return self._get_state_dimension()
    
    def _get_state_dimension(self) -> int:
        """获取状态维度"""
        if self.selected_feature_names is not None:
            return len(self.selected_feature_names)
        total_dim = 0
        for feature_list in self.state_features_config.values():
            total_dim += len(feature_list)
        return total_dim
    
    def _features_to_state(
        self,
        features: Dict[str, Any],
        cash: float,
        shares_held: int
    ) -> np.ndarray:
        """
        将特征字典转换为状态向量（辅助方法，用于缓存命中时快速返回）
        
        Args:
            features: 预计算的特征字典
            cash: 当前现金
            shares_held: 当前持股数
            
        Returns:
            状态向量
        """
        state_list = []
        
        # 1. 价格特征
        for feat in self.state_features_config.get("price_features", []):
            if feat in features:
                state_list.append(features[feat])
        
        # 2. 技术指标
        for feat in self.state_features_config.get("technical_indicators", []):
            if feat in features:
                state_list.append(features[feat])
        
        # 3. 成交量特征
        for feat in self.state_features_config.get("volume_features", []):
            if feat in features:
                state_list.append(features[feat])
        
        # 4. 持仓特征
        portfolio_features = {
            "cash_ratio": cash / (cash + shares_held * features.get("current_price", 1)) if (cash + shares_held * features.get("current_price", 1)) > 0 else 0.0,
            "shares_ratio": 0.5,  # 简化处理
            "asset_ratio": 1.0,
            "position_ratio": shares_held * features.get("current_price", 1) / (cash + shares_held * features.get("current_price", 1)) if (cash + shares_held * features.get("current_price", 1)) > 0 else 0.0,
        }
        for feat in self.state_features_config.get("portfolio_features", []):
            state_list.append(portfolio_features.get(feat, 0.0))
        
        # 5. 市场特征
        for feat in self.state_features_config.get("market_features", []):
            if feat in features:
                state_list.append(features[feat])
        
        # 6. 方向特征
        for feat in self.state_features_config.get("direction_features", []):
            if feat in features:
                state_list.append(features[feat])
        
        return np.array(state_list, dtype=np.float32)

    def _get_price_features(
        self,
        stock_code: str,
        current_date: date,
        lookback_days: int
    ) -> Dict[str, float]:
        """获取价格特征"""
        try:
            # 获取历史价格数据
            end_date = current_date
            start_date = end_date - timedelta(days=lookback_days * 2)
            
            query = text("""
                SELECT trade_date, close_price, open_price, high_price, low_price
                FROM stock_kline_data
                WHERE stock_code = :stock_code
                AND period = 'daily'
                AND trade_date >= :start_date
                AND trade_date <= :end_date
                ORDER BY trade_date ASC
            """)
            
            result = self.db.execute(query, {
                'stock_code': stock_code,
                'start_date': start_date,
                'end_date': end_date
            })
            
            rows = result.fetchall()
            if not rows:
                return self._get_default_price_features()
            
            # 转换为DataFrame
            prices = []
            for row in rows:
                if row[1] and row[1] > 0:  # close_price存在且大于0
                    prices.append({
                        'date': row[0],
                        'close': float(row[1]),
                        'open': float(row[2]) if row[2] else float(row[1]),
                        'high': float(row[3]) if row[3] else float(row[1]),
                        'low': float(row[4]) if row[4] else float(row[1]),
                    })
            
            if len(prices) < 5:
                return self._get_default_price_features()
            
            df = pd.DataFrame(prices)
            df = df.sort_values('date').reset_index(drop=True)
            
            current_price = df['close'].iloc[-1]
            
            # 计算相对价格
            ma5 = df['close'].tail(5).mean() if len(df) >= 5 else current_price
            ma10 = df['close'].tail(10).mean() if len(df) >= 10 else current_price
            ma20 = df['close'].tail(20).mean() if len(df) >= 20 else current_price
            
            # 计算价格变化
            price_change_1 = (df['close'].iloc[-1] - df['close'].iloc[-2]) / df['close'].iloc[-2] if len(df) >= 2 else 0.0
            price_change_5 = (df['close'].iloc[-1] - df['close'].iloc[-6]) / df['close'].iloc[-6] if len(df) >= 6 else 0.0
            price_change_10 = (df['close'].iloc[-1] - df['close'].iloc[-11]) / df['close'].iloc[-11] if len(df) >= 11 else 0.0
            
            return {
                'current_price': self._normalize_price(current_price),
                'relative_price_5': current_price / ma5 if ma5 > 0 else 1.0,
                'relative_price_10': current_price / ma10 if ma10 > 0 else 1.0,
                'relative_price_20': current_price / ma20 if ma20 > 0 else 1.0,
                'price_change_1': price_change_1,
                'price_change_5': price_change_5,
                'price_change_10': price_change_10,
            }
            
        except Exception as e:
            logger.error(f"获取价格特征失败: {e}")
            return self._get_default_price_features()
    
    def _get_technical_indicators(
        self,
        stock_code: str,
        current_date: date
    ) -> Dict[str, float]:
        """获取技术指标"""
        try:
            # 获取最近60天的数据用于计算技术指标
            end_date = current_date
            start_date = end_date - timedelta(days=100)
            
            query = text("""
                SELECT trade_date, close_price, high_price, low_price, volume
                FROM stock_kline_data
                WHERE stock_code = :stock_code
                AND period = 'daily'
                AND trade_date >= :start_date
                AND trade_date <= :end_date
                ORDER BY trade_date ASC
            """)
            
            result = self.db.execute(query, {
                'stock_code': stock_code,
                'start_date': start_date,
                'end_date': end_date
            })
            
            rows = result.fetchall()
            if not rows:
                return self._get_default_technical_features()
            
            # 转换为DataFrame
            df_data = []
            for row in rows:
                # SQL查询返回: trade_date(0), close_price(1), high_price(2), low_price(3), volume(4)
                if len(row) >= 5 and row[1] and row[1] > 0:  # 确保有足够的列且close_price存在
                    df_data.append({
                        'close': float(row[1]),
                        'high': float(row[2]) if len(row) > 2 and row[2] else float(row[1]),
                        'low': float(row[3]) if len(row) > 3 and row[3] else float(row[1]),
                        'volume': int(row[4]) if len(row) > 4 and row[4] else 0,
                    })
            
            if len(df_data) < 30:
                return self._get_default_technical_features()
            
            df = pd.DataFrame(df_data)
            
            # 计算RSI
            rsi_6 = self._calculate_rsi(df['close'], 6)
            rsi_12 = self._calculate_rsi(df['close'], 12)
            
            # 计算MACD
            macd_result = self._calculate_macd(df['close'])
            
            # 计算KDJ
            kdj_result = self._calculate_kdj(df['high'], df['low'], df['close'])
            
            return {
                'rsi_6': rsi_6 / 100.0 if not np.isnan(rsi_6) else 0.5,
                'rsi_12': rsi_12 / 100.0 if not np.isnan(rsi_12) else 0.5,
                'rsi_24': 0.5,  # 简化处理
                'macd': macd_result.get('macd', 0.0),
                'macd_signal': macd_result.get('signal', 0.0),
                'macd_hist': macd_result.get('hist', 0.0),
                'kdj_k': kdj_result.get('k', 50.0) / 100.0,
                'kdj_d': kdj_result.get('d', 50.0) / 100.0,
                'kdj_j': kdj_result.get('j', 50.0) / 100.0,
            }
            
        except Exception as e:
            logger.error(f"获取技术指标失败: {e}")
            return self._get_default_technical_features()
    
    def _get_volume_features(
        self,
        stock_code: str,
        current_date: date,
        lookback_days: int
    ) -> Dict[str, float]:
        """获取成交量特征"""
        try:
            end_date = current_date
            start_date = end_date - timedelta(days=lookback_days * 2)
            
            query = text("""
                SELECT trade_date, volume
                FROM stock_kline_data
                WHERE stock_code = :stock_code
                AND period = 'daily'
                AND trade_date >= :start_date
                AND trade_date <= :end_date
                ORDER BY trade_date ASC
            """)
            
            result = self.db.execute(query, {
                'stock_code': stock_code,
                'start_date': start_date,
                'end_date': end_date
            })
            
            rows = result.fetchall()
            if not rows:
                return self._get_default_volume_features()
            
            volumes = [float(row[1]) for row in rows if row[1] and row[1] > 0]
            if len(volumes) < 5:
                return self._get_default_volume_features()
            
            current_volume = volumes[-1]
            avg_volume_5 = np.mean(volumes[-5:]) if len(volumes) >= 5 else current_volume
            avg_volume_20 = np.mean(volumes[-20:]) if len(volumes) >= 20 else current_volume
            
            volume_change = (volumes[-1] - volumes[-2]) / volumes[-2] if len(volumes) >= 2 else 0.0
            
            return {
                'volume_ratio_5': current_volume / avg_volume_5 if avg_volume_5 > 0 else 1.0,
                'volume_ratio_20': current_volume / avg_volume_20 if avg_volume_20 > 0 else 1.0,
                'volume_change': volume_change,
            }
            
        except Exception as e:
            logger.error(f"获取成交量特征失败: {e}")
            return self._get_default_volume_features()
    
    def _get_portfolio_features(
        self,
        stock_code: str,
        current_date: date,
        cash: float,
        shares_held: int
    ) -> Dict[str, float]:
        """获取持仓特征"""
        try:
            # 获取当前价格
            query = text("""
                SELECT close_price
                FROM stock_kline_data
                WHERE stock_code = :stock_code
                AND period = 'daily'
                AND trade_date <= :current_date
                ORDER BY trade_date DESC
                LIMIT 1
            """)
            
            result = self.db.execute(query, {
                'stock_code': stock_code,
                'current_date': current_date
            })
            
            row = result.fetchone()
            if not row or not row[0]:
                return self._get_default_portfolio_features()
            
            current_price = float(row[0])
            total_asset = cash + shares_held * current_price
            
            # 假设初始资产为100000（可以从配置中获取）
            initial_balance = 100000.0
            
            return {
                'cash_ratio': cash / initial_balance if initial_balance > 0 else 0.0,
                'shares_ratio': shares_held / 10000.0,  # 归一化持股数
                'asset_ratio': total_asset / initial_balance if initial_balance > 0 else 1.0,
                'position_ratio': (shares_held * current_price) / total_asset if total_asset > 0 else 0.0,
            }
            
        except Exception as e:
            logger.error(f"获取持仓特征失败: {e}")
            return self._get_default_portfolio_features()
    
    def _get_market_features(
        self,
        stock_code: str,
        current_date: date,
        lookback_days: int
    ) -> Dict[str, float]:
        """获取市场特征（简化版）"""
        try:
            end_date = current_date
            start_date = end_date - timedelta(days=lookback_days * 2)
            
            query = text("""
                SELECT trade_date, close_price
                FROM stock_kline_data
                WHERE stock_code = :stock_code
                AND period = 'daily'
                AND trade_date >= :start_date
                AND trade_date <= :end_date
                ORDER BY trade_date ASC
            """)
            
            result = self.db.execute(query, {
                'stock_code': stock_code,
                'start_date': start_date,
                'end_date': end_date
            })
            
            rows = result.fetchall()
            if not rows or len(rows) < 10:
                return self._get_default_market_features()
            
            prices = [float(row[1]) for row in rows if row[1] and row[1] > 0]
            if len(prices) < 10:
                return self._get_default_market_features()
            
            # 计算收益率
            returns_5 = [(prices[i] - prices[i-1]) / prices[i-1] for i in range(-5, 0) if i > 0]
            returns_10 = [(prices[i] - prices[i-1]) / prices[i-1] for i in range(-10, 0) if i > 0]
            
            market_trend_5 = np.mean(returns_5) if returns_5 else 0.0
            market_trend_10 = np.mean(returns_10) if returns_10 else 0.0
            
            # 计算波动率
            volatility_5 = np.std(returns_5) if len(returns_5) > 1 else 0.0
            volatility_20 = np.std(returns_10) if len(returns_10) > 1 else 0.0
            
            # 波动率聚集：20日收益率标准差的变化率（近期波动相对前期的变化）
            returns_all = [(prices[i] - prices[i - 1]) / prices[i - 1] for i in range(1, len(prices))]
            if len(returns_all) >= 21:
                returns_series = pd.Series(returns_all)
                rolling_std = returns_series.rolling(window=20).std()
                std_pct_change = rolling_std.pct_change()
                volatility_clustering = float(std_pct_change.iloc[-1]) if not pd.isna(std_pct_change.iloc[-1]) else 0.0
                volatility_clustering = float(np.clip(volatility_clustering, -1.0, 1.0))
            else:
                volatility_clustering = 0.0
            
            return {
                'market_trend_5': market_trend_5,
                'market_trend_10': market_trend_10,
                'volatility_5': volatility_5,
                'volatility_20': volatility_20,
                'volatility_clustering': volatility_clustering,
            }
            
        except Exception as e:
            logger.error(f"获取市场特征失败: {e}")
            return self._get_default_market_features()
    
    def _normalize_features(self, features: Dict[str, float]) -> np.ndarray:
        """归一化特征并构建状态向量"""
        state_vector = []
        names = self.selected_feature_names if self.selected_feature_names is not None else [
            name for _group in self.state_features_config.values() for name in _group
        ]
        for feature_name in names:
            value = features.get(feature_name, 0.0)
            if abs(value) > 1.0:
                value = np.clip(value, -1.0, 1.0)
            state_vector.append(value)
        return np.array(state_vector, dtype=np.float32)
    
    def _normalize_price(self, price: float) -> float:
        """归一化价格（简化处理）"""
        # 假设价格在0-1000范围内，归一化到[0, 1]
        return price / 1000.0
    
    def _calculate_rsi(self, prices: pd.Series, period: int = 14) -> float:
        """计算RSI"""
        try:
            delta = prices.diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
            rs = gain / loss
            rsi = 100 - (100 / (1 + rs))
            return float(rsi.iloc[-1]) if not rsi.empty and not np.isnan(rsi.iloc[-1]) else 50.0
        except:
            return 50.0
    
    def _calculate_macd(self, prices: pd.Series) -> Dict[str, float]:
        """计算MACD"""
        try:
            ema12 = prices.ewm(span=12, adjust=False).mean()
            ema26 = prices.ewm(span=26, adjust=False).mean()
            macd = ema12 - ema26
            signal = macd.ewm(span=9, adjust=False).mean()
            hist = macd - signal
            
            return {
                'macd': float(macd.iloc[-1]) / 100.0 if not macd.empty else 0.0,
                'signal': float(signal.iloc[-1]) / 100.0 if not signal.empty else 0.0,
                'hist': float(hist.iloc[-1]) / 100.0 if not hist.empty else 0.0,
            }
        except:
            return {'macd': 0.0, 'signal': 0.0, 'hist': 0.0}
    
    def _calculate_kdj(self, high: pd.Series, low: pd.Series, close: pd.Series) -> Dict[str, float]:
        """计算KDJ"""
        try:
            low_min = low.rolling(window=9).min()
            high_max = high.rolling(window=9).max()
            rsv = (close - low_min) / (high_max - low_min) * 100
            k = rsv.ewm(com=2).mean()
            d = k.ewm(com=2).mean()
            j = 3 * k - 2 * d
            
            return {
                'k': float(k.iloc[-1]) if not k.empty and not np.isnan(k.iloc[-1]) else 50.0,
                'd': float(d.iloc[-1]) if not d.empty and not np.isnan(d.iloc[-1]) else 50.0,
                'j': float(j.iloc[-1]) if not j.empty and not np.isnan(j.iloc[-1]) else 50.0,
            }
        except:
            return {'k': 50.0, 'd': 50.0, 'j': 50.0}
    
    def _get_default_price_features(self) -> Dict[str, float]:
        """获取默认价格特征"""
        return {
            'current_price': 0.5,
            'relative_price_5': 1.0,
            'relative_price_10': 1.0,
            'relative_price_20': 1.0,
            'price_change_1': 0.0,
            'price_change_5': 0.0,
            'price_change_10': 0.0,
        }
    
    def _get_default_technical_features(self) -> Dict[str, float]:
        """获取默认技术指标特征"""
        return {
            'rsi_6': 0.5,
            'rsi_12': 0.5,
            'rsi_24': 0.5,
            'macd': 0.0,
            'macd_signal': 0.0,
            'macd_hist': 0.0,
            'kdj_k': 0.5,
            'kdj_d': 0.5,
            'kdj_j': 0.5,
        }
    
    def _get_default_volume_features(self) -> Dict[str, float]:
        """获取默认成交量特征"""
        return {
            'volume_ratio_5': 1.0,
            'volume_ratio_20': 1.0,
            'volume_change': 0.0,
        }
    
    def _get_default_portfolio_features(self) -> Dict[str, float]:
        """获取默认持仓特征"""
        return {
            'cash_ratio': 1.0,
            'shares_ratio': 0.0,
            'asset_ratio': 1.0,
            'position_ratio': 0.0,
        }
    
    def _get_default_market_features(self) -> Dict[str, float]:
        """获取默认市场特征"""
        return {
            'market_trend_5': 0.0,
            'market_trend_10': 0.0,
            'volatility_5': 0.0,
            'volatility_20': 0.0,
            'volatility_clustering': 0.0,
        }
    
    def _get_direction_features(
        self,
        stock_code: str,
        current_date: date,
        lookback_days: int
    ) -> Dict[str, float]:
        """获取方向特征"""
        try:
            end_date = current_date
            start_date = end_date - timedelta(days=lookback_days * 2)
            
            query = text("""
                SELECT trade_date, close_price, high_price, low_price, volume
                FROM stock_kline_data
                WHERE stock_code = :stock_code
                AND period = 'daily'
                AND trade_date >= :start_date
                AND trade_date <= :end_date
                ORDER BY trade_date ASC
            """)
            
            result = self.db.execute(query, {
                'stock_code': stock_code,
                'start_date': start_date,
                'end_date': end_date
            })
            
            rows = result.fetchall()
            if not rows or len(rows) < 10:
                return self._get_default_direction_features()
            
            # 转换为DataFrame
            prices = []
            for row in rows:
                if row[1] and row[1] > 0:
                    prices.append({
                        'date': row[0],
                        'close': float(row[1]),
                        'high': float(row[2]) if row[2] else float(row[1]),
                        'low': float(row[3]) if row[3] else float(row[1]),
                        'volume': int(row[4]) if row[4] else 0,
                    })
            
            if len(prices) < 10:
                return self._get_default_direction_features()
            
            df = pd.DataFrame(prices)
            df = df.sort_values('date').reset_index(drop=True)
            
            # 计算方向一致性
            direction_consistency_5 = self._calculate_direction_consistency(df['close'], 5)
            direction_consistency_10 = self._calculate_direction_consistency(df['close'], 10)
            
            # 计算趋势强度
            trend_strength_5 = self._calculate_trend_strength(df['close'], 5)
            trend_strength_10 = self._calculate_trend_strength(df['close'], 10)
            
            # 计算动量得分
            momentum_score = self._calculate_momentum_score(df['close'])
            
            # 检测反转信号
            reversal_signal = self._detect_reversal_signal(df)
            
            # 计算方向置信度
            direction_confidence = self._calculate_direction_confidence(
                stock_code, current_date, df
            )
            
            return {
                'direction_consistency_5': direction_consistency_5,
                'direction_consistency_10': direction_consistency_10,
                'trend_strength_5': trend_strength_5,
                'trend_strength_10': trend_strength_10,
                'momentum_score': momentum_score,
                'reversal_signal': reversal_signal,
                'direction_confidence': direction_confidence,
            }
            
        except Exception as e:
            logger.error(f"获取方向特征失败: {e}")
            return self._get_default_direction_features()
    
    def _calculate_direction_consistency(self, prices: pd.Series, window: int) -> float:
        """计算方向一致性 (-1到1之间，1表示完全向上，-1表示完全向下)"""
        try:
            if len(prices) < window + 1:
                return 0.0
            
            # 计算每日价格变化方向
            price_changes = prices.diff().dropna()
            directions = price_changes.apply(lambda x: 1 if x > 0 else -1 if x < 0 else 0)
            
            # 取最近window天的方向
            recent_directions = directions.tail(window)
            
            # 计算方向一致性：正方向占比 - 负方向占比
            up_count = (recent_directions == 1).sum()
            down_count = (recent_directions == -1).sum()
            total_count = up_count + down_count
            
            if total_count == 0:
                return 0.0
            
            consistency = (up_count - down_count) / total_count
            return float(np.clip(consistency, -1.0, 1.0))
        except:
            return 0.0
    
    def _calculate_trend_strength(self, prices: pd.Series, window: int) -> float:
        """计算趋势强度 (0到1之间，接近1表示强趋势)"""
        try:
            if len(prices) < window:
                return 0.0
            
            # 计算线性回归斜率
            recent_prices = prices.tail(window).values
            x = np.arange(len(recent_prices))
            
            # 线性回归
            slope = np.polyfit(x, recent_prices, 1)[0]
            
            # 归一化斜率（相对于价格水平）
            price_mean = np.mean(recent_prices)
            if price_mean > 0:
                normalized_slope = slope / price_mean
            else:
                normalized_slope = 0.0
            
            # 转换为趋势强度（0-1）
            trend_strength = min(1.0, abs(normalized_slope) * 100)
            return float(trend_strength)
        except:
            return 0.0
    
    def _calculate_momentum_score(self, prices: pd.Series) -> float:
        """计算动量得分 (-1到1之间)"""
        try:
            if len(prices) < 10:
                return 0.0
            
            # 计算不同周期的动量
            momentum_5 = (prices.iloc[-1] - prices.iloc[-6]) / prices.iloc[-6] if len(prices) >= 6 else 0.0
            momentum_10 = (prices.iloc[-1] - prices.iloc[-11]) / prices.iloc[-11] if len(prices) >= 11 else 0.0
            momentum_20 = (prices.iloc[-1] - prices.iloc[-21]) / prices.iloc[-21] if len(prices) >= 21 else 0.0
            
            # 加权平均动量
            momentum_score = (0.5 * momentum_5 + 0.3 * momentum_10 + 0.2 * momentum_20)
            
            # 归一化到-1到1之间
            return float(np.clip(momentum_score * 10, -1.0, 1.0))
        except:
            return 0.0
    
    def _detect_reversal_signal(self, df: pd.DataFrame) -> float:
        """检测反转信号 (-1到1之间，接近1表示可能反转)"""
        try:
            if len(df) < 20:
                return 0.0
            
            close = df['close']
            high = df['high']
            low = df['low']
            volume = df['volume']
            
            # 检测价格创新高但成交量萎缩（可能反转）
            recent_high = high.tail(5).max()
            prev_high = high.tail(10).head(5).max()
            recent_vol = volume.tail(5).mean()
            prev_vol = volume.tail(10).head(5).mean()
            
            reversal_score = 0.0
            
            # 价格创新高但成交量下降
            if recent_high > prev_high and recent_vol < prev_vol * 0.8:
                reversal_score += 0.5
            
            # 检测上影线/下影线（反转信号）
            recent_close = close.iloc[-1]
            recent_high_val = high.iloc[-1]
            recent_low_val = low.iloc[-1]
            
            if recent_high_val > recent_close:
                upper_shadow = (recent_high_val - recent_close) / recent_close
                if upper_shadow > 0.02:  # 上影线超过2%
                    reversal_score += 0.3
            
            if recent_low_val < recent_close:
                lower_shadow = (recent_close - recent_low_val) / recent_close
                if lower_shadow > 0.02:  # 下影线超过2%
                    reversal_score -= 0.3  # 下影线是看涨反转信号，所以是负数
            
            return float(np.clip(reversal_score, -1.0, 1.0))
        except:
            return 0.0
    
    def _calculate_direction_confidence(
        self,
        stock_code: str,
        current_date: date,
        df: pd.DataFrame
    ) -> float:
        """计算方向置信度 (0到1之间，基于多个技术指标的一致性)"""
        try:
            if len(df) < 30:
                return 0.5
            
            close = df['close']
            high = df['high']
            low = df['low']
            
            # 计算多个技术指标的方向信号
            signals = []
            
            # RSI方向
            rsi_6 = self._calculate_rsi(close, 6)
            if rsi_6 > 70:
                signals.append(-1)  # 超买，看跌
            elif rsi_6 < 30:
                signals.append(1)  # 超卖，看涨
            else:
                signals.append(0)
            
            # MACD方向
            macd_result = self._calculate_macd(close)
            macd_hist = macd_result.get('hist', 0.0)
            if macd_hist > 0:
                signals.append(1)  # MACD向上，看涨
            elif macd_hist < 0:
                signals.append(-1)  # MACD向下，看跌
            else:
                signals.append(0)
            
            # KDJ方向
            kdj_result = self._calculate_kdj(high, low, close)
            kdj_k = kdj_result.get('k', 50.0)
            kdj_d = kdj_result.get('d', 50.0)
            if kdj_k > kdj_d and kdj_k > 50:
                signals.append(1)  # KDJ向上，看涨
            elif kdj_k < kdj_d and kdj_k < 50:
                signals.append(-1)  # KDJ向下，看跌
            else:
                signals.append(0)
            
            # 价格趋势方向
            price_change_5 = (close.iloc[-1] - close.iloc[-6]) / close.iloc[-6] if len(close) >= 6 else 0.0
            if price_change_5 > 0.01:
                signals.append(1)
            elif price_change_5 < -0.01:
                signals.append(-1)
            else:
                signals.append(0)
            
            # 计算信号一致性
            if not signals:
                return 0.5
            
            positive_signals = sum(1 for s in signals if s > 0)
            negative_signals = sum(1 for s in signals if s < 0)
            total_signals = len(signals)
            
            # 一致性 = 同一方向信号占比
            consistency = max(positive_signals, negative_signals) / total_signals
            
            return float(consistency)
        except:
            return 0.5
    
    def _get_default_direction_features(self) -> Dict[str, float]:
        """获取默认方向特征"""
        return {
            'direction_consistency_5': 0.0,
            'direction_consistency_10': 0.0,
            'trend_strength_5': 0.0,
            'trend_strength_10': 0.0,
            'momentum_score': 0.0,
            'reversal_signal': 0.0,
            'direction_confidence': 0.5,
        }

