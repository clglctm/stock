"""
滚动窗口特征计算模块
====================

计算多窗口期的滚动统计特征，捕捉不同时间尺度的市场动态：
- 滚动均值：5/10/20/30/60日均值
- 滚动标准差：5/10/20日标准差（波动性）
- 滚动最大值/最小值：10/20日最高/最低
- 滚动偏度/峰度：20日分布形态
- 滚动分位数：25%/50%/75%分位数
- 滚动相关性：价格与成交量的相关性

作者: KNN增强团队
版本: v1.0
创建时间: 2025-10-12
"""

import pandas as pd
import numpy as np
import logging
from typing import List, Dict, Any, Optional
from scipy import stats

logger = logging.getLogger(__name__)


class RollingFeatureCalculator:
    """滚动窗口特征计算器"""
    
    def __init__(self, windows: List[int] = [5, 10, 20, 30]):
        """
        初始化滚动特征计算器
        
        Args:
            windows: 滚动窗口大小列表，优化为[5, 10, 20, 30]以减少数据丢失
        """
        self.windows = windows
        self.statistics = ['mean', 'std', 'max', 'min', 'skew', 'kurt']
        
        logger.info(f"滚动特征计算器初始化完成，窗口={windows}")
    
    def calculate_rolling_statistics(
        self,
        df: pd.DataFrame,
        column: str,
        windows: Optional[List[int]] = None
    ) -> pd.DataFrame:
        """
        计算指定列的滚动统计特征
        
        Args:
            df: 输入DataFrame
            column: 要计算的列名
            windows: 窗口大小列表，None则使用默认窗口
            
        Returns:
            添加了滚动统计特征的DataFrame
        """
        try:
            if column not in df.columns:
                logger.warning(f"列 {column} 不存在")
                return df
            
            if windows is None:
                windows = self.windows
            
            new_cols: Dict[str, pd.Series] = {}
            for window in windows:
                rolling_mean = df[column].rolling(window=window, min_periods=window).mean()
                rolling_std = df[column].rolling(window=window, min_periods=window).std()
                rolling_max = df[column].rolling(window=window, min_periods=window).max()
                rolling_min = df[column].rolling(window=window, min_periods=window).min()
                rolling_range = rolling_max - rolling_min
                rolling_pos = np.where(
                    rolling_range > 0,
                    (df[column] - rolling_min) / rolling_range,
                    0.5
                )

                new_cols[f'{column}_rolling_mean_{window}'] = rolling_mean
                new_cols[f'{column}_rolling_std_{window}'] = rolling_std
                new_cols[f'{column}_rolling_max_{window}'] = rolling_max
                new_cols[f'{column}_rolling_min_{window}'] = rolling_min
                new_cols[f'{column}_rolling_range_{window}'] = rolling_range
                new_cols[f'{column}_rolling_position_{window}'] = pd.Series(rolling_pos, index=df.index)

            if new_cols:
                df = pd.concat([df, pd.DataFrame(new_cols, index=df.index)], axis=1)
            
            logger.debug(f"滚动统计特征计算完成: {column}")
            return df
            
        except Exception as e:
            logger.error(f"计算滚动统计特征失败 {column}: {e}")
            raise
    
    def calculate_rolling_quantiles(
        self,
        df: pd.DataFrame,
        column: str,
        windows: List[int] = [10, 20],
        quantiles: List[float] = [0.25, 0.5, 0.75]
    ) -> pd.DataFrame:
        """
        计算滚动分位数特征
        
        Args:
            df: 输入DataFrame
            column: 要计算的列名
            windows: 窗口大小列表
            quantiles: 分位数列表
            
        Returns:
            添加了滚动分位数特征的DataFrame
        """
        try:
            if column not in df.columns:
                logger.warning(f"列 {column} 不存在")
                return df
            
            for window in windows:
                new_cols: Dict[str, pd.Series] = {}
                for q in quantiles:
                    q_name = int(q * 100)
                    new_cols[f'{column}_rolling_q{q_name}_{window}'] = df[column].rolling(window=window, min_periods=window).quantile(q)
                if new_cols:
                    df = pd.concat([df, pd.DataFrame(new_cols, index=df.index)], axis=1)
            
            logger.debug(f"滚动分位数特征计算完成: {column}")
            return df
            
        except Exception as e:
            logger.error(f"计算滚动分位数特征失败 {column}: {e}")
            raise
    
    def calculate_rolling_skew_kurt(
        self,
        df: pd.DataFrame,
        column: str,
        windows: List[int] = [20, 60]
    ) -> pd.DataFrame:
        """
        计算滚动偏度和峰度（分布形态特征）
        
        偏度：分布对称性
        - 偏度 > 0：右偏（正偏），长尾在右侧
        - 偏度 < 0：左偏（负偏），长尾在左侧
        
        峰度：分布尖锐程度
        - 峰度 > 3：尖峰分布
        - 峰度 < 3：扁平分布
        
        Args:
            df: 输入DataFrame
            column: 要计算的列名
            windows: 窗口大小列表
            
        Returns:
            添加了偏度峰度特征的DataFrame
        """
        try:
            if column not in df.columns:
                logger.warning(f"列 {column} 不存在")
                return df
            
            new_cols: Dict[str, pd.Series] = {}
            for window in windows:
                new_cols[f'{column}_rolling_skew_{window}'] = df[column].rolling(window=window, min_periods=window).skew()
                new_cols[f'{column}_rolling_kurt_{window}'] = df[column].rolling(window=window, min_periods=window).kurt()
            if new_cols:
                df = pd.concat([df, pd.DataFrame(new_cols, index=df.index)], axis=1)
            
            logger.debug(f"滚动偏度峰度特征计算完成: {column}")
            return df
            
        except Exception as e:
            logger.error(f"计算滚动偏度峰度特征失败 {column}: {e}")
            raise
    
    def calculate_rolling_correlation(
        self,
        df: pd.DataFrame,
        col1: str,
        col2: str,
        windows: List[int] = [10, 20, 60]
    ) -> pd.DataFrame:
        """
        计算两列之间的滚动相关性
        
        常用于：
        - 价格与成交量的相关性
        - 不同技术指标之间的相关性
        
        Args:
            df: 输入DataFrame
            col1: 第一列名
            col2: 第二列名
            windows: 窗口大小列表
            
        Returns:
            添加了滚动相关性特征的DataFrame
        """
        try:
            if col1 not in df.columns or col2 not in df.columns:
                logger.warning(f"列 {col1} 或 {col2} 不存在")
                return df
            
            new_cols: Dict[str, pd.Series] = {}
            for window in windows:
                new_cols[f'{col1}_{col2}_rolling_corr_{window}'] = df[col1].rolling(window=window, min_periods=window).corr(df[col2])
            if new_cols:
                df = pd.concat([df, pd.DataFrame(new_cols, index=df.index)], axis=1)
            
            logger.debug(f"滚动相关性特征计算完成: {col1} vs {col2}")
            return df
            
        except Exception as e:
            logger.error(f"计算滚动相关性特征失败: {e}")
            raise
    
    def calculate_rolling_zscore(
        self,
        df: pd.DataFrame,
        column: str,
        windows: List[int] = [20, 60]
    ) -> pd.DataFrame:
        """
        计算滚动Z-score（标准化得分）
        
        Z-score = (X - μ) / σ
        表示当前值偏离均值多少个标准差
        
        Args:
            df: 输入DataFrame
            column: 要计算的列名
            windows: 窗口大小列表
            
        Returns:
            添加了Z-score特征的DataFrame
        """
        try:
            if column not in df.columns:
                logger.warning(f"列 {column} 不存在")
                return df
            
            new_cols: Dict[str, pd.Series] = {}
            for window in windows:
                rolling_mean = df[column].rolling(window=window, min_periods=window).mean()
                rolling_std = df[column].rolling(window=window, min_periods=window).std()
                z = np.where(
                    rolling_std > 0,
                    (df[column] - rolling_mean) / rolling_std,
                    0
                )
                new_cols[f'{column}_rolling_zscore_{window}'] = pd.Series(z, index=df.index)
            if new_cols:
                df = pd.concat([df, pd.DataFrame(new_cols, index=df.index)], axis=1)
            
            logger.debug(f"滚动Z-score特征计算完成: {column}")
            return df
            
        except Exception as e:
            logger.error(f"计算滚动Z-score特征失败 {column}: {e}")
            raise
    
    def calculate_rolling_rsi_style(
        self,
        df: pd.DataFrame,
        column: str,
        windows: List[int] = [10, 20]
    ) -> pd.DataFrame:
        """
        计算滚动RSI风格指标（0-100之间）
        
        类似RSI，但可应用于任何特征
        
        Args:
            df: 输入DataFrame
            column: 要计算的列名
            windows: 窗口大小列表
            
        Returns:
            添加了RSI风格特征的DataFrame
        """
        try:
            if column not in df.columns:
                logger.warning(f"列 {column} 不存在")
                return df
            
            new_cols: Dict[str, pd.Series] = {}
            for window in windows:
                delta = df[column].diff()
                gain = delta.where(delta > 0, 0).rolling(window=window, min_periods=window).mean()
                loss = -delta.where(delta < 0, 0).rolling(window=window, min_periods=window).mean()
                rs = gain / loss.replace(0, np.nan)
                new_cols[f'{column}_rolling_rsi_style_{window}'] = 100 - (100 / (1 + rs))
            if new_cols:
                df = pd.concat([df, pd.DataFrame(new_cols, index=df.index)], axis=1)
            
            logger.debug(f"滚动RSI风格特征计算完成: {column}")
            return df
            
        except Exception as e:
            logger.error(f"计算滚动RSI风格特征失败 {column}: {e}")
            raise
    
    def calculate_rolling_efficiency_ratio(
        self,
        df: pd.DataFrame,
        column: str = 'close',
        windows: List[int] = [10, 20]
    ) -> pd.DataFrame:
        """
        计算滚动效率比率（Efficiency Ratio）
        
        效率比率 = |净变化| / 总变化路径
        衡量价格运动的效率
        - ER接近1：趋势强劲
        - ER接近0：震荡市场
        
        Args:
            df: 输入DataFrame
            column: 要计算的列名
            windows: 窗口大小列表
            
        Returns:
            添加了效率比率特征的DataFrame
        """
        try:
            if column not in df.columns:
                logger.warning(f"列 {column} 不存在")
                return df
            
            new_cols: Dict[str, pd.Series] = {}
            for window in windows:
                net_change = np.abs(df[column] - df[column].shift(window))
                total_change = df[column].diff().abs().rolling(window=window, min_periods=window).sum()
                er = np.where(total_change > 0, net_change / total_change, 0)
                new_cols[f'{column}_efficiency_ratio_{window}'] = pd.Series(er, index=df.index)
            if new_cols:
                df = pd.concat([df, pd.DataFrame(new_cols, index=df.index)], axis=1)
            
            logger.debug(f"滚动效率比率特征计算完成: {column}")
            return df
            
        except Exception as e:
            logger.error(f"计算滚动效率比率特征失败 {column}: {e}")
            raise
    
    def calculate_all_rolling_features(
        self,
        df: pd.DataFrame,
        price_column: str = 'close',
        volume_column: str = 'volume',
        include_advanced: bool = True
    ) -> pd.DataFrame:
        """
        计算所有滚动窗口特征
        
        Args:
            df: 输入DataFrame
            price_column: 价格列名
            volume_column: 成交量列名
            include_advanced: 是否包含高级特征（偏度、峰度、效率比率等）
            
        Returns:
            添加了所有滚动特征的DataFrame
        """
        try:
            logger.info("开始计算所有滚动窗口特征...")
            
            # 1. 基础滚动统计 - 价格
            df = self.calculate_rolling_statistics(df, price_column)
            
            # 2. 基础滚动统计 - 成交量
            df = self.calculate_rolling_statistics(df, volume_column)
            
            # 3. 滚动分位数 - 价格
            df = self.calculate_rolling_quantiles(df, price_column)
            
            # 4. 价格与成交量的滚动相关性
            df = self.calculate_rolling_correlation(df, price_column, volume_column)
            
            # 5. Z-score标准化
            df = self.calculate_rolling_zscore(df, price_column)
            df = self.calculate_rolling_zscore(df, volume_column, windows=[20, 60])
            
            # 6. 高级特征
            if include_advanced:
                # 偏度和峰度
                df = self.calculate_rolling_skew_kurt(df, price_column)
                
                # RSI风格指标
                df = self.calculate_rolling_rsi_style(df, price_column)
                
                # 效率比率
                df = self.calculate_rolling_efficiency_ratio(df, price_column)
            
            # 7. 对已有技术指标计算滚动统计（如果存在）
            technical_indicators = ['rsi', 'macd', 'kdj_k', 'atr']
            for indicator in technical_indicators:
                if indicator in df.columns:
                    df = self.calculate_rolling_statistics(
                        df, indicator, windows=[10, 20]
                    )
            
            logger.info("所有滚动窗口特征计算完成")
            return df
            
        except Exception as e:
            logger.error(f"计算滚动特征失败: {e}")
            raise
    
    def get_rolling_feature_names(self, df: pd.DataFrame) -> List[str]:
        """
        获取所有滚动特征的名称
        
        Args:
            df: DataFrame
            
        Returns:
            滚动特征名称列表
        """
        rolling_patterns = [
            '_rolling_mean_', '_rolling_std_', '_rolling_max_', '_rolling_min_',
            '_rolling_range_', '_rolling_position_', '_rolling_q', '_rolling_skew_',
            '_rolling_kurt_', '_rolling_corr_', '_rolling_zscore_', 
            '_rolling_rsi_style_', '_efficiency_ratio_'
        ]
        
        rolling_features = [
            col for col in df.columns 
            if any(pattern in col for pattern in rolling_patterns)
        ]
        
        return rolling_features


# 全局实例
rolling_feature_calculator = RollingFeatureCalculator()

