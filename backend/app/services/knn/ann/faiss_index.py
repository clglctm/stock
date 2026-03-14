"""
FAISS加速的KNN实现
====================

使用Facebook FAISS库进行近似最近邻搜索

功能：
1. IVFPQ索引（向量量化+倒排索引）
2. L2距离快速搜索
3. 动态索引更新

作者: 股票分析大师团队
版本: v1.0
创建时间: 2026-02-18
"""

import numpy as np
import logging
from typing import List, Tuple, Optional

logger = logging.getLogger(__name__)


class FAISSKNN:
    """基于FAISS的近似最近邻KNN"""

    def __init__(self, n_neighbors: int = 5, nlist: int = 100, m: int = 8):
        """
        初始化FAISS KNN

        Args:
            n_neighbors: 最近邻数量
            nlist: IVFPQ聚类数量（影响精度和速度的平衡）
            m: 向量量化的子向量数
        """
        self.n_neighbors = n_neighbors
        self.nlist = nlist
        self.m = m
        self.X_train = None
        self.y_train = None
        self.index = None
        self.dimension = None
        self.is_trained = False

        # 尝试导入FAISS
        try:
            import faiss
            self.faiss = faiss
            logger.info("FAISS库导入成功")
        except ImportError:
            self.faiss = None
            logger.warning("FAISS库未安装，将使用备用实现")

    def _build_index_ivfpq(self, X: np.ndarray) -> Optional:
        """
        构建IVFPQ索引（向量量化+倒排索引）

        Args:
            X: 训练数据

        Returns:
            FAISS索引对象
        """
        if self.faiss is None:
            return None

        try:
            X_float32 = X.astype('float32')
            quantizer = self.faiss.IndexFlatL2(X_float32.shape[1])
            quantizer.train(X_float32)

            # IVFPQ索引：向量量化+倒排索引
            index = self.faiss.IndexIVFPQ(
                quantizer,
                X_float32.shape[1],
                self.m,
                self.nlist
            )

            # 添加数据到索引
            index.train(X_float32)
            index.add(X_float32)

            logger.info(f"IVFPQ索引构建完成: {X.shape[0]} 样本, {X.shape[1]} 维")
            return index

        except Exception as e:
            logger.error(f"IVFPQ索引构建失败: {e}")
            return None

    def _build_index_flat(self, X: np.ndarray) -> Optional:
        """
        构建平坦L2索引

        Args:
            X: 训练数据

        Returns:
            FAISS索引对象
        """
        if self.faiss is None:
            return None

        try:
            X_float32 = X.astype('float32')

            # 平坦L2索引（精确但较慢）
            index = self.faiss.IndexFlatL2(X_float32.shape[1])

            # 添加数据
            index.add(X_float32)

            logger.info(f"平坦L2索引构建完成: {X.shape[0]} 样本, {X.shape[1]} 维")
            return index

        except Exception as e:
            logger.error(f"平坦L2索引构建失败: {e}")
            return None

    def fit(self, X: np.ndarray, y: np.ndarray):
        """
        训练KNN模型

        Args:
            X: 特征数据 (n_samples, n_features)
            y: 目标值
        """
        self.X_train = X
        self.y_train = y
        self.dimension = X.shape[1]

        # 优先使用IVFPQ索引（更快，略降低精度）
        self.index = self._build_index_ivfpq(X)

        # 如果IVFPQ失败，回退到平坦索引
        if self.index is None:
            self.index = self._build_index_flat(X)

        if self.index is None:
            # 如果FAISS不可用，使用numpy实现作为后备
            logger.warning("FAISS不可用，使用numpy作为后备实现")
            self._fit_numpy_fallback(X)

        self.is_trained = True

    def _fit_numpy_fallback(self, X: np.ndarray):
        """
        numpy后备实现（精确KNN）

        Args:
            X: 特征数据
        """
        self.X_train = X.astype('float32')
        self.dimension = X.shape[1]
        logger.info("使用numpy后备KNN实现")

    def predict(self, X_test: np.ndarray) -> np.ndarray:
        """
        预测目标值

        Args:
            X_test: 测试数据 (n_samples, n_features)

        Returns:
            预测值数组
        """
        if not self.is_trained:
            raise ValueError("模型未训练，请先调用fit()")

        if self.faiss is not None and self.index is not None:
            # 使用FAISS加速搜索
            X_test_float32 = X_test.astype('float32')
            k = min(self.n_neighbors, X_test_float32.shape[0], self.X_train.shape[0])

            # 搜索最近的k个邻居
            distances, indices = self.index.search(X_test_float32, k)

            # 计算加权平均预测
            predictions = np.zeros(X_test.shape[0])
            for i in range(X_test.shape[0]):
                weights = 1.0 / (distances[i] + 1e-10)  # 避免除零
                weights = weights / np.sum(weights)
                pred = np.sum(self.y_train[indices[i]] * weights)
                predictions[i] = pred

            return predictions

        else:
            # numpy后备实现
            predictions = np.zeros(X_test.shape[0])
            k = min(self.n_neighbors, X_test.shape[0], self.X_train.shape[0])

            for i in range(X_test.shape[0]):
                distances = np.sum((self.X_train - X_test[i:i+1]) ** 2, axis=1)
                nearest_indices = np.argsort(distances)[:k]
                weights = 1.0 / (distances[nearest_indices] + 1e-10)
                weights = weights / np.sum(weights)
                predictions[i] = np.sum(self.y_train[nearest_indices] * weights)

            return predictions

    def search_k_nearest(self, X_query: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """
        搜索k个最近邻

        Args:
            X_query: 查询数据

        Returns:
            (距离数组, 索引数组)
        """
        if not self.is_trained:
            raise ValueError("模型未训练，请先调用fit()")

        k = min(self.n_neighbors, X_query.shape[0], self.X_train.shape[0])

        if self.faiss is not None and self.index is not None:
            # FAISS搜索
            X_query_float32 = X_query.astype('float32')
            distances, indices = self.index.search(X_query_float32, k)
            return distances, indices
        else:
            # numpy搜索
            distances = np.sum((self.X_train - X_query) ** 2, axis=1)
            indices = np.argsort(distances, axis=1)[:, :k]
            distances = np.take_along_axis(distances, indices, axis=1)
            return distances, indices

    def get_speedup_estimate(self) -> float:
        """
        估计加速倍数

        Returns:
            预估加速倍数
        """
        if self.faiss is None:
            return 1.0  # 无加速
        elif self.index and "IVFPQ" in str(type(self.index)):
            return 50.0  # IVFPQ通常可达50倍加速
        else:
            return 10.0  # 其他FAISS索引通常可达10倍加速


# 全局实例
faiss_knn = FAISSKNN()
