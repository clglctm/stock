"""
KNN 核心预测引擎
=================

统一的 KNN 预测入口，集成 ModelRegistry、FeaturePipeline、PredictionCache，
支持 Performance/Accuracy 模式切换。

核心功能：
- 统一预测接口
- 模式切换（Performance 优先 / Accuracy 优先）
- 自动缓存管理
- 预测结果验证

作者：KNN 增强团队
版本：v1.0
创建时间：2026-04-02
"""

import logging
import time
import hashlib
import numpy as np
from datetime import datetime
from typing import Dict, Any, Optional, List, Literal
from sqlalchemy.orm import Session

# 特征管道
from app.services.knn.feature_pipeline import FeaturePipeline, FeatureCacheConfig
# 预测缓存
from app.services.knn.prediction_cache import PredictionCache, PredictionResult
# 模型注册表
from app.services.knn.model_registry import ModelRegistry, ModelConfig
# KNN 配置
from app.core.knn_config import knn_algorithm_config
# K 值缓存
from app.services.knn.k_value_cache import k_value_cache
# 特征选择器
from app.services.knn.feature_engineering.feature_selector import FeatureSelector

logger = logging.getLogger(__name__)


# ========== 预测模式配置 ==========

class PredictionMode:
    """预测模式定义"""
    PERFORMANCE = "performance"  # 性能优先，快速预测
    ACCURACY = "accuracy"        # 精度优先，最优预测
    BALANCED = "balanced"        # 平衡模式


# 模式配置
MODE_CONFIGS = {
    PredictionMode.PERFORMANCE: {
        "use_feature_selection": True,
        "n_features": 15,                    # 减少特征数量
        "selection_method": "variance",      # 简单方差过滤
        "use_advanced_features": False,      # 关闭高级特征
        "use_dtw": False,                    # 关闭 DTW
        "use_ensemble": False,               # 关闭集成
        "cache_ttl": 3600,                   # 1 小时缓存
        "use_faiss": True,                   # 启用 FAISS 加速
    },
    PredictionMode.ACCURACY: {
        "use_feature_selection": True,
        "n_features": 50,                    # 更多特征
        "selection_method": "hybrid",        # 混合特征选择
        "use_advanced_features": True,       # 启用高级特征
        "use_dtw": True,                     # 启用 DTW
        "use_ensemble": True,                # 启用集成
        "cache_ttl": 1800,                   # 30 分钟缓存
        "use_faiss": False,                  # 不强制 FAISS
    },
    PredictionMode.BALANCED: {
        "use_feature_selection": True,
        "n_features": 30,                    # 中等特征数量
        "selection_method": "correlation",   # 相关性过滤
        "use_advanced_features": True,       # 启用高级特征
        "use_dtw": False,                    # 关闭 DTW
        "use_ensemble": True,                # 启用简化集成
        "cache_ttl": 2400,                   # 40 分钟缓存
        "use_faiss": True,                   # 启用 FAISS
    }
}


