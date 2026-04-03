"""
集成模型辅助函数
===============

替代已删除的ensemble.model_factory模块的功能

性能优化（v2.0）：
- RF: n_estimators从100减少到50，max_depth从10减少到8
- XGB: n_estimators从100减少到50，max_depth从6减少到4
- 启用子采样加速（subsample=0.8, colsample_bytree=0.8）
"""

import logging
from sklearn.neighbors import KNeighborsRegressor, KNeighborsClassifier
from sklearn.ensemble import RandomForestRegressor
from xgboost import XGBRegressor

# 尝试导入Faiss KNN
try:
    from app.services.knn.faiss_knn_service import FaissKNNRegressor
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False

logger = logging.getLogger(__name__)


def get_default_ensemble_config(simplified=False, use_faiss=False):
    """
    返回默认的集成配置（性能优化版本，支持Faiss）

    Args:
        simplified: 是否使用简化模式（仅KNN回归 + RandomForest）
        use_faiss: 是否使用Faiss加速KNN

    Returns:
        默认集成配置字典（包含模型超参数，不是模型实例）
    """
    # 尝试从性能配置读取参数
    try:
        from app.core.performance_config import performance_config
        rf_params = performance_config.get_model_params().get('random_forest', {})
        xgb_params = performance_config.get_model_params().get('xgboost', {})
        faiss_config = {
            'metric': performance_config.faiss_metric,
            'use_gpu': performance_config.faiss_use_gpu
        }

        # 基础配置
        knn_config = {'n_neighbors': 15, 'weights': 'distance'}
        rf_base_config = {
            'n_estimators': rf_params.get('n_estimators', 50),
            'max_depth': rf_params.get('max_depth', 8),
            'random_state': 42,
            'n_jobs': -1
        }
        xgb_base_config = {
            'n_estimators': xgb_params.get('n_estimators', 50),
            'max_depth': xgb_params.get('max_depth', 4),
            'learning_rate': 0.1,
            'random_state': 42,
            'verbosity': 0,
            'subsample': xgb_params.get('subsample', 0.8),
            'colsample_bytree': xgb_params.get('colsample_bytree', 0.8),
            'n_jobs': -1
        }

        if use_faiss and FAISS_AVAILABLE:
            # 使用Faiss加速
            logger.info("使用Faiss加速KNN配置")
            config = {
                'knn_regressor': knn_config,
                'random_forest': rf_base_config,
                'use_faiss': True,
                'faiss': faiss_config
            }
        else:
            # 使用sklearn KNN
            config = {
                'knn_regressor': knn_config,
                'random_forest': rf_base_config,
                'use_faiss': False
            }

        if simplified:
            # 简化模式：仅KNN回归 + RandomForest（移除XGBoost）
            logger.info("使用简化集成配置（仅KNN + RandomForest）")
            # 不包含 xgboost
        else:
            # 完整模式：添加XGBoost配置
            config['xgboost'] = xgb_base_config

        return config
    except Exception:
        # 降级为优化后的硬编码参数
        knn_config = {'n_neighbors': 15, 'weights': 'distance'}
        rf_base_config = {'n_estimators': 50, 'max_depth': 8, 'random_state': 42, 'n_jobs': -1}
        xgb_base_config = {'n_estimators': 50, 'max_depth': 4, 'learning_rate': 0.1, 'random_state': 42, 'verbosity': 0,
                        'subsample': 0.8, 'colsample_bytree': 0.8, 'n_jobs': -1}
        faiss_config = {'metric': 'l2', 'use_gpu': False}

        config = {
            'knn_regressor': knn_config,
            'random_forest': rf_base_config,
            'use_faiss': use_faiss
        }

        if use_faiss:
            config['faiss'] = faiss_config

        if not simplified:
            config['xgboost'] = xgb_base_config

        return config


