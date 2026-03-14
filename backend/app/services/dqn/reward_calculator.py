"""
奖励计算器
==========
负责计算DQN训练中的奖励信号
"""

import logging
from typing import Dict, List, Any, Optional
import numpy as np

logger = logging.getLogger(__name__)


class RewardCalculator:
    """奖励计算器"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        初始化奖励计算器
        
        Args:
            config: 奖励配置字典，包含reward_type, trade_penalty等
        """
        self.config = config
        self.reward_type = config.get("reward_type", "asset_change")
        self.trade_penalty = config.get("trade_penalty", 0.001)
        self.risk_free_rate = config.get("risk_free_rate", 0.03)
        self.use_sharpe_ratio = config.get("use_sharpe_ratio", False)
        self.use_max_drawdown_penalty = config.get("use_max_drawdown_penalty", False)
        
        # 方向准确性相关配置
        self.direction_accuracy_weight = config.get("direction_accuracy_weight", 0.75)
        self.asset_change_weight = config.get("asset_change_weight", 0.25)
        self.direction_reward_scale = config.get("direction_reward_scale", 10.0)
        self.multi_step_windows = config.get("multi_step_windows", [1, 3, 5])
        self.multi_step_weights = config.get("multi_step_weights", [0.4, 0.35, 0.25])
        self.direction_threshold = config.get("direction_threshold", 0.001)
        self.multi_objective_weights = config.get("multi_objective_weights", {
            "return": 0.5, "sharpe": 0.2, "direction": 0.2,
            "drawdown_penalty": -0.05, "turnover_penalty": -0.05,
        })
        self.drawdown_threshold = config.get("drawdown_threshold", 0.05)
        self.sharpe_window = config.get("sharpe_window", 20)
        
        logger.info(f"奖励计算器初始化完成: reward_type={self.reward_type}, direction_weight={self.direction_accuracy_weight}")
    
    def calculate_reward(
        self,
        prev_asset: float,
        current_asset: float,
        action: int,
        trade_penalty: Optional[float] = None,
        current_price: Optional[float] = None,
        future_prices: Optional[Dict[str, float]] = None,
        action_taken_at_price: Optional[float] = None,
        market_state: Optional[Dict[str, Any]] = None
    ) -> float:
        """
        计算奖励
        
        Args:
            prev_asset: 上一步的总资产
            current_asset: 当前总资产
            action: 执行的动作 (0=卖出, 1=持有, 2=买入)
            trade_penalty: 交易惩罚，如果为None则使用配置值
            current_price: 当前价格（用于方向准确性计算）
            future_prices: 未来价格字典，格式 {"1day": price, "3day": price, "5day": price}（仅在训练模式可用）
            action_taken_at_price: 执行动作时的价格（用于方向准确性计算）
            market_state: 市场状态，含 volatility、max_drawdown（多目标奖励时使用）
            
        Returns:
            奖励值
        """
        if trade_penalty is None:
            trade_penalty = self.trade_penalty
        
        # 计算资产变化奖励
        asset_change = current_asset - prev_asset
        asset_reward = asset_change
        
        # 交易惩罚（只在买入或卖出时应用）
        if action != 1:  # 不是持有动作
            penalty = current_asset * trade_penalty
            asset_reward -= penalty
        
        # 归一化资产奖励（相对于上一步资产）
        if prev_asset > 0:
            asset_reward_normalized = asset_reward / prev_asset * 100  # 转换为百分比
        else:
            asset_reward_normalized = 0.0
        
        # 多目标奖励（reward_type == "multi_objective" 且提供 market_state）
        if self.reward_type == "multi_objective" and market_state is not None:
            w = self.multi_objective_weights
            volatility = float(market_state.get("volatility", 0.0)) or 1e-8
            max_drawdown = float(market_state.get("max_drawdown", 0.0))
            raw_return = asset_reward_normalized
            sharpe_term = raw_return / volatility
            drawdown_penalty_val = max(0.0, abs(max_drawdown) - self.drawdown_threshold) * 2.0
            turnover_penalty_val = 0.001 * (current_asset or 0) / (prev_asset or 1) * 100 if action != 1 else 0.0
            direction_reward_val = 0.0
            if future_prices is not None and current_price is not None and action_taken_at_price is not None:
                direction_reward_val = self.calculate_direction_accuracy_reward(
                    action=action,
                    current_price=current_price,
                    future_prices=future_prices,
                    action_taken_at_price=action_taken_at_price
                ) / self.direction_reward_scale
            total_reward = (
                w.get("return", 0.5) * raw_return
                + w.get("sharpe", 0.2) * sharpe_term
                + w.get("direction", 0.2) * direction_reward_val
                + w.get("drawdown_penalty", -0.05) * drawdown_penalty_val
                + w.get("turnover_penalty", -0.05) * turnover_penalty_val
            )
            return float(total_reward)
        
        if self.reward_type == "multi_objective" and market_state is None:
            logger.debug("multi_objective 未提供 market_state，回退为资产+方向奖励")
        
        # 如果启用方向准确性奖励且提供了未来价格信息
        if (self.reward_type == "direction_accuracy_focused" and 
            future_prices is not None and 
            current_price is not None and 
            action_taken_at_price is not None):
            
            direction_reward = self.calculate_direction_accuracy_reward(
                action=action,
                current_price=current_price,
                future_prices=future_prices,
                action_taken_at_price=action_taken_at_price
            )
            total_reward = (
                self.direction_accuracy_weight * direction_reward +
                self.asset_change_weight * asset_reward_normalized
            )
        else:
            total_reward = asset_reward_normalized
        
        return total_reward
    
    def calculate_risk_adjusted_reward(
        self,
        returns: List[float],
        risk_free_rate: Optional[float] = None
    ) -> float:
        """
        计算风险调整后的奖励（基于夏普比率）
        
        Args:
            returns: 收益率列表
            risk_free_rate: 无风险利率，如果为None则使用配置值
            
        Returns:
            风险调整后的奖励
        """
        if risk_free_rate is None:
            risk_free_rate = self.risk_free_rate
        
        if len(returns) == 0:
            return 0.0
        
        returns_array = np.array(returns)
        
        # 计算平均超额收益
        excess_returns = returns_array - risk_free_rate / 252  # 日化无风险利率
        
        if len(excess_returns) < 2:
            return 0.0
        
        # 计算夏普比率
        mean_excess = float(np.mean(excess_returns))
        std_excess = float(np.std(excess_returns))
        
        if std_excess == 0:
            return 0.0
        
        sharpe_ratio = mean_excess / std_excess * float(np.sqrt(252))  # 年化
        
        return float(sharpe_ratio)  # 转换为Python原生float类型，避免数据库类型错误
    
    def calculate_max_drawdown(self, balances: List[float]) -> float:
        """
        计算最大回撤
        
        Args:
            balances: 资产余额列表
            
        Returns:
            最大回撤值（负数）
        """
        if len(balances) < 2:
            return 0.0
        
        balances_array = np.array(balances)
        peak = np.maximum.accumulate(balances_array)
        drawdown = (balances_array - peak) / peak
        
        return float(np.min(drawdown))
    
    def calculate_direction_accuracy_reward(
        self,
        action: int,
        current_price: float,
        future_prices: Dict[str, float],
        action_taken_at_price: float
    ) -> float:
        """
        计算方向准确性奖励
        
        Args:
            action: 执行的动作 (0=卖出, 1=持有, 2=买入)
            current_price: 当前价格
            future_prices: 未来价格字典，格式 {"1day": price, "3day": price, "5day": price}
            action_taken_at_price: 执行动作时的价格
            
        Returns:
            方向准确性奖励值
        """
        # 持有动作不给予方向奖励（因为不涉及方向判断）
        if action == 1:
            return 0.0
        
        # 计算多步方向奖励
        price_changes = []
        weights = []
        
        for window, weight in zip(self.multi_step_windows, self.multi_step_weights):
            key = f"{window}day"
            if key in future_prices:
                future_price = future_prices[key]
                price_change = (future_price - action_taken_at_price) / action_taken_at_price
                price_changes.append(price_change)
                weights.append(weight)
        
        if not price_changes:
            return 0.0
        
        # 计算加权平均方向准确性
        direction_reward = self.calculate_multi_step_direction_reward(
            action=action,
            price_changes=price_changes,
            weights=weights
        )
        
        return direction_reward * self.direction_reward_scale
    
    def calculate_multi_step_direction_reward(
        self,
        action: int,
        price_changes: List[float],
        weights: List[float]
    ) -> float:
        """
        计算多步方向奖励
        
        Args:
            action: 执行的动作 (0=卖出, 1=持有, 2=买入)
            price_changes: 未来N天的价格变化列表（相对于动作执行时的价格）
            weights: 每个时间步的权重
            
        Returns:
            多步方向奖励值
        """
        if len(price_changes) != len(weights):
            logger.warning(f"价格变化列表长度({len(price_changes)})与权重列表长度({len(weights)})不匹配")
            weights = [1.0 / len(price_changes)] * len(price_changes)
        
        # 归一化权重
        total_weight = sum(weights)
        if total_weight > 0:
            normalized_weights = [w / total_weight for w in weights]
        else:
            normalized_weights = [1.0 / len(weights)] * len(weights)
        
        # 预期方向：买入(2)期望价格上涨，卖出(0)期望价格下跌
        expected_direction = 1 if action == 2 else -1 if action == 0 else 0
        
        if expected_direction == 0:  # 持有动作
            return 0.0
        
        # 计算每个时间步的方向准确性
        direction_scores = []
        for price_change, weight in zip(price_changes, normalized_weights):
            # 判断实际方向
            if abs(price_change) < self.direction_threshold:
                # 价格变化太小，视为无方向
                actual_direction = 0
                score = 0.0
            else:
                actual_direction = 1 if price_change > 0 else -1
                # 方向正确则给正分，方向错误则给负分，分数与价格变化幅度相关
                if actual_direction == expected_direction:
                    score = abs(price_change) * weight  # 方向正确，奖励与幅度正相关
                else:
                    score = -abs(price_change) * weight * 2  # 方向错误，惩罚加倍
            
            direction_scores.append(score)
        
        # 返回加权平均方向分数
        total_score = sum(direction_scores)
        return total_score

