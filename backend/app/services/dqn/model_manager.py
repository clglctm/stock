"""
模型管理器
==========
负责DQN模型的保存和加载
"""

import logging
import os
import json
from typing import Dict, List, Any, Optional
from pathlib import Path
from sqlalchemy.orm import Session
from sqlalchemy import and_, desc
from stable_baselines3 import DQN

from app.models.dqn_model import DQNModelVersion

logger = logging.getLogger(__name__)


class DQNModelManager:
    """DQN模型管理器"""
    
    def __init__(self, db: Session, model_storage_path: str = "backend/models/dqn"):
        """
        初始化模型管理器
        
        Args:
            db: 数据库会话
            model_storage_path: 模型存储路径
        """
        self.db = db
        self.model_storage_path = Path(model_storage_path)
        self.model_storage_path.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"模型管理器初始化完成: {model_storage_path}")
    
    async def load_model(
        self,
        stock_code: str,
        version: str = "latest"
    ) -> Optional[DQN]:
        """
        加载模型
        
        Args:
            stock_code: 股票代码
            version: 模型版本，'latest'表示最新版本
            
        Returns:
            DQN模型对象，如果不存在则返回None
        """
        try:
            # 获取模型版本
            if version == "latest":
                model_version = self.db.query(DQNModelVersion).filter(
                    DQNModelVersion.stock_code == stock_code,
                    DQNModelVersion.status == "completed"
                ).order_by(desc(DQNModelVersion.created_at)).first()
            else:
                model_version = self.db.query(DQNModelVersion).filter(
                    DQNModelVersion.stock_code == stock_code,
                    DQNModelVersion.version == version,
                    DQNModelVersion.status == "completed"
                ).first()
            
            if not model_version or not model_version.model_path:
                logger.warning(f"未找到模型: {stock_code}, version={version}")
                return None
            
            model_path = Path(model_version.model_path)
            if not model_path.exists():
                logger.error(f"模型文件不存在: {model_path}")
                return None
            
            # 加载模型
            model = DQN.load(str(model_path))
            logger.info(f"模型加载成功: {stock_code}, version={version}")
            return model
            
        except Exception as e:
            logger.error(f"加载模型失败: {e}", exc_info=True)
            return None
    
    async def save_model(
        self,
        model: DQN,
        stock_code: str,
        version: str,
        metadata: Dict[str, Any]
    ) -> str:
        """
        保存模型
        
        Args:
            model: DQN模型对象
            stock_code: 股票代码
            version: 模型版本
            metadata: 元数据
            
        Returns:
            保存的模型文件路径
        """
        try:
            # 确保目录存在
            stock_dir = self._ensure_model_directory(stock_code)
            
            # 保存模型文件
            model_path = stock_dir / f"model_{version}.zip"
            model.save(str(model_path))
            
            # 保存元数据
            metadata_path = stock_dir / f"metadata_{version}.json"
            with open(metadata_path, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, indent=2, ensure_ascii=False)
            
            logger.info(f"模型保存成功: {stock_code}, version={version}, path={model_path}")
            return str(model_path)
            
        except Exception as e:
            logger.error(f"保存模型失败: {e}", exc_info=True)
            raise
    
    async def list_models(self, stock_code: str) -> List[Dict[str, Any]]:
        """
        列出股票的所有模型版本
        
        Args:
            stock_code: 股票代码
            
        Returns:
            模型版本列表
        """
        try:
            models = self.db.query(DQNModelVersion).filter(
                DQNModelVersion.stock_code == stock_code
            ).order_by(desc(DQNModelVersion.created_at)).all()
            
            result = []
            for model in models:
                result.append({
                    "id": model.id,
                    "version": model.version,
                    "status": model.status,
                    "training_episodes": model.training_episodes,
                    "total_return": float(model.total_return) if model.total_return else None,
                    "sharpe_ratio": float(model.sharpe_ratio) if model.sharpe_ratio else None,
                    "max_drawdown": float(model.max_drawdown) if model.max_drawdown else None,
                    "created_at": model.created_at.isoformat() if model.created_at else None,
                })
            
            return result
            
        except Exception as e:
            logger.error(f"列出模型失败: {e}", exc_info=True)
            return []
    
    async def get_latest_model_version(self, stock_code: str) -> Optional[str]:
        """
        获取最新模型版本号
        
        Args:
            stock_code: 股票代码
            
        Returns:
            最新版本号，如果不存在则返回None
        """
        try:
            model = self.db.query(DQNModelVersion).filter(
                DQNModelVersion.stock_code == stock_code,
                DQNModelVersion.status == "completed"
            ).order_by(desc(DQNModelVersion.created_at)).first()
            
            return model.version if model else None
            
        except Exception as e:
            logger.error(f"获取最新模型版本失败: {e}", exc_info=True)
            return None
    
    def _ensure_model_directory(self, stock_code: str) -> Path:
        """确保模型目录存在"""
        stock_dir = self.model_storage_path / stock_code
        stock_dir.mkdir(parents=True, exist_ok=True)
        return stock_dir

