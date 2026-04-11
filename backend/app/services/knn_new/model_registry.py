"""
模型注册表模块
==============

提供模型的热插拔管理：
- 模型注册/注销
- 模型版本管理
- 模型元数据追踪
- 支持 A/B 测试

作者：KNN 重构团队
版本：v3.0.0
创建时间：2026-04-02
"""

import logging
from typing import Dict, Any, Optional, List, Type, Callable
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import threading

logger = logging.getLogger(__name__)


class ModelType(Enum):
    """模型类型"""
    BASE_KNN = "base_knn"
    FAISS_KNN = "faiss_knn"
    MAHALANOBIS_KNN = "mahalanobis_knn"
    LIGHTWEIGHT_KNN = "lightweight_knn"
    ENSEMBLE = "ensemble"
    # Phase 3 新增距离度量
    COSINE_KNN = "cosine_knn"
    HYBRID_KNN = "hybrid_knn"


class ProfileType(Enum):
    """配置模式类型"""
    PERFORMANCE = "performance"  # 性能优先
    ACCURACY = "accuracy"  # 准确率优先
    BALANCED = "balanced"  # 平衡模式


class ModelStatus(Enum):
    """模型状态"""
    REGISTERED = "registered"
    ACTIVE = "active"
    TRAINING = "training"
    READY = "ready"
    ERROR = "error"
    DEPRECATED = "deprecated"


@dataclass
class ModelInfo:
    """模型元信息"""
    model_id: str
    model_type: ModelType
    stock_code: str
    created_at: datetime
    updated_at: datetime
    status: ModelStatus = ModelStatus.REGISTERED
    version: str = "1.0.0"
    metrics: Dict[str, float] = field(default_factory=dict)
    config: Dict[str, Any] = field(default_factory=dict)
    description: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "model_id": self.model_id,
            "model_type": self.model_type.value,
            "stock_code": self.stock_code,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "status": self.status.value,
            "version": self.version,
            "metrics": self.metrics,
            "config": self.config,
            "description": self.description,
        }


