"""
股票交易环境
============
实现Gymnasium接口的股票交易环境
"""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Any, Optional, Tuple
from datetime import date, datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import text
import gymnasium as gym
from gymnasium import spaces

from app.services.dqn.state_builder import StateBuilder
from app.services.dqn.reward_calculator import RewardCalculator
from app.core.dqn_config import DEFAULT_ENV_CONFIG, STATE_DIMENSION, ACTION_SPACE_SIZE

logger = logging.getLogger(__name__)


class StockTradingEnv(gym.Env):
    """股票交易环境"""
    
    metadata = {"render_modes": ["human"], "render_fps": 4}
    
    def __init__(
        self,
        stock_code: str,
        db: Session,
        config: Dict[str, Any],
        state_builder: Optional[StateBuilder] = None,
        reward_calculator: Optional[RewardCalculator] = None
    ):
        """
        初始化交易环境
        
        Args:
            stock_code: 股票代码
            db: 数据库会话
            config: 环境配置
            state_builder: 状态构建器
            reward_calculator: 奖励计算器
        """
        super().__init__()
        
        self.stock_code = stock_code
        self.db = db
        self.config = config
        
        # 环境参数
        self.initial_balance = config.get("initial_balance", DEFAULT_ENV_CONFIG["initial_balance"])
        self.lookback_days = config.get("lookback_days", DEFAULT_ENV_CONFIG["lookback_days"])
        self.max_steps = config.get("max_steps", DEFAULT_ENV_CONFIG["max_steps"])
        self.trade_penalty = config.get("trade_penalty", 0.001)
        
        # 状态和奖励组件
        self.state_builder = state_builder
        self.reward_calculator = reward_calculator
        
        # 环境状态
        self.cash = self.initial_balance
        self.shares_held = 0
        self.current_step = 0
        self.kline_data = []
        self.dates = []
        
        # 训练模式相关（用于方向准确性评估）
        self.training_mode = False
        self.future_prices_cache = {}  # 缓存未来价格 {step_index: {"1day": price, "3day": price, "5day": price}}
        self.episode_balances = []  # 当前 episode 每步总资产（用于多目标奖励的波动率与回撤）
        
        # 阶段一优化：数据预加载标志
        self._data_loaded = False  # 标记数据是否已预加载
        
        # 定义动作和观察空间（状态维度由 state_builder 决定，无 state_builder 时用默认维度）
        state_dim = state_builder.get_state_dimension() if state_builder else STATE_DIMENSION
        self.action_space = spaces.Discrete(ACTION_SPACE_SIZE)  # 0: 卖出, 1: 持有, 2: 买入
        self.observation_space = spaces.Box(
            low=-np.inf,
            high=np.inf,
            shape=(state_dim,),
            dtype=np.float32
        )
        
        logger.info(f"股票交易环境初始化完成: {stock_code}")
    
    def reset(
        self,
        seed: Optional[int] = None,
        options: Optional[Dict] = None
    ) -> Tuple[np.ndarray, Dict]:
        """
        重置环境
        
        Args:
            seed: 随机种子
            options: 可选参数
            
        Returns:
            (observation, info)
        """
        super().reset(seed=seed)
        
        # 重置环境状态
        self.cash = self.initial_balance
        self.shares_held = 0
        self.current_step = 0
        self.future_prices_cache = {}
        self.episode_balances = []
        
        # 加载K线数据
        self._load_kline_data()
        
        if len(self.kline_data) == 0:
            raise ValueError(f"股票 {self.stock_code} 没有可用的K线数据")
        
        # 如果处于训练模式，预加载未来价格数据
        if self.training_mode:
            self._load_future_prices()
        
        # 获取初始观察并记录 episode 首步资产
        observation = self._get_observation()
        self.episode_balances.append(self._get_total_asset())
        
        info = {
            "cash": self.cash,
            "shares_held": self.shares_held,
            "total_asset": self._get_total_asset(),
            "current_date": self.dates[self.current_step] if self.dates else None,
        }
        
        return observation, info
    
    def step(self, action: int) -> Tuple[np.ndarray, float, bool, bool, Dict]:
        """
        执行一步动作
        
        Args:
            action: 动作 (0=卖出, 1=持有, 2=买入)
            
        Returns:
            (observation, reward, terminated, truncated, info)
        """
        if self.current_step >= len(self.kline_data) - 1:
            return self._get_observation(), 0.0, True, False, {}
        
        # 记录执行动作前的资产
        prev_total_asset = self._get_total_asset()
        
        # 执行动作
        self._execute_action(action)
        
        # 移动到下一步
        self.current_step += 1
        current_total_asset = self._get_total_asset()
        self.episode_balances.append(current_total_asset)
        
        # 检查是否结束
        terminated = self.current_step >= len(self.kline_data) - 1
        truncated = False  # 可以添加其他终止条件
        
        # 构建 market_state（多目标奖励用）：当前 episode 波动率与最大回撤
        market_state = None
        if len(self.episode_balances) >= 2:
            balances = np.array(self.episode_balances, dtype=np.float64)
            peak = np.maximum.accumulate(balances)
            drawdowns = (balances - peak) / (peak + 1e-12)
            max_drawdown = float(np.min(drawdowns))
            returns = np.diff(balances) / (balances[:-1] + 1e-12)
            window = min(20, len(returns))
            volatility = float(np.std(returns[-window:])) if window > 0 else 1e-8
            market_state = {"volatility": volatility, "max_drawdown": max_drawdown}
        
        # 获取未来价格信息（仅在训练模式且可用时）
        future_prices = None
        action_taken_at_price = None
        current_price = None
        
        if self.training_mode and self.current_step > 0:
            action_step = self.current_step - 1
            if action_step in self.future_prices_cache:
                future_prices = self.future_prices_cache[action_step]
            if action_step < len(self.kline_data):
                action_taken_at_price = self.kline_data[action_step]['close']
            if self.current_step < len(self.kline_data):
                current_price = self.kline_data[self.current_step]['close']
        
        reward = self._calculate_reward(
            prev_total_asset,
            current_total_asset,
            action,
            current_price=current_price,
            future_prices=future_prices,
            action_taken_at_price=action_taken_at_price,
            market_state=market_state
        )
        
        # 获取新观察
        observation = self._get_observation()
        
        info = {
            "cash": self.cash,
            "shares_held": self.shares_held,
            "total_asset": current_total_asset,
            "action": action,
            "reward": reward,
            "current_date": self.dates[self.current_step] if self.current_step < len(self.dates) else None,
            "return": (current_total_asset - self.initial_balance) / self.initial_balance,
        }
        
        return observation, reward, terminated, truncated, info
    
    def _load_kline_data(self):
        """加载K线数据"""
        try:
            # 获取历史数据（足够长以支持回看）
            start_date = date.today() - timedelta(days=self.lookback_days * 3)
            end_date = date.today()
            
            query = text("""
                SELECT trade_date, open_price, close_price, high_price, low_price, volume, turnover
                FROM stock_kline_data
                WHERE stock_code = :stock_code
                AND period = 'daily'
                AND trade_date >= :start_date
                AND trade_date <= :end_date
                ORDER BY trade_date ASC
            """)
            
            result = self.db.execute(query, {
                'stock_code': self.stock_code,
                'start_date': start_date,
                'end_date': end_date
            })
            
            rows = result.fetchall()
            
            self.kline_data = []
            self.dates = []
            
            for row in rows:
                if row[2] and row[2] > 0:  # close_price存在且大于0
                    self.kline_data.append({
                        'date': row[0],
                        'open': float(row[1]) if row[1] else float(row[2]),
                        'close': float(row[2]),
                        'high': float(row[3]) if row[3] else float(row[2]),
                        'low': float(row[4]) if row[4] else float(row[2]),
                        'volume': int(row[5]) if row[5] else 0,
                        'turnover': float(row[6]) if row[6] else 0.0,
                    })
                    self.dates.append(row[0])
            
            # 限制最大步数
            if len(self.kline_data) > self.max_steps:
                self.kline_data = self.kline_data[:self.max_steps]
                self.dates = self.dates[:self.max_steps]
            
            logger.info(f"加载K线数据成功: {self.stock_code}, 数据量: {len(self.kline_data)}")
            
        except Exception as e:
            logger.error(f"加载K线数据失败: {e}", exc_info=True)
            self.kline_data = []
            self.dates = []
    
    def _get_observation(self) -> np.ndarray:
        """获取当前观察"""
        if self.current_step >= len(self.kline_data):
            # 返回零向量作为fallback
            return np.zeros(self.observation_space.shape, dtype=np.float32)
        
        current_date = self.dates[self.current_step]
        
        if self.state_builder:
            try:
                observation = self.state_builder.build_state(
                    stock_code=self.stock_code,
                    current_date=current_date,
                    cash=self.cash,
                    shares_held=self.shares_held,
                    lookback_days=self.lookback_days
                )
                return observation
            except Exception as e:
                logger.error(f"构建状态失败: {e}")
                return np.zeros(self.observation_space.shape, dtype=np.float32)
        else:
            # 如果没有状态构建器，返回简单的价格特征
            return self._get_simple_observation()
    
    def _get_simple_observation(self) -> np.ndarray:
        """获取简单观察（fallback）"""
        if self.current_step >= len(self.kline_data):
            return np.zeros(self.observation_space.shape, dtype=np.float32)
        
        current_price = self.kline_data[self.current_step]['close']
        
        # 简单的状态向量：价格、现金比例、持股比例
        observation = np.array([
            current_price / 1000.0,  # 归一化价格
            self.cash / self.initial_balance,  # 现金比例
            self.shares_held / 10000.0,  # 持股比例
        ], dtype=np.float32)
        
        # 填充到所需维度
        if len(observation) < self.observation_space.shape[0]:
            padding = np.zeros(self.observation_space.shape[0] - len(observation), dtype=np.float32)
            observation = np.concatenate([observation, padding])
        
        return observation[:self.observation_space.shape[0]]
    
    def _execute_action(self, action: int):
        """执行动作"""
        if self.current_step >= len(self.kline_data):
            return
        
        current_price = self.kline_data[self.current_step]['close']
        
        if action == 0:  # 卖出
            if self.shares_held > 0:
                # 全部卖出
                sale_value = self.shares_held * current_price * (1 - self.trade_penalty)
                self.cash += sale_value
                self.shares_held = 0
                
        elif action == 2:  # 买入
            if self.cash > current_price:
                # 全部买入
                shares_to_buy = int(self.cash // (current_price * (1 + self.trade_penalty)))
                if shares_to_buy > 0:
                    cost = shares_to_buy * current_price * (1 + self.trade_penalty)
                    self.cash -= cost
                    self.shares_held += shares_to_buy
        
        # action == 1 为持有，不需要操作
    
    def _calculate_reward(
        self,
        prev_asset: float,
        current_asset: float,
        action: int,
        current_price: Optional[float] = None,
        future_prices: Optional[Dict[str, float]] = None,
        action_taken_at_price: Optional[float] = None,
        market_state: Optional[Dict] = None
    ) -> float:
        """计算奖励"""
        if self.reward_calculator:
            return self.reward_calculator.calculate_reward(
                prev_asset=prev_asset,
                current_asset=current_asset,
                action=action,
                trade_penalty=self.trade_penalty,
                current_price=current_price,
                future_prices=future_prices,
                action_taken_at_price=action_taken_at_price,
                market_state=market_state
            )
        else:
            # 简单的奖励计算
            asset_change = current_asset - prev_asset
            if action != 1:  # 交易动作
                penalty = current_asset * self.trade_penalty
                asset_change -= penalty
            return asset_change / prev_asset * 100 if prev_asset > 0 else 0.0
    
    def _get_total_asset(self) -> float:
        """计算总资产"""
        if self.current_step >= len(self.kline_data):
            return self.cash
        
        current_price = self.kline_data[self.current_step]['close']
        return self.cash + self.shares_held * current_price
    
    def render(self):
        """渲染环境（可选）"""
        if self.current_step < len(self.kline_data):
            current_price = self.kline_data[self.current_step]['close']
            total_asset = self._get_total_asset()
            logger.info(
                f"Step {self.current_step}: "
                f"Price={current_price:.2f}, "
                f"Cash={self.cash:.2f}, "
                f"Shares={self.shares_held}, "
                f"Total={total_asset:.2f}"
            )
    
    def set_training_mode(self, mode: bool):
        """设置训练模式"""
        self.training_mode = mode
    
    def _load_future_prices(self):
        """加载未来价格数据（仅在训练模式下使用）"""
        try:
            self.future_prices_cache = {}
            
            # 为每个时间步计算未来价格
            windows = [1, 3, 5]  # 对应1天、3天、5天
            
            for step in range(len(self.kline_data)):
                future_prices = {}
                
                for window in windows:
                    future_step = step + window
                    if future_step < len(self.kline_data):
                        future_price = self.kline_data[future_step]['close']
                        future_prices[f"{window}day"] = future_price
                
                if future_prices:
                    self.future_prices_cache[step] = future_prices
            
            logger.debug(f"加载未来价格数据完成: {len(self.future_prices_cache)}个时间步")
            
        except Exception as e:
            logger.error(f"加载未来价格数据失败: {e}")
            self.future_prices_cache = {}

