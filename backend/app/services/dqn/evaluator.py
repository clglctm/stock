"""
DQN评估器
=========
负责DQN模型的回测和评估
"""

import logging
from typing import Dict, List, Any, Optional
from datetime import date, datetime
from sqlalchemy.orm import Session

from stable_baselines3 import DQN

from app.services.dqn.trading_env import StockTradingEnv
from app.services.dqn.model_manager import DQNModelManager
from app.services.dqn.state_builder import StateBuilder
from app.services.dqn.reward_calculator import RewardCalculator
from app.services.feature_engineering_service import FeatureEngineeringService
from app.services.technical_service import TechnicalIndicatorService
from app.core.dqn_config import DEFAULT_ENV_CONFIG, DEFAULT_REWARD_CONFIG

logger = logging.getLogger(__name__)


class DQNEvaluator:
    """DQN评估器"""
    
    def __init__(self, db: Session):
        """
        初始化评估器
        
        Args:
            db: 数据库会话
        """
        self.db = db
        
        # 初始化服务
        self.feature_service = FeatureEngineeringService()
        self.technical_service = TechnicalIndicatorService()
        
        # 初始化组件
        self.state_builder = StateBuilder(
            db=db,
            feature_service=self.feature_service,
            technical_service=self.technical_service
        )
        self.reward_calculator = RewardCalculator(DEFAULT_REWARD_CONFIG)
        self.model_manager = DQNModelManager(db=db)
        
        logger.info("DQN评估器初始化完成")
    
    async def evaluate(
        self,
        model_path: str,
        stock_code: str,
        start_date: str,
        end_date: str,
        initial_balance: float = 100000.0
    ) -> Dict[str, Any]:
        """
        评估模型（回测）
        
        Args:
            model_path: 模型文件路径
            stock_code: 股票代码
            start_date: 开始日期 (YYYY-MM-DD)
            end_date: 结束日期 (YYYY-MM-DD)
            initial_balance: 初始资金
            
        Returns:
            评估结果字典
        """
        try:
            logger.info(f"开始评估模型: {stock_code}, {start_date} to {end_date}")
            
            # 加载模型
            model = DQN.load(model_path)
            
            # 检查模型期望的观察空间维度
            model_obs_dim = model.observation_space.shape[0]
            logger.info(f"模型期望的观察空间维度: {model_obs_dim}")
            
            # 创建环境
            env_config = {
                **DEFAULT_ENV_CONFIG,
                "initial_balance": initial_balance,
            }
            
            env = StockTradingEnv(
                stock_code=stock_code,
                db=self.db,
                config=env_config,
                state_builder=self.state_builder,
                reward_calculator=self.reward_calculator
            )
            
            # 临时修改环境的observation_space以匹配模型
            if env.observation_space.shape[0] != model_obs_dim:
                logger.warning(
                    f"环境观察空间维度({env.observation_space.shape[0]})与模型期望维度({model_obs_dim})不匹配，"
                    f"将调整观察向量以匹配模型"
                )
                import gymnasium as gym
                env.observation_space = gym.spaces.Box(
                    low=-np.inf,
                    high=np.inf,
                    shape=(model_obs_dim,),
                    dtype=np.float32
                )
            
            # 重置环境（需要调整日期范围）
            # 注意：这里简化处理，实际需要根据start_date和end_date过滤数据
            observation, info = env.reset()
            
            # 如果观察向量维度与模型期望不一致，进行调整
            if len(observation) != model_obs_dim:
                if len(observation) > model_obs_dim:
                    # 如果观察向量维度大于模型期望，截断到模型期望的维度
                    logger.warning(f"观察向量维度({len(observation)})大于模型期望({model_obs_dim})，将截断")
                    observation = observation[:model_obs_dim]
                else:
                    # 如果观察向量维度小于模型期望，填充零
                    logger.warning(f"观察向量维度({len(observation)})小于模型期望({model_obs_dim})，将填充零")
                    padding = np.zeros(model_obs_dim - len(observation), dtype=np.float32)
                    observation = np.concatenate([observation, padding])
            
            # 运行回测
            history = []
            done = False
            step = 0
            
            # 预先加载价格数据（用于方向准确率计算）
            price_data = []
            if hasattr(env, 'kline_data') and env.kline_data:
                price_data = [item.get('close') for item in env.kline_data]
            
            while not done and step < 1000:  # 限制最大步数
                # 预测动作
                action, _states = model.predict(observation, deterministic=True)
                
                # 记录执行动作时的价格（用于方向准确率计算）
                action_price = None
                if step < len(price_data) and price_data[step] is not None:
                    action_price = price_data[step]
                
                # 执行动作
                observation, reward, terminated, truncated, info = env.step(int(action))
                
                # 如果观察向量维度与模型期望不一致，进行调整
                if len(observation) != model_obs_dim:
                    if len(observation) > model_obs_dim:
                        observation = observation[:model_obs_dim]
                    else:
                        padding = np.zeros(model_obs_dim - len(observation), dtype=np.float32)
                        observation = np.concatenate([observation, padding])
                
                # 记录历史
                current_date = info.get("current_date")
                # 将date对象转换为字符串
                date_str = None
                if current_date:
                    if isinstance(current_date, date):
                        date_str = current_date.strftime('%Y-%m-%d')
                    elif isinstance(current_date, str):
                        date_str = current_date
                    elif hasattr(current_date, 'strftime'):
                        # 处理其他日期类型（如datetime.datetime）
                        date_str = current_date.strftime('%Y-%m-%d')
                    else:
                        date_str = str(current_date)
                
                # 确保return_pct字段存在
                return_value = info.get("return", 0.0)
                return_pct = float(return_value) if return_value is not None else 0.0
                
                # 获取当前价格和未来价格（用于方向准确率计算）
                current_price = None
                future_price_1day = None
                future_price_3day = None
                future_price_5day = None
                
                if price_data:
                    # 执行动作后，环境已经前进了一步，所以当前价格在step+1位置
                    if step + 1 < len(price_data) and price_data[step + 1] is not None:
                        current_price = price_data[step + 1]
                    if step + 2 < len(price_data) and price_data[step + 2] is not None:
                        future_price_1day = price_data[step + 2]
                    if step + 4 < len(price_data) and price_data[step + 4] is not None:
                        future_price_3day = price_data[step + 4]
                    if step + 6 < len(price_data) and price_data[step + 6] is not None:
                        future_price_5day = price_data[step + 6]
                
                history.append({
                    "step": step,
                    "action": int(action),
                    "reward": float(reward),
                    "cash": float(info.get("cash", 0)),
                    "shares_held": int(info.get("shares_held", 0)),
                    "total_asset": float(info.get("total_asset", 0)),
                    "date": date_str,
                    "return_pct": return_pct,
                    "action_price": float(action_price) if action_price else None,
                    "current_price": float(current_price) if current_price else None,
                    "future_price_1day": float(future_price_1day) if future_price_1day else None,
                    "future_price_3day": float(future_price_3day) if future_price_3day else None,
                    "future_price_5day": float(future_price_5day) if future_price_5day else None,
                })
                
                done = terminated or truncated
                step += 1
            
            # 计算指标
            metrics = self._calculate_metrics(history, initial_balance)
            
            logger.info(f"评估完成: {stock_code}, 总收益率={metrics.get('total_return', 0):.2%}")
            
            return {
                "success": True,
                "stock_code": stock_code,
                "start_date": start_date,
                "end_date": end_date,
                "initial_balance": initial_balance,
                "final_balance": history[-1]["total_asset"] if history else initial_balance,
                "metrics": metrics,
                "history": history[-100:],  # 只返回最后100条记录
            }
            
        except Exception as e:
            logger.error(f"评估失败: {e}", exc_info=True)
            raise
    
    def _calculate_metrics(self, history: List[Dict[str, Any]], initial_balance: float) -> Dict[str, Any]:
        """计算评估指标"""
        try:
            if not history:
                return {}
            
            # 提取数据
            balances = [h["total_asset"] for h in history]
            returns = [h.get("return_pct", 0) for h in history]  # 使用return_pct字段
            rewards = [h["reward"] for h in history]
            
            # 基本指标
            final_balance = balances[-1] if balances else initial_balance
            total_return = (final_balance - initial_balance) / initial_balance if initial_balance > 0 else 0.0
            
            # 计算收益率序列（用于计算夏普比率）
            daily_returns = []
            for i in range(1, len(balances)):
                if balances[i-1] > 0:
                    daily_return = (balances[i] - balances[i-1]) / balances[i-1]
                    daily_returns.append(daily_return)
            
            # 夏普比率
            sharpe_ratio = self.reward_calculator.calculate_risk_adjusted_reward(daily_returns) if daily_returns else 0.0
            
            # 最大回撤
            max_drawdown = self.reward_calculator.calculate_max_drawdown(balances)
            
            # 交易统计
            actions = [h["action"] for h in history]
            buy_count = sum(1 for a in actions if a == 2)
            sell_count = sum(1 for a in actions if a == 0)
            hold_count = sum(1 for a in actions if a == 1)
            
            # 平均奖励
            avg_reward = sum(rewards) / len(rewards) if rewards else 0.0
            
            # 计算最大资产和最小资产
            max_balance = max(balances) if balances else initial_balance
            min_balance = min(balances) if balances else initial_balance
            
            # 计算方向准确率
            direction_metrics = self._calculate_direction_accuracy(history)
            
            # 合并所有指标
            metrics = {
                "total_return": total_return,
                "sharpe_ratio": sharpe_ratio,
                "max_drawdown": max_drawdown,
                "final_balance": final_balance,
                "max_balance": max_balance,
                "min_balance": min_balance,
                "total_steps": len(history),
                "buy_count": buy_count,
                "sell_count": sell_count,
                "hold_count": hold_count,
                "total_trades": buy_count + sell_count,
                "avg_reward": avg_reward,
                "total_reward": sum(rewards),
            }
            
            # 添加方向准确率指标
            metrics.update(direction_metrics)
            
            return metrics
            
        except Exception as e:
            logger.error(f"计算指标失败: {e}", exc_info=True)
            return {}
    
    async def _run_backtest(
        self,
        model: DQN,
        env: StockTradingEnv
    ) -> Dict[str, Any]:
        """运行回测"""
        observation, info = env.reset()
        done = False
        history = []
        step = 0
        
        while not done and step < 1000:
            action, _states = model.predict(observation, deterministic=True)
            observation, reward, terminated, truncated, info = env.step(int(action))
            
            history.append({
                "step": step,
                "action": int(action),
                "reward": float(reward),
                "info": info
            })
            
            done = terminated or truncated
            step += 1
        
        return {"history": history}
    
    def _calculate_direction_accuracy(self, history: List[Dict[str, Any]]) -> Dict[str, Any]:
        """计算方向准确率"""
        try:
            if not history:
                return {}
            
            # 过滤出有效的方向判断样本（有价格信息的交易动作）
            valid_samples_1day = []
            valid_samples_3day = []
            valid_samples_5day = []
            
            for i, record in enumerate(history):
                action = record.get("action")
                action_price = record.get("action_price")
                
                # 只评估买入和卖出动作（持有动作不涉及方向判断）
                if action not in [0, 2] or action_price is None:
                    continue
                
                # T+1日方向准确率
                future_price_1day = record.get("future_price_1day")
                if future_price_1day is not None:
                    price_change_1day = (future_price_1day - action_price) / action_price
                    expected_direction = 1 if action == 2 else -1  # 买入期望涨，卖出期望跌
                    actual_direction = 1 if price_change_1day > 0.001 else -1 if price_change_1day < -0.001 else 0
                    is_correct = (actual_direction == expected_direction) if actual_direction != 0 else False
                    valid_samples_1day.append({
                        "action": action,
                        "is_correct": is_correct,
                        "price_change": price_change_1day
                    })
                
                # T+3日方向准确率
                future_price_3day = record.get("future_price_3day")
                if future_price_3day is not None:
                    price_change_3day = (future_price_3day - action_price) / action_price
                    expected_direction = 1 if action == 2 else -1
                    actual_direction = 1 if price_change_3day > 0.001 else -1 if price_change_3day < -0.001 else 0
                    is_correct = (actual_direction == expected_direction) if actual_direction != 0 else False
                    valid_samples_3day.append({
                        "action": action,
                        "is_correct": is_correct,
                        "price_change": price_change_3day
                    })
                
                # T+5日方向准确率
                future_price_5day = record.get("future_price_5day")
                if future_price_5day is not None:
                    price_change_5day = (future_price_5day - action_price) / action_price
                    expected_direction = 1 if action == 2 else -1
                    actual_direction = 1 if price_change_5day > 0.001 else -1 if price_change_5day < -0.001 else 0
                    is_correct = (actual_direction == expected_direction) if actual_direction != 0 else False
                    valid_samples_5day.append({
                        "action": action,
                        "is_correct": is_correct,
                        "price_change": price_change_5day
                    })
            
            # 计算各时间窗口的方向准确率
            direction_accuracy_1day = sum(1 for s in valid_samples_1day if s["is_correct"]) / len(valid_samples_1day) if valid_samples_1day else 0.0
            direction_accuracy_3day = sum(1 for s in valid_samples_3day if s["is_correct"]) / len(valid_samples_3day) if valid_samples_3day else 0.0
            direction_accuracy_5day = sum(1 for s in valid_samples_5day if s["is_correct"]) / len(valid_samples_5day) if valid_samples_5day else 0.0
            
            # 计算综合方向准确率（加权平均）
            if valid_samples_1day or valid_samples_3day or valid_samples_5day:
                weights = [0.4, 0.35, 0.25]  # 对应1天、3天、5天的权重
                accuracies = [direction_accuracy_1day, direction_accuracy_3day, direction_accuracy_5day]
                valid_weights = [w for w, acc in zip(weights, accuracies) if acc > 0]
                valid_accuracies = [acc for acc in accuracies if acc > 0]
                
                if valid_weights:
                    # 归一化权重
                    total_weight = sum(valid_weights)
                    normalized_weights = [w / total_weight for w in valid_weights]
                    direction_accuracy_overall = sum(acc * w for acc, w in zip(valid_accuracies, normalized_weights))
                else:
                    direction_accuracy_overall = 0.0
            else:
                direction_accuracy_overall = 0.0
            
            # 按动作类型分别计算方向准确率
            direction_by_action = self._calculate_direction_accuracy_by_action(valid_samples_1day, valid_samples_3day, valid_samples_5day)
            
            return {
                "direction_accuracy_1day": float(direction_accuracy_1day),
                "direction_accuracy_3day": float(direction_accuracy_3day),
                "direction_accuracy_5day": float(direction_accuracy_5day),
                "direction_accuracy_overall": float(direction_accuracy_overall),
                "direction_samples_1day": len(valid_samples_1day),
                "direction_samples_3day": len(valid_samples_3day),
                "direction_samples_5day": len(valid_samples_5day),
                **direction_by_action
            }
            
        except Exception as e:
            logger.error(f"计算方向准确率失败: {e}", exc_info=True)
            return {}
    
    def _calculate_direction_accuracy_by_action(
        self,
        samples_1day: List[Dict[str, Any]],
        samples_3day: List[Dict[str, Any]],
        samples_5day: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """按动作类型分别计算方向准确率"""
        try:
            result = {}
            
            for action_type, action_name in [(0, "sell"), (2, "buy")]:
                # T+1日
                action_samples_1day = [s for s in samples_1day if s["action"] == action_type]
                if action_samples_1day:
                    acc_1day = sum(1 for s in action_samples_1day if s["is_correct"]) / len(action_samples_1day)
                    result[f"{action_name}_direction_accuracy_1day"] = float(acc_1day)
                
                # T+3日
                action_samples_3day = [s for s in samples_3day if s["action"] == action_type]
                if action_samples_3day:
                    acc_3day = sum(1 for s in action_samples_3day if s["is_correct"]) / len(action_samples_3day)
                    result[f"{action_name}_direction_accuracy_3day"] = float(acc_3day)
                
                # T+5日
                action_samples_5day = [s for s in samples_5day if s["action"] == action_type]
                if action_samples_5day:
                    acc_5day = sum(1 for s in action_samples_5day if s["is_correct"]) / len(action_samples_5day)
                    result[f"{action_name}_direction_accuracy_5day"] = float(acc_5day)
            
            return result
            
        except Exception as e:
            logger.error(f"按动作类型计算方向准确率失败: {e}")
            return {}