def create_ensemble_models(k_value: int, config: dict) -> dict:
    """
    创建集成模型（支持简化模式和Faiss加速）

    Args:
        k_value: KNN的K值
        config: 配置字典

    Returns:
        模型字典，包含knn_classifier, knn_regressor, random_forest, xgboost（可选）
    """
    knn_config = config.get('knn_regressor', {'n_neighbors': k_value, 'weights': 'distance'})
    rf_config = config.get('random_forest', {'n_estimators': 50, 'max_depth': 8, 'random_state': 42, 'n_jobs': -1})

    # 检查是否使用Faiss KNN
    use_faiss = config.get('use_faiss', False)

    if use_faiss and FAISS_AVAILABLE:
        # 使用Faiss KNN
        faiss_config = config.get('faiss', {'metric': 'l2', 'use_gpu': False})
        logger.info("使用Faiss加速的KNN回归器")
        knn_regressor = FaissKNNRegressor(
            n_neighbors=knn_config.get('n_neighbors', k_value),
            metric=faiss_config.get('metric', 'l2'),
            use_gpu=faiss_config.get('use_gpu', False)
        )
    else:
        # 使用sklearn KNN
        if use_faiss and not FAISS_AVAILABLE:
            logger.warning("Faiss不可用，降级为sklearn KNN")
        knn_regressor = KNeighborsRegressor(
            n_neighbors=knn_config.get('n_neighbors', k_value),
            weights=knn_config.get('weights', 'distance')
        )

    models = {
        'knn_classifier': KNeighborsClassifier(n_neighbors=k_value, weights='distance'),
        'knn_regressor': knn_regressor,
        'random_forest': RandomForestRegressor(
            n_estimators=rf_config.get('n_estimators', 50),
            max_depth=rf_config.get('max_depth', 8),
            random_state=rf_config.get('random_state', 42),
            n_jobs=rf_config.get('n_jobs', -1)
        )
    }

    # 简化模式：不创建XGBoost模型
    if 'xgboost' in config:
        xgb_config = config.get('xgboost', {'n_estimators': 50, 'max_depth': 4, 'learning_rate': 0.1, 'random_state': 42})
        models['xgboost'] = XGBRegressor(
            n_estimators=xgb_config.get('n_estimators', 50),
            max_depth=xgb_config.get('max_depth', 4),
            learning_rate=xgb_config.get('learning_rate', 0.1),
            random_state=xgb_config.get('random_state', 42),
            verbosity=0,
            subsample=xgb_config.get('subsample', 0.8),
            colsample_bytree=xgb_config.get('colsample_bytree', 0.8),
            n_jobs=xgb_config.get('n_jobs', -1)
        )

    simplified = 'xgboost' not in config
    faiss_enabled = use_faiss and FAISS_AVAILABLE
    logger.info(f"创建集成模型: 简化模式={simplified}, Faiss={faiss_enabled}, 包含模型={list(models.keys())}")

    return models


class EnsembleRegressor:
    """集成回归器（支持简化模式）"""

    # 预定义权重配置
    FULL_MODE_WEIGHTS = {'knn': 0.40, 'random_forest': 0.30, 'xgboost': 0.30}
    SIMPLIFIED_MODE_WEIGHTS = {'knn': 0.60, 'random_forest': 0.40}  # 简化模式专用权重

    def __init__(self, regression_models: dict, weights: dict, auto_optimize: bool = False):
        self.regression_models = regression_models
        self.auto_optimize = auto_optimize

        # 检测是否是简化模式（没有 XGBoost）
        available_models = set(regression_models.keys())
        has_xgboost = 'xgboost' in available_models

        # 智能权重选择：
        # 1. 如果用户提供了自定义权重，优先使用
        # 2. 否则根据模式（完整/简化）使用预定义权重
        if weights and len(weights) == len(available_models):
            # 用户提供的权重与可用模型匹配，使用用户权重
            self.weights = {k: v for k, v in weights.items() if k in available_models}
            # 归一化确保权重和为1
            total_weight = sum(self.weights.values())
            if total_weight > 0:
                self.weights = {k: v / total_weight for k, v in self.weights.items()}
        elif has_xgboost:
            # 完整模式：使用完整模式权重
            self.weights = {k: v for k, v in self.FULL_MODE_WEIGHTS.items() if k in available_models}
            logger.info(f"使用完整模式权重: {self.weights}")
        else:
            # 简化模式：使用简化模式专用权重，保持 KNN 主导
            self.weights = {k: v for k, v in self.SIMPLIFIED_MODE_WEIGHTS.items() if k in available_models}
            # 如果有其他模型（非KNN/RF），添加到权重中
            other_models = available_models - {'knn', 'random_forest'}
            if other_models:
                # 将其他模型的权重设为较小值，并重新归一化
                other_weight = 0.1  # 其他模型总共占10%
                main_weight = 0.9   # KNN+RF总共占90%
                # 重新计算主模型权重比例
                main_total = sum(self.weights.values())
                if main_total > 0:
                    self.weights = {k: v / main_total * main_weight for k, v in self.weights.items()}
                # 添加其他模型权重
                other_weight_per_model = other_weight / len(other_models)
                for model in other_models:
                    self.weights[model] = other_weight_per_model
            logger.info(f"使用简化模式权重: {self.weights}")

    def fit(self, X, y):
        """训练所有回归模型"""
        import numpy as np
        for name, model in self.regression_models.items():
            try:
                model.fit(X, y)
                logger.info(f"  {name} 训练完成")
            except Exception as e:
                logger.warning(f"  {name} 训练失败: {e}")

    def predict_with_contributions(self, X) -> dict:
        """
        使用集成模型预测，并返回各模型贡献

        Args:
            X: 特征数据

        Returns:
            预测结果字典
        """
        import numpy as np

        # 获取各模型预测
        predictions = {}
        for name, model in self.regression_models.items():
            try:
                pred = model.predict(X)
                # 转换numpy类型为Python类型
                pred_value = float(pred[0]) if len(pred) == 1 else float(pred)
                predictions[name] = pred_value
            except Exception as e:
                logger.warning(f"{name} 预测失败: {e}")
                predictions[name] = 0.0

        # 使用权重加权平均
        final_prediction = sum(predictions[name] * self.weights.get(name, 0) for name in predictions)

        return {
            'final_prediction': float(final_prediction),
            'individual_predictions': {name: float(pred) if isinstance(pred, (np.floating, np.integer)) else pred for name, pred in predictions.items()},
            'model_performance': {name: 1.0 for name in predictions},
            'model_weights': self.weights.copy(),
            'uncertainty': float(np.std(list(predictions.values()))) if predictions else 0.1
        }
