"""
市场环境特征提取模块
===================

整合大盘指数和市场情绪特征，让KNN模型能够感知宏观市场环境：
- 市场指数涨跌幅：上证、深证、创业板、沪深300
- 个股相关性：个股与大盘的相关系数
- Beta系数：个股相对市场的风险系数
- 市场宽度：涨跌家数比例
- 板块效应：行业板块表现
- 市场情绪：综合市场强弱指标

作者: KNN增强团队
版本: v1.0
创建时间: 2025-10-12
"""

import pandas as pd
import numpy as np
import logging
from typing import Dict, List, Any, Optional, Tuple
from datetime import date, datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import text

logger = logging.getLogger(__name__)


class MarketFeatureExtractor:
    """市场环境特征提取器"""
    
    def __init__(self, db: Session):
        """
        初始化市场特征提取器
        
        Args:
            db: 数据库会话
        """
        self.db = db
        
        # 主要市场指数代码
        self.market_indices = {
            '1A0001': '上证指数',
            '399001': '深证成指',
            '399006': '创业板指',
            '1B0300': '沪深300'
        }
        # 根据业务要求：指数参与预测没有意义，跳过所有基于指数的市场特征
        self.skip_index_features = True
        
        logger.info("市场特征提取器初始化完成")
    
    async def get_market_index_data(
        self,
        index_code: str,
        start_date: date,
        end_date: date
    ) -> pd.DataFrame:
        """
        获取市场指数数据
        
        Args:
            index_code: 指数代码
            start_date: 开始日期
            end_date: 结束日期
            
        Returns:
            指数数据DataFrame
        """
        try:
            # 先尝试从market_data表查询
            query = text("""
                SELECT trade_date, close_price, open_price, high_price, low_price, volume
                FROM market_data
                WHERE index_code = :index_code
                AND trade_date >= :start_date
                AND trade_date <= :end_date
                ORDER BY trade_date ASC
            """)
            
            result = self.db.execute(query, {
                'index_code': index_code,
                'start_date': start_date,
                'end_date': end_date
            })
            
            data = []
            for row in result.fetchall():
                data.append({
                    'trade_date': row[0],
                    'close': float(row[1]) if row[1] else 0,
                    'open': float(row[2]) if row[2] else 0,
                    'high': float(row[3]) if row[3] else 0,
                    'low': float(row[4]) if row[4] else 0,
                    'volume': int(row[5]) if row[5] else 0
                })
            
            df = pd.DataFrame(data)
            if not df.empty:
                df['trade_date'] = pd.to_datetime(df['trade_date'])
                df = df.sort_values('trade_date').reset_index(drop=True)
            
            logger.debug(f"获取市场指数数据成功: {index_code}, 数据量={len(df)}")
            return df
            
        except Exception as e:
            # 回滚事务，避免事务中止
            try:
                self.db.rollback()
            except Exception as rollback_error:
                logger.warning(f"回滚事务失败: {rollback_error}")
            
            logger.error(f"获取市场指数数据失败 {index_code}: {e}")
            
            # 如果market_data表不存在，尝试从stock_kline_data表查询指数数据
            if "relation \"market_data\" does not exist" in str(e) or "UndefinedTable" in str(type(e).__name__):
                logger.warning(f"market_data表不存在，尝试从stock_kline_data表查询指数数据: {index_code}")
                try:
                    query = text("""
                        SELECT trade_date, close_price, open_price, high_price, low_price, volume
                        FROM stock_kline_data
                        WHERE stock_code = :stock_code
                        AND trade_date >= :start_date
                        AND trade_date <= :end_date
                        ORDER BY trade_date ASC
                    """)
                    
                    result = self.db.execute(query, {
                        'stock_code': index_code,
                        'start_date': start_date,
                        'end_date': end_date
                    })
                    
                    data = []
                    for row in result.fetchall():
                        data.append({
                            'trade_date': row[0],
                            'close': float(row[1]) if row[1] else 0,
                            'open': float(row[2]) if row[2] else 0,
                            'high': float(row[3]) if row[3] else 0,
                            'low': float(row[4]) if row[4] else 0,
                            'volume': int(row[5]) if row[5] else 0
                        })
                    
                    df = pd.DataFrame(data)
                    if not df.empty:
                        df['trade_date'] = pd.to_datetime(df['trade_date'])
                        df = df.sort_values('trade_date').reset_index(drop=True)
                    
                    logger.debug(f"从stock_kline_data表获取指数数据成功: {index_code}, 数据量={len(df)}")
                    return df
                    
                except Exception as fallback_error:
                    logger.error(f"从stock_kline_data表查询指数数据也失败 {index_code}: {fallback_error}")
                    return pd.DataFrame()
            
            return pd.DataFrame()
    
    async def get_market_returns(
        self,
        stock_df: pd.DataFrame
    ) -> pd.DataFrame:
        """
        获取所有主要市场指数的收益率
        
        Args:
            stock_df: 股票数据DataFrame（用于匹配日期）
            
        Returns:
            添加了市场收益率特征的DataFrame
        """
        try:
            if stock_df.empty:
                return stock_df
            if getattr(self, 'skip_index_features', False):
                # 跳过指数相关特征的获取
                logger.debug("skip_index_features=True，跳过市场指数收益率特征")
                return stock_df
            
            start_date = stock_df['trade_date'].min().date()
            end_date = stock_df['trade_date'].max().date()
            
            # 扩展日期范围以计算收益率
            start_date = start_date - timedelta(days=10)
            
            logger.info(f"开始获取市场指数收益率: {start_date} 到 {end_date}")
            
            # 获取所有指数数据
            for index_code, index_name in self.market_indices.items():
                index_df = await self.get_market_index_data(index_code, start_date, end_date)
                
                if index_df.empty:
                    logger.debug(f"指数 {index_code} 数据为空，跳过合并")
                    continue
                
                # 计算收益率
                index_df[f'{index_code}_return'] = index_df['close'].pct_change()
                index_df[f'{index_code}_return_5d'] = index_df['close'].pct_change(5)
                
                # 合并到股票数据
                merge_cols = ['trade_date', f'{index_code}_return', f'{index_code}_return_5d']
                stock_df = stock_df.merge(
                    index_df[merge_cols],
                    on='trade_date',
                    how='left'
                )
            
            # 对市场特征列进行前向填充（处理市场数据滞后问题）
            market_feature_cols = [col for col in stock_df.columns 
                                  if any(idx in col for idx in self.market_indices.keys())]
            if market_feature_cols:
                stock_df[market_feature_cols] = stock_df[market_feature_cols].ffill()
                logger.debug(f"市场指数收益率特征前向填充完成，填充列数={len(market_feature_cols)}")
            
            # 计算市场平均收益率
            return_cols = [col for col in stock_df.columns if col.endswith('_return') and not col.endswith('_return_5d')]
            if return_cols:
                stock_df['market_avg_return'] = stock_df[return_cols].mean(axis=1)
            
            logger.info("市场指数收益率特征添加完成")
            return stock_df
            
        except Exception as e:
            logger.error(f"获取市场收益率失败: {e}")
            return stock_df
    
    async def calculate_stock_beta(
        self,
        stock_df: pd.DataFrame,
        market_index: str = '1A0001',
        lookback_days: int = 60
    ) -> pd.DataFrame:
        """
        计算个股Beta系数（滚动）
        
        Beta = Cov(stock_return, market_return) / Var(market_return)
        - Beta > 1: 股票波动大于市场
        - Beta < 1: 股票波动小于市场
        - Beta = 1: 股票与市场同步
        
        Args:
            stock_df: 股票数据DataFrame
            market_index: 参考市场指数
            lookback_days: 回溯天数
            
        Returns:
            添加了Beta系数的DataFrame
        """
        try:
            if getattr(self, 'skip_index_features', False):
                logger.debug("skip_index_features=True，跳过Beta计算")
                return stock_df
            if 'return_1d' not in stock_df.columns:
                logger.debug("股票数据缺少return_1d列，跳过Beta计算")
                return stock_df
            
            market_return_col = f'{market_index}_return'
            if market_return_col not in stock_df.columns:
                logger.debug(f"缺少市场收益率列 {market_return_col}，跳过Beta计算")
                return stock_df
            
            # 计算滚动协方差和方差
            rolling_cov = stock_df['return_1d'].rolling(window=lookback_days).cov(
                stock_df[market_return_col]
            )
            rolling_var = stock_df[market_return_col].rolling(window=lookback_days).var()
            
            # Beta = 协方差 / 方差
            stock_df[f'beta_{lookback_days}d'] = np.where(
                rolling_var > 0,
                rolling_cov / rolling_var,
                1.0  # 默认为1
            )
            
            # 前向填充Beta特征（处理市场数据滞后）
            stock_df[f'beta_{lookback_days}d'] = stock_df[f'beta_{lookback_days}d'].ffill()
            
            logger.debug(f"Beta系数计算完成，周期={lookback_days}天")
            return stock_df
            
        except Exception as e:
            logger.error(f"计算Beta系数失败: {e}")
            return stock_df
    
    async def calculate_market_correlation(
        self,
        stock_df: pd.DataFrame,
        market_index: str = '1A0001',
        windows: List[int] = [20, 60]
    ) -> pd.DataFrame:
        """
        计算个股与市场的滚动相关性
        
        相关系数范围 -1 到 1：
        - 接近1: 强正相关
        - 接近0: 无相关
        - 接近-1: 强负相关
        
        Args:
            stock_df: 股票数据DataFrame
            market_index: 参考市场指数
            windows: 滚动窗口列表
            
        Returns:
            添加了相关性特征的DataFrame
        """
        try:
            if getattr(self, 'skip_index_features', False):
                logger.debug("skip_index_features=True，跳过市场相关性计算")
                return stock_df
            if 'return_1d' not in stock_df.columns:
                logger.debug("股票数据缺少return_1d列，跳过相关性计算")
                return stock_df
            
            market_return_col = f'{market_index}_return'
            if market_return_col not in stock_df.columns:
                logger.debug(f"缺少市场收益率列 {market_return_col}，跳过相关性计算")
                return stock_df
            
            for window in windows:
                stock_df[f'market_corr_{window}d'] = stock_df['return_1d'].rolling(
                    window=window
                ).corr(stock_df[market_return_col])
                
                # 前向填充相关性特征（处理市场数据滞后）
                stock_df[f'market_corr_{window}d'] = stock_df[f'market_corr_{window}d'].ffill()
            
            logger.debug(f"市场相关性计算完成，窗口={windows}")
            return stock_df
            
        except Exception as e:
            logger.error(f"计算市场相关性失败: {e}")
            return stock_df
    
    async def calculate_relative_strength(
        self,
        stock_df: pd.DataFrame,
        market_index: str = '1A0001',
        periods: List[int] = [5, 10, 20]
    ) -> pd.DataFrame:
        """
        计算相对强度（个股收益率 - 市场收益率）
        
        相对强度 > 0: 跑赢市场
        相对强度 < 0: 跑输市场
        
        Args:
            stock_df: 股票数据DataFrame
            market_index: 参考市场指数
            periods: 计算周期列表
            
        Returns:
            添加了相对强度特征的DataFrame
        """
        try:
            if getattr(self, 'skip_index_features', False):
                logger.debug("skip_index_features=True，跳过相对强度计算")
                return stock_df
            if 'close' not in stock_df.columns:
                return stock_df
            
            market_return_col = f'{market_index}_return'
            if market_return_col not in stock_df.columns:
                logger.debug(f"缺少市场收益率列，跳过相对强度计算")
                return stock_df
            
            for period in periods:
                # 个股收益率
                stock_return = stock_df['close'].pct_change(period)
                
                # 市场累积收益率
                market_cum_return = (1 + stock_df[market_return_col]).rolling(window=period).apply(
                    lambda x: np.prod(1 + x) - 1, raw=True
                )
                
                # 相对强度
                stock_df[f'relative_strength_{period}d'] = stock_return - market_cum_return
                
                # 前向填充相对强度特征（处理市场数据滞后）
                stock_df[f'relative_strength_{period}d'] = stock_df[f'relative_strength_{period}d'].ffill()
            
            logger.debug(f"相对强度计算完成，周期={periods}")
            return stock_df
            
        except Exception as e:
            logger.error(f"计算相对强度失败: {e}")
            return stock_df
    
    async def calculate_market_breadth(
        self,
        trade_date: date
    ) -> Dict[str, float]:
        """
        计算市场宽度指标（涨跌家数比例）
        
        Args:
            trade_date: 交易日期
            
        Returns:
            市场宽度指标字典
        """
        try:
            query = text("""
                SELECT 
                    COUNT(*) as total_stocks,
                    SUM(CASE WHEN close_price > open_price THEN 1 ELSE 0 END) as up_stocks,
                    SUM(CASE WHEN close_price < open_price THEN 1 ELSE 0 END) as down_stocks,
                    SUM(CASE WHEN close_price = open_price THEN 1 ELSE 0 END) as flat_stocks
                FROM stock_kline_data
                WHERE trade_date = :trade_date
                AND period = 'daily'
            """)
            
            result = self.db.execute(query, {'trade_date': trade_date}).fetchone()
            
            if result and result[0] > 0:
                total = result[0]
                up = result[1]
                down = result[2]
                
                return {
                    'advance_decline_ratio': up / down if down > 0 else 10.0,
                    'advance_percent': up / total,
                    'decline_percent': down / total,
                    'market_breadth_score': (up - down) / total  # -1到1之间
                }
            
            return {
                'advance_decline_ratio': 1.0,
                'advance_percent': 0.5,
                'decline_percent': 0.5,
                'market_breadth_score': 0.0
            }
            
        except Exception as e:
            logger.error(f"计算市场宽度失败: {e}")
            return {
                'advance_decline_ratio': 1.0,
                'advance_percent': 0.5,
                'decline_percent': 0.5,
                'market_breadth_score': 0.0
            }
    
    async def add_market_breadth_features(
        self,
        stock_df: pd.DataFrame
    ) -> pd.DataFrame:
        """
        为每个交易日添加市场宽度特征
        
        Args:
            stock_df: 股票数据DataFrame
            
        Returns:
            添加了市场宽度特征的DataFrame
        """
        try:
            if stock_df.empty:
                return stock_df
            
            logger.info("开始添加市场宽度特征...")
            
            # 为避免大量数据库查询，只查询关键日期
            unique_dates = stock_df['trade_date'].unique()
            
            breadth_data = []
            for trade_date in unique_dates:
                breadth = await self.calculate_market_breadth(trade_date.date())
                breadth['trade_date'] = trade_date
                breadth_data.append(breadth)
            
            if breadth_data:
                breadth_df = pd.DataFrame(breadth_data)
                stock_df = stock_df.merge(breadth_df, on='trade_date', how='left')
            
            logger.info("市场宽度特征添加完成")
            return stock_df
            
        except Exception as e:
            logger.error(f"添加市场宽度特征失败: {e}")
            return stock_df
    
    def check_market_data_freshness(
        self,
        stock_df: pd.DataFrame,
        warning_threshold_days: int = 2
    ) -> Dict[str, Any]:
        """
        检查市场数据新鲜度
        
        通过检查市场特征列中是否有NaN（被前向填充的标志）来判断市场数据是否滞后
        
        Args:
            stock_df: 包含市场特征的股票DataFrame
            warning_threshold_days: 警告阈值（天数）
            
        Returns:
            {
                'stock_latest_date': date,
                'market_has_na': bool,
                'lag_estimated_days': int,
                'is_stale': bool,
                'warning_message': str
            }
        """
        try:
            if stock_df.empty:
                return {
                    'stock_latest_date': None,
                    'market_has_na': False,
                    'lag_estimated_days': 0,
                    'is_stale': False,
                    'warning_message': ''
                }
            
            stock_latest_date = stock_df['trade_date'].max()
            
            # 检查市场特征列
            market_feature_cols = [col for col in stock_df.columns 
                                  if any(idx in col for idx in self.market_indices.keys())]
            
            if not market_feature_cols:
                return {
                    'stock_latest_date': stock_latest_date,
                    'market_has_na': False,
                    'lag_estimated_days': 0,
                    'is_stale': False,
                    'warning_message': '无市场特征列'
                }
            
            # 检查最近N行中市场特征是否有前向填充的迹象
            # 通过比较最后几行的市场特征值是否完全相同来判断
            check_rows = min(3, len(stock_df))
            recent_data = stock_df.tail(check_rows)[market_feature_cols]
            
            # 计算每列最近几行的唯一值数量
            lag_estimated = 0
            for col in market_feature_cols[:5]:  # 检查前5个市场特征列即可
                unique_count = recent_data[col].nunique()
                if unique_count == 1:  # 如果最近几行值完全相同，可能是前向填充的
                    lag_estimated = max(lag_estimated, check_rows - 1)
            
            is_stale = lag_estimated >= warning_threshold_days
            
            warning_msg = ''
            if is_stale:
                warning_msg = f"市场数据可能滞后约{lag_estimated}天，已使用前向填充"
            
            return {
                'stock_latest_date': stock_latest_date,
                'market_has_na': lag_estimated > 0,
                'lag_estimated_days': lag_estimated,
                'is_stale': is_stale,
                'warning_message': warning_msg
            }
            
        except Exception as e:
            logger.error(f"检查数据新鲜度失败: {e}")
            return {
                'stock_latest_date': None,
                'market_has_na': False,
                'lag_estimated_days': 0,
                'is_stale': False,
                'warning_message': f'检查失败: {e}'
            }
    
    async def extract_all_market_features(
        self,
        stock_code: str,
        stock_df: pd.DataFrame,
        include_breadth: bool = False  # 市场宽度计算量大，可选
    ) -> pd.DataFrame:
        """
        提取所有市场环境特征
        
        Args:
            stock_code: 股票代码
            stock_df: 股票数据DataFrame（需包含trade_date, close, return_1d等）
            include_breadth: 是否包含市场宽度特征（计算量大）
            
        Returns:
            添加了所有市场特征的DataFrame
        """
        try:
            if stock_df.empty:
                logger.warning(f"股票数据为空: {stock_code}")
                return stock_df
            
            logger.info(f"开始提取市场环境特征: {stock_code}")
            
            # 1. 市场指数收益率
            stock_df = await self.get_market_returns(stock_df)
            
            # 2. Beta系数
            stock_df = await self.calculate_stock_beta(stock_df, lookback_days=60)
            stock_df = await self.calculate_stock_beta(stock_df, lookback_days=20)
            
            # 3. 市场相关性
            stock_df = await self.calculate_market_correlation(stock_df, windows=[20, 60])
            
            # 4. 相对强度
            stock_df = await self.calculate_relative_strength(stock_df, periods=[5, 10, 20])
            
            # 5. 市场宽度（可选，计算量大）
            if include_breadth:
                stock_df = await self.add_market_breadth_features(stock_df)
            
            logger.info(f"市场环境特征提取完成: {stock_code}")
            return stock_df
            
        except Exception as e:
            logger.error(f"提取市场特征失败 {stock_code}: {e}")
            return stock_df
    
    def get_market_feature_names(self, df: pd.DataFrame) -> List[str]:
        """
        获取所有市场特征的名称
        
        Args:
            df: DataFrame
            
        Returns:
            市场特征名称列表
        """
        market_patterns = [
            '_return', 'beta_', 'market_corr_', 'relative_strength_',
            'advance_decline_ratio', 'advance_percent', 'decline_percent',
            'market_breadth_score', 'market_avg_return'
        ]
        
        market_features = [
            col for col in df.columns 
            if any(pattern in col for pattern in market_patterns)
        ]
        
        return market_features


# 工厂函数
def create_market_feature_extractor(db: Session) -> MarketFeatureExtractor:
    """
    创建市场特征提取器实例
    
    Args:
        db: 数据库会话
        
    Returns:
        MarketFeatureExtractor实例
    """
    return MarketFeatureExtractor(db)

