"""
DQN训练器
=========
负责DQN模型的训练
"""

import logging
import time
import uuid
import asyncio
import os
from typing import Dict, List, Any, Optional
from datetime import datetime
from sqlalchemy.orm import Session

from stable_baselines3 import DQN
from stable_baselines3.common.callbacks import BaseCallback
from stable_baselines3.common.logger import configure
import torch

from app.services.dqn.trading_env import StockTradingEnv
from app.services.dqn.model_manager import DQNModelManager
from app.services.dqn.state_builder import StateBuilder
from app.services.dqn.reward_calculator import RewardCalculator
from app.services.dqn.evaluator import DQNEvaluator
from app.services.feature_engineering_service import FeatureEngineeringService
from app.services.technical_service import TechnicalIndicatorService
from app.models.dqn_model import DQNTrainingConfig, DQNModelVersion, DQNTrainingHistory
from app.core.dqn_config import DEFAULT_HYPERPARAMETERS, DEFAULT_REWARD_CONFIG, DEFAULT_ENV_CONFIG
from app.core.websocket_manager import progress_tracker

logger = logging.getLogger(__name__)

def _column_exists(db: Session, table_name: str, column_name: str) -> bool:
    """检查数据库列是否存在（用于兼容未执行迁移的情况）"""
    try:
        from sqlalchemy import text
        row = db.execute(
            text(
                """
                SELECT 1
                FROM information_schema.columns
                WHERE table_name = :table_name AND column_name = :column_name
                LIMIT 1
                """
            ),
            {"table_name": table_name, "column_name": column_name},
        ).fetchone()
        return row is not None
    except Exception:
        return False


def _configure_pytorch_threads():
    """
    配置PyTorch和OpenMP线程设置，避免macOS ARM架构上的多线程崩溃问题
    
    这个函数设置了以下环境变量和PyTorch配置来避免OpenMP线程崩溃：
    - OMP_NUM_THREADS: 限制OpenMP线程数
    - MKL_NUM_THREADS: 限制Intel MKL线程数
    - NUMEXPR_NUM_THREADS: 限制NumExpr线程数
    - torch.set_num_threads: 限制PyTorch内部线程数
    """
    # 设置环境变量（在导入torch之前设置更有效，但这里作为备用）
    # 限制线程数为1，避免多线程竞争导致的崩溃
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    os.environ.setdefault("MKL_NUM_THREADS", "1")
    os.environ.setdefault("NUMEXPR_NUM_THREADS", "1")
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    
    # 设置 PyTorch 线程数
    # 注意：set_num_interop_threads 只能在 PyTorch 并行工作开始前调用一次
    # 如果已经设置过或并行工作已启动，会抛出异常，这是正常的
    try:
        torch.set_num_threads(1)
        torch.set_num_interop_threads(1)
        logger.info("PyTorch 线程数已设置为 1，避免多线程崩溃")
    except Exception as e:
        # 如果是因为已经设置过或并行工作已启动，忽略此警告
        error_msg = str(e)
        if "after parallel work has started" in error_msg or "set_num_interop_threads" in error_msg:
            logger.debug(f"PyTorch 线程数已配置过，跳过设置：{e}")
        else:
            logger.warning(f"设置 PyTorch 线程数失败：{e}")


