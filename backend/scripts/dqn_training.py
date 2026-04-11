#!/usr/bin/env python3
"""
DQN模型训练脚本
===============
独立执行DQN模型训练的脚本
"""

import sys
import os
import logging
import asyncio
from datetime import datetime, date, timedelta
from pathlib import Path
from typing import Dict, Any, Optional

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy.orm import Session
from sqlalchemy import text

from app.core.database_manager import database_manager
from app.models.stock import Stock
from app.models.dqn_model import (
    DQNTrainingConfig,
    DQNModelVersion,
    DQNTrainingHistory,
    DQNTradingSignal,
)
from app.models.today_stock import TodayStock
from app.services.dqn_new.trainer import DQNTrainer
from app.services.dqn_new.config import get_default_config

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
    ]
)
logger = logging.getLogger(__name__)


def get_stock_name(db: Session, stock_code: str) -> str:
    """
    获取股票名称
    
    Args:
        db: 数据库会话
        stock_code: 股票代码
        
    Returns:
        股票名称
    """
    try:
        stock = db.query(Stock).filter(Stock.code == stock_code).first()
        if stock and stock.name:
            return stock.name
        else:
            logger.warning(f"未找到股票代码 {stock_code} 的名称，使用代码作为名称")
            return stock_code
    except Exception as e:
        logger.error(f"获取股票名称失败: {e}")
        return stock_code


