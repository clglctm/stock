"""
KNN 核心预测引擎
================

统一预测入口，整合所有模块：
- FeaturePipeline: 特征处理
- ModelRegistry: 模型管理
- PredictionCache: 结果缓存
- 多种 KNN 算法选择

这是新架构的核心主模块。

作者：KNN 重构团队
版本：v3.0.0
创建时间：2026-04-02
"""

import logging
import time
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import numpy as np

from app.services.knn_new.config import (
    DefaultConfig,
    ProfileType,
    profile_config,
    DistanceMetric,
)
from app.services.knn_new.feature_pipeline import FeaturePipeline, FeatureConfig
from app.services.knn_new.model_registry import ModelRegistry, ModelType, model_registry
from app.services.knn_new.prediction_cache import PredictionCache, get_prediction_cache
from app.services.knn_new.algorithms.base_knn import BaseKNN, KNNConfig
from app.services.knn_new.algorithms.faiss_knn import FaissKNN, FaissConfig
from app.services.knn_new.algorithms.mahalanobis_knn import MahalanobisKNN, MahalanobisConfig
from app.services.knn_new.algorithms.lightweight_knn import LightweightKNN, LightweightConfig

logger = logging.getLogger(__name__)


class PredictionStatus(Enum):
    """预测状态"""
    SUCCESS = "success"
    ERROR = "error"
    SKIPPED = "skipped"
    CACHE_HIT = "cache_hit"


@dataclass
class PredictionRequest:
    """预测请求"""
    stock_code: str
    stock_name: str
    prediction_days: int = 3
    use_cache: bool = True
    model_type: ModelType = ModelType.BASE_KNN
    profile: ProfileType = ProfileType.BALANCED
    custom_config: Optional[Dict[str, Any]] = None


@dataclass
class PredictionResult:
    """预测结果"""
    # 基本信息
    stock_code: str
    stock_name: str
    prediction_days: int

    # 预测结果
    predicted_price: float
    predicted_change_percent: float
    current_price: float

    # 分类结果
    predicted_direction: str = "neutral"
    direction_probability: float = 0.2
    direction_probabilities: Dict[str, float] = field(default_factory=dict)

    # 模型信息
    model_type: str = ""
    k_value: int = 15
    confidence_score: float = 0.5

    # 执行信息
    status: PredictionStatus = PredictionStatus.SUCCESS
    execution_time_ms: float = 0.0
    cache_hit: bool = False
    error_message: Optional[str] = None

    # 元数据
    prediction_id: str = ""
    created_at: str = ""
    feature_count: int = 0
    selected_features: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "prediction_id": self.prediction_id,
            "stock_code": self.stock_code,
            "stock_name": self.stock_name,
            "prediction_days": self.prediction_days,
            "predicted_price": self.predicted_price,
            "predicted_change_percent": self.predicted_change_percent,
            "current_price": self.current_price,
            "predicted_direction": self.predicted_direction,
            "direction_probability": self.direction_probability,
            "direction_probabilities": self.direction_probabilities,
            "model_type": self.model_type,
            "k_value": self.k_value,
            "confidence_score": self.confidence_score,
            "status": self.status.value,
            "execution_time_ms": self.execution_time_ms,
            "cache_hit": self.cache_hit,
            "error_message": self.error_message,
            "feature_count": self.feature_count,
            "selected_features": self.selected_features,
            "created_at": self.created_at,
        }


