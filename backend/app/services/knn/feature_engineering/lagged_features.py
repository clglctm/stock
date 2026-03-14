"""
滞后特征生成模块
==================

为时间序列数据创建滞后特征，让KNN模型能够看到历史模式：
- 价格滞后特征：close_lag_1, close_lag_2, close_lag_3, close_lag_5, close_lag_10
- 成交量滞后特征：volume_lag_1, volume_lag_2, volume_lag_3
- 技术指标滞后特征：rsi_lag_1, macd_lag_1, kdj_k_lag_1
- 涨跌幅滞后特征：return_lag_1, return_lag_2, return_lag_3, return_lag_5
- 差分特征：反映变化趋势

作者: KNN增强团队
版本: v1.0
创建时间: 2025-10-12
"""

import pandas as pd
import numpy as np
import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)


class LaggedFeatureGenerator:
    """滞后特征生成器"""
    
    def __init__(self, lag_periods: List[int] = [1, 2, 3, 5]):
        """
        初始化滞后特征生成器
        
        Args:
            lag_periods: 滞后周期列表，优化为[1, 2, 3, 5]以减少数据丢失
        """
        self.lag_periods = lag_periods
        
        # 定义需要创建滞后特征的基础特征
        self.base_features = {
            'price': ['close', 'open', 'high', 'low'],
            'volume': ['volume', 'turnover'],
            'return': ['return_1d'],
            'technical': ['rsi', 'macd', 'macd_hist', 'kdj_k', 'kdj_d']
        }
        
        logger.info(f"滞后特征生成器初始化完成，滞后周期={lag_periods}")
    
    def create_lagged_features(
        self,
        df: pd.DataFrame,
        feature_categories: Optional[List[str]] = None
    ) -> pd.DataFrame:
        """
        创建滞后特征
        
        Args:
            df: 输入DataFrame
            feature_categories: 要创建滞后特征的类别列表，如['price', 'volume']
                               None则创建所有类别
            
        Returns:
            添加了滞后特征的DataFrame
        """
        try:
            if feature_categories is None:
                feature_categories = list(self.base_features.keys())
            
            logger.info(f"开始创建滞后特征，类别={feature_categories}")
            
            created_features = 0
            # 批量新增列以避免DataFrame碎片化
            new_cols: Dict[str, pd.Series] = {}

            for category in feature_categories:
                if category not in self.base_features:
                    logger.warning(f"未知特征类别: {category}")
                    continue
                
                features = self.base_features[category]
                
                for feature in features:
                    if feature not in df.columns:
                        logger.debug(f"特征 {feature} 不存在，跳过")
                        continue
                    
                    # 为该特征创建所有滞后期
                    for lag in self.lag_periods:
                        lag_feature_name = f'{feature}_lag_{lag}'
                        new_cols[lag_feature_name] = df[feature].shift(lag)
                        created_features += 1

            if new_cols:
                df = pd.concat([df, pd.DataFrame(new_cols, index=df.index)], axis=1)
            
            logger.info(f"滞后特征创建完成，共创建{created_features}个特征")
            return df
            
        except Exception as e:
            logger.error(f"创建滞后特征失败: {e}")
            raise
    
    def create_diff_features(
        self,
        df: pd.DataFrame,
        diff_periods: List[int] = [1, 2, 3, 5]
    ) -> pd.DataFrame:
        """
        创建差分特征（反映变化趋势）
        
        diff_1 = current - lag_1 (一阶差分)
        diff_2 = current - lag_2 (二阶差分)
        
        Args:
            df: 输入DataFrame
            diff_periods: 差分周期列表
            
        Returns:
            添加了差分特征的DataFrame
        """
        try:
            logger.info(f"开始创建差分特征，周期={diff_periods}")
            
            # 主要价格和成交量指标的差分
            diff_features = ['close', 'volume', 'rsi', 'macd']
            
            created_features = 0
            new_cols: Dict[str, pd.Series] = {}

            for feature in diff_features:
                if feature not in df.columns:
                    continue
                
                for period in diff_periods:
                    diff_name = f'{feature}_diff_{period}'
                    new_cols[diff_name] = df[feature] - df[feature].shift(period)
                    created_features += 1
                    
                    # 百分比差分（对价格特征）
                    if feature in ['close', 'open', 'high', 'low']:
                        pct_diff_name = f'{feature}_pct_diff_{period}'
                        new_cols[pct_diff_name] = df[feature].pct_change(period)
                        created_features += 1

            if new_cols:
                df = pd.concat([df, pd.DataFrame(new_cols, index=df.index)], axis=1)
            
            logger.info(f"差分特征创建完成，共创建{created_features}个特征")
            return df
            
        except Exception as e:
            logger.error(f"创建差分特征失败: {e}")
            raise
    
    def create_momentum_features(
        self,
        df: pd.DataFrame,
        periods: List[int] = [3, 5, 10, 20]
    ) -> pd.DataFrame:
        """
        创建动量特征（价格相对变化）
        
        momentum_n = (close - close_lag_n) / close_lag_n
        
        Args:
            df: 输入DataFrame
            periods: 动量计算周期
            
        Returns:
            添加了动量特征的DataFrame
        """
        try:
            logger.info(f"开始创建动量特征，周期={periods}")
            
            new_cols: Dict[str, pd.Series] = {}
            for period in periods:
                # 价格动量
                new_cols[f'momentum_{period}'] = (df['close'] - df['close'].shift(period)) / df['close'].shift(period)
                # 成交量动量
                new_cols[f'volume_momentum_{period}'] = (df['volume'] - df['volume'].shift(period)) / df['volume'].shift(period)

            if new_cols:
                df = pd.concat([df, pd.DataFrame(new_cols, index=df.index)], axis=1)
            
            logger.info(f"动量特征创建完成")
            return df
            
        except Exception as e:
            logger.error(f"创建动量特征失败: {e}")
            raise
    
    def create_acceleration_features(
        self,
        df: pd.DataFrame,
        periods: List[int] = [5, 10, 20]
    ) -> pd.DataFrame:
        """
        创建加速度特征（变化率的变化）
        
        acceleration = momentum_t - momentum_t-1
        
        Args:
            df: 输入DataFrame
            periods: 计算周期
            
        Returns:
            添加了加速度特征的DataFrame
        """
        try:
            logger.info(f"开始创建加速度特征，周期={periods}")
            
            new_cols: Dict[str, pd.Series] = {}
            for period in periods:
                momentum_col = f'momentum_{period}'
                if momentum_col not in df.columns:
                    # 先创建动量特征（仅在缺失时补齐到 batch 新列）
                    new_cols[momentum_col] = (df['close'] - df['close'].shift(period)) / df['close'].shift(period)
                # 加速度 = 动量的变化
                # 注意：若本轮才创建 momentum_col，需要先将其加入 df 再 diff；因此先统一收集，后续一次性 concat 后再计算加速度
            if new_cols:
                df = pd.concat([df, pd.DataFrame(new_cols, index=df.index)], axis=1)

            # 现在 df 已包含所有所需 momentum_*，再批量生成加速度列
            accel_cols: Dict[str, pd.Series] = {}
            for period in periods:
                momentum_col = f'momentum_{period}'
                accel_cols[f'acceleration_{period}'] = df[momentum_col].diff()

            if accel_cols:
                df = pd.concat([df, pd.DataFrame(accel_cols, index=df.index)], axis=1)
            
            logger.info(f"加速度特征创建完成")
            return df
            
        except Exception as e:
            logger.error(f"创建加速度特征失败: {e}")
            raise
    
    def create_pattern_features(
        self,
        df: pd.DataFrame,
        window: int = 5
    ) -> pd.DataFrame:
        """
        创建模式特征（连续涨跌天数、形态识别）
        
        Args:
            df: 输入DataFrame
            window: 观察窗口
            
        Returns:
            添加了模式特征的DataFrame
        """
        try:
            logger.info(f"开始创建模式特征，窗口={window}")
            
            # 涨跌标记
            up_down = np.sign(df['close'].diff())
            
            # 连续涨天数
            df['consecutive_up'] = (up_down == 1).astype(int).groupby((up_down != 1).cumsum()).cumsum()
            
            # 连续跌天数
            df['consecutive_down'] = (up_down == -1).astype(int).groupby((up_down != -1).cumsum()).cumsum()
            
            # 最近N天的涨跌比例
            df[f'up_days_ratio_{window}'] = (up_down == 1).rolling(window=window).mean()
            
            # 价格在窗口内的位置（0-1之间）
            df[f'price_position_{window}'] = (
                (df['close'] - df['close'].rolling(window=window).min()) /
                (df['close'].rolling(window=window).max() - df['close'].rolling(window=window).min())
            )
            
            # 最近高点/低点距离
            df['days_since_high'] = df['high'].rolling(window=window).apply(
                lambda x: window - x.argmax() if len(x) == window else np.nan
            )
            df['days_since_low'] = df['low'].rolling(window=window).apply(
                lambda x: window - x.argmin() if len(x) == window else np.nan
            )
            
            logger.info(f"模式特征创建完成")
            return df
            
        except Exception as e:
            logger.error(f"创建模式特征失败: {e}")
            raise
    
    def create_all_lagged_features(
        self,
        df: pd.DataFrame,
        include_diff: bool = True,
        include_momentum: bool = True,
        include_acceleration: bool = True,
        include_pattern: bool = True
    ) -> pd.DataFrame:
        """
        创建所有滞后相关特征
        
        Args:
            df: 输入DataFrame
            include_diff: 是否包含差分特征
            include_momentum: 是否包含动量特征
            include_acceleration: 是否包含加速度特征
            include_pattern: 是否包含模式特征
            
        Returns:
            添加了所有滞后特征的DataFrame
        """
        try:
            logger.info("开始创建所有滞后相关特征...")
            
            # 基础滞后特征
            df = self.create_lagged_features(df)
            
            # 差分特征
            if include_diff:
                df = self.create_diff_features(df)
            
            # 动量特征
            if include_momentum:
                df = self.create_momentum_features(df)
            
            # 加速度特征
            if include_acceleration:
                df = self.create_acceleration_features(df)
            
            # 模式特征
            if include_pattern:
                df = self.create_pattern_features(df)
            
            logger.info("所有滞后相关特征创建完成")
            return df
            
        except Exception as e:
            logger.error(f"创建滞后特征失败: {e}")
            raise
    
    def get_lagged_feature_names(self, df: pd.DataFrame) -> List[str]:
        """
        获取所有滞后特征的名称
        
        Args:
            df: DataFrame
            
        Returns:
            滞后特征名称列表
        """
        lag_patterns = ['_lag_', '_diff_', '_pct_diff_', 'momentum_', 'acceleration_', 
                       'consecutive_', 'up_days_ratio_', 'price_position_', 'days_since_']
        
        lagged_features = [
            col for col in df.columns 
            if any(pattern in col for pattern in lag_patterns)
        ]
        
        return lagged_features


# 全局实例
lagged_feature_generator = LaggedFeatureGenerator()