def check_data_availability(db: Session, stock_code: str, required_days: int = 200) -> Dict[str, Any]:
    """
    检查股票数据是否足够
    
    Args:
        db: 数据库会话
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
        
        result = db.execute(query, {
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


def create_training_config(db: Session, stock_code: str, stock_name: str, max_steps: int = 252) -> int:
    """
    创建训练配置
    
    Args:
        db: 数据库会话
        stock_code: 股票代码
        stock_name: 股票名称
        max_steps: 最大步数（每个Episode的最大步数）
        
    Returns:
        配置ID
    """
    try:
        # 统一配置
        config_name = f"DQN训练配置_{stock_name}_{datetime.now().strftime('%Y%m%d')}"
        
        # 环境配置：使用传入的max_steps
        env_config = {
            "initial_balance": 100000.0,
            "lookback_days": 30,
            "max_steps": max_steps,
            "min_data_points": 60,
        }
        
        # 超参数配置
        hyperparameters = {
            "learning_rate": 0.0001,
            "batch_size": 32,
            "gamma": 0.95,
            "tau": 0.01,
            "target_update_interval": 1000,
            "buffer_size": 10000,
            "exploration_fraction": 0.1,
            "exploration_initial_eps": 1.0,
            "exploration_final_eps": 0.05,
            "train_freq": 4,
            "gradient_steps": 1,
            "learning_starts": 1000,
            "env_config": env_config,
            "log_interval": 100,
            "verbose": 1,
        }
        
        training_config = DQNTrainingConfig(
            stock_code=stock_code,
            config_name=config_name,
            state_features={},
            reward_config={},
            hyperparameters=hyperparameters,
            is_active=True
        )
        
        db.add(training_config)
        db.commit()
        db.refresh(training_config)
        
        logger.info(f"✅ 训练配置创建成功: config_id={training_config.id}, name={config_name}")
        return training_config.id
        
    except Exception as e:
        logger.error(f"创建训练配置失败: {e}", exc_info=True)
        db.rollback()
        raise


class ConsoleTrainingCallback:
    """控制台训练回调，用于显示训练进度"""
    
    def __init__(self, model_version_id: int, db: Session):
        self.model_version_id = model_version_id
        self.db = db
        self.episode_count = 0
        self.start_time = datetime.now()
    
    def on_episode_end(self, episode: int, reward: float, total_asset: float):
        """Episode结束回调"""
        self.episode_count = episode
        elapsed_time = (datetime.now() - self.start_time).total_seconds()
        
        # 估算总进度（假设约400个episode）
        estimated_total_episodes = 794  # 200000 / 252 ≈ 794
        progress = min(100, (episode / estimated_total_episodes) * 100)
        
        logger.info(
            f"📊 Episode {episode:4d} | "
            f"奖励: {reward:8.2f} | "
            f"总资产: {total_asset:10.2f} | "
            f"进度: {progress:5.1f}% | "
            f"用时: {elapsed_time/60:.1f}分钟"
        )


async def train_dqn_model(
    stock_code: str,
    stock_name: str,
    total_timesteps: int = 200000,
    max_steps: int = 252,
    required_days: int = 200
) -> Dict[str, Any]:
    """
    训练DQN模型
    
    Args:
        stock_code: 股票代码
        stock_name: 股票名称
        total_timesteps: 总训练步数
        max_steps: 最大步数（每个Episode的最大步数）
        required_days: 数据校验要求的天数（由档位决定）
        
    Returns:
        训练结果字典
    """
    db = None
    try:
        # 获取数据库会话
        SessionLocal = database_manager.get_session_factory()
        db = SessionLocal()
        
        logger.info("=" * 60)
        logger.info("开始DQN模型训练")
        logger.info("=" * 60)
        tier_desc = {200: "平衡", 600: "高质量", 900: "专业"}.get(required_days, "自定义")
        logger.info(f"配置档位: {tier_desc} (required_days={required_days})")
        logger.info(f"股票代码: {stock_code}")
        logger.info(f"股票名称: {stock_name}")
        logger.info(f"训练步数: {total_timesteps:,}")
        logger.info(f"最大步数: {max_steps}")
        logger.info(f"数据要求: 至少 {required_days} 天")
        logger.info("")
        
        # 1. 检查数据可用性（required_days 由档位或命令行传入）
        logger.info("📋 步骤 1/4: 检查数据可用性...")
        data_check = check_data_availability(db, stock_code, required_days=required_days)
        
        logger.info(f"   数据记录数: {data_check['count']} 条")
        logger.info(f"   需要记录数: {data_check['required']} 条")
        if data_check.get('min_date') and data_check.get('max_date'):
            logger.info(f"   日期范围: {data_check['min_date']} 到 {data_check['max_date']}")
        
        if not data_check['available']:
            logger.error(f"❌ {data_check['message']}")
            logger.error("训练终止：数据不足")
            return {
                'success': False,
                'error': data_check['message']
            }
        
        logger.info(f"✅ {data_check['message']}")
        logger.info("")
        
        # 2. 创建训练配置
        logger.info("📋 步骤 2/4: 创建训练配置...")
        config_id = create_training_config(db, stock_code, stock_name, max_steps=max_steps)
        logger.info("")
        
        # 3. 执行训练
        logger.info("📋 步骤 3/4: 开始模型训练...")
        logger.info("   这可能需要较长时间，请耐心等待...")
        logger.info("")
        
        # 初始化训练器
        config = get_default_config()
        trainer = DQNTrainer(db=db, config=config)
        
        # 模型版本名称：股票名称_YYYYMMDD
        current_date = datetime.now().strftime('%Y%m%d')
        model_version_name = f"{stock_name}_{current_date}"
        
        training_start_time = datetime.now()
        
        # 执行训练
        result = await trainer.train(
            stock_code=stock_code,
            training_config_id=config_id,
            total_timesteps=total_timesteps,
            client_id=None  # 不使用WebSocket
        )
        
        training_end_time = datetime.now()
        training_duration = (training_end_time - training_start_time).total_seconds()
        
        logger.info("")
        logger.info("✅ 训练完成！")
        logger.info(f"   训练耗时: {training_duration/60:.1f} 分钟 ({training_duration:.0f} 秒)")
        logger.info(f"   训练Episode数: {result.get('training_episodes', 0)}")
        logger.info("")
        
        # 4. 更新模型版本名称和文件
        logger.info("📋 步骤 4/4: 更新模型版本信息...")
        model_version = db.query(DQNModelVersion).filter(
            DQNModelVersion.id == result['model_version_id']
        ).first()
        
        if model_version:
            # 覆盖已有同日版本（如果存在）
            existing_versions = db.query(DQNModelVersion).filter(
                DQNModelVersion.stock_code == stock_code,
                DQNModelVersion.version == model_version_name,
                DQNModelVersion.id != model_version.id
            ).all()
            
            if existing_versions:
                logger.info(f"检测到 {len(existing_versions)} 个已存在的模型版本将被覆盖: {model_version_name}")
                
                conflict_paths = []
                for old_version in existing_versions:
                    model_path = Path(old_version.model_path) if old_version.model_path else None
                    metadata_path = None
                    if model_path:
                        metadata_path = model_path.parent / f"metadata_{old_version.version}.json"
                    conflict_paths.append((model_path, metadata_path, old_version.id))
                
                try:
                    for old_version in existing_versions:
                        histories_deleted = db.query(DQNTrainingHistory).filter(
                            DQNTrainingHistory.model_version_id == old_version.id
                        ).delete(synchronize_session=False)
                        signals_deleted = db.query(DQNTradingSignal).filter(
                            DQNTradingSignal.model_version_id == old_version.id
                        ).delete(synchronize_session=False)
                        
                        logger.info(
                            f"已清理旧模型版本关联数据: version_id={old_version.id}, "
                            f"训练历史={histories_deleted}, 交易信号={signals_deleted}"
                        )
                        
                        db.delete(old_version)
                    
                    db.commit()
                    logger.info("旧模型版本记录已删除，准备覆盖为最新训练结果")
                except Exception as cleanup_error:
                    db.rollback()
                    logger.error(f"覆盖旧模型版本失败，已回滚: {cleanup_error}")
                    raise
                
                # 删除旧模型文件与元数据文件
                for model_path, metadata_path, version_id in conflict_paths:
                    if model_path and model_path.exists():
                        try:
                            model_path.unlink()
                            logger.info(f"已删除旧模型文件: version_id={version_id}, path={model_path}")
                        except Exception as file_error:
                            logger.warning(f"删除旧模型文件失败: {model_path}, 错误: {file_error}")
                    if metadata_path and metadata_path.exists():
                        try:
                            metadata_path.unlink()
                            logger.info(f"已删除旧元数据文件: version_id={version_id}, path={metadata_path}")
                        except Exception as file_error:
                            logger.warning(f"删除旧元数据文件失败: {metadata_path}, 错误: {file_error}")
            
            old_version = model_version.version
            old_model_path = Path(model_version.model_path) if model_version.model_path else None
            
            # 更新版本名称为：股票名称_YYYYMMDD
            model_version.version = model_version_name
            db.commit()
            logger.info(f"✅ 模型版本名称已更新: {old_version} -> {model_version_name}")
            
            # 重命名模型文件
            if old_model_path and old_model_path.exists():
                try:
                    # 构建新的文件路径
                    stock_dir = old_model_path.parent
                    new_model_path = stock_dir / f"model_{model_version_name}.zip"
                    new_metadata_path = stock_dir / f"metadata_{model_version_name}.json"
                    
                    # 重命名模型文件
                    if old_model_path.exists():
                        if new_model_path.exists():
                            try:
                                new_model_path.unlink()
                                logger.info(f"已先删除旧的目标模型文件: {new_model_path.name}")
                            except Exception as remove_error:
                                logger.warning(f"删除旧模型文件失败: {new_model_path}, 错误: {remove_error}")
                        old_model_path.rename(new_model_path)
                        logger.info(f"✅ 模型文件已重命名: {old_model_path.name} -> {new_model_path.name}")
                    
                    # 重命名元数据文件
                    old_metadata_path = stock_dir / f"metadata_{old_version}.json"
                    if old_metadata_path.exists():
                        if new_metadata_path.exists():
                            try:
                                new_metadata_path.unlink()
                                logger.info(f"已先删除旧的目标元数据文件: {new_metadata_path.name}")
                            except Exception as remove_error:
                                logger.warning(f"删除旧元数据文件失败: {new_metadata_path}, 错误: {remove_error}")
                        old_metadata_path.rename(new_metadata_path)
                        logger.info(f"✅ 元数据文件已重命名: {old_metadata_path.name} -> {new_metadata_path.name}")
                    
                    # 更新数据库中的模型路径
                    model_version.model_path = str(new_model_path)
                    db.commit()
                    logger.info(f"✅ 数据库中的模型路径已更新")
                    
                except Exception as e:
                    logger.warning(f"⚠️  重命名模型文件失败: {e}")
                    logger.warning(f"   模型文件路径: {old_model_path}")
                    logger.warning(f"   新版本名称: {model_version_name}")
        else:
            logger.warning("⚠️  未找到模型版本记录")
        
        logger.info("")
        logger.info("=" * 60)
        logger.info("训练结果摘要")
        logger.info("=" * 60)
        logger.info(f"股票代码: {stock_code}")
        logger.info(f"股票名称: {stock_name}")
        logger.info(f"模型版本: {model_version_name}")
        logger.info(f"模型ID: {result['model_version_id']}")
        logger.info(f"模型路径: {result.get('model_path', 'N/A')}")
        logger.info(f"训练步数: {total_timesteps:,}")
        logger.info(f"训练Episode数: {result.get('training_episodes', 0)}")
        logger.info(f"训练耗时: {training_duration/60:.1f} 分钟")
        
        metrics = result.get('metrics', {})
        if metrics:
            # 获取初始资产（从模型版本记录或使用默认值）
            initial_balance = 100000.0
            if model_version and model_version.initial_balance:
                initial_balance = float(model_version.initial_balance)
            
            logger.info("")
            logger.info("训练指标:")
            logger.info(f"  最初资产: {initial_balance:,.2f}")
            logger.info(f"  最终资产: {metrics.get('final_balance', initial_balance):,.2f}")
            logger.info(f"  总收益率: {metrics.get('total_return', 0):.4f}")
            logger.info(f"  夏普比率: {metrics.get('sharpe_ratio', 0):.4f}")
            logger.info(f"  最大回撤: {metrics.get('max_drawdown', 0):.4f}")
        
        logger.info("=" * 60)
        
        return {
            'success': True,
            'model_version_id': result['model_version_id'],
            'version': model_version_name,
            'model_path': result.get('model_path'),
            'training_time': training_duration,
            'metrics': metrics
        }
        
    except Exception as e:
        logger.error(f"❌ 训练失败: {e}", exc_info=True)
        if db:
            db.rollback()
        return {
            'success': False,
            'error': str(e)
        }
    finally:
        if db:
            db.close()


async def predict_and_update_direction(
    db: Session,
    stock_code: str,
    stock_name: str,
    model_version_id: int
) -> Dict[str, Any]:
    """
    使用训练好的模型进行预测并更新 today_stock 表

    Args:
        db: 数据库会话
        stock_code: 股票代码
        stock_name: 股票名称
        model_version_id: 模型版本 ID

    Returns:
        预测结果字典
    """
    logger.info("")
    logger.info("=" * 60)
    logger.info("开始执行方向预测")
    logger.info("=" * 60)
    logger.info(f"股票代码：{stock_code}")
    logger.info(f"股票名称：{stock_name}")
    logger.info("")

    try:
        from sqlalchemy import desc
        import torch
        import numpy as np
        from app.services.dqn_new.model_manager import DQNModelManager
        from app.services.dqn_new.trading_env import StockTradingEnv
        from app.services.dqn_new.state_builder import StateBuilder
        from app.services.dqn_new.config import DEFAULT_ENV_CONFIG
        from app.services.feature_engineering_service import FeatureEngineeringService
        from app.services.technical_service import TechnicalIndicatorService
        from app.services.dqn_new.sb3_per_buffer import DuelingDQNWithPER
        from stable_baselines3 import DQN

        # 获取模型版本
        model_version_record = db.query(DQNModelVersion).filter(
            DQNModelVersion.id == model_version_id
        ).first()

        if not model_version_record:
            raise Exception(f"未找到模型版本 ID: {model_version_id}")

        if not model_version_record.model_path:
            raise Exception(f"模型文件路径不存在")

        # 获取模型类型
        is_dueling_model = False
        hyperparameters = {}

        if model_version_record.evaluation_metrics:
            if isinstance(model_version_record.evaluation_metrics, dict):
                model_type = model_version_record.evaluation_metrics.get("model_type", "standard")
                is_dueling_model = (model_type == "dueling_per")
                hyperparameters = model_version_record.evaluation_metrics.get("hyperparameters", {})

        # 创建环境
        env_config = {**DEFAULT_ENV_CONFIG}
        feature_service = FeatureEngineeringService()
        technical_service = TechnicalIndicatorService()
        state_builder = StateBuilder(
            db=db,
            feature_service=feature_service,
            technical_service=technical_service
        )

        env = StockTradingEnv(
            stock_code=stock_code,
            db=db,
            config=env_config,
            state_builder=state_builder,
            reward_calculator=None
        )

        observation, info = env.reset()

        if is_dueling_model:
            # 加载 Dueling DQN + PER 模型
            model_obs_dim = hyperparameters.get("state_dim", env.observation_space.shape[0])

            # 调整观察值维度
            if len(observation) != model_obs_dim:
                if len(observation) > model_obs_dim:
                    observation = observation[:model_obs_dim]
                else:
                    padding = np.zeros(model_obs_dim - len(observation), dtype=np.float32)
                    observation = np.concatenate([observation, padding])

            # 创建并加载模型
            model_wrapper = DuelingDQNWithPER(
                state_dim=model_obs_dim,
                action_dim=3,
                hidden_dim=hyperparameters.get("dueling_hidden_dim", 256),
                use_noisy=hyperparameters.get("use_noisy", False),
                per_alpha=hyperparameters.get("per_alpha", 0.6),
                per_beta=hyperparameters.get("per_beta", 0.4),
            )
            model_wrapper.load(model_version_record.model_path)

            # 预测动作和 Q 值
            action, q_values = model_wrapper.predict(observation, deterministic=True)
        else:
            # 加载标准 DQN 模型
            model = DQN.load(model_version_record.model_path)
            model_obs_dim = model.observation_space.shape[0]

            import gymnasium as gym
            if env.observation_space.shape[0] != model_obs_dim:
                env.observation_space = gym.spaces.Box(
                    low=-np.inf,
                    high=np.inf,
                    shape=(model_obs_dim,),
                    dtype=np.float32
                )

            # 调整观察值维度
            if len(observation) != model_obs_dim:
                if len(observation) > model_obs_dim:
                    observation = observation[:model_obs_dim]
                else:
                    padding = np.zeros(model_obs_dim - len(observation), dtype=np.float32)
                    observation = np.concatenate([observation, padding])

            # 预测动作
            action, _states = model.predict(observation, deterministic=True)

            # 获取 Q 值
            with torch.no_grad():
                obs_tensor = torch.FloatTensor(observation.reshape(1, -1))
                q_values_tensor = model.policy.q_net(obs_tensor)
                q_values = q_values_tensor.cpu().numpy()[0]

        # 计算置信度（softmax）
        temperature = 1.0
        q_values_exp = np.exp((q_values - np.max(q_values)) / temperature)
        probabilities = q_values_exp / np.sum(q_values_exp)
        confidence = float(np.max(probabilities))
        confidence = max(0.0, min(1.0, confidence))

        # 获取预测动作和置信度
        action_name = ["卖出", "持有", "买入"][int(action)]
        q_values_dict = {
            "sell": float(q_values[0]),
            "hold": float(q_values[1]),
            "buy": float(q_values[2]),
        }

        # 动作映射到 direction（0=下跌，1=持有，2=上涨）
        action_to_direction = {
            0: '下跌',
            1: '持有',
            2: '上涨',
        }
        direction = action_to_direction.get(int(action), '持有')

        logger.info("✅ 预测完成！")
        logger.info(f"   预测动作：{action_name} ({action})")
        logger.info(f"   预测方向：{direction}")
        logger.info(f"   置信度：{confidence:.2f}")
        logger.info(f"   Q 值：{q_values_dict}")
        logger.info("")

        # 查询或创建 today_stocks 记录
        logger.info("正在更新 today_stocks 表...")
        today_stock = db.query(TodayStock).filter(
            TodayStock.stock_code == stock_code
        ).first()

        if today_stock:
            old_direction = today_stock.direction
            today_stock.direction = direction
            today_stock.stock_name = stock_name
            db.commit()
            logger.info(f"✅ 已更新 today_stocks 记录：{old_direction} -> {direction}")
        else:
            today_stock = TodayStock(
                stock_code=stock_code,
                stock_name=stock_name,
                direction=direction,
                nine_turn_signal=None
            )
            db.add(today_stock)
            db.commit()
            logger.info(f"✅ 已创建新的 today_stocks 记录：{direction}")

        logger.info("")
        logger.info("========================================")
        logger.info("预测结果摘要")
        logger.info("========================================")
        logger.info(f"股票代码：{stock_code}")
        logger.info(f"股票名称：{stock_name}")
        logger.info(f"预测动作：{action_name} ({action})")
        logger.info(f"预测方向：{direction}")
        logger.info(f"置信度：{confidence:.2f}")
        logger.info(f"Q 值：{q_values_dict}")
        logger.info("")
        logger.info("today_stocks 表更新:")
        logger.info(f"  - 股票代码：{stock_code}")
        logger.info(f"  - 股票名称：{stock_name}")
        logger.info(f"  - 方向预测：{direction}")
        logger.info(f"  - 更新状态：✅ 成功")
        logger.info("========================================")
        logger.info("")

        return {
            'success': True,
            'stock_code': stock_code,
            'stock_name': stock_name,
            'action': int(action),
            'action_name': action_name,
            'direction': direction,
            'confidence': confidence,
            'q_values': q_values_dict
        }

    except Exception as e:
        logger.error(f"❌ 预测或更新失败：{e}", exc_info=True)
        return {
            'success': False,
            'error': str(e)
        }



def main():
    """主函数"""
    if len(sys.argv) < 2:
        print("用法: python dqn_training.py <股票代码> [训练步数] [max_steps] [required_days]")
        print("示例: python dqn_training.py 600519")
        print("示例: python dqn_training.py SZ000001 200000 252 200")
        sys.exit(1)
    
    stock_code = sys.argv[1].strip().upper()
    
    # 验证股票代码格式
    if (
        not stock_code
        or len(stock_code) not in {6, 8}
        or not stock_code.isalnum()
    ):
        logger.error(f"❌ 无效的股票代码: {stock_code}")
        logger.error("股票代码需为6位或8位字母数字组合（不区分大小写）")
        sys.exit(1)
    
    # 获取训练步数（默认200000）
    total_timesteps = 200000
    if len(sys.argv) >= 3:
        try:
            total_timesteps = int(sys.argv[2])
            if total_timesteps <= 0:
                raise ValueError("训练步数必须为正整数")
        except ValueError as e:
            logger.error(f"❌ 无效的训练步数: {sys.argv[2]}")
            logger.error(f"错误: {e}")
            sys.exit(1)
    
    # 获取max_steps（默认252）
    max_steps = 252
    if len(sys.argv) >= 4:
        try:
            max_steps = int(sys.argv[3])
            if max_steps <= 0:
                raise ValueError("max_steps必须为正整数")
        except ValueError as e:
            logger.error(f"❌ 无效的max_steps: {sys.argv[3]}")
            logger.error(f"错误: {e}")
            sys.exit(1)
    
    # 获取 required_days（默认200，由 Shell 档位传入）
    required_days = 200
    if len(sys.argv) >= 5:
        try:
            required_days = int(sys.argv[4])
            if required_days <= 0:
                raise ValueError("required_days必须为正整数")
        except ValueError as e:
            logger.error(f"❌ 无效的required_days: {sys.argv[4]}")
            logger.error(f"错误: {e}")
            sys.exit(1)
    
    # 获取数据库会话
    SessionLocal = database_manager.get_session_factory()
    db = SessionLocal()
    
    try:
        # 获取股票名称
        stock_name = get_stock_name(db, stock_code)
        
        # 执行训练
        result = asyncio.run(train_dqn_model(
            stock_code=stock_code,
            stock_name=stock_name,
            total_timesteps=total_timesteps,
            max_steps=max_steps,
            required_days=required_days
        ))
        
        if result['success']:
            logger.info("")
            logger.info("🎉 训练成功完成！模型已保存到数据库。")
            logger.info("")

            # 训练成功后，执行预测和更新 today_stock 表
            try:
                prediction_result = asyncio.run(predict_and_update_direction(
                    db=db,
                    stock_code=stock_code,
                    stock_name=stock_name,
                    model_version_id=result['model_version_id']
                ))

                if prediction_result['success']:
                    logger.info("✅ 预测和数据库更新全部完成！")
                else:
                    logger.warning(f"⚠️  预测或更新失败: {prediction_result.get('error', '未知错误')}")
                    logger.warning("训练已完成，但方向预测未成功")
                    sys.exit(0)  # 训练成功，即使预测失败也正常退出
            except Exception as e:
                logger.warning(f"⚠️  预测或更新时出错: {e}", exc_info=True)
                logger.warning("训练已完成，但方向预测未成功")
                sys.exit(0)  # 训练成功，即使预测失败也正常退出

            sys.exit(0)
        else:
            logger.error("")
            logger.error(f"❌ 训练失败: {result.get('error', '未知错误')}")
            sys.exit(1)
            
    except Exception as e:
        logger.error(f"❌ 程序执行失败: {e}", exc_info=True)
        sys.exit(1)
    finally:
        db.close()


if __name__ == "__main__":
    main()

