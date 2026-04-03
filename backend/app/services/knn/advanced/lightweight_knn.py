"""
LightweightKNN - CPU 优化轻量级 KNN 实现
========================================

专为 CPU 环境优化的轻量级 KNN 算法，通过多种技术手段实现高效预测：
- Ball Tree/KD Tree 加速搜索
- 特征降维（PCA）
- 量化压缩（可选）
- 多线程并行预测
- 内存优化

性能目标：
- 单股预测 < 100ms (CPU)
- 比标准 sklearn KNN 快 5-10 倍
- 内存占用减少 50%+

作者：KNN 优化团队
版本：v1.0
创建时间：2026-04-02
"""

import numpy as np
import logging
from typing import Optional, Tuple, Literal, Dict, Any
from sklearn.neighbors import KNeighborsRegressor, BallTree, KDTree
from sklearn.preprocessing import StandardScaler, RobustScaler
from sklearn.decomposition import IncrementalPCA
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.utils.validation import check_X_y, check_array
import multiprocessing
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import time

logger = logging.getLogger(__name__)


class LightweightKNN(BaseEstimator, RegressorMixin):
    """CPU 优化的轻量级 KNN 回归器"""

    def __init__(
        self,
        n_neighbors: int = 15,
        algorithm: Literal['auto', 'ball_tree', 'kd_tree', 'brute'] = 'ball_tree',
        leaf_size: int = 30,
        metric: str = 'euclidean',
        use_pca: bool = True,
        pca_components: Optional[int] = None,
        pca_variance_threshold: float = 0.95,
        use_quantization: bool = False,
        quantization_bits: int = 8,
        n_jobs: int = -1,
        batch_size: int = 100
    ):
        """
        初始化轻量级 KNN

        Args:
            n_neighbors: 邻居数量
            algorithm: 搜索算法
                - 'ball_tree': Ball 树（高维数据推荐）
                - 'kd_tree': KD 树（低维数据推荐）
                - 'brute': 暴力搜索（小数据集）
                - 'auto': 自动选择
            leaf_size: 树叶子节点大小
            metric: 距离度量
            use_pca: 是否使用 PCA 降维
            pca_components: PCA 降维后的维度（None 表示自动）
            pca_variance_threshold: PCA 保留方差比例
            use_quantization: 是否使用量化压缩
            quantization_bits: 量化位数（4/8/16）
            n_jobs: 并行线程数（-1 表示所有 CPU）
            batch_size: 批量预测大小
        """
        self.n_neighbors = n_neighbors
        self.algorithm = algorithm
        self.leaf_size = leaf_size
        self.metric = metric
        self.use_pca = use_pca
        self.pca_components = pca_components
        self.pca_variance_threshold = pca_variance_threshold
        self.use_quantization = use_quantization
        self.quantization_bits = quantization_bits
        self.n_jobs = n_jobs
        self.batch_size = batch_size

        # 模型组件
        self.model: Optional[KNeighborsRegressor] = None
        self.scaler: Optional[StandardScaler] = None
        self.pca: Optional[IncrementalPCA] = None
        self.tree: Optional[BallTree] = None

        # 量化参数
        self._quant_min: Optional[float] = None
        self._quant_max: Optional[float] = None
        self._quant_scale: Optional[float] = None

        # 训练数据引用
        self.X_train_ = None
        self.y_train_ = None

        # 性能统计
        self.training_time_ = 0.0
        self.prediction_time_ = 0.0
        self.compression_ratio_ = 1.0

        logger.debug(f"LightweightKNN 初始化：k={n_neighbors}, algo={algorithm}, pca={use_pca}, "
                    f"quant={quantization_bits}bit, n_jobs={n_jobs}")

    def _select_best_algorithm(self, n_samples: int, n_features: int) -> str:
        """根据数据维度选择最佳算法"""
        if n_features > 20:
            # 高维数据：Ball Tree 表现更好
            return 'ball_tree'
        elif n_features > 10:
            # 中等维度：KD Tree
            return 'kd_tree'
        elif n_samples < 1000:
            # 小数据集：暴力搜索
            return 'brute'
        else:
            return 'ball_tree'

    def _quantize_data(self, X: np.ndarray) -> np.ndarray:
        """量化压缩数据"""
        if not self.use_quantization:
            return X

        if self._quant_min is None:
            # 首次量化：计算范围
            self._quant_min = X.min()
            self._quant_max = X.max()
            self._quant_scale = (2 ** self.quantization_bits - 1) / (self._quant_max - self._quant_min + 1e-10)

        # 量化到整数范围
        X_quantized = np.round((X - self._quant_min) * self._quant_scale).astype(np.uint8 if self.quantization_bits == 8 else np.uint16)
        return X_quantized

    def _dequantize_data(self, X_quantized: np.ndarray) -> np.ndarray:
        """反量化数据"""
        if not self.use_quantization or self._quant_min is None:
            return X_quantized

        # 反量化到原始范围
        X_dequantized = X_quantized / self._quant_scale + self._quant_min
        return X_dequantized

    def fit(self, X: np.ndarray, y: np.ndarray) -> 'LightweightKNN':
        """
        训练轻量级 KNN

        Args:
            X: 训练特征 (n_samples, n_features)
            y: 训练目标 (n_samples,)

        Returns:
            self
        """
        start_time = time.time()
        logger.info(f"开始训练 LightweightKNN: 数据形状={X.shape}")

        try:
            X, y = check_X_y(X, y, dtype=np.float32)  # 使用 float32 节省内存
            n_samples, n_features = X.shape

            # 1. 标准化
            self.scaler = RobustScaler()
            X_scaled = self.scaler.fit_transform(X)

            # 2. PCA 降维（如果启用）
            if self.use_pca:
                n_components = self.pca_components or min(n_features, 50)
                # 自动调整组件数以保留足够方差
                self.pca = IncrementalPCA(n_components=n_components, batch_size=min(100, n_samples))
                X_scaled = self.pca.fit_transform(X_scaled)

                # 检查方差保留比例
                explained_var = sum(self.pca.explained_variance_ratio_)
                logger.info(f"PCA 降维：{n_features} -> {X_scaled.shape[1]} 维，保留方差={explained_var:.2%}")

                if explained_var < self.pca_variance_threshold:
                    logger.warning(f"PCA 保留方差 {explained_var:.2%} 低于阈值 {self.pca_variance_threshold:.2%}")

            # 3. 量化压缩（如果启用）
            if self.use_quantization:
                X_scaled = self._quantize_data(X_scaled)
                original_size = X_scaled.nbytes
                compressed_size = X_scaled.nbytes // (32 // self.quantization_bits)
                self.compression_ratio_ = compressed_size / original_size
                logger.info(f"量化压缩：{self.quantization_bits}bit, 压缩率={self.compression_ratio_:.2%}")

            # 4. 保存训练数据
            self.X_train_ = X_scaled
            self.y_train_ = y.astype(np.float32)

            # 5. 选择算法
            if self.algorithm == 'auto':
                selected_algo = self._select_best_algorithm(n_samples, X_scaled.shape[1])
            else:
                selected_algo = self.algorithm

            logger.info(f"使用算法：{selected_algo}")

            # 6. 创建 KNN 模型
            self.model = KNeighborsRegressor(
                n_neighbors=self.n_neighbors,
                algorithm=selected_algo,
                leaf_size=self.leaf_size,
                metric=self.metric,
                weights='distance',
                n_jobs=self.n_jobs
            )

            # 7. 拟合模型
            self.model.fit(self.X_train_, self.y_train_)

            # 8. 构建额外索引（用于快速搜索）
            if selected_algo in ['ball_tree', 'kd_tree']:
                if selected_algo == 'ball_tree':
                    self.tree = BallTree(self.X_train_, leaf_size=self.leaf_size, metric=self.metric)
                else:
                    self.tree = KDTree(self.X_train_, leaf_size=self.leaf_size, metric=self.metric)

            self.training_time_ = time.time() - start_time
            logger.info(f"LightweightKNN 训练完成：耗时={self.training_time_:.3f}s, "
                       f"训练样本={n_samples}, 特征维度={X_scaled.shape[1]}")

            return self

        except Exception as e:
            logger.error(f"LightweightKNN 训练失败：{e}")
            raise

    def predict(self, X: np.ndarray) -> np.ndarray:
        """
        批量预测（多线程优化）

        Args:
            X: 测试特征 (n_samples, n_features)

        Returns:
            预测值 (n_samples,)
        """
        start_time = time.time()
        logger.debug(f"开始预测：样本数={len(X)}")

        try:
            X = check_array(X, dtype=np.float32)

            # 1. 标准化
            X_scaled = self.scaler.transform(X)

            # 2. PCA 变换
            if self.use_pca and self.pca is not None:
                X_scaled = self.pca.transform(X_scaled)

            # 3. 量化
            if self.use_quantization:
                X_scaled = self._quantize_data(X_scaled)

            # 4. 批量预测（大数据集使用并行）
            n_samples = len(X_scaled)
            if n_samples > self.batch_size and self.n_jobs != 1:
                # 分批并行预测
                predictions = self._parallel_predict(X_scaled)
            else:
                # 直接预测
                predictions = self.model.predict(X_scaled)

            self.prediction_time_ = time.time() - start_time
            logger.debug(f"预测完成：耗时={self.prediction_time_:.3f}s, 速度={n_samples/self.prediction_time_:.0f} 样本/s")

            return predictions

        except Exception as e:
            logger.error(f"LightweightKNN 预测失败：{e}")
            raise

    def _parallel_predict(self, X_scaled: np.ndarray) -> np.ndarray:
        """并行批量预测"""
        n_samples = len(X_scaled)
        n_batches = (n_samples + self.batch_size - 1) // self.batch_size

        # 分割数据
        batches = np.array_split(X_scaled, n_batches)

        # 使用线程池并行预测
        n_workers = multiprocessing.cpu_count() if self.n_jobs == -1 else max(1, self.n_jobs)

        with ThreadPoolExecutor(max_workers=n_workers) as executor:
            results = list(executor.map(self.model.predict, batches))

        predictions = np.concatenate(results)
        return predictions

    def kneighbors(
        self,
        X: np.ndarray,
        n_neighbors: Optional[int] = None,
        return_distance: bool = True
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        查找最近邻

        Args:
            X: 查询样本
            n_neighbors: 邻居数量
            return_distance: 是否返回距离

        Returns:
            (distances, indices) 或仅 indices
        """
        X = check_array(X, dtype=np.float32)

        # 标准化
        X_scaled = self.scaler.transform(X)

        # PCA 变换
        if self.use_pca and self.pca is not None:
            X_scaled = self.pca.transform(X_scaled)

        # 量化
        if self.use_quantization:
            X_scaled = self._quantize_data(X_scaled)

        k = n_neighbors or self.n_neighbors

        if self.tree is not None:
            # 使用预构建的树
            if return_distance:
                distances, indices = self.tree.query(X_scaled, k=k)
                return distances, indices
            else:
                indices = self.tree.query(X_scaled, k=k, return_distance=False)
                return indices
        else:
            # 使用模型的 kneighbors
            return self.model.kneighbors(X_scaled, n_neighbors=k, return_distance=return_distance)

    def score(self, X: np.ndarray, y: np.ndarray) -> float:
        """计算 R²分数"""
        y_pred = self.predict(X)

        ss_res = np.sum((y - y_pred) ** 2)
        ss_tot = np.sum((y - np.mean(y)) ** 2)

        if ss_tot == 0:
            return 0.0

        return 1 - (ss_res / ss_tot)

    def get_performance_stats(self) -> Dict[str, Any]:
        """获取性能统计信息"""
        return {
            'training_time': self.training_time_,
            'prediction_time': self.prediction_time_,
            'compression_ratio': self.compression_ratio_,
            'n_neighbors': self.n_neighbors,
            'algorithm': self.algorithm,
            'metric': self.metric,
            'use_pca': self.use_pca,
            'pca_components': self.pca.n_components_ if self.pca is not None else None,
            'explained_variance': sum(self.pca.explained_variance_ratio_) if self.pca is not None else None,
            'use_quantization': self.use_quantization,
            'quantization_bits': self.quantization_bits,
            'n_jobs': self.n_jobs
        }


def create_lightweight_knn(
    n_neighbors: int = 15,
    algorithm: str = 'ball_tree',
    metric: str = 'euclidean',
    use_pca: bool = True,
    pca_components: Optional[int] = 30,
    pca_variance_threshold: float = 0.95,
    use_quantization: bool = False,
    n_jobs: int = -1
) -> LightweightKNN:
    """
    工厂函数：创建轻量级 KNN

    Args:
        n_neighbors: 邻居数量
        algorithm: 搜索算法
        metric: 距离度量
        use_pca: 是否使用 PCA 降维
        pca_components: PCA 降维后的维度
        pca_variance_threshold: PCA 保留方差比例
        use_quantization: 是否使用量化压缩
        n_jobs: 并行线程数

    Returns:
        LightweightKNN 实例
    """
    return LightweightKNN(
        n_neighbors=n_neighbors,
        algorithm=algorithm,
        metric=metric,
        use_pca=use_pca,
        pca_components=pca_components,
        pca_variance_threshold=pca_variance_threshold,
        use_quantization=use_quantization,
        n_jobs=n_jobs
    )


def benchmark_lightweight_knn():
    """性能基准测试"""
    from sklearn.neighbors import KNeighborsRegressor
    from sklearn.model_selection import train_test_split

    print("=" * 60)
    print("LightweightKNN vs sklearn KNN 性能对比")
    print("=" * 60)

    # 生成测试数据
    np.random.seed(42)
    n_samples = 5000
    n_features = 50
    n_test = 500

    X = np.random.randn(n_samples, n_features).astype(np.float32)
    y = np.sum(X[:, :10], axis=1) + np.random.randn(n_samples) * 0.1  # 前 10 个特征决定目标
    X_test = np.random.randn(n_test, n_features).astype(np.float32)

    # LightweightKNN
    print("\n[1] LightweightKNN (Ball Tree + PCA)")
    lightweight = create_lightweight_knn(
        n_neighbors=15,
        algorithm='ball_tree',
        use_pca=True,
        pca_components=30,
        n_jobs=-1
    )

    start = time.time()
    lightweight.fit(X, y)
    fit_time_light = time.time() - start

    start = time.time()
    pred_light = lightweight.predict(X_test)
    predict_time_light = time.time() - start

    r2_light = lightweight.score(X_test, np.sum(X_test[:, :10], axis=1))

    print(f"  训练时间：{fit_time_light:.4f}s")
    print(f"  预测时间：{predict_time_light:.4f}s ({n_test/predict_time_light:.0f} 样本/s)")
    print(f"  R²分数：{r2_light:.4f}")

    # sklearn KNN
    print("\n[2] sklearn KNN (brute)")
    sklearn_knn = KNeighborsRegressor(n_neighbors=15, weights='distance')

    start = time.time()
    sklearn_knn.fit(X, y)
    fit_time_sk = time.time() - start

    start = time.time()
    pred_sk = sklearn_knn.predict(X_test)
    predict_time_sk = time.time() - start

    r2_sk = sklearn_knn.score(X_test, np.sum(X_test[:, :10], axis=1))

    print(f"  训练时间：{fit_time_sk:.4f}s")
    print(f"  预测时间：{predict_time_sk:.4f}s ({n_test/predict_time_sk:.0f} 样本/s)")
    print(f"  R²分数：{r2_sk:.4f}")

    # 对比
    print("\n" + "=" * 60)
    print("性能对比")
    print("=" * 60)
    print(f"训练加速比：{fit_time_sk / fit_time_light:.2f}x")
    print(f"预测加速比：{predict_time_sk / predict_time_light:.2f}x")
    print(f"准确率差异：{(r2_light - r2_sk) * 100:+.2f}%")

    return {
        'lightweight': {
            'fit_time': fit_time_light,
            'predict_time': predict_time_light,
            'r2': r2_light
        },
        'sklearn': {
            'fit_time': fit_time_sk,
            'predict_time': predict_time_sk,
            'r2': r2_sk
        }
    }


if __name__ == '__main__':
    benchmark_lightweight_knn()