class ModelRegistry:
    """模型注册表（线程安全单例）"""

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not hasattr(self, "_initialized"):
            self._models: Dict[str, Any] = {}  # model_id -> model instance
            self._metadata: Dict[str, ModelInfo] = {}  # model_id -> ModelInfo
            self._active_models: Dict[str, str] = {}  # stock_code -> model_id
            self._factories: Dict[ModelType, Callable] = {}  # ModelType -> factory func
            self._lock = threading.RLock()
            self._initialized = True
            logger.debug("ModelRegistry 初始化完成")

    def register_factory(
        self,
        model_type: ModelType,
        factory: Callable
    ):
        """
        注册模型工厂函数

        Args:
            model_type: 模型类型
            factory: 工厂函数，返回模型实例
        """
        with self._lock:
            self._factories[model_type] = factory
            logger.debug(f"注册模型工厂：{model_type.value}")

    def create_model(
        self,
        model_type: ModelType,
        model_id: str,
        stock_code: str,
        **kwargs
    ) -> Any:
        """
        创建模型实例

        Args:
            model_type: 模型类型
            model_id: 模型 ID
            stock_code: 股票代码
            **kwargs: 传递给工厂的参数

        Returns:
            模型实例
        """
        with self._lock:
            if model_type not in self._factories:
                raise ValueError(f"未知模型类型：{model_type.value}")

            factory = self._factories[model_type]
            model = factory(**kwargs)

            # 创建元信息
            now = datetime.now()
            info = ModelInfo(
                model_id=model_id,
                model_type=model_type,
                stock_code=stock_code,
                created_at=now,
                updated_at=now,
                status=ModelStatus.REGISTERED,
                config=kwargs,
            )

            self._models[model_id] = model
            self._metadata[model_id] = info

            logger.info(f"模型创建：{model_id} ({model_type.value})")
            return model

    def register_model(
        self,
        model: Any,
        model_id: str,
        model_type: ModelType,
        stock_code: str,
        config: Optional[Dict[str, Any]] = None
    ):
        """
        注册外部创建的模型

        Args:
            model: 模型实例
            model_id: 模型 ID
            model_type: 模型类型
            stock_code: 股票代码
            config: 模型配置
        """
        with self._lock:
            now = datetime.now()
            info = ModelInfo(
                model_id=model_id,
                model_type=model_type,
                stock_code=stock_code,
                created_at=now,
                updated_at=now,
                status=ModelStatus.REGISTERED,
                config=config or {},
            )

            self._models[model_id] = model
            self._metadata[model_id] = info

            logger.info(f"模型注册：{model_id}")

    def get_model(self, model_id: str) -> Optional[Any]:
        """获取模型实例"""
        with self._lock:
            return self._models.get(model_id)

    def get_model_info(self, model_id: str) -> Optional[ModelInfo]:
        """获取模型元信息"""
        with self._lock:
            return self._metadata.get(model_id)

    def set_active(self, model_id: str) -> bool:
        """
        设置模型为活动状态

        Args:
            model_id: 模型 ID

        Returns:
            是否成功
        """
        with self._lock:
            if model_id not in self._models:
                logger.error(f"模型不存在：{model_id}")
                return False

            info = self._metadata[model_id]
            info.status = ModelStatus.ACTIVE
            info.updated_at = datetime.now()

            # 更新活动模型映射
            self._active_models[info.stock_code] = model_id

            logger.info(f"模型激活：{model_id}")
            return True

    def get_active_model(self, stock_code: str) -> Optional[Any]:
        """获取指定股票的活动模型"""
        with self._lock:
            model_id = self._active_models.get(stock_code)
            if model_id:
                return self._models.get(model_id)
            return None

    def update_metrics(
        self,
        model_id: str,
        metrics: Dict[str, float]
    ) -> bool:
        """
        更新模型评估指标

        Args:
            model_id: 模型 ID
            metrics: 指标字典

        Returns:
            是否成功
        """
        with self._lock:
            if model_id not in self._metadata:
                return False

            info = self._metadata[model_id]
            info.metrics.update(metrics)
            info.updated_at = datetime.now()

            logger.debug(f"模型指标更新：{model_id}, {metrics}")
            return True

    def set_status(
        self,
        model_id: str,
        status: ModelStatus
    ) -> bool:
        """设置模型状态"""
        with self._lock:
            if model_id not in self._metadata:
                return False

            info = self._metadata[model_id]
            info.status = status
            info.updated_at = datetime.now()

            logger.debug(f"模型状态更新：{model_id} -> {status.value}")
            return True

    def list_models(
        self,
        stock_code: Optional[str] = None,
        model_type: Optional[ModelType] = None,
        status: Optional[ModelStatus] = None
    ) -> List[ModelInfo]:
        """
        列出模型

        Args:
            stock_code: 按股票代码过滤
            model_type: 按模型类型过滤
            status: 按状态过滤

        Returns:
            模型元信息列表
        """
        with self._lock:
            results = []
            for info in self._metadata.values():
                if stock_code and info.stock_code != stock_code:
                    continue
                if model_type and info.model_type != model_type:
                    continue
                if status and info.status != status:
                    continue
                results.append(info)
            return results

    def remove_model(self, model_id: str) -> bool:
        """
        移除模型

        Args:
            model_id: 模型 ID

        Returns:
            是否成功
        """
        with self._lock:
            if model_id not in self._models:
                return False

            # 从活动模型中移除
            info = self._metadata.get(model_id)
            if info:
                active_id = self._active_models.get(info.stock_code)
                if active_id == model_id:
                    del self._active_models[info.stock_code]

            del self._models[model_id]
            del self._metadata[model_id]

            logger.info(f"模型移除：{model_id}")
            return True

    def clear(self):
        """清空所有模型"""
        with self._lock:
            self._models.clear()
            self._metadata.clear()
            self._active_models.clear()
            logger.info("模型注册表已清空")

    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        with self._lock:
            status_counts = {}
            for info in self._metadata.values():
                status = info.status.value
                status_counts[status] = status_counts.get(status, 0) + 1

            return {
                "total_models": len(self._models),
                "active_models": len(self._active_models),
                "by_status": status_counts,
                "registered_factories": list(self._factories.keys()),
            }


# 全局单例
model_registry = ModelRegistry()