class TrainingCallback(BaseCallback):
    """训练回调，用于记录训练进度"""
    
    def __init__(self, model_version_id: int, db: Session, task_id: str, client_id: Optional[str] = None, event_loop: Optional[asyncio.AbstractEventLoop] = None, verbose=1):
        super().__init__(verbose)
        self.model_version_id = model_version_id
        self.db = db
        self.task_id = task_id
        self.client_id = client_id
        self.event_loop = event_loop
        self.episode_rewards = []
        self.episode_lengths = []
    
    def _on_step(self) -> bool:
        """每步回调"""
        return True
    
    def _on_rollout_end(self) -> None:
        """每个rollout结束回调"""
        # 记录训练历史
        if self.locals.get("infos"):
            for info in self.locals["infos"]:
                if "episode" in info:
                    episode_reward = info["episode"]["r"]
                    episode_length = info["episode"]["l"]
                    
                    self.episode_rewards.append(episode_reward)
                    self.episode_lengths.append(episode_length)
                    
                    # 计算总资产和收益率
                    total_asset = info.get("total_asset", 0.0)
                    total_return = (total_asset - 100000.0) / 100000.0 if total_asset > 0 else 0.0
                    
                    # 保存训练历史（错误不影响训练流程）
                    try:
                        # 先验证模型版本是否存在，避免外键约束错误
                        model_version_exists = self.db.query(DQNModelVersion).filter(
                            DQNModelVersion.id == self.model_version_id
                        ).first() is not None
                        
                        if not model_version_exists:
                            # 如果模型版本不存在，记录警告但继续训练
                            if len(self.episode_rewards) % 100 == 0:  # 每100个episode记录一次，避免日志过多
                                logger.warning(f"模型版本 {self.model_version_id} 不存在，跳过训练历史保存（episode {len(self.episode_rewards)}）")
                        else:
                            # 模型版本存在，尝试保存训练历史
                            history = DQNTrainingHistory(
                                model_version_id=self.model_version_id,
                                episode=len(self.episode_rewards),
                                total_reward=episode_reward,
                                final_balance=total_asset,
                                total_return=total_return,
                                num_trades=info.get("num_trades", 0),
                                win_rate=info.get("win_rate", 0.0),
                                metrics={}
                            )
                            self.db.add(history)
                            self.db.commit()
                    except Exception as e:
                        # 捕获所有异常，确保不影响训练流程
                        error_str = str(e)
                        
                        # 如果是外键约束错误，记录详细信息但继续训练
                        if "ForeignKeyViolation" in error_str or "foreign key constraint" in error_str.lower():
                            # 每100个episode记录一次，避免日志过多
                            if len(self.episode_rewards) % 100 == 0:
                                logger.warning(
                                    f"保存训练历史失败（外键约束）: model_version_id={self.model_version_id}, "
                                    f"episode={len(self.episode_rewards)}, error={error_str[:200]}"
                                )
                        else:
                            # 其他类型的错误，也要记录但继续训练
                            if len(self.episode_rewards) % 100 == 0:  # 控制日志频率
                                logger.error(
                                    f"保存训练历史失败: model_version_id={self.model_version_id}, "
                                    f"episode={len(self.episode_rewards)}, error={error_str[:200]}"
                                )
                        
                        # 回滚事务，确保不影响后续操作
                        try:
                            self.db.rollback()
                        except Exception as rollback_error:
                            logger.debug(f"回滚失败: {rollback_error}")
                        
                        # 继续训练，不抛出异常
                    
                    # 更新进度（在同步回调中使用线程安全方式）
                    if self.client_id and self.event_loop:
                        progress = min(100, (len(self.episode_rewards) / 1000) * 100)
                        try:
                            # 使用线程安全的方式调用异步函数
                            asyncio.run_coroutine_threadsafe(
                                progress_tracker.update_progress(
                                    self.task_id,
                                    self.client_id,
                                    "training",
                                    progress,
                                    f"训练中... Episode {len(self.episode_rewards)}, 奖励: {episode_reward:.2f}"
                                ),
                                self.event_loop
                            )
                        except Exception as e:
                            logger.warning(f"更新进度失败: {e}")
        
        return True


