"""
模型注册表服务
===============

管理 KNN 模型的注册、加载和版本控制。

核心功能：
- 模型注册和注销
- 模型版本控制
- 模型元数据管理
- 模型加载和保存

作者：KNN 增强团队
版本：v1.0
创建时间：2026-04-02
"""

import logging
import json
import os
from datetime import datetime
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, asdict
import threading

logger = logging.getLogger(__name__)


@dataclass
class ModelConfig:
    """模型配置"""
    model_id: str
    model_type: str  # 'knn', 'ensemble', 'adaptive_window', etc.
    stock_code: str
    prediction_days: int
    k_value: int = 10
    distance_metric: str = 'euclidean'
    feature_count: int = 0
    training_samples: int = 0
    accuracy: float = 0.0
    created_at: str = ""
    version: str = "1.0"
    metadata: Optional[Dict[str, Any]] = None

    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().isoformat()

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return asdict(self)


@dataclass
class ModelInfo:
    """模型信息"""
    config: ModelConfig
    model_path: Optional[str]
    is_loaded: bool = False
    last_used: Optional[str] = None
    use_count: int = 0


class ModelRegistry:
    """模型注册表

    管理所有 KNN 模型的注册、加载和版本控制：
    - 按股票代码和预测天数索引
    - 支持多版本管理
    - 内存缓存已加载模型
    """

    # 类级别共享注册表
    _registry: Dict[str, ModelInfo] = {}
    _lock = threading.Lock()

    # 默认模型存储路径
    DEFAULT_MODEL_DIR = "backend/app/models/knn"

    def __init__(self, model_dir: Optional[str] = None):
        """
        初始化模型注册表

        Args:
            model_dir: 模型存储目录
        """
        self._model_dir = model_dir or self.DEFAULT_MODEL_DIR
        logger.info(f"✅ 模型注册表初始化完成 (目录：{self._model_dir})")

    def _make_model_key(
        self,
        stock_code: str,
        prediction_days: int,
        version: str = "1.0"
    ) -> str:
        """生成模型键"""
        return f"{stock_code}_{prediction_days}_{version}"

    def register(
        self,
        stock_code: str,
        prediction_days: int,
        model_type: str = "knn",
        k_value: int = 10,
        distance_metric: str = "euclidean",
        feature_count: int = 0,
        training_samples: int = 0,
        accuracy: float = 0.0,
        metadata: Optional[Dict[str, Any]] = None,
        version: str = "1.0"
    ) -> str:
        """
        注册新模型

        Args:
            stock_code: 股票代码
            prediction_days: 预测天数
            model_type: 模型类型
            k_value: KNN 的 K 值
            distance_metric: 距离度量
            feature_count: 特征数量
            training_samples: 训练样本数
            accuracy: 模型准确率
            metadata: 额外元数据
            version: 版本号

        Returns:
            模型 ID
        """
        model_id = f"{stock_code}_{prediction_days}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        config = ModelConfig(
            model_id=model_id,
            model_type=model_type,
            stock_code=stock_code,
            prediction_days=prediction_days,
            k_value=k_value,
            distance_metric=distance_metric,
            feature_count=feature_count,
            training_samples=training_samples,
            accuracy=accuracy,
            version=version,
            metadata=metadata
        )

        model_info = ModelInfo(
            config=config,
            model_path=None,
            is_loaded=False
        )

        with self._lock:
            key = self._make_model_key(stock_code, prediction_days, version)
            self._registry[key] = model_info

        logger.info(f"📝 模型注册：{model_id}")
        return model_id

    def get_model(
        self,
        stock_code: str,
        prediction_days: int,
        version: str = "1.0"
    ) -> Optional[ModelInfo]:
        """
        获取模型信息

        Args:
            stock_code: 股票代码
            prediction_days: 预测天数
            version: 版本号

        Returns:
            模型信息，如果不存在则返回 None
        """
        key = self._make_model_key(stock_code, prediction_days, version)

        with self._lock:
            if key not in self._registry:
                return None

            info = self._registry[key]
            info.last_used = datetime.now().isoformat()
            info.use_count += 1

            return info

    def unregister(
        self,
        stock_code: str,
        prediction_days: int,
        version: str = "1.0"
    ) -> bool:
        """
        注销模型

        Args:
            stock_code: 股票代码
            prediction_days: 预测天数
            version: 版本号

        Returns:
            是否注销成功
        """
        key = self._make_model_key(stock_code, prediction_days, version)

        with self._lock:
            if key in self._registry:
                del self._registry[key]
                logger.info(f"🗑️ 模型注销：{key}")
                return True
            return False

    def list_models(
        self,
        stock_code: Optional[str] = None,
        model_type: Optional[str] = None
    ) -> List[ModelInfo]:
        """
        列出模型

        Args:
            stock_code: 股票代码过滤（可选）
            model_type: 模型类型过滤（可选）

        Returns:
            模型信息列表
        """
        with self._lock:
            models = list(self._registry.values())

        if stock_code:
            models = [m for m in models if m.config.stock_code == stock_code]

        if model_type:
            models = [m for m in models if m.config.model_type == model_type]

        return models

    def get_model_config(
        self,
        stock_code: str,
        prediction_days: int,
        version: str = "1.0"
    ) -> Optional[ModelConfig]:
        """获取模型配置"""
        info = self.get_model(stock_code, prediction_days, version)
        return info.config if info else None

    def update_model_path(
        self,
        stock_code: str,
        prediction_days: int,
        model_path: str,
        version: str = "1.0"
    ) -> bool:
        """
        更新模型文件路径

        Args:
            stock_code: 股票代码
            prediction_days: 预测天数
            model_path: 模型文件路径
            version: 版本号

        Returns:
            是否更新成功
        """
        key = self._make_model_key(stock_code, prediction_days, version)

        with self._lock:
            if key not in self._registry:
                return False

            self._registry[key].model_path = model_path
            self._registry[key].is_loaded = True
            return True

    def save_metadata(
        self,
        stock_code: str,
        prediction_days: int,
        version: str = "1.0"
    ) -> Optional[str]:
        """
        保存模型元数据到文件

        Args:
            stock_code: 股票代码
            prediction_days: 预测天数
            version: 版本号

        Returns:
            元数据文件路径，如果失败则返回 None
        """
        key = self._make_model_key(stock_code, prediction_days, version)

        with self._lock:
            if key not in self._registry:
                return None

            info = self._registry[key]

        # 创建目录
        model_dir = os.path.join(self._model_dir, stock_code)
        os.makedirs(model_dir, exist_ok=True)

        # 保存元数据
        metadata_file = os.path.join(
            model_dir,
            f"metadata_{prediction_days}d_{version}.json"
        )

        try:
            with open(metadata_file, 'w', encoding='utf-8') as f:
                json.dump(info.config.to_dict(), f, indent=2, ensure_ascii=False)

            logger.info(f"💾 模型元数据已保存：{metadata_file}")
            return metadata_file

        except Exception as e:
            logger.error(f"保存元数据失败：{e}")
            return None

    def load_metadata(
        self,
        stock_code: str,
        prediction_days: int,
        version: str = "1.0"
    ) -> Optional[ModelConfig]:
        """
        从文件加载模型元数据

        Args:
            stock_code: 股票代码
            prediction_days: 预测天数
            version: 版本号

        Returns:
            模型配置，如果失败则返回 None
        """
        metadata_file = os.path.join(
            self._model_dir,
            stock_code,
            f"metadata_{prediction_days}d_{version}.json"
        )

        if not os.path.exists(metadata_file):
            return None

        try:
            with open(metadata_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            config = ModelConfig(**data)

            # 注册到内存
            model_info = ModelInfo(
                config=config,
                model_path=None,
                is_loaded=False
            )

            key = self._make_model_key(stock_code, prediction_days, version)
            with self._lock:
                self._registry[key] = model_info

            logger.info(f"📖 模型元数据已加载：{metadata_file}")
            return config

        except Exception as e:
            logger.error(f"加载元数据失败：{e}")
            return None

    def get_stats(self) -> Dict[str, Any]:
        """获取注册表统计信息"""
        with self._lock:
            total = len(self._registry)
            loaded = sum(1 for m in self._registry.values() if m.is_loaded)

            # 按股票分组
            stock_groups = {}
            for m in self._registry.values():
                code = m.config.stock_code
                if code not in stock_groups:
                    stock_groups[code] = 0
                stock_groups[code] += 1

            # 按模型类型分组
            type_groups = {}
            for m in self._registry.values():
                mtype = m.config.model_type
                if mtype not in type_groups:
                    type_groups[mtype] = 0
                type_groups[mtype] += 1

            return {
                'total_models': total,
                'loaded_models': loaded,
                'unloaded_models': total - loaded,
                'stock_count': len(stock_groups),
                'model_types': type_groups,
                'top_stocks': sorted(
                    stock_groups.items(),
                    key=lambda x: x[1],
                    reverse=True
                )[:10]
            }

    def get_info(self) -> Dict[str, Any]:
        """获取注册表信息"""
        stats = self.get_stats()
        return {
            'version': '1.0',
            'model_dir': self._model_dir,
            'registry_size': stats['total_models'],
            'loaded_count': stats['loaded_models']
        }

    def clear(self) -> int:
        """
        清空注册表

        Returns:
            清空的条目数
        """
        with self._lock:
            count = len(self._registry)
            self._registry.clear()
            logger.info(f"🗑️ 清空模型注册表：{count} 条")
            return count


# 全局单例实例
model_registry = ModelRegistry()
