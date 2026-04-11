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
from app.services.knn_new.algorithms.adaptive_knn import AdaptiveKNN, AdaptiveKNNConfig
from app.services.knn_new.algorithms.time_decay_knn import TimeDecayKNN, TimeDecayConfig
from app.services.knn_new.algorithms.quality_knn import QualityKNN, QualityKNNConfig
from app.services.knn_new.algorithms.cosine_knn import (
    CosineKNN,
    CosineKNNConfig,
    HybridCosineEuclideanKNN,
)
from app.services.knn_new.sample_processor import SampleProcessor, SampleProcessorConfig, SampleProcessorResult

logger = logging.getLogger(__name__)


class PredictionStatus(Enum):
    """预测状态"""
    SUCCESS = "success"
    ERROR = "error"
    SKIPPED = "skipped"
    CACHE_HIT = "cache_hit"


class DistanceMetricType(Enum):
    """距离度量类型（Phase 3）"""
    EUCLIDEAN = "euclidean"           # 欧氏距离
    MAHALANOBIS = "mahalanobis"       # 马氏距离
    COSINE = "cosine"                 # 余弦相似度
    HYBRID = "hybrid"                 # 混合距离（余弦 + 欧氏）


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

    # Phase 2 优化选项
    use_adaptive_k: bool = False           # 使用自适应 K 值
    use_time_decay: bool = False           # 使用时间衰减加权
    use_quality_filter: bool = False       # 使用样本质量筛选

    # Phase 2 高级参数
    adaptive_k_config: Optional[AdaptiveKNNConfig] = None
    time_decay_config: Optional[TimeDecayConfig] = None
    quality_config: Optional[QualityKNNConfig] = None

    # Phase 2 样本数据（用于时间衰减）
    sample_dates: Optional[List[datetime]] = None  # 样本日期列表
    current_date: Optional[datetime] = None        # 当前日期

    # Phase 3 距离度量选项
    distance_metric: DistanceMetricType = DistanceMetricType.EUCLIDEAN
    hybrid_weight: float = 0.5  # 混合距离权重（余弦相似度权重）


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

    # Phase 2 优化信息
    phase2_optimization: Optional[Dict[str, Any]] = field(default_factory=dict)

    # Phase 3 距离度量信息
    distance_metric: str = "euclidean"
    distance_metric_info: Optional[Dict[str, Any]] = field(default_factory=dict)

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
            "phase2_optimization": self.phase2_optimization,
            "distance_metric": self.distance_metric,
            "distance_metric_info": self.distance_metric_info,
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

        def cosine_factory(**kwargs):
            config = CosineKNNConfig(
                n_neighbors=self._config.knn.n_neighbors,
                use_normalized=True,
            )
            return CosineKNN(config)

        def hybrid_factory(**kwargs):
            config = CosineKNNConfig(
                n_neighbors=self._config.knn.n_neighbors,
                use_hybrid=True,
                hybrid_weight=self._config.knn.get('hybrid_weight', 0.5) if hasattr(self._config.knn, 'get') else 0.5,
            )
            return HybridCosineEuclideanKNN(config)

        self._registry.register_factory(ModelType.BASE_KNN, base_factory)
        self._registry.register_factory(ModelType.FAISS_KNN, faiss_factory)
        self._registry.register_factory(ModelType.MAHALANOBIS_KNN, mahal_factory)
        self._registry.register_factory(ModelType.LIGHTWEIGHT_KNN, lightweight_factory)
        self._registry.register_factory(ModelType.COSINE_KNN, cosine_factory)
        self._registry.register_factory(ModelType.HYBRID_KNN, hybrid_factory)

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

        # 2. 应用 Phase 2 优化（如果启用）
        optimization_info = {}
        if request.use_adaptive_k or request.use_time_decay or request.use_quality_filter:
            X_train, y_train, optimization_info = self._apply_phase2_optimizations(
                X_train, y_train, request,
                sample_dates=request.sample_dates,
                current_date=request.current_date
            )

        # 3. 创建/获取模型
        model_id = f"knn_{request.stock_code}_{request.model_type.value}"
        model = self._get_or_create_model(request, model_id)

        # 4. 训练模型
        try:
            model.fit(X_train, y_train, feature_names)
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

            predicted_price = float(current_price) * (1 + predicted_change)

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

        # Phase 3 距离度量信息
        distance_metric_info = {
            "metric_type": request.distance_metric.value,
            "hybrid_weight": request.hybrid_weight if request.distance_metric == DistanceMetricType.HYBRID else None,
        }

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
            phase2_optimization=optimization_info if optimization_info else None,
            distance_metric=request.distance_metric.value,
            distance_metric_info=distance_metric_info,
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

    def _apply_phase2_optimizations(
        self,
        X_train: np.ndarray,
        y_train: np.ndarray,
        request: PredictionRequest,
        sample_dates: Optional[List[datetime]] = None,
        current_date: Optional[datetime] = None
    ) -> Tuple[np.ndarray, np.ndarray, Dict[str, Any]]:
        """
        应用 Phase 2 样本选择优化（使用 SampleProcessor 统一处理）

        Args:
            X_train: 原始训练特征
            y_train: 原始训练标签
            request: 预测请求（包含优化选项）
            sample_dates: 样本日期列表（用于时间衰减）
            current_date: 当前日期

        Returns:
            (X_optimized, y_optimized, optimization_info) 元组
        """
        # 如果未启用任何 Phase 2 优化，直接返回
        if not (request.use_adaptive_k or request.use_time_decay or request.use_quality_filter):
            return X_train, y_train, {}

        optimization_info = {
            "original_samples": len(X_train),
            "sample_processor_applied": False,
        }

        try:
            # 构建 SampleProcessorConfig
            processor_config = SampleProcessorConfig(
                use_adaptive_k=request.use_adaptive_k,
                use_time_decay=request.use_time_decay,
                use_quality_filter=request.use_quality_filter,
                # 使用自定义参数或默认值
                k_min=request.adaptive_k_config.k_min if request.adaptive_k_config else 5,
                k_max=request.adaptive_k_config.k_max if request.adaptive_k_config else 30,
                decay_factor=request.time_decay_config.decay_factor if request.time_decay_config else 0.95,
                quality_threshold=request.quality_config.threshold if request.quality_config else 0.7,
            )

            # 创建 SampleProcessor 实例
            processor = SampleProcessor(config=processor_config)

            # 执行样本处理
            result: SampleProcessorResult = processor.process(
                X=X_train,
                y=y_train,
                sample_dates=sample_dates,
                stock_code=request.stock_code,
                current_date=current_date or datetime.now()
            )

            # 更新优化信息
            optimization_info["sample_processor_applied"] = True
            optimization_info["processed_samples"] = result.processed_n_samples
            optimization_info["selected_k"] = result.selected_k
            optimization_info["elbow_k"] = result.elbow_k
            optimization_info["density_k"] = result.density_k
            optimization_info["quality_score"] = result.quality_score
            optimization_info["retained_ratio"] = result.retained_ratio
            optimization_info["time_weight_mean"] = result.time_weight_mean
            optimization_info["execution_time_ms"] = result.execution_time_ms
            optimization_info["steps_applied"] = result.steps_applied

            # 更新 KNN 配置的 K 值（如果使用了自适应 K）
            if request.use_adaptive_k and result.selected_k:
                self._config.knn.n_neighbors = result.selected_k

            logger.info(
                f"SampleProcessor 处理：{result.original_n_samples} → {result.processed_n_samples}, "
                f"selected_k={result.selected_k}, "
                f"steps={result.steps_applied}"
            )

            return result.X_processed, result.y_processed, optimization_info

        except Exception as e:
            logger.error(f"SampleProcessor 处理失败：{e}，使用原始数据")
            optimization_info["error"] = str(e)
            return X_train, y_train, optimization_info

    def predict_with_adaptive_k(
        self,
        request: PredictionRequest,
        X_train: np.ndarray,
        y_train: np.ndarray,
        current_price: float,
        feature_names: Optional[List[str]] = None
    ) -> PredictionResult:
        """
        使用自适应 K 值的预测（便捷方法）

        Args:
            request: 预测请求
            X_train: 训练特征
            y_train: 训练目标
            current_price: 当前价格
            feature_names: 特征名称列表

        Returns:
            预测结果
        """
        request.use_adaptive_k = True
        return self.predict(request, X_train, y_train, current_price, feature_names)

    def predict_with_time_decay(
        self,
        request: PredictionRequest,
        X_train: np.ndarray,
        y_train: np.ndarray,
        sample_dates: List[datetime],
        current_price: float,
        feature_names: Optional[List[str]] = None,
        current_date: Optional[datetime] = None
    ) -> PredictionResult:
        """
        使用时间衰减加权的预测（便捷方法）

        Args:
            request: 预测请求
            X_train: 训练特征
            y_train: 训练目标
            sample_dates: 样本日期列表
            current_price: 当前价格
            feature_names: 特征名称列表
            current_date: 当前日期

        Returns:
            预测结果
        """
        request.use_time_decay = True
        request.sample_dates = sample_dates
        request.current_date = current_date
        return self.predict(request, X_train, y_train, current_price, feature_names)

    def predict_with_quality_filter(
        self,
        request: PredictionRequest,
        X_train: np.ndarray,
        y_train: np.ndarray,
        current_price: float,
        feature_names: Optional[List[str]] = None
    ) -> PredictionResult:
        """
        使用样本质量筛选的预测（便捷方法）

        Args:
            request: 预测请求
            X_train: 训练特征
            y_train: 训练目标
            current_price: 当前价格
            feature_names: 特征名称列表

        Returns:
            预测结果
        """
        request.use_quality_filter = True
        return self.predict(request, X_train, y_train, current_price, feature_names)

    def predict_with_all_optimizations(
        self,
        request: PredictionRequest,
        X_train: np.ndarray,
        y_train: np.ndarray,
        sample_dates: Optional[List[datetime]] = None,
        current_price: float = 0.0,
        feature_names: Optional[List[str]] = None,
        current_date: Optional[datetime] = None
    ) -> PredictionResult:
        """
        使用全部 Phase 2 优化的预测（便捷方法）

        Args:
            request: 预测请求
            X_train: 训练特征
            y_train: 训练目标
            sample_dates: 样本日期列表（用于时间衰减）
            current_price: 当前价格
            feature_names: 特征名称列表
            current_date: 当前日期

        Returns:
            预测结果
        """
        request.use_adaptive_k = True
        request.use_time_decay = True
        request.use_quality_filter = True
        request.sample_dates = sample_dates
        request.current_date = current_date
        return self.predict(request, X_train, y_train, current_price, feature_names)

    # ==================== Phase 3 距离度量便捷方法 ====================

    def predict_with_cosine(
        self,
        request: PredictionRequest,
        X_train: np.ndarray,
        y_train: np.ndarray,
        current_price: float,
        feature_names: Optional[List[str]] = None
    ) -> PredictionResult:
        """
        使用余弦相似度的预测（便捷方法）

        Args:
            request: 预测请求
            X_train: 训练特征
            y_train: 训练目标
            current_price: 当前价格
            feature_names: 特征名称列表

        Returns:
            预测结果
        """
        request.distance_metric = DistanceMetricType.COSINE
        request.model_type = ModelType.COSINE_KNN
        return self.predict(request, X_train, y_train, current_price, feature_names)

    def predict_with_hybrid(
        self,
        request: PredictionRequest,
        X_train: np.ndarray,
        y_train: np.ndarray,
        current_price: float,
        feature_names: Optional[List[str]] = None,
        hybrid_weight: float = 0.5
    ) -> PredictionResult:
        """
        使用混合距离的预测（便捷方法）

        Args:
            request: 预测请求
            X_train: 训练特征
            y_train: 训练目标
            current_price: 当前价格
            feature_names: 特征名称列表
            hybrid_weight: 混合权重（余弦相似度权重，0-1 之间）

        Returns:
            预测结果
        """
        request.distance_metric = DistanceMetricType.HYBRID
        request.model_type = ModelType.HYBRID_KNN
        request.hybrid_weight = hybrid_weight
        return self.predict(request, X_train, y_train, current_price, feature_names)

    def predict_with_mahalanobis(
        self,
        request: PredictionRequest,
        X_train: np.ndarray,
        y_train: np.ndarray,
        current_price: float,
        feature_names: Optional[List[str]] = None
    ) -> PredictionResult:
        """
        使用马氏距离的预测（便捷方法）

        Args:
            request: 预测请求
            X_train: 训练特征
            y_train: 训练目标
            current_price: 当前价格
            feature_names: 特征名称列表

        Returns:
            预测结果
        """
        request.distance_metric = DistanceMetricType.MAHALANOBIS
        request.model_type = ModelType.MAHALANOBIS_KNN
        return self.predict(request, X_train, y_train, current_price, feature_names)

    def predict_with_full_optimization(
        self,
        request: PredictionRequest,
        X_train: np.ndarray,
        y_train: np.ndarray,
        sample_dates: Optional[List[datetime]] = None,
        current_price: float = 0.0,
        feature_names: Optional[List[str]] = None,
        current_date: Optional[datetime] = None,
        distance_metric: DistanceMetricType = DistanceMetricType.COSINE,
        hybrid_weight: float = 0.5
    ) -> PredictionResult:
        """
        使用全部 Phase 2 + Phase 3 优化的预测（便捷方法）

        Args:
            request: 预测请求
            X_train: 训练特征
            y_train: 训练目标
            sample_dates: 样本日期列表（用于时间衰减）
            current_price: 当前价格
            feature_names: 特征名称列表
            current_date: 当前日期
            distance_metric: 距离度量类型
            hybrid_weight: 混合权重（如果使用混合距离）

        Returns:
            预测结果
        """
        # Phase 2 优化
        request.use_adaptive_k = True
        request.use_time_decay = True
        request.use_quality_filter = True
        request.sample_dates = sample_dates
        request.current_date = current_date

        # Phase 3 距离度量
        request.distance_metric = distance_metric
        request.hybrid_weight = hybrid_weight

        # 根据距离度量选择模型类型
        if distance_metric == DistanceMetricType.HYBRID:
            request.model_type = ModelType.HYBRID_KNN
        elif distance_metric == DistanceMetricType.COSINE:
            request.model_type = ModelType.COSINE_KNN
        elif distance_metric == DistanceMetricType.MAHALANOBIS:
            request.model_type = ModelType.MAHALANOBIS_KNN
        else:
            request.model_type = ModelType.BASE_KNN

        return self.predict(request, X_train, y_train, current_price, feature_names)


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