class KNNPredictionEngine:
    """KNN 核心预测引擎

    统一管理 KNN 预测的完整流程：
    1. 接收预测请求
    2. 检查缓存
    3. 特征处理
    4. 模型预测
    5. 结果验证
    6. 缓存结果
    """

    def __init__(self):
        """初始化预测引擎"""
        self._feature_pipeline = FeaturePipeline()
        self._prediction_cache = PredictionCache()
        self._model_registry = ModelRegistry()
        self._current_mode = PredictionMode.BALANCED

        logger.info("✅ KNN 预测引擎初始化完成")

    def set_mode(self, mode: Literal["performance", "accuracy", "balanced"]) -> None:
        """
        设置预测模式

        Args:
            mode: 预测模式
                - "performance": 性能优先
                - "accuracy": 精度优先
                - "balanced": 平衡模式
        """
        if mode not in MODE_CONFIGS:
            raise ValueError(f"未知模式：{mode}")
        self._current_mode = mode
        logger.info(f"📊 预测模式切换：{self._current_mode}")

    def get_mode(self) -> str:
        """获取当前预测模式"""
        return self._current_mode

    def get_mode_config(self) -> Dict[str, Any]:
        """获取当前模式的配置"""
        return MODE_CONFIGS[self._current_mode].copy()

    def _make_cache_key(
        self,
        stock_code: str,
        prediction_days: int,
        feature_hash: str
    ) -> str:
        """生成缓存键"""
        return f"{stock_code}_{prediction_days}_{feature_hash}"

    def _compute_feature_hash(self, features: Dict[str, Any]) -> str:
        """计算特征哈希值"""
        # 序列化特征配置
        feature_str = "_".join(f"{k}={v}" for k, v in sorted(features.items()))
        return hashlib.md5(feature_str.encode()).hexdigest()[:12]

    async def predict(
        self,
        stock_code: str,
        stock_name: str,
        prediction_days: int,
        db: Session,
        mode: Optional[str] = None,
        k_value: Optional[int] = None,
        use_cache: bool = True
    ) -> Dict[str, Any]:
        """
        统一预测接口

        Args:
            stock_code: 股票代码
            stock_name: 股票名称
            prediction_days: 预测天数 (1/2/3)
            db: 数据库会话
            mode: 预测模式（可选，覆盖默认模式）
            k_value: KNN 的 K 值（可选，None 表示自动优化）
            use_cache: 是否使用缓存

        Returns:
            预测结果字典
        """
        start_time = time.time()
        current_mode = mode or self._current_mode
        mode_config = MODE_CONFIGS[current_mode]

        logger.info(
            f"🔮 KNN 预测开始：{stock_code}, "
            f"天数={prediction_days}, "
            f"模式={current_mode}, "
            f"K 值={k_value or 'auto'}"
        )

        # ========== 1. 准备特征配置 ==========
        feature_config = {
            "stock_code": stock_code,
            "prediction_days": prediction_days,
            "use_advanced_features": mode_config["use_advanced_features"],
            "n_features": mode_config["n_features"],
            "selection_method": mode_config["selection_method"],
        }
        feature_hash = self._compute_feature_hash(feature_config)

        # ========== 2. 检查预测缓存 ==========
        cache_key = self._make_cache_key(stock_code, prediction_days, feature_hash)

        if use_cache:
            cached_result = self._prediction_cache.get(cache_key)
            if cached_result:
                logger.info(f"✅ 预测缓存命中：{cache_key}")
                return self._format_result(
                    cached_result,
                    stock_code,
                    stock_name,
                    prediction_days,
                    time.time() - start_time,
                    from_cache=True
                )

        # ========== 3. 特征提取和处理 ==========
        try:
            features_df = await self._feature_pipeline.extract_features(
                stock_code=stock_code,
                lookback_days=200 + prediction_days * 100,
                db=db,
                config=FeatureCacheConfig(
                    use_advanced_features=mode_config["use_advanced_features"],
                    use_feature_selection=mode_config["use_feature_selection"],
                    n_features=mode_config["n_features"],
                    selection_method=mode_config["selection_method"],
                )
            )

            if len(features_df) < 50:
                raise ValueError(f"数据不足：{len(features_df)} 天")

            logger.debug(f"特征提取完成：{len(features_df)} 样本，{len(features_df.columns)} 特征")

        except Exception as e:
            logger.error(f"特征提取失败：{e}")
            raise

        # ========== 4. 准备训练数据 ==========
        try:
            # 获取特征列
            feature_cols = [
                col for col in features_df.columns
                if col not in ['trade_date', 'open', 'close', 'high', 'low', 'volume',
                              'turnover', 'target_class', 'target_direction', 'target_return']
            ]

            # 获取最新数据
            latest_price = float(features_df['close'].iloc[-1])
            latest_features_raw = features_df.iloc[-1:][feature_cols].copy()

            # 准备训练数据（减去 prediction_days 行用于预测）
            training_df = features_df[:-prediction_days].dropna().copy()

            if len(training_df) < 150:
                raise ValueError(f"训练数据不足：{len(training_df)} 天")

            X_train = training_df[feature_cols].values
            y_train = training_df['target_class'].values

            # 数据清理
            if not np.isfinite(X_train).all():
                X_train = np.nan_to_num(X_train, nan=0.0, posinf=0.0, neginf=0.0)

            logger.info(f"训练数据准备完成：{len(X_train)} 样本")

        except Exception as e:
            logger.error(f"训练数据准备失败：{e}")
            raise

        # ========== 5. 获取 K 值 ==========
        if k_value is None:
            # 尝试从缓存获取
            k_value = k_value_cache.get_k(stock_code, prediction_days)

            if k_value is None:
                # 优化 K 值
                k_value = self._optimize_k_value(X_train, y_train)
                k_value_cache.set_k(stock_code, prediction_days, k_value)
                logger.debug(f"K 值优化完成：k={k_value}")
            else:
                logger.debug(f"K 值缓存命中：k={k_value}")

        # ========== 6. 模型预测 ==========
        try:
            from sklearn.neighbors import KNeighborsClassifier
            from sklearn.preprocessing import RobustScaler
            import numpy as np

            # 标准化
            scaler = RobustScaler()
            X_train_scaled = scaler.fit_transform(X_train)

            # 特征选择（如果需要）
            if mode_config["use_feature_selection"] and len(feature_cols) > mode_config["n_features"]:
                selector = FeatureSelector(
                    method=mode_config["selection_method"],
                    n_features=mode_config["n_features"],
                    task_type="classification"
                )
                X_train_selected, selected_features = selector.fit_transform(
                    X_train_scaled, y_train, feature_cols
                )
                selected_indices = [feature_cols.index(f) for f in selected_features]
                latest_features_scaled = scaler.transform(latest_features_raw.values)[:, selected_indices]
                feature_cols = selected_features
            else:
                X_train_selected = X_train_scaled
                latest_features_scaled = scaler.transform(latest_features_raw.values)

            # 训练模型
            model = KNeighborsClassifier(n_neighbors=k_value, weights='distance')
            model.fit(X_train_selected, y_train)

            # 预测
            predicted_class = model.predict(latest_features_scaled)[0]

            # 获取概率
            if hasattr(model, 'predict_proba'):
                probabilities = model.predict_proba(latest_features_scaled)[0]
                prob_dict = dict(zip(model.classes_, probabilities))
                confidence = float(max(probabilities))
            else:
                prob_dict = {predicted_class: 1.0}
                confidence = 1.0

            logger.debug(f"模型预测完成：class={predicted_class}, confidence={confidence:.2%}")

        except Exception as e:
            logger.error(f"模型预测失败：{e}")
            raise

        # ========== 7. 计算最终预测值 ==========
        # 类别到变化率的映射
        base_change = 0.02 + 0.015 * prediction_days
        direction_map = {
            'strong_down': -base_change * 2.5,
            'down': -base_change * 1.2,
            'neutral': 0.005 * (prediction_days - 2),
            'up': base_change * 1.2,
            'strong_up': base_change * 2.5
        }

        predicted_change = direction_map.get(predicted_class, 0.0)
        predicted_price = float(latest_price * (1 + predicted_change))

        # 确定方向
        if predicted_change < -0.05:
            predicted_direction = 'strong_down'
        elif predicted_change < -0.015:
            predicted_direction = 'down'
        elif predicted_change < 0.015:
            predicted_direction = 'neutral'
        elif predicted_change < 0.05:
            predicted_direction = 'up'
        else:
            predicted_direction = 'strong_up'

        # ========== 8. 构建预测结果 ==========
        result = PredictionResult(
            stock_code=stock_code,
            prediction_days=prediction_days,
            predicted_direction=predicted_direction,
            predicted_price=predicted_price,
            current_price=latest_price,
            predicted_change_percent=predicted_change * 100,
            confidence_score=confidence,
            direction_probabilities=prob_dict,
            k_value=k_value,
            model_type=current_mode,
            feature_count=len(feature_cols),
            execution_time=time.time() - start_time
        )

        # ========== 9. 缓存结果 ==========
        if use_cache:
            ttl = mode_config["cache_ttl"]
            self._prediction_cache.set(cache_key, result, ttl_seconds=ttl)
            logger.debug(f"预测结果已缓存：TTL={ttl}s")

        # ========== 10. 返回结果 ==========
        return self._format_result(
            result,
            stock_code,
            stock_name,
            prediction_days,
            time.time() - start_time,
            from_cache=False
        )

    def _format_result(
        self,
        result: 'PredictionResult',
        stock_code: str,
        stock_name: str,
        prediction_days: int,
        execution_time: float,
        from_cache: bool
    ) -> Dict[str, Any]:
        """格式化预测结果"""
        return {
            'prediction_id': f"knn_{stock_code}_{int(time.time() * 1000)}",
            'stock_code': stock_code,
            'stock_name': stock_name,
            'prediction_days': prediction_days,
            'prediction_type': 'classification',
            'from_cache': from_cache,

            # 分类结果
            'predicted_direction': result.predicted_direction,
            'direction_probability': result.confidence_score,
            'direction_probabilities': result.direction_probabilities,

            # 价格预测
            'predicted_price': result.predicted_price,
            'predicted_change_percent': result.predicted_change_percent,
            'current_price': result.current_price,
            'confidence_score': result.confidence_score,

            # 模型信息
            'model_type': result.model_type,
            'k_value': result.k_value,
            'feature_count': result.feature_count,

            # 执行信息
            'execution_time': execution_time,
            'timestamp': datetime.now().isoformat()
        }

    def _optimize_k_value(self, X: np.ndarray, y: np.ndarray) -> int:
        """
        优化 K 值

        Args:
            X: 训练特征
            y: 训练目标

        Returns:
            最优 K 值
        """
        from sklearn.neighbors import KNeighborsClassifier
        from sklearn.model_selection import TimeSeriesSplit
        import numpy as np

        best_k = 5
        best_score = 0

        for k in range(3, 15):
            try:
                model = KNeighborsClassifier(n_neighbors=k, weights='distance')
                scores = []
                tscv = TimeSeriesSplit(n_splits=3)

                for train_idx, val_idx in tscv.split(X):
                    X_train, X_val = X[train_idx], X[val_idx]
                    y_train, y_val = y[train_idx], y[val_idx]
                    model.fit(X_train, y_train)
                    score = model.score(X_val, y_val)
                    scores.append(score)

                avg_score = np.mean(scores)
                if avg_score > best_score:
                    best_score = avg_score
                    best_k = k

            except Exception:
                continue

        logger.debug(f"K 值优化完成：best_k={best_k}, best_score={best_score:.3f}")
        return best_k

    def clear_cache(self, stock_code: Optional[str] = None) -> int:
        """
        清除缓存

        Args:
            stock_code: 股票代码（可选，None 表示清除所有）

        Returns:
            清除的缓存条目数
        """
        if stock_code:
            return self._prediction_cache.clear_by_stock(stock_code)
        else:
            return self._prediction_cache.clear_all()

    def get_cache_stats(self) -> Dict[str, Any]:
        """获取缓存统计信息"""
        return self._prediction_cache.get_stats()

    def get_engine_info(self) -> Dict[str, Any]:
        """获取引擎信息"""
        return {
            'version': '1.0',
            'current_mode': self._current_mode,
            'available_modes': list(MODE_CONFIGS.keys()),
            'cache_stats': self.get_cache_stats(),
            'feature_pipeline_info': self._feature_pipeline.get_info(),
            'model_registry_info': self._model_registry.get_info()
        }


# 全局单例实例
knn_prediction_engine = KNNPredictionEngine()
