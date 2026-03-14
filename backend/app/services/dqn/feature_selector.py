"""
特征选择器
==========
基于随机森林重要性筛选 DQN 状态特征，供训练配置或离线分析使用
"""

import logging
from typing import List, Optional
from datetime import date, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import text
import numpy as np

from app.services.dqn.state_builder import StateBuilder
from app.services.feature_engineering_service import FeatureEngineeringService
from app.services.technical_service import TechnicalIndicatorService
from app.core.dqn_config import ALL_FEATURE_NAMES

logger = logging.getLogger(__name__)


def compute_feature_importance(
    stock_code: str,
    db: Session,
    lookback_days: int = 30,
    max_steps: int = 252,
    importance_threshold: float = 0.01
) -> List[str]:
    """
    基于历史状态与下一日涨跌方向，用随机森林计算特征重要性，返回不低于阈值的特征名列表。
    顺序与 ALL_FEATURE_NAMES 一致。
    
    Args:
        stock_code: 股票代码
        db: 数据库会话
        lookback_days: 状态回看天数
        max_steps: 最多使用的样本步数（交易日）
        importance_threshold: 重要性阈值，保留 >= 该值的特征
        
    Returns:
        特征名列表（顺序与 ALL_FEATURE_NAMES 一致）
    """
    try:
        from sklearn.ensemble import RandomForestClassifier
    except ImportError:
        logger.warning("sklearn 未安装，返回全部特征名")
        return list(ALL_FEATURE_NAMES)
    
    try:
        start_date = date.today() - timedelta(days=lookback_days * 3 + max_steps)
        end_date = date.today()
        query = text("""
            SELECT trade_date, close_price
            FROM stock_kline_data
            WHERE stock_code = :stock_code
            AND period = 'daily'
            AND trade_date >= :start_date
            AND trade_date <= :end_date
            AND close_price IS NOT NULL
            AND close_price > 0
            ORDER BY trade_date ASC
        """)
        result = db.execute(query, {
            "stock_code": stock_code,
            "start_date": start_date,
            "end_date": end_date
        })
        rows = result.fetchall()
        if not rows or len(rows) < lookback_days + 10:
            logger.warning(f"数据不足: {stock_code}, 行数={len(rows) if rows else 0}")
            return list(ALL_FEATURE_NAMES)
        
        dates = [row[0] for row in rows]
        prices = [float(row[1]) for row in rows]
        if len(dates) > max_steps + lookback_days:
            dates = dates[-(max_steps + lookback_days):]
            prices = prices[-(max_steps + lookback_days):]
        
        feature_service = FeatureEngineeringService()
        technical_service = TechnicalIndicatorService()
        state_builder = StateBuilder(
            db=db,
            feature_service=feature_service,
            technical_service=technical_service
        )
        initial_balance = 100000.0
        
        X_list = []
        y_list = []
        for i in range(len(dates) - 1):
            current_date = dates[i]
            state = state_builder.build_state(
                stock_code=stock_code,
                current_date=current_date,
                cash=initial_balance,
                shares_held=0,
                lookback_days=lookback_days
            )
            if state is None or len(state) != len(ALL_FEATURE_NAMES):
                continue
            ret = (prices[i + 1] - prices[i]) / prices[i] if prices[i] > 0 else 0.0
            direction = 1 if ret > 0.001 else (-1 if ret < -0.001 else 0)
            X_list.append(state)
            y_list.append(direction)
        
        if len(X_list) < 20:
            logger.warning(f"有效样本不足: {len(X_list)}")
            return list(ALL_FEATURE_NAMES)
        
        X = np.array(X_list, dtype=np.float32)
        y = np.array(y_list, dtype=np.int32)
        y_binary = np.where(y != 0, np.sign(y), 1)
        clf = RandomForestClassifier(n_estimators=100, random_state=42)
        clf.fit(X, y_binary)
        importance = clf.feature_importances_
        selected = [
            ALL_FEATURE_NAMES[j]
            for j in range(len(ALL_FEATURE_NAMES))
            if j < len(importance) and importance[j] >= importance_threshold
        ]
        if not selected:
            selected = list(ALL_FEATURE_NAMES)
        logger.info(f"特征筛选: {stock_code}, 保留 {len(selected)}/{len(ALL_FEATURE_NAMES)} 个特征")
        return selected
    except Exception as e:
        logger.warning(f"compute_feature_importance 失败: {e}", exc_info=True)
        return list(ALL_FEATURE_NAMES)
