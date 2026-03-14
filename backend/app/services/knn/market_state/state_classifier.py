"""
市场状态分类器模块
===================

识别当前市场状态，支持自适应建模：
- 牛市(bull)：上证指数20日均线向上，波动率低
- 熊市(bear)：上证指数20日均线向下，波动率高
- 震荡市(sideways)：无明显趋势，波动率中等

作者: KNN增强团队
版本: v2.0
创建时间: 2025-10-12
"""

import pandas as pd
import numpy as np
import logging
from typing import Dict, Any, Optional, Tuple
from datetime import date, datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import text

logger = logging.getLogger(__name__)


class MarketStateClassifier:
    """市场状态分类器"""
    
    def __init__(self, db: Session):
        """
        初始化市场状态分类器
        
        Args:
            db: 数据库会话
        """
        self.db = db
        self.current_state_ = None
        self.state_history_ = []
        
        logger.info("市场状态分类器初始化完成")
    
    async def identify_current_state(
        self,
        trade_date: Optional[date] = None
    ) -> str:
        """
        识别当前市场状态
        
        Args:
            trade_date: 交易日期，None表示最新日期
            
        Returns:
            市场状态 'bull', 'bear', 'sideways'
        """
        try:
            if trade_date is None:
                trade_date = datetime.now().date()
            
            # 获取上证指数数据
            trend = await self._get_trend_direction(trade_date)
            volatility = await self._calculate_volatility_level(trade_date)
            
            # 状态判断规则
            if trend > 0.3 and volatility in ['low', 'medium']:
                state = 'bull'
            elif trend < -0.3 and volatility in ['medium', 'high']:
                state = 'bear'
            else:
                state = 'sideways'
            
            self.current_state_ = state
            logger.info(f"市场状态识别: {state} (trend={trend:.2f}, vol={volatility})")
            
            return state
            
        except Exception as e:
            logger.error(f"识别市场状态失败: {e}")
            return 'sideways'
    
    async def _get_trend_direction(self, trade_date: date) -> float:
        """计算趋势方向 (-1到1)"""
        try:
            query = text("""
                SELECT close_price, trade_date
                FROM market_data
                WHERE index_code = '1A0001'
                AND trade_date <= :trade_date
                ORDER BY trade_date DESC
                LIMIT 60
            """)
            
            result = self.db.execute(query, {'trade_date': trade_date})
            data = [(float(row[0]), row[1]) for row in result.fetchall()]
            
            if len(data) < 20:
                return 0.0
            
            closes = [d[0] for d in reversed(data)]
            
            # 计算20日均线斜率
            ma20 = np.mean(closes[-20:])
            ma20_prev = np.mean(closes[-40:-20]) if len(closes) >= 40 else ma20
            
            trend_strength = (ma20 - ma20_prev) / ma20_prev if ma20_prev > 0 else 0
            
            # 归一化到-1到1
            trend_strength = np.clip(trend_strength * 20, -1, 1)
            
            return float(trend_strength)
            
        except Exception as e:
            logger.error(f"计算趋势方向失败: {e}")
            return 0.0
    
    async def _calculate_volatility_level(
        self,
        trade_date: date,
        lookback_days: int = 20
    ) -> str:
        """计算波动率水平"""
        try:
            query = text("""
                SELECT close_price
                FROM market_data
                WHERE index_code = '1A0001'
                AND trade_date <= :trade_date
                ORDER BY trade_date DESC
                LIMIT :limit
            """)
            
            result = self.db.execute(query, {
                'trade_date': trade_date,
                'limit': lookback_days + 1
            })
            
            closes = [float(row[0]) for row in result.fetchall()]
            
            if len(closes) < lookback_days:
                return 'medium'
            
            # 计算收益率标准差
            returns = np.diff(closes) / closes[:-1]
            volatility = np.std(returns)
            
            # 分级
            if volatility < 0.01:
                return 'low'
            elif volatility > 0.02:
                return 'high'
            else:
                return 'medium'
                
        except Exception as e:
            logger.error(f"计算波动率失败: {e}")
            return 'medium'
    
    async def save_state_to_db(
        self,
        trade_date: date,
        state: str,
        volatility: float,
        trend_strength: float,
        confidence: float = 0.8
    ):
        """保存市场状态到数据库"""
        try:
            from sqlalchemy import insert
            from app.models.market_state import MarketState
            
            query = insert(MarketState.__table__).values(
                trade_date=trade_date,
                state_type=state,
                volatility_level=volatility,
                trend_strength=trend_strength,
                confidence=confidence
            ).on_conflict_do_update(
                index_elements=['trade_date'],
                set_={
                    'state_type': state,
                    'trend_strength': trend_strength,
                    'confidence': confidence
                }
            )
            
            self.db.execute(query)
            self.db.commit()
            
            logger.debug(f"市场状态已保存: {trade_date} - {state}")
            
        except Exception as e:
            logger.error(f"保存市场状态失败: {e}")

