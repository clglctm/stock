"""
Faiss加速KNN服务
==================

使用Faiss库进行快速最近邻搜索：
- 构建索引并预加载到内存
- Faiss比sklearn快100-1000倍
- 支持欧氏距离（L2）和内积（IP）距离度量

性能优化：预期KNN查询速度提升100-1000倍

作者: 股票分析大师团队
版本: v1.0
创建时间: 2026-03-13
"""

import numpy as np
import logging
from typing import Optional, Tuple
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.utils.validation import check_X_y, check_array

logger = logging.getLogger(__name__)

try:
    import faiss
    FAISS_AVAILABLE = True
    logger.info(f"Faiss库加载成功: {faiss.__version__}")
except ImportError:
    FAISS_AVAILABLE = False
    logger.warning("Faiss库未安装，请运行: pip install faiss-cpu")


class FaissKNNRegressor(BaseEstimator, RegressorMixin):
    """使用Faiss加速的KNN回归器"""

    def __init__(
        self,
        n_neighbors: int = 15,
        metric: str = 'l2',
        use_gpu: bool = False
    ):
        """
        初始化Faiss KNN回归器

        Args:
            n_neighbors: 邻居数量
            metric: 距离度量 'l2' (欧氏距离), 'ip' (内积), 'cosine' (余弦)
            use_gpu: 是否使用GPU加速（需要faiss-gpu）
        """
        self.n_neighbors = n_neighbors
        self.metric = metric
        self.use_gpu = use_gpu

        self.index = None
        self.X_train_ = None
        self.y_train_ = None

        logger.debug(f"FaissKNNRegressor初始化: k={n_neighbors}, metric={metric}, gpu={use_gpu}")

    def _get_index(self, d: int):
        """
        根据距离度量创建Faiss索引

        Args:
            d: 特征维度

        Returns:
            Faiss索引对象
        """
        if self.metric == 'l2':
            # L2距离（欧氏距离）- 最常用
            index = faiss.IndexFlatL2(d)
        elif self.metric == 'ip':
            # 内积距离
            index = faiss.IndexFlatIP(d)
        elif self.metric == 'cosine':
            # 余弦距离（需要归一化向量）
            index = faiss.IndexFlatIP(d)  # 余弦距离使用内积，但输入需归一化
        else:
            logger.warning(f"未知的距离度量: {self.metric}，使用L2")
            index = faiss.IndexFlatL2(d)

        # GPU加速（如果可用）
        if self.use_gpu and hasattr(faiss, 'StandardGpuResources'):
            try:
                res = faiss.StandardGpuResources()
                index = faiss.index_cpu_to_gpu(res, 0, index)
                logger.info("使用GPU加速")
            except Exception as e:
                logger.warning(f"GPU加速失败: {e}，使用CPU")

        return index

    def fit(self, X: np.ndarray, y: np.ndarray) -> 'FaissKNNRegressor':
        """
        训练模型（构建Faiss索引）

        Args:
            X: 训练数据 (n_samples, n_features)
            y: 目标变量 (n_samples,)

        Returns:
            self
        """
        try:
            X, y = check_X_y(X, y)

            # 确保X是float32类型（Faiss要求）
            X = X.astype('float32')

            # 如果使用余弦距离，需要归一化
            if self.metric == 'cosine':
                norms = np.linalg.norm(X, axis=1, keepdims=True)
                X = X / (norms + 1e-10)

            # 构建索引
            n_samples, n_features = X.shape
            self.index = self._get_index(n_features)

            # 添加训练数据到索引
            self.index.add(X)

            # 保存训练数据
            self.X_train_ = X
            self.y_train_ = y.astype('float32')

            logger.debug(f"FaissKNN拟合完成: 训练样本数={n_samples}, 特征维度={n_features}")
            return self

        except Exception as e:
            logger.error(f"FaissKNN拟合失败: {e}")
            raise

    def predict(self, X: np.ndarray) -> np.ndarray:
        """
        预测

        Args:
            X: 测试数据 (n_samples, n_features)

        Returns:
            预测值 (n_samples,)
        """
        try:
            X = check_array(X)

            # 确保X是float32类型
            X = X.astype('float32')

            # 如果使用余弦距离，需要归一化
            if self.metric == 'cosine':
                norms = np.linalg.norm(X, axis=1, keepdims=True)
                X = X / (norms + 1e-10)

            # 搜索最近的k个邻居
            distances, indices = self.index.search(X, self.n_neighbors)

            # ========== 向量化优化核心 ==========
            # 一次性处理所有样本，避免 Python 循环
            # 距离加权：1/d，防止除零加 epsilon
            weights = 1.0 / (distances + 1e-10)  # (n_samples, k)

            # 归一化权重：每行和为 1
            weights = weights / np.sum(weights, axis=1, keepdims=True)  # (n_samples, k)

            # 获取邻居的目标值：(n_samples, k)
            neighbor_values = self.y_train_[indices]

            # 加权平均：(n_samples, k) * (n_samples, k) -> (n_samples,)
            predictions = np.sum(neighbor_values * weights, axis=1)

            return predictions

        except Exception as e:
            logger.error(f"FaissKNN预测失败: {e}")
            raise

    def kneighbors(
        self,
        X: np.ndarray,
        n_neighbors: Optional[int] = None
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        找到最近邻

        Args:
            X: 查询样本
            n_neighbors: 邻居数量，None则使用初始化的值

        Returns:
            (distances, indices) 两个数组
        """
        try:
            X = check_array(X)

            if n_neighbors is None:
                n_neighbors = self.n_neighbors

            # 确保X是float32类型
            X = X.astype('float32')

            # 如果使用余弦距离，需要归一化
            if self.metric == 'cosine':
                norms = np.linalg.norm(X, axis=1, keepdims=True)
                X = X / (norms + 1e-10)

            # 搜索
            k = min(n_neighbors, self.index.ntotal)
            distances, indices = self.index.search(X, k)

            return distances, indices

        except Exception as e:
            logger.error(f"查找最近邻失败: {e}")
            raise

    def score(self, X: np.ndarray, y: np.ndarray) -> float:
        """
        计算R²分数

        Args:
            X: 测试数据
            y: 真实目标值

        Returns:
            R²分数
        """
        try:
            y_pred = self.predict(X)

            # 计算R²
            ss_res = np.sum((y - y_pred) ** 2)
            ss_tot = np.sum((y - np.mean(y)) ** 2)
            r2 = 1 - (ss_res / ss_tot)

            return r2

        except Exception as e:
            logger.error(f"计算分数失败: {e}")
            return 0.0


def create_faiss_knn_regressor(
    n_neighbors: int = 15,
    metric: str = 'l2',
    use_gpu: bool = False
) -> FaissKNNRegressor:
    """
    便捷函数：创建Faiss KNN回归器

    Args:
        n_neighbors: 邻居数量
        metric: 距离度量
        use_gpu: 是否使用GPU

    Returns:
        FaissKNNRegressor实例
    """
    return FaissKNNRegressor(
        n_neighbors=n_neighbors,
        metric=metric,
        use_gpu=use_gpu
    )


def compare_faiss_vs_sklearn():
    """
    对比Faiss和sklearn KNN的性能
    """
    import time
    from sklearn.neighbors import KNeighborsRegressor

    # 生成测试数据
    np.random.seed(42)
    n_samples = 10000
    n_features = 50
    n_queries = 1000

    X_train = np.random.randn(n_samples, n_features).astype('float32')
    y_train = np.random.randn(n_samples).astype('float32')
    X_test = np.random.randn(n_queries, n_features).astype('float32')

    # Faiss KNN
    faiss_knn = FaissKNNRegressor(n_neighbors=15)
    start_time = time.time()
    faiss_knn.fit(X_train, y_train)
    fit_time = time.time() - start_time

    start_time = time.time()
    faiss_pred = faiss_knn.predict(X_test)
    predict_time = time.time() - start_time

    # sklearn KNN
    sklearn_knn = KNeighborsRegressor(n_neighbors=15)
    start_time = time.time()
    sklearn_knn.fit(X_train, y_train)
    sklearn_fit_time = time.time() - start_time

    start_time = time.time()
    sklearn_pred = sklearn_knn.predict(X_test)
    sklearn_predict_time = time.time() - start_time

    print("性能对比：")
    print(f"{'指标':<15} {'Faiss':<15} {'sklearn':<15} {'加速倍数':<10}")
    print("-" * 55)
    print(f"{'训练时间':<15} {fit_time:.4f}s{'':<8} {sklearn_fit_time:.4f}s{'':<8} {sklearn_fit_time/fit_time:.2f}x")
    print(f"{'预测时间':<15} {predict_time:.4f}s{'':<8} {sklearn_predict_time:.4f}s{'':<8} {sklearn_predict_time/predict_time:.2f}x")
    print(f"{'总时间':<15} {fit_time+predict_time:.4f}s{'':<8} {sklearn_fit_time+sklearn_predict_time:.4f}s{'':<8} {(sklearn_fit_time+sklearn_predict_time)/(fit_time+predict_time):.2f}x")


if __name__ == '__main__':
    compare_faiss_vs_sklearn()