class DQNTrainer:
    """DQN训练器"""
    
    def __init__(self, db: Session, config: Dict[str, Any]):
        """
        初始化训练器
        
        Args:
            db: 数据库会话
            config: 训练配置
        """
        self.db = db
        self.config = config
        
        # 配置PyTorch线程设置，避免macOS ARM架构上的多线程崩溃
        _configure_pytorch_threads()
        
        # 初始化服务
        self.feature_service = FeatureEngineeringService()
        self.technical_service = TechnicalIndicatorService()
        
        # 初始化组件
        self.state_builder = StateBuilder(
            db=db,
            feature_service=self.feature_service,
            technical_service=self.technical_service
        )
        self.reward_calculator = RewardCalculator(
            config.get("reward_config", DEFAULT_REWARD_CONFIG)
        )
        self.model_manager = DQNModelManager(db=db)
        
        logger.info("DQN训练器初始化完成")
    
    async def train(
        self,
        stock_code: str,
        training_config_id: int,
        total_timesteps: int = 100000,
        client_id: Optional[str] = None,
        model_version_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        训练DQN模型
        
        Args:
            stock_code: 股票代码
            training_config_id: 训练配置ID
            total_timesteps: 总训练步数
            client_id: WebSocket客户端ID
            model_version_id: 可选的模型版本ID，如果提供则使用现有版本，否则创建新版本
            
        Returns:
            训练结果字典
        """
        try:
            # 确保线程配置在训练开始前生效
            _configure_pytorch_threads()
            
            start_time = time.time()
            task_id = str(uuid.uuid4())
            
            logger.info(f"开始训练DQN模型: stock_code={stock_code}, config_id={training_config_id}, model_version_id={model_version_id}")
            
            # 获取训练配置
            training_config = self.db.query(DQNTrainingConfig).filter(
                DQNTrainingConfig.id == training_config_id
            ).first()
            
            if not training_config:
                raise ValueError(f"训练配置不存在: {training_config_id}")

            # 初始化 version 变量，确保在所有代码路径中都有定义
            version = None
            model_version = None

            # 如果提供了model_version_id，使用现有版本；否则创建新版本
            if model_version_id:
                model_version = self.db.query(DQNModelVersion).filter(
                    DQNModelVersion.id == model_version_id
                ).first()
                
                if not model_version:
                    raise ValueError(f"模型版本不存在: {model_version_id}")
                
                if model_version.stock_code != stock_code:
                    raise ValueError(f"模型版本股票代码不匹配: 期望{stock_code}, 实际{model_version.stock_code}")
                
                if model_version.config_id != training_config_id:
                    raise ValueError(f"模型版本配置ID不匹配: 期望{training_config_id}, 实际{model_version.config_id}")
                
                # 更新状态为训练中
                model_version.status = "training"
                self.db.commit()
                self.db.refresh(model_version)
                
                # 获取版本号，确保后续代码可以正常使用
                version = model_version.version
                
                logger.info(f"使用现有模型版本: model_version_id={model_version_id}, version={version}")
            else:
                # 创建新模型版本
                version = f"v{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                model_version = DQNModelVersion(
                    stock_code=stock_code,
                    version=version,
                    config_id=training_config_id,
                    training_episodes=0,
                    initial_balance=DEFAULT_ENV_CONFIG["initial_balance"],
                    status="training"
                )
                self.db.add(model_version)
                self.db.commit()
                self.db.refresh(model_version)
                logger.info(f"创建新模型版本: model_version_id={model_version.id}, version={version}")
            
            # 创建环境
            env_config = {
                **DEFAULT_ENV_CONFIG,
                **training_config.hyperparameters.get("env_config", {})
            }
            
            env = StockTradingEnv(
                stock_code=stock_code,
                db=self.db,
                config=env_config,
                state_builder=self.state_builder,
                reward_calculator=self.reward_calculator
            )
            
            # 设置训练模式，允许访问未来价格用于方向准确性奖励计算
            env.set_training_mode(True)
            
            # 创建模型
            hyperparameters = {
                **DEFAULT_HYPERPARAMETERS,
                **training_config.hyperparameters
            }
            
            model = self._create_model(env, hyperparameters)
            
            # 获取当前事件循环（用于回调中的异步调用）
            event_loop = None
            if client_id:
                try:
                    event_loop = asyncio.get_event_loop()
                except RuntimeError:
                    # 如果没有事件循环，尝试创建新的
                    try:
                        event_loop = asyncio.new_event_loop()
                        asyncio.set_event_loop(event_loop)
                    except Exception:
                        pass
            
            # 创建回调
            callback = TrainingCallback(
                model_version_id=model_version.id,
                db=self.db,
                task_id=task_id,
                client_id=client_id,
                event_loop=event_loop
            )
            
            # 开始训练
            if client_id:
                await progress_tracker.update_progress(
                    task_id,
                    client_id,
                    "initializing",
                    0,
                    "开始训练..."
                )
            
            model.learn(
                total_timesteps=total_timesteps,
                callback=callback,
                log_interval=hyperparameters.get("log_interval", 100)
            )
            
            # 验证 version 和 model_version 已被正确赋值
            if version is None or model_version is None:
                raise ValueError("version 或 model_version 未正确初始化，这不应该发生")
            
            # 训练完成，保存模型
            model_path = await self.model_manager.save_model(
                model=model,
                stock_code=stock_code,
                version=version,
                metadata={
                    "training_config_id": training_config_id,
                    "total_timesteps": total_timesteps,
                    "hyperparameters": hyperparameters,
                }
            )
            
            # 计算最终指标（训练历史统计）
            final_metrics = self._calculate_final_metrics(model_version.id)
            
            # 训练结束闭环：对当前模型跑一次回测，得到方向准确率等评估指标
            try:
                observation, info = env.reset(seed=0)
                if env.dates and len(env.dates) >= 2:
                    start_date = env.dates[0].isoformat() if hasattr(env.dates[0], "isoformat") else str(env.dates[0])
                    end_date = env.dates[-1].isoformat() if hasattr(env.dates[-1], "isoformat") else str(env.dates[-1])
                    initial_balance = float(env.initial_balance)
                    evaluator = DQNEvaluator(db=self.db)
                    eval_result = await evaluator.evaluate(
                        model_path=model_path,
                        stock_code=stock_code,
                        start_date=start_date,
                        end_date=end_date,
                        initial_balance=initial_balance,
                    )
                    if eval_result.get("success") and eval_result.get("metrics"):
                        eval_metrics = eval_result["metrics"]
                        final_metrics.update(eval_metrics)
                        if _column_exists(self.db, "dqn_model_versions", "evaluation_metrics"):
                            model_version.evaluation_metrics = eval_metrics
                        else:
                            logger.warning(
                                "数据库缺少 dqn_model_versions.evaluation_metrics 列，"
                                "请执行迁移 71_add_dqn_evaluation_metrics.sql；本次将跳过写入。"
                            )
                        logger.info(
                            f"训练结束回测完成: direction_accuracy_overall={eval_metrics.get('direction_accuracy_overall')}"
                        )
                else:
                    logger.warning("环境日期不足，跳过训练结束回测")
            except Exception as eval_err:
                logger.warning(f"训练结束回测失败，不影响训练结果: {eval_err}", exc_info=True)
            
            # 更新模型版本 - 确保所有值都是Python原生类型
            training_time = int(time.time() - start_time)
            model_version.model_path = model_path
            model_version.training_episodes = int(len(callback.episode_rewards))
            model_version.training_time = int(training_time)
            
            # 强制转换为Python原生类型，避免NumPy类型导致数据库错误
            final_balance_val = final_metrics.get("final_balance", env_config["initial_balance"])
            model_version.final_balance = float(final_balance_val) if final_balance_val is not None else float(env_config["initial_balance"])
            
            total_return_val = final_metrics.get("total_return", 0.0)
            model_version.total_return = float(total_return_val) if total_return_val is not None else 0.0
            
            sharpe_ratio_val = final_metrics.get("sharpe_ratio", 0.0)
            model_version.sharpe_ratio = float(sharpe_ratio_val) if sharpe_ratio_val is not None else 0.0
            
            max_drawdown_val = final_metrics.get("max_drawdown", 0.0)
            model_version.max_drawdown = float(max_drawdown_val) if max_drawdown_val is not None else 0.0
            
            model_version.status = "completed"
            
            try:
                self.db.commit()
            except Exception as commit_error:
                logger.error(f"提交模型版本更新失败: {commit_error}")
                self.db.rollback()
                raise
            
            # 清理旧的模型版本，只保留当前最新版本
            try:
                from app.services.dqn.cleanup_service import DQNCleanupService
                cleanup_service = DQNCleanupService(db=self.db)
                cleanup_result = await cleanup_service.cleanup_old_model_versions(
                    stock_code=stock_code,
                    keep_version_id=model_version.id
                )
                if cleanup_result.get("success"):
                    logger.info(f"清理旧模型版本完成: 删除 {cleanup_result.get('deleted_versions', 0)} 个版本, {cleanup_result.get('deleted_files', 0)} 个文件")
                else:
                    logger.warning(f"清理旧模型版本失败: {cleanup_result.get('error', '未知错误')}")
            except Exception as cleanup_error:
                logger.warning(f"清理旧模型版本时出错: {cleanup_error}", exc_info=True)
                # 清理失败不影响训练结果
            
            if client_id:
                await progress_tracker.update_progress(
                    task_id,
                    client_id,
                    "completed",
                    100,
                    "训练完成"
                )
            
            logger.info(f"训练完成: {stock_code}, version={version}, 耗时={training_time}秒")
            
            return {
                "success": True,
                "model_version_id": model_version.id,
                "version": version,
                "model_path": model_path,
                "training_time": training_time,
                "training_episodes": len(callback.episode_rewards),
                "metrics": final_metrics,
            }
            
        except Exception as e:
            logger.error(f"训练失败: {e}", exc_info=True)
            
            # 回滚之前的错误事务
            try:
                self.db.rollback()
            except Exception as rollback_error:
                logger.warning(f"回滚事务失败: {rollback_error}")
            
            # 更新模型版本状态为失败
            if 'model_version' in locals():
                try:
                    model_version.status = "failed"
                    self.db.commit()
                except Exception as update_error:
                    logger.error(f"更新失败状态失败: {update_error}")
                    self.db.rollback()
            
            # 通知客户端训练失败
            if client_id and 'task_id' in locals():
                try:
                    await progress_tracker.fail_task(
                        task_id,
                        client_id,
                        f"训练失败: {str(e)}"
                    )
                except Exception as progress_error:
                    logger.warning(f"发送失败通知失败: {progress_error}")
            
            raise
    
    def _create_model(self, env: StockTradingEnv, hyperparameters: Dict[str, Any]) -> DQN:
        """创建DQN模型"""
        model = DQN(
            "MlpPolicy",
            env,
            learning_rate=hyperparameters.get("learning_rate", 0.0001),
            buffer_size=hyperparameters.get("buffer_size", 10000),
            learning_starts=hyperparameters.get("learning_starts", 1000),
            batch_size=hyperparameters.get("batch_size", 32),
            tau=hyperparameters.get("tau", 0.01),
            gamma=hyperparameters.get("gamma", 0.95),
            train_freq=hyperparameters.get("train_freq", 4),
            gradient_steps=hyperparameters.get("gradient_steps", 1),
            target_update_interval=hyperparameters.get("target_update_interval", 1000),
            exploration_fraction=hyperparameters.get("exploration_fraction", 0.1),
            exploration_initial_eps=hyperparameters.get("exploration_initial_eps", 1.0),
            exploration_final_eps=hyperparameters.get("exploration_final_eps", 0.05),
            verbose=hyperparameters.get("verbose", 1),
        )
        
        return model
    
    def _calculate_final_metrics(self, model_version_id: int) -> Dict[str, Any]:
        """计算最终指标"""
        try:
            # 获取训练历史
            histories = self.db.query(DQNTrainingHistory).filter(
                DQNTrainingHistory.model_version_id == model_version_id
            ).order_by(DQNTrainingHistory.episode).all()
            
            if not histories:
                return {}
            
            # 提取数据
            balances = [float(h.final_balance) for h in histories]
            returns = [float(h.total_return) for h in histories]
            
            # 计算指标
            final_balance = balances[-1] if balances else 0.0
            total_return = returns[-1] if returns else 0.0
            
            # 计算夏普比率
            sharpe_ratio = self.reward_calculator.calculate_risk_adjusted_reward(returns)
            
            # 计算最大回撤
            max_drawdown = self.reward_calculator.calculate_max_drawdown(balances)
            
            # 确保返回的所有值都是Python原生类型
            return {
                "final_balance": float(final_balance) if final_balance is not None else 0.0,
                "total_return": float(total_return) if total_return is not None else 0.0,
                "sharpe_ratio": float(sharpe_ratio) if sharpe_ratio is not None else 0.0,
                "max_drawdown": float(max_drawdown) if max_drawdown is not None else 0.0,
            }
            
        except Exception as e:
            logger.error(f"计算最终指标失败: {e}")
            return {}

