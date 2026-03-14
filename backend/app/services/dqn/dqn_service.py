"""
DQN主服务
=========
提供DQN相关的统一接口
"""

import logging
import numpy as np
from typing import Dict, List, Any, Optional
from datetime import datetime, date, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.services.dqn.trainer import DQNTrainer
from app.services.dqn.evaluator import DQNEvaluator
from app.services.dqn.model_manager import DQNModelManager
from app.models.dqn_model import DQNTrainingConfig, DQNModelVersion, DQNTradingSignal
from app.core.dqn_config import get_default_config, DEFAULT_ENV_CONFIG

logger = logging.getLogger(__name__)


class DQNService:
    """DQN主服务"""
    
    def __init__(self, db: Session):
        """
        初始化DQN服务
        
        Args:
            db: 数据库会话
        """
        self.db = db
        self.trainer = DQNTrainer(db=db, config=get_default_config())
        self.evaluator = DQNEvaluator(db=db)
        self.model_manager = DQNModelManager(db=db)
        
        logger.info("DQN服务初始化完成")
    
    async def predict_action(
        self,
        stock_code: str,
        model_version: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        预测交易动作
        
        Args:
            stock_code: 股票代码
            model_version: 模型版本，None表示使用最新版本
            
        Returns:
            预测结果字典
        """
        try:
            logger.info(f"开始预测动作: {stock_code}, version={model_version}")
            
            # 加载模型
            model = await self.model_manager.load_model(
                stock_code=stock_code,
                version=model_version or "latest"
            )
            
            if not model:
                raise ValueError(f"未找到模型: {stock_code}, version={model_version}")
            
            # 检查模型期望的观察空间维度
            model_obs_dim = model.observation_space.shape[0]
            logger.info(f"模型期望的观察空间维度: {model_obs_dim}")
            
            # 获取当前状态（需要创建环境）
            from app.services.dqn.trading_env import StockTradingEnv
            from app.services.dqn.state_builder import StateBuilder
            from app.services.dqn.reward_calculator import RewardCalculator
            from app.services.feature_engineering_service import FeatureEngineeringService
            from app.services.technical_service import TechnicalIndicatorService
            from app.core.dqn_config import DEFAULT_ENV_CONFIG, DEFAULT_REWARD_CONFIG, STATE_DIMENSION
            
            feature_service = FeatureEngineeringService()
            technical_service = TechnicalIndicatorService()
            
            state_builder = StateBuilder(
                db=self.db,
                feature_service=feature_service,
                technical_service=technical_service
            )
            reward_calculator = RewardCalculator(DEFAULT_REWARD_CONFIG)
            
            # 创建环境时，需要根据模型期望的维度来设置observation_space
            # 如果模型期望的维度与当前配置不一致，需要调整
            env_config = DEFAULT_ENV_CONFIG.copy()
            
            env = StockTradingEnv(
                stock_code=stock_code,
                db=self.db,
                config=env_config,
                state_builder=state_builder,
                reward_calculator=reward_calculator
            )
            
            # 临时修改环境的observation_space以匹配模型
            if env.observation_space.shape[0] != model_obs_dim:
                logger.warning(
                    f"环境观察空间维度({env.observation_space.shape[0]})与模型期望维度({model_obs_dim})不匹配，"
                    f"将调整观察向量以匹配模型"
                )
                # 修改环境的observation_space
                import gymnasium as gym
                env.observation_space = gym.spaces.Box(
                    low=-np.inf,
                    high=np.inf,
                    shape=(model_obs_dim,),
                    dtype=np.float32
                )
            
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
            
            # 预测动作
            action, _states = model.predict(observation, deterministic=True)
            
            # 获取模型版本ID
            model_version_obj = self.db.query(DQNModelVersion).filter(
                DQNModelVersion.stock_code == stock_code,
                DQNModelVersion.status == "completed"
            )
            if model_version:
                model_version_obj = model_version_obj.filter(
                    DQNModelVersion.version == model_version
                )
            model_version_obj = model_version_obj.order_by(DQNModelVersion.created_at.desc()).first()
            model_version_id = model_version_obj.id if model_version_obj else None
            
            # 获取Q值（需要访问模型的Q网络）
            import torch
            with torch.no_grad():
                obs_tensor = torch.FloatTensor(observation.reshape(1, -1))
                q_values_tensor = model.policy.q_net(obs_tensor)
                q_values = q_values_tensor.cpu().numpy()[0]
            
            # 计算置信度（使用softmax将Q值转换为概率分布）
            # 使用温度参数来调节softmax的尖锐程度
            temperature = 1.0
            q_values_exp = np.exp((q_values - np.max(q_values)) / temperature)
            probabilities = q_values_exp / np.sum(q_values_exp)
            
            # 置信度 = 最高动作的概率
            confidence = float(np.max(probabilities))
            
            # 确保置信度在 [0, 1] 范围内
            confidence = max(0.0, min(1.0, confidence))
            
            # 保存交易信号
            signal = DQNTradingSignal(
                stock_code=stock_code,
                model_version_id=model_version_id,
                trade_date=datetime.now().date(),
                action=int(action),
                q_values={
                    "sell": float(q_values[0]),
                    "hold": float(q_values[1]),
                    "buy": float(q_values[2]),
                },
                state_features={},  # 可以保存状态特征
                confidence=confidence
            )
            self.db.add(signal)
            self.db.commit()
            
            # 清理旧的交易信号，只保留当前最新信号
            try:
                from app.services.dqn.cleanup_service import DQNCleanupService
                cleanup_service = DQNCleanupService(db=self.db)
                cleanup_result = await cleanup_service.cleanup_old_trading_signals(
                    stock_code=stock_code,
                    keep_signal_id=signal.id
                )
                if cleanup_result.get("success"):
                    logger.info(f"清理旧交易信号完成: 删除 {cleanup_result.get('deleted_signals', 0)} 条信号")
                else:
                    logger.warning(f"清理旧交易信号失败: {cleanup_result.get('error', '未知错误')}")
            except Exception as cleanup_error:
                logger.warning(f"清理旧交易信号时出错: {cleanup_error}", exc_info=True)
                # 清理失败不影响预测结果
            
            logger.info(f"预测完成: {stock_code}, action={action}, confidence={confidence:.2f}")
            
            return {
                "success": True,
                "stock_code": stock_code,
                "action": int(action),
                "action_name": ["卖出", "持有", "买入"][int(action)],
                "q_values": {
                    "sell": float(q_values[0]),
                    "hold": float(q_values[1]),
                    "buy": float(q_values[2]),
                },
                "confidence": confidence,
                "state_features": {},
            }
            
        except Exception as e:
            logger.error(f"预测失败: {e}", exc_info=True)
            raise
    
    async def get_latest_prediction(
        self,
        stock_code: str
    ) -> Dict[str, Any]:
        """
        从数据库获取最新的预测结果
        
        Args:
            stock_code: 股票代码
            
        Returns:
            预测结果字典，如果没有数据则返回 success=False
        """
        try:
            logger.info(f"查询最新预测结果: {stock_code}")
            
            # 从数据库查询最新的交易信号
            latest_signal = self.db.query(DQNTradingSignal).filter(
                DQNTradingSignal.stock_code == stock_code
            ).order_by(DQNTradingSignal.created_at.desc()).first()
            
            if not latest_signal:
                logger.info(f"股票 {stock_code} 没有预测结果")
                return {
                    "success": False,
                    "stock_code": stock_code,
                    "error": "没有找到预测结果"
                }
            
            # 转换数据格式
            action_names = ["卖出", "持有", "买入"]
            action_name = action_names[latest_signal.action] if 0 <= latest_signal.action < 3 else "未知"
            
            q_values = latest_signal.q_values or {}
            # 确保q_values包含所有必要的键
            if not isinstance(q_values, dict):
                q_values = {}
            q_values_dict = {
                "sell": float(q_values.get("sell", 0.0)),
                "hold": float(q_values.get("hold", 0.0)),
                "buy": float(q_values.get("buy", 0.0)),
            }
            
            confidence = float(latest_signal.confidence) if latest_signal.confidence else 0.0
            state_features = latest_signal.state_features or {}
            
            logger.info(f"找到最新预测结果: {stock_code}, action={latest_signal.action}, confidence={confidence:.2f}")
            
            return {
                "success": True,
                "stock_code": stock_code,
                "action": int(latest_signal.action),
                "action_name": action_name,
                "q_values": q_values_dict,
                "confidence": confidence,
                "state_features": state_features,
            }
            
        except Exception as e:
            logger.error(f"获取最新预测结果失败: {e}", exc_info=True)
            return {
                "success": False,
                "stock_code": stock_code,
                "error": str(e)
            }
    
    async def train_model(
        self,
        stock_code: str,
        config_id: int,
        total_timesteps: int = 100000,
        client_id: Optional[str] = None,
        model_version_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        训练模型
        
        Args:
            stock_code: 股票代码
            config_id: 训练配置ID
            total_timesteps: 总训练步数
            client_id: WebSocket客户端ID，用于进度推送
            model_version_id: 可选的模型版本ID，如果提供则使用现有版本
            
        Returns:
            训练结果字典
        """
        try:
            result = await self.trainer.train(
                stock_code=stock_code,
                training_config_id=config_id,
                total_timesteps=total_timesteps,
                client_id=client_id,
                model_version_id=model_version_id
            )
            return result
            
        except Exception as e:
            logger.error(f"训练失败: {e}", exc_info=True)
            raise
    
    async def evaluate_model(
        self,
        stock_code: str,
        version: str,
        start_date: str,
        end_date: str
    ) -> Dict[str, Any]:
        """
        评估模型
        
        Args:
            stock_code: 股票代码
            version: 模型版本
            start_date: 开始日期
            end_date: 结束日期
            
        Returns:
            评估结果字典
        """
        try:
            # 获取模型路径
            model_version = self.db.query(DQNModelVersion).filter(
                DQNModelVersion.stock_code == stock_code,
                DQNModelVersion.version == version
            ).first()
            
            if not model_version or not model_version.model_path:
                raise ValueError(f"模型不存在: {stock_code}, version={version}")
            
            result = await self.evaluator.evaluate(
                model_path=model_version.model_path,
                stock_code=stock_code,
                start_date=start_date,
                end_date=end_date,
                initial_balance=float(model_version.initial_balance)
            )
            
            return result
            
        except Exception as e:
            logger.error(f"评估失败: {e}", exc_info=True)
            raise
    
    async def create_training_config(
        self,
        stock_code: str,
        config: Dict[str, Any]
    ) -> int:
        """
        创建训练配置
        
        Args:
            stock_code: 股票代码
            config: 配置字典
            
        Returns:
            配置ID
        """
        try:
            training_config = DQNTrainingConfig(
                stock_code=stock_code,
                config_name=config.get("config_name", "default"),
                state_features=config.get("state_features", {}),
                reward_config=config.get("reward_config", {}),
                hyperparameters=config.get("hyperparameters", {}),
                is_active=True
            )
            
            self.db.add(training_config)
            self.db.commit()
            self.db.refresh(training_config)
            
            # 清理旧的训练配置，只保留当前最新配置
            try:
                from app.services.dqn.cleanup_service import DQNCleanupService
                cleanup_service = DQNCleanupService(db=self.db)
                cleanup_result = await cleanup_service.cleanup_old_training_configs(
                    stock_code=stock_code,
                    keep_config_id=training_config.id
                )
                if cleanup_result.get("success"):
                    logger.info(f"清理旧训练配置完成: 删除 {cleanup_result.get('deleted_configs', 0)} 个配置")
                else:
                    logger.warning(f"清理旧训练配置失败: {cleanup_result.get('error', '未知错误')}")
            except Exception as cleanup_error:
                logger.warning(f"清理旧训练配置时出错: {cleanup_error}", exc_info=True)
                # 清理失败不影响配置创建
            
            logger.info(f"创建训练配置成功: {stock_code}, config_id={training_config.id}")
            
            return training_config.id
            
        except Exception as e:
            logger.error(f"创建训练配置失败: {e}", exc_info=True)
            self.db.rollback()
            raise
    
    async def get_training_status(self, training_id: int) -> Dict[str, Any]:
        """
        获取训练状态
        
        Args:
            training_id: 训练ID（模型版本ID）
            
        Returns:
            训练状态字典
        """
        try:
            model_version = self.db.query(DQNModelVersion).filter(
                DQNModelVersion.id == training_id
            ).first()
            
            if not model_version:
                raise ValueError(f"训练记录不存在: {training_id}")
            
            return {
                "id": model_version.id,
                "stock_code": model_version.stock_code,
                "version": model_version.version,
                "status": model_version.status,
                "training_episodes": model_version.training_episodes,
                "training_time": model_version.training_time,
                "total_return": float(model_version.total_return) if model_version.total_return else None,
                "sharpe_ratio": float(model_version.sharpe_ratio) if model_version.sharpe_ratio else None,
                "max_drawdown": float(model_version.max_drawdown) if model_version.max_drawdown else None,
                "created_at": model_version.created_at.isoformat() if model_version.created_at else None,
                "updated_at": model_version.updated_at.isoformat() if model_version.updated_at else None,
            }
            
        except Exception as e:
            logger.error(f"获取训练状态失败: {e}", exc_info=True)
            raise
    
    def _check_data_availability(self, stock_code: str, required_days: int = 200) -> Dict[str, Any]:
        """
        检查股票数据是否足够
        
        Args:
            stock_code: 股票代码
            required_days: 需要的数据天数
            
        Returns:
            检查结果字典
        """
        try:
            # 计算日期范围（需要足够的历史数据）
            end_date = date.today()
            start_date = end_date - timedelta(days=required_days * 2)  # 多获取一些以确保足够
            
            query = text("""
                SELECT COUNT(*) as count,
                       MIN(trade_date) as min_date,
                       MAX(trade_date) as max_date
                FROM stock_kline_data
                WHERE stock_code = :stock_code
                AND period = 'daily'
                AND trade_date >= :start_date
                AND trade_date <= :end_date
                AND close_price IS NOT NULL
                AND close_price > 0
            """)
            
            result = self.db.execute(query, {
                'stock_code': stock_code,
                'start_date': start_date,
                'end_date': end_date
            })
            
            row = result.fetchone()
            
            if not row or row[0] == 0:
                return {
                    'available': False,
                    'count': 0,
                    'required': required_days,
                    'message': f'股票 {stock_code} 没有可用的K线数据'
                }
            
            data_count = row[0]
            min_date = row[1]
            max_date = row[2]
            
            # 计算实际数据天数（考虑交易日）
            if min_date and max_date:
                actual_days = (max_date - min_date).days
            else:
                actual_days = 0
            
            available = data_count >= required_days
            
            return {
                'available': available,
                'count': data_count,
                'required': required_days,
                'min_date': min_date.isoformat() if min_date else None,
                'max_date': max_date.isoformat() if max_date else None,
                'actual_days': actual_days,
                'message': f'数据充足: {data_count} 条记录（需要至少 {required_days} 条）' if available 
                          else f'数据不足: 仅有 {data_count} 条记录，需要至少 {required_days} 条'
            }
            
        except Exception as e:
            logger.error(f"检查数据可用性失败: {e}", exc_info=True)
            return {
                'available': False,
                'count': 0,
                'required': required_days,
                'message': f'检查数据失败: {str(e)}'
            }
    
    async def train_model_with_auto_config(
        self,
        stock_code: str,
        stock_name: str,
        total_timesteps: int = 100000,
        max_steps: int = 252,
        required_days: int = 200,
        client_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        自动创建配置并训练模型
        
        Args:
            stock_code: 股票代码
            stock_name: 股票名称（用于模型命名）
            total_timesteps: 总训练步数
            max_steps: 最大步数（每个Episode的最大步数）
            required_days: 数据要求天数
            client_id: WebSocket客户端ID，用于进度推送
            
        Returns:
            训练结果字典
        """
        try:
            logger.info(f"开始自动创建配置并训练: {stock_code}, 股票名称={stock_name}")
            
            # 1. 检查数据可用性
            logger.info(f"检查数据可用性: {stock_code}, 需要{required_days}天数据")
            data_check = self._check_data_availability(stock_code, required_days)
            
            if not data_check['available']:
                error_msg = data_check['message']
                logger.error(f"数据不足: {error_msg}")
                raise ValueError(error_msg)
            
            logger.info(f"数据检查通过: {data_check['message']}")
            
            # 2. 自动创建训练配置
            config_name = f"DQN训练配置_{stock_name}_{datetime.now().strftime('%Y%m%d')}"
            
            # 环境配置：使用传入的max_steps
            env_config = {
                "initial_balance": DEFAULT_ENV_CONFIG["initial_balance"],
                "lookback_days": DEFAULT_ENV_CONFIG["lookback_days"],
                "max_steps": max_steps,
                "min_data_points": DEFAULT_ENV_CONFIG["min_data_points"],
            }
            
            # 超参数配置
            from app.core.dqn_config import DEFAULT_HYPERPARAMETERS
            hyperparameters = {
                **DEFAULT_HYPERPARAMETERS,
                "env_config": env_config,
            }
            
            training_config = DQNTrainingConfig(
                stock_code=stock_code,
                config_name=config_name,
                state_features={},
                reward_config={},
                hyperparameters=hyperparameters,
                is_active=True
            )
            
            self.db.add(training_config)
            self.db.commit()
            self.db.refresh(training_config)
            
            logger.info(f"训练配置创建成功: config_id={training_config.id}, name={config_name}")
            
            # 3. 创建模型版本（训练状态）
            version = f"v{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            model_version = DQNModelVersion(
                stock_code=stock_code,
                version=version,
                config_id=training_config.id,
                training_episodes=0,
                initial_balance=DEFAULT_ENV_CONFIG["initial_balance"],
                status="training"
            )
            self.db.add(model_version)
            self.db.commit()
            self.db.refresh(model_version)
            
            logger.info(f"模型版本创建成功: model_version_id={model_version.id}, version={version}")
            
            # 4. 立即返回训练任务ID，训练在后台执行
            return {
                "success": True,
                "model_version_id": model_version.id,
                "version": version,
                "model_path": None,  # 训练完成后才有
                "training_time": None,  # 训练完成后才有
                "training_episodes": None,  # 训练完成后才有
                "metrics": {},
                "status": "training",
                "message": "训练任务已启动，正在后台执行"
            }
            
        except ValueError:
            # 数据不足等业务错误，直接抛出
            raise
        except Exception as e:
            logger.error(f"自动创建配置并训练失败: {e}", exc_info=True)
            self.db.rollback()
            raise
    
    async def train_model_with_auto_config_async(
        self,
        stock_code: str,
        stock_name: str,
        total_timesteps: int = 100000,
        max_steps: int = 252,
        required_days: int = 200,
        client_id: Optional[str] = None,
        background_tasks = None
    ) -> Dict[str, Any]:
        """
        自动创建配置并异步启动训练（立即返回）
        
        Args:
            stock_code: 股票代码
            stock_name: 股票名称（用于模型命名）
            total_timesteps: 总训练步数
            max_steps: 最大步数（每个Episode的最大步数）
            required_days: 数据要求天数
            client_id: WebSocket客户端ID，用于进度推送
            background_tasks: FastAPI后台任务管理器
            
        Returns:
            训练任务ID字典（立即返回）
        """
        # 快速创建配置和模型版本
        result = await self.train_model_with_auto_config(
            stock_code=stock_code,
            stock_name=stock_name,
            total_timesteps=total_timesteps,
            max_steps=max_steps,
            required_days=required_days,
            client_id=client_id
        )
        
        # 在后台启动训练（使用asyncio.create_task，FastAPI已经在运行事件循环）
        import asyncio
        model_version_id = result["model_version_id"]
        
        # 查询config_id
        model_version_obj = self.db.query(DQNModelVersion).filter(
            DQNModelVersion.id == model_version_id
        ).first()
        
        if not model_version_obj:
            logger.error(f"未找到模型版本: model_version_id={model_version_id}")
            raise ValueError(f"模型版本不存在: {model_version_id}")
        
        config_id = model_version_obj.config_id
        logger.info(f"准备创建后台训练任务: stock_code={stock_code}, model_version_id={model_version_id}, config_id={config_id}")
        
        # 在FastAPI的事件循环中创建后台任务
        # FastAPI已经在运行事件循环，直接使用create_task即可
        try:
            task = asyncio.create_task(
                self._run_training_in_background(
                    stock_code=stock_code,
                    config_id=config_id,
                    model_version_id=model_version_id,
                    total_timesteps=total_timesteps,
                    client_id=client_id
                )
            )
            logger.info(f"后台训练任务已创建: stock_code={stock_code}, model_version_id={model_version_id}, task={task}")
        except Exception as task_error:
            logger.error(f"创建后台训练任务失败: {task_error}", exc_info=True)
            # 如果创建任务失败，更新模型版本状态为失败
            try:
                model_version_obj.status = "failed"
                self.db.commit()
            except Exception as update_error:
                logger.error(f"更新模型版本状态失败: {update_error}")
                self.db.rollback()
            raise
        
        return result
    
    async def _run_training_in_background(
        self,
        stock_code: str,
        config_id: int,
        model_version_id: int,
        total_timesteps: int,
        client_id: Optional[str] = None
    ):
        """在后台执行训练"""
        # 创建新的数据库会话用于后台任务
        from app.core.database import SessionLocal
        db = SessionLocal()
        try:
            logger.info(f"后台训练任务启动: stock_code={stock_code}, model_version_id={model_version_id}, config_id={config_id}")
            
            # 创建新的服务实例（使用新的数据库会话）
            background_service = DQNService(db=db)
            logger.info(f"后台服务实例创建成功，开始调用train_model，使用现有model_version_id={model_version_id}")
            
            result = await background_service.train_model(
                stock_code=stock_code,
                config_id=config_id,
                total_timesteps=total_timesteps,
                client_id=client_id,
                model_version_id=model_version_id  # 传递已创建的模型版本ID
            )
            
            logger.info(f"后台训练任务完成: stock_code={stock_code}, model_version_id={model_version_id}, result={result}")
        except Exception as e:
            logger.error(f"后台训练任务失败: stock_code={stock_code}, model_version_id={model_version_id}, error={e}", exc_info=True)
            # 更新模型版本状态为失败
            try:
                model_version = db.query(DQNModelVersion).filter(
                    DQNModelVersion.id == model_version_id
                ).first()
                if model_version:
                    model_version.status = "failed"
                    db.commit()
                    logger.info(f"已更新模型版本状态为失败: model_version_id={model_version_id}")
                else:
                    logger.warning(f"未找到模型版本: model_version_id={model_version_id}")
            except Exception as update_error:
                logger.error(f"更新模型版本状态失败: {update_error}", exc_info=True)
                db.rollback()
        finally:
            db.close()
            logger.info(f"后台训练任务数据库会话已关闭: model_version_id={model_version_id}")