class KNNEngine:
    """KNN 核心预测引擎"""

    def __init__(
        self,
        config: Optional[DefaultConfig] = None,
        cache_enabled: bool = True,
        registry: Optional[ModelRegistry] = None
    ):
        """
        初始化 KNN 引擎

        Args:
            config: 配置，None 则使用当前 profile 的配置
            cache_enabled: 是否启用缓存
            registry: 模型注册表，None 则使用全局单例
        """
        self._config = config or profile_config.get_current_config()
        self._cache = get_prediction_cache(
            max_size=self._config.cache.max_cache_size,
            ttl=self._config.cache.prediction_cache_ttl_seconds,
            enabled=cache_enabled,
        ) if cache_enabled else None
        self._registry = registry or model_registry

        # 注册模型工厂
        self._register_factories()

        # 特征管道
        self._feature_pipeline = FeaturePipeline(
            config=FeatureConfig(
                n_features=self._config.feature.n_features,
                use_feature_selection=self._config.feature.use_feature_selection,
                use_pca=self._config.feature.use_pca,
            )
        )

        logger.info(f"KNNEngine 初始化完成，配置模式={profile_config.get_current_profile().value}")

    def _register_factories(self):
        """注册模型工厂"""
        def base_factory(**kwargs):
            config = KNNConfig(
                n_neighbors=self._config.knn.n_neighbors,
                weights=self._config.knn.weights,
                metric=self._config.knn.metric.value,
            )
            return BaseKNN(config)

        def faiss_factory(**kwargs):
            config = FaissConfig(
                n_neighbors=self._config.knn.n_neighbors,
                use_gpu=self._config.performance.use_gpu,
            )
            return FaissKNN(config)

        def mahal_factory(**kwargs):
            config = MahalanobisConfig(
                n_neighbors=self._config.knn.n_neighbors,
            )
            return MahalanobisKNN(config)

        def lightweight_factory(**kwargs):
            config = LightweightConfig(
                n_neighbors=self._config.knn.n_neighbors,
                max_samples=self._config.training.window_size,
            )
            return LightweightKNN(config)

        self._registry.register_factory(ModelType.BASE_KNN, base_factory)
        self._registry.register_factory(ModelType.FAISS_KNN, faiss_factory)
        self._registry.register_factory(ModelType.MAHALANOBIS_KNN, mahal_factory)
        self._registry.register_factory(ModelType.LIGHTWEIGHT_KNN, lightweight_factory)

    def predict(
        self,
        request: PredictionRequest,
        X_train: np.ndarray,
        y_train: np.ndarray,
        current_price: float,
        feature_names: Optional[List[str]] = None
    ) -> PredictionResult:
        """
        单次预测

        Args:
            request: 预测请求
            X_train: 训练特征
            y_train: 训练目标
            current_price: 当前价格
            feature_names: 特征名称列表

        Returns:
            预测结果
        """
        start_time = time.time()
        now = datetime.now()

        # 1. 检查缓存
        if request.use_cache and self._cache:
            cached = self._cache.get(
                stock_code=request.stock_code,
                prediction_days=request.prediction_days,
            )
            if cached:
                execution_time = (time.time() - start_time) * 1000
                return PredictionResult(
                    stock_code=request.stock_code,
                    stock_name=request.stock_name,
                    prediction_days=request.prediction_days,
                    predicted_price=cached.get("predicted_price", 0),
                    predicted_change_percent=cached.get("predicted_change_percent", 0),
                    current_price=cached.get("current_price", current_price),
                    predicted_direction=cached.get("predicted_direction", "neutral"),
                    direction_probability=cached.get("direction_probability", 0.2),
                    direction_probabilities=cached.get("direction_probabilities", {}),
                    model_type=cached.get("model_type", "cached"),
                    k_value=cached.get("k_value", 15),
                    confidence_score=cached.get("confidence_score", 0.5),
                    status=PredictionStatus.CACHE_HIT,
                    execution_time_ms=execution_time,
                    cache_hit=True,
                    created_at=cached.get("created_at", now.isoformat()),
                )

        # 2. 创建/获取模型
        model_id = f"knn_{request.stock_code}_{request.model_type.value}"
        model = self._get_or_create_model(request, model_id)

        # 3. 训练模型
        try:
            is_classification = True  # 默认使用分类模式
            model.fit(X_train, y_train, feature_names, is_classification=is_classification)
        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            logger.error(f"模型训练失败：{e}")
            return PredictionResult(
                stock_code=request.stock_code,
                stock_name=request.stock_name,
                prediction_days=request.prediction_days,
                predicted_price=current_price,
                predicted_change_percent=0.0,
                current_price=current_price,
                status=PredictionStatus.ERROR,
                execution_time_ms=execution_time,
                error_message=str(e),
                created_at=now.isoformat(),
            )

        # 4. 获取最新特征（用于预测）
        # 注意：实际使用时，这里需要从特征管道获取最新的特征向量
        # 为简化，这里假设 X_train 的最后一行是最新特征
        latest_features = X_train[-1:]

        # 5. 预测
        try:
            if hasattr(model, 'predict_proba') and model._is_classifier:
                pred_class = model.predict(latest_features)[0]
                proba = model.predict_proba(latest_features)[0]

                # 构建概率字典
                classes = getattr(model._model, 'classes_', ['down', 'neutral', 'up'])
                prob_dict = {c: float(p) for c, p in zip(classes, proba)}

                # 映射为价格变化
                direction_map = {
                    'strong_down': -0.075,
                    'down': -0.035,
                    'neutral': 0.0,
                    'up': 0.035,
                    'strong_up': 0.075,
                }
                predicted_change = direction_map.get(pred_class, 0.0)
                confidence = max(prob_dict.values()) if prob_dict else 0.5
            else:
                # 回归模式
                predicted_change = float(model.predict(latest_features)[0])
                pred_class = "up" if predicted_change > 0 else ("down" if predicted_change < 0 else "neutral")
                prob_dict = {pred_class: 0.5}
                confidence = 0.5

            predicted_price = current_price * (1 + predicted_change)

        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            logger.error(f"预测失败：{e}")
            return PredictionResult(
                stock_code=request.stock_code,
                stock_name=request.stock_name,
                prediction_days=request.prediction_days,
                predicted_price=current_price,
                predicted_change_percent=0.0,
                current_price=current_price,
                status=PredictionStatus.ERROR,
                execution_time_ms=execution_time,
                error_message=str(e),
                created_at=now.isoformat(),
            )

        # 6. 构建结果
        execution_time = (time.time() - start_time) * 1000

        result = PredictionResult(
            stock_code=request.stock_code,
            stock_name=request.stock_name,
            prediction_days=request.prediction_days,
            predicted_price=float(predicted_price),
            predicted_change_percent=float(predicted_change * 100),
            current_price=float(current_price),
            predicted_direction=pred_class,
            direction_probability=prob_dict.get(pred_class, 0.5),
            direction_probabilities=prob_dict,
            model_type=request.model_type.value,
            k_value=self._config.knn.n_neighbors,
            confidence_score=confidence,
            status=PredictionStatus.SUCCESS,
            execution_time_ms=execution_time,
            cache_hit=False,
            prediction_id=f"knn_{request.stock_code}_{int(now.timestamp() * 1000)}",
            created_at=now.isoformat(),
            feature_count=len(feature_names) if feature_names else X_train.shape[1],
            selected_features=(feature_names[:20] if feature_names else []),
        )

        # 7. 缓存结果
        if self._cache and result.status == PredictionStatus.SUCCESS:
            self._cache.set(
                stock_code=request.stock_code,
                prediction_days=request.prediction_days,
                prediction=result.to_dict(),
            )

        logger.info(
            f"预测完成：{request.stock_code}, "
            f"方向={pred_class}({confidence:.1%}), "
            f"耗时={execution_time:.1f}ms"
        )

        return result

    def _get_or_create_model(
        self,
        request: PredictionRequest,
        model_id: str
    ) -> Any:
        """获取或创建模型"""
        # 尝试获取已存在的模型
        model = self._registry.get_model(model_id)
        if model:
            return model

        # 创建新模型
        model = self._registry.create_model(
            model_type=request.model_type,
            model_id=model_id,
            stock_code=request.stock_code,
        )

        logger.debug(f"创建新模型：{model_id}")
        return model

    def set_profile(self, profile: ProfileType) -> DefaultConfig:
        """切换配置模式"""
        new_config = profile_config.set_profile(profile)
        self._config = new_config
        logger.info(f"配置模式切换：{profile.value}")
        return new_config

    def get_config(self) -> DefaultConfig:
        """获取当前配置"""
        return self._config

    def get_cache_stats(self) -> Dict[str, Any]:
        """获取缓存统计"""
        if self._cache:
            return self._cache.get_stats()
        return {"enabled": False}

    def get_registry_stats(self) -> Dict[str, Any]:
        """获取模型注册表统计"""
        return self._registry.get_stats()


# 全局单例
_knn_engine: Optional[KNNEngine] = None


def get_knn_engine(
    config: Optional[DefaultConfig] = None,
    cache_enabled: bool = True
) -> KNNEngine:
    """获取全局 KNN 引擎实例"""
    global _knn_engine
    if _knn_engine is None:
        _knn_engine = KNNEngine(config=config, cache_enabled=cache_enabled)
    return _knn_engine


def reset_knn_engine():
    """重置全局引擎（用于测试）"""
    global _knn_engine
    _knn_engine = None
