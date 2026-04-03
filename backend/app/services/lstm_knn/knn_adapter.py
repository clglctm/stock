"""
KNN 适配器：负责将 LSTM 特征接入 KNN 模型
支持 DTW 距离、自适应 K 值和时间衰减权重
"""

from __future__ import annotations

import logging
from typing import Dict, Optional, Tuple, Union

import joblib
import numpy as np
from sklearn.neighbors import KNeighborsRegressor

from app.services.lstm_knn.dtw_distance import DTWKNeighborsRegressor, compute_dtw_distance

logger = logging.getLogger(__name__)

# 【性能优化】导入 FAISS 加速 KNN
try:
    from app.services.knn.faiss_knn_service import FaissKNNRegressor
    FAISS_AVAILABLE = True
    logger.info("FAISS KNN 加速器可用")
except ImportError:
    FAISS_AVAILABLE = False
    logger.warning("FAISS KNN 加速器不可用，将使用 sklearn KNN")


class KNNAdapter:
    """封装 KNN 训练与预测，支持 DTW 距离、自适应 K 值和时间衰减权重"""

    def __init__(self, params: Optional[Dict] = None):
        self.params = params or {}
        self.use_dtw = self.params.get("use_dtw", False)
        self.adaptive_k = self.params.get("adaptive_k", True)  # 默认启用
        self.time_decay = self.params.get("time_decay", True)  # 默认启用
        self.use_confidence_weight = self.params.get("use_confidence_weight", True)  # 新增：置信度加权
        self.sample_indices_ = None  # 用于时间衰减权重
        # 【性能优化】快速 K 值选择模式：跳过密度因子计算，使用经验法则
        self.fast_k_selection = self.params.get("fast_k_selection", False)

    def _select_adaptive_k(
        self,
        features: np.ndarray,
        targets: np.ndarray,
        min_k: int = 5,
        max_k: int = 25,
        use_cross_validation: bool = False,
    ) -> int:
        """
        根据特征空间密度自适应选择 K 值（增强版）

        改进策略：
        1. 增加最小 K 值以减少过拟合
        2. 基于样本量和特征维度的经验法则
        3. 考虑数据分布的不均匀性
        4. 可选：交叉验证选择最优 K 值

        Args:
            features: 特征数组 [n_samples, n_features]
            targets: 目标数组 [n_samples] 或 [n_samples, n_outputs]
            min_k: 最小 K 值
            max_k: 最大 K 值
            use_cross_validation: 是否使用交叉验证选择 K 值

        Returns:
            最优 K 值
        """
        n_samples = len(features)
        n_features = features.shape[1]

        # 小数据集：使用较小的 K 值以避免使用过多不相关样本
        if n_samples < 50:
            k = max(min_k, min(n_samples // 3, min_k + 3))
            logger.debug(f"小数据集 K 值选择：n_samples={n_samples}, k={k}")
            return k

        # 经验法则：K ≈ sqrt(n_samples)，但不超过 n_features
        base_k = int(np.sqrt(n_samples))
        # 防止 K 值过大（导致过拟合），限制为特征数的一半
        max_recommended_k = min(max_k, max(min_k, n_features // 2))

        # 【性能优化】快速 K 值选择模式：完全跳过密度计算和 NearestNeighbors
        if self.fast_k_selection:
            # 快速模式：纯经验法则，不进行任何密度计算
            # 根据样本量微调：小样本保守，大样本激进
            if n_samples < 200:
                k_fast = max(min_k, int(base_k * 0.9))  # 小样本略保守
            elif n_samples < 500:
                k_fast = base_k  # 中等样本使用基准值
            else:
                k_fast = min(base_k + 2, max_recommended_k)  # 大样本略激进
            k = k_fast
            logger.debug(f"快速 K 值选择：n_samples={n_samples}, k={k}")
            return k

        # 方案 1: 基于数据密度的快速调整（默认，完整模式）
        # 【性能优化】仅在非快速模式下执行密度计算
        from sklearn.neighbors import NearestNeighbors

        try:
            nn = NearestNeighbors(n_neighbors=min(5, n_samples - 1))
            nn.fit(features)
            distances, _ = nn.kneighbors(features)

            avg_distances = np.mean(distances[:, 1:], axis=1)  # 排除自身
            median_avg_dist = np.median(avg_distances)
            std_avg_dist = np.std(avg_distances)

            # 如果数据非常稀疏，使用较小 K 值；密集则可以使用较大 K 值
            density_factor = (median_avg_dist - std_avg_dist) / (median_avg_dist + 1e-10)

            if density_factor > 1.2:  # 数据稀疏
                k_density = base_k - 2
            elif density_factor < 0.8:  # 数据密集
                k_density = base_k + 3
            else:  # 正常密度
                k_density = base_k

        except Exception:
            # 降级为简单策略
            k_density = base_k

        # 方案 2: 交叉验证选择最优 K 值（可选，更精确但更慢）
        if use_cross_validation and n_samples >= 100:
            from sklearn.model_selection import cross_val_score

            k_candidates = [
                max(min_k, min(k_density - 2, max_recommended_k)),
                max(min_k, min(k_density, max_recommended_k)),
                max(min_k, min(k_density + 2, max_recommended_k)),
            ]
            # 去重
            k_candidates = sorted(list(set(k_candidates)))

            best_k = k_density
            best_score = float("inf")

            for k in k_candidates:
                if k < min_k or k > max_recommended_k:
                    continue

                try:
                    knn = KNeighborsRegressor(n_neighbors=k, weights="distance")
                    # 使用 5 折交叉验证
                    scores = cross_val_score(
                        knn,
                        features,
                        targets,
                        cv=min(5, n_samples // 20),  # 确保每折至少有 20 个样本
                        scoring="neg_mean_squared_error",
                        n_jobs=-1,  # 使用所有 CPU 核心
                    )
                    mean_score = np.mean(scores)

                    if mean_score < best_score:
                        best_score = mean_score
                        best_k = k

                except Exception as e:
                    logger.warning(f"K 值交叉验证失败 (k={k}): {e}")
                    continue

            k = best_k
            logger.debug(f"交叉验证 K 值选择：k={k}, cv_score={-best_score:.6f}")
        else:
            k = k_density

        # 确保 K 值在合理范围内
        k = max(min_k, min(k, max_recommended_k))

        logger.debug(
            f"自适应 K 值选择：n_samples={n_samples}, n_features={n_features}, k={k}, "
            f"density_factor={(median_avg_dist - std_avg_dist) / (median_avg_dist + 1e-10):.4f}"
        )
        return k

    def _apply_confidence_weighted_distance_vectorized(
        self,
        distances: np.ndarray,
        indices: np.ndarray,
        y_train: np.ndarray,
    ) -> np.ndarray:
        """
        基于邻居一致性应用置信度加权 - 向量化版本

        逻辑：
        1. 计算邻居的预测方向一致性
        2. 如果邻居预测方向一致，增加其权重
        3. 减少异常邻居的影响

        Args:
            distances: 距离数组 [n_samples, k]
            indices: 邻居索引 [n_samples, k]
            y_train: 训练目标值

        Returns:
            加权后的权重 [n_samples, k]
        """
        # 获取邻居的目标值
        if y_train.ndim == 1:
            neighbor_values = y_train[indices]  # (n_samples, k)
        else:
            neighbor_values = y_train[indices]  # (n_samples, k, n_outputs)

        # 计算邻居的方向一致性（向量化）
        neighbor_signs = np.sign(neighbor_values)
        non_zero_mask = neighbor_signs != 0

        # 对每个样本，计算其 k 个邻居中方向一致的比例
        if neighbor_values.ndim == 2:
            # 多维情况：对每个输出维度分别计算
            # 取第一个输出维度作为一致性判断基准
            neighbor_signs_flat = neighbor_signs[:, :, 0] if neighbor_signs.ndim > 2 else neighbor_signs
            non_zero_mask_flat = non_zero_mask[:, :, 0] if non_zero_mask.ndim > 2 else non_zero_mask
        else:
            neighbor_signs_flat = neighbor_signs
            non_zero_mask_flat = non_zero_mask

        # 计算每个样本的一致性比率 - 向量化版本
        n_samples, k = distances.shape

        # 取每个样本第一个非零邻居的符号作为基准
        first_nonzero_idx = np.argmax(non_zero_mask_flat, axis=1)  # (n_samples,)
        batch_indices = np.arange(n_samples)
        first_signs = neighbor_signs_flat[batch_indices, first_nonzero_idx]  # (n_samples,)

        # 计算所有邻居与基准符号的一致性
        sign_agreement = (neighbor_signs_flat == first_signs[:, np.newaxis]).astype(float)

        # 只统计非零邻居的一致性
        non_zero_count = non_zero_mask_flat.sum(axis=1)  # (n_samples,)
        consistency_ratios = np.where(
            non_zero_count > 0,
            (sign_agreement * non_zero_mask_flat).sum(axis=1) / (non_zero_count + 1e-10),
            0.0
        )

        # 一致性越高，距离权重越大
        consistency_boost = 1.0 + 0.5 * consistency_ratios  # (n_samples,)

        # 距离倒数作为基础权重
        distance_weights = 1.0 / (distances + 1e-10)

        # 应用置信度加权：将 boost 广播到每个邻居
        weights = distance_weights * consistency_boost[:, np.newaxis]

        # 归一化
        row_sums = np.sum(weights, axis=1, keepdims=True)
        weights = weights / (row_sums + 1e-10)

        return weights

    def _apply_time_decay_weights_vectorized(
        self,
        distances: np.ndarray,
        indices: np.ndarray,
        sample_indices: np.ndarray,
        decay_factor: float = 0.95,
    ) -> np.ndarray:
        """
        应用时间衰减权重 - 向量化版本
        假设样本索引越大，时间越新
        """
        if self.sample_indices_ is None:
            # 如果没有提供样本索引，假设索引就是时间顺序
            time_weights = np.ones_like(distances)
        else:
            # 计算每个邻居的时间权重（越新权重越大）
            neighbor_indices = sample_indices[indices]  # (n_samples, k)
            max_index = np.max(sample_indices)
            # 归一化索引到 [0, 1]，然后应用指数衰减
            normalized_indices = neighbor_indices / (max_index + 1e-10)
            time_weights = decay_factor ** (1 - normalized_indices)

        # 结合距离权重和时间权重
        distance_weights = 1.0 / (distances + 1e-10)
        combined_weights = distance_weights * time_weights
        return combined_weights / np.sum(combined_weights, axis=1, keepdims=True)

    def _apply_confidence_weighted_distance(
        self,
        distances: np.ndarray,
        indices: np.ndarray,
        y_train: np.ndarray,
    ) -> np.ndarray:
        """
        基于邻居一致性应用置信度加权（保留向后兼容）
        """
        return self._apply_confidence_weighted_distance_vectorized(distances, indices, y_train)

    def _apply_time_decay_weights(
        self,
        distances: np.ndarray,
        indices: np.ndarray,
        sample_indices: np.ndarray,
        decay_factor: float = 0.95,
    ) -> np.ndarray:
        """
        应用时间衰减权重（保留向后兼容）
        """
        return self._apply_time_decay_weights_vectorized(distances, indices, sample_indices, decay_factor)

    def train(
        self,
        features: np.ndarray,
        targets: np.ndarray,
        weights: Optional[str] = None,
        sample_indices: Optional[np.ndarray] = None,
    ) -> Tuple[Union[KNeighborsRegressor, DTWKNeighborsRegressor], Dict[str, float]]:
        """
        训练 KNN 并返回模型与简单指标

        Args:
            features: 特征数组
            targets: 目标数组
            weights: 权重类型（向后兼容）
            sample_indices: 样本索引，用于时间衰减权重
        """
        # 保存样本索引用于时间衰减
        if sample_indices is not None:
            self.sample_indices_ = sample_indices
        elif self.time_decay:
            # 如果没有提供，假设索引就是时间顺序
            self.sample_indices_ = np.arange(len(features))

        # 自适应 K 值选择
        if self.adaptive_k:
            n_neighbors = self._select_adaptive_k(
                features,
                targets,
                use_cross_validation=self.params.get("use_cross_validation", False)
            )
            logger.debug(f"自适应 K 值选择：{n_neighbors}")
        else:
            n_neighbors = self.params.get("n_neighbors", 7)

        # 选择模型类型
        if self.use_dtw:
            dtw_window = self.params.get("dtw_window")
            model = DTWKNeighborsRegressor(
                n_neighbors=n_neighbors, dtw_window=dtw_window
            )
            logger.debug("使用 DTW 距离的 KNN 模型")
        elif FAISS_AVAILABLE and self.params.get("use_faiss", True):
            # 【性能优化】使用 FAISS 加速 KNN，提速 10-50 倍
            metric = self.params.get("metric", "l2")
            model = FaissKNNRegressor(
                n_neighbors=n_neighbors,
                metric=metric if metric in ['l2', 'ip', 'cosine'] else 'l2',
                use_gpu=self.params.get("use_gpu", False)
            )
            logger.debug(f"使用 FAISS 加速 KNN 模型，metric={metric}")
        else:
            metric = self.params.get("metric", "minkowski")
            weights_param = weights or self.params.get("weights", "distance")
            model = KNeighborsRegressor(
                n_neighbors=n_neighbors, metric=metric, weights=weights_param
            )
            logger.debug(f"使用标准 KNN 模型，metric={metric}")

        model.fit(features, targets)

        # 【性能优化】跳过训练集预测误差计算
        # 原因：1) 训练误差只是参考指标，不影响最终预测
        #       2) KNN 训练误差天然低（用自身预测自身），参考价值有限
        #       3) _predict_with_enhanced_weights 是 O(n²) 操作，耗时占总训练时间 40-50%
        # 注意：这里只返回空指标字典，留到实际预测时再计算
        metrics = {"rmse": 0.0, "mae": 0.0, "direction_accuracy": None}
        logger.debug("KNN 训练完成（跳过训练误差计算以优化性能）")
        return model, metrics

    def _predict_with_enhanced_weights(
        self,
        model: Union[KNeighborsRegressor, DTWKNeighborsRegressor],
        X: np.ndarray,
        y_train: np.ndarray,
        use_confidence: bool = True,
    ) -> np.ndarray:
        """使用增强权重进行预测 - 简化版（配置已禁用时间衰减和置信度加权）"""
        # ========== 向量化优化核心 ============
        # 一次性获取所有样本的邻居
        # distances: (n_samples, k), indices: (n_samples, k)
        distances, indices = model.kneighbors(X)

        # 获取邻居的目标值：(n_samples, k)
        neighbor_values = y_train[indices]

        # 距离加权：1/d，防止除零加 epsilon
        weights = 1.0 / (distances + 1e-10)  # (n_samples, k)

        # 归一化权重：每行和为 1
        weights = weights / np.sum(weights, axis=1, keepdims=True)  # (n_samples, k)

        # 加权平均预测
        if neighbor_values.ndim == 2:
            predictions = np.sum(weights * neighbor_values, axis=1)
        else:
            predictions = np.sum(weights * neighbor_values, axis=1)

        return predictions

    def _predict_with_time_decay(
        self,
        model: Union[KNeighborsRegressor, DTWKNeighborsRegressor],
        X: np.ndarray,
        y_train: np.ndarray,
    ) -> np.ndarray:
        """使用时间衰减权重进行预测（保留向后兼容）"""
        return self._predict_with_enhanced_weights(model, X, y_train, use_confidence=False)

    @staticmethod
    def save(model: KNeighborsRegressor, path: str) -> None:
        joblib.dump(model, path)

    @staticmethod
    def load(path: str) -> KNeighborsRegressor:
        return joblib.load(path)

