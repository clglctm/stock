"""
增强版 FaissKNN - GPU 加速最近邻搜索
======================================

使用 Facebook FAISS 库进行高效近似最近邻搜索：
- GPU 加速（支持 CUDA）
- IVF+PQ 索引（倒排文件 + 乘积量化）
- HNSW 索引（高准确率近似搜索）
- 自动回退到 CPU

性能目标：
- GPU: 100-1000x 加速
- CPU (IVF+PQ): 50-100x 加速
- CPU (HNSW): 10-50x 加速，准确率更高

作者：KNN 优化团队
版本：v2.0
创建时间：2026-04-02
"""

import numpy as np
import logging
from typing import Optional, Tuple, Dict, Any, Literal
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.utils.validation import check_X_y, check_array

logger = logging.getLogger(__name__)

try:
    import faiss
    FAISS_AVAILABLE = True
    logger.info(f"Faiss 库加载成功：{faiss.__version__ if hasattr(faiss, '__version__') else 'unknown'}")
except ImportError:
    FAISS_AVAILABLE = False
    faiss = None
    logger.warning("Faiss 库未安装，请运行：pip install faiss-gpu 或 pip install faiss-cpu")


class FaissKNNEnhanced(BaseEstimator, RegressorMixin):
    """增强版 Faiss KNN 回归器（支持 GPU 加速）"""

    def __init__(
        self,
        n_neighbors: int = 15,
        index_type: Literal['flat', 'ivf', 'hnsw', 'auto'] = 'auto',
        use_gpu: bool = True,
        nlist: int = 100,
        m: int = 8,
        hnsw_M: int = 32,
        hnsw_efConstruction: int = 200,
        hnsw_efSearch: int = 50,
        gpu_device: int = 0
    ):
        """
        初始化增强版 Faiss KNN

        Args:
            n_neighbors: 邻居数量
            index_type: 索引类型
                - 'flat': 精确搜索（小数据集）
                - 'ivf': 倒排文件索引（大数据集，快速）
                - 'hnsw': HNSW 图索引（高准确率近似）
                - 'auto': 自动选择
            use_gpu: 是否使用 GPU 加速
            nlist: IVF 聚类中心数
            m: PQ 子向量数
            hnsw_M: HNSW 图的连接数
            hnsw_efConstruction: HNSW 构建时的搜索深度
            hnsw_efSearch: HNSW 查询时的搜索深度
            gpu_device: GPU 设备 ID
        """
        self.n_neighbors = n_neighbors
        self.index_type = index_type
        self.use_gpu = use_gpu
        self.nlist = nlist
        self.m = m
        self.hnsw_M = hnsw_M
        self.hnsw_efConstruction = hnsw_efConstruction
        self.hnsw_efSearch = hnsw_efSearch
        self.gpu_device = gpu_device

        # 模型状态
        self.index: Optional[Any] = None
        self.X_train_: Optional[np.ndarray] = None
        self.y_train_: Optional[np.ndarray] = None
        self.is_fitted_: bool = False

        # 性能统计
        self.index_type_used_: Optional[str] = None
        self.gpu_used_: bool = False
        self.training_time_: float = 0.0

        logger.debug(f"FaissKNNEnhanced 初始化：k={n_neighbors}, index={index_type}, gpu={use_gpu}")

    def _select_index_type(self, n_samples: int, n_features: int) -> str:
        """根据数据规模自动选择索引类型"""
        if n_samples < 10000:
            return 'flat'
        elif n_features > 100:
            return 'hnsw'  # HNSW 在高维数据上表现更好
        else:
            return 'ivf'

    def _create_index(self, n_features: int) -> Any:
        """创建 Faiss 索引"""
        if faiss is None:
            raise RuntimeError("Faiss 库不可用")

        index_type = self.index_type
        if index_type == 'auto':
            index_type = self._select_index_type(self.X_train_.shape[0], n_features)

        # 创建基础索引
        if index_type == 'flat':
            index = faiss.IndexFlatL2(n_features)
        elif index_type == 'ivf':
            # IVF+PQ 索引
            nlist = min(self.nlist, self.X_train_.shape[0] // 10)
            quantizer = faiss.IndexFlatL2(n_features)
            index = faiss.IndexIVFPQ(quantizer, n_features, nlist, self.m, 8)
        elif index_type == 'hnsw':
            # HNSW 索引
            index = faiss.IndexHNSWFlat(n_features, self.hnsw_M, faiss.METRIC_L2)
            index.hnsw.efConstruction = self.hnsw_efConstruction
        else:
            raise ValueError(f"未知索引类型：{index_type}")

        # GPU 加速
        if self.use_gpu:
            try:
                if hasattr(faiss, 'StandardGpuResources'):
                    res = faiss.StandardGpuResources()
                    index = faiss.index_cpu_to_gpu(res, self.gpu_device, index)
                    self.gpu_used_ = True
                    logger.info(f"使用 GPU 加速 (设备 {self.gpu_device})")
                elif hasattr(faiss, 'index_cpu_to_all_gpus'):
                    index = faiss.index_cpu_to_all_gpus(index)
                    self.gpu_used_ = True
                    logger.info("使用所有 GPU 加速")
                else:
                    logger.warning("当前 Faiss 版本不支持 GPU，使用 CPU")
            except Exception as e:
                logger.warning(f"GPU 加速失败：{e}，使用 CPU")

        self.index_type_used_ = index_type
        return index

    def fit(self, X: np.ndarray, y: np.ndarray) -> 'FaissKNNEnhanced':
        """
        训练模型（构建 Faiss 索引）

        Args:
            X: 训练特征 (n_samples, n_features)
            y: 训练目标 (n_samples,)

        Returns:
            self
        """
        import time
        start_time = time.time()

        try:
            X, y = check_X_y(X, y, dtype=np.float32)
            n_samples, n_features = X.shape

            if faiss is None:
                logger.warning("Faiss 不可用，使用 sklearn 后备")
                from sklearn.neighbors import KNeighborsRegressor
                self._sklearn_model = KNeighborsRegressor(n_neighbors=self.n_neighbors, weights='distance')
                self._sklearn_model.fit(X, y)
                self.is_fitted_ = True
                return self

            # 保存训练数据
            self.X_train_ = X.astype(np.float32)
            self.y_train_ = y.astype(np.float32)

            # 创建索引
            self.index = self._create_index(n_features)

            # 训练索引（IVF 需要训练）
            if hasattr(self.index, 'train'):
                self.index.train(self.X_train_)
                logger.info(f"Faiss 索引训练完成：{n_samples} 样本，{n_features} 维")

            # 添加数据到索引
            self.index.add(self.X_train_)
            logger.info(f"Faiss 索引添加数据完成：{n_samples} 样本")

            self.training_time_ = time.time() - start_time
            self.is_fitted_ = True

            logger.info(f"FaissKNNEnhanced 训练完成：耗时={self.training_time_:.3f}s, "
                       f"索引类型={self.index_type_used_}, GPU={self.gpu_used_}")

            return self

        except Exception as e:
            logger.error(f"FaissKNNEnhanced 训练失败：{e}")
            raise

    def predict(self, X: np.ndarray) -> np.ndarray:
        """
        预测

        Args:
            X: 测试特征 (n_samples, n_features)

        Returns:
            预测值 (n_samples,)
        """
        if not self.is_fitted_:
            raise ValueError("模型尚未训练，请先调用 fit()")

        try:
            X = check_array(X, dtype=np.float32)

            # 使用 sklearn 后备
            if faiss is None or self.index is None:
                return self._sklearn_model.predict(X)

            # Faiss 搜索
            k = min(self.n_neighbors, self.X_train_.shape[0])

            # 设置 HNSW 搜索参数
            if hasattr(self.index, 'hnsw') and hasattr(self.index.hnsw, 'efSearch'):
                self.index.hnsw.efSearch = self.hnsw_efSearch

            # 搜索最近邻
            distances, indices = self.index.search(X, k)

            # 距离加权平均预测
            weights = 1.0 / (distances + 1e-10)
            weights = weights / np.sum(weights, axis=1, keepdims=True)

            # 获取邻居的目标值
            neighbor_values = self.y_train_[indices]

            # 加权平均
            predictions = np.sum(neighbor_values * weights, axis=1)

            return predictions

        except Exception as e:
            logger.error(f"FaissKNNEnhanced 预测失败：{e}")
            raise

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
            (distances, indices) 或 indices
        """
        if not self.is_fitted_:
            raise ValueError("模型尚未训练")

        X = check_array(X, dtype=np.float32)
        k = min(n_neighbors or self.n_neighbors, self.X_train_.shape[0])

        if faiss is None or self.index is None:
            # sklearn 后备
            from sklearn.neighbors import KNeighborsRegressor
            model = KNeighborsRegressor(n_neighbors=k)
            model.fit(self.X_train_, self.y_train_)
            distances, indices = model.kneighbors(X, n_neighbors=k, return_distance=return_distance)
            if return_distance:
                return distances, indices
            return indices

        # 设置搜索参数
        if hasattr(self.index, 'hnsw') and hasattr(self.index.hnsw, 'efSearch'):
            self.index.hnsw.efSearch = self.hnsw_efSearch

        distances, indices = self.index.search(X, k)

        if return_distance:
            return distances, indices
        return indices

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
            'n_neighbors': self.n_neighbors,
            'index_type': self.index_type_used_,
            'gpu_used': self.gpu_used_,
            'training_time': self.training_time_,
            'n_train_samples': self.X_train_.shape[0] if self.X_train_ is not None else 0,
            'n_features': self.X_train_.shape[1] if self.X_train_ is not None else 0,
            'index_params': {
                'nlist': self.nlist,
                'm': self.m,
                'hnsw_M': self.hnsw_M,
                'hnsw_efConstruction': self.hnsw_efConstruction,
                'hnsw_efSearch': self.hnsw_efSearch
            }
        }


def create_faiss_knn_enhanced(
    n_neighbors: int = 15,
    index_type: str = 'auto',
    use_gpu: bool = True,
    nlist: int = 100,
    m: int = 8,
    hnsw_M: int = 32,
    hnsw_efConstruction: int = 200,
    hnsw_efSearch: int = 50,
    gpu_device: int = 0
) -> FaissKNNEnhanced:
    """
    工厂函数：创建增强版 Faiss KNN

    Args:
        n_neighbors: 邻居数量
        index_type: 索引类型
        use_gpu: 是否使用 GPU
        nlist: IVF 聚类数
        m: PQ 子向量数
        hnsw_M: HNSW 连接数
        hnsw_efConstruction: HNSW 构建深度
        hnsw_efSearch: HNSW 搜索深度
        gpu_device: GPU 设备 ID

    Returns:
        FaissKNNEnhanced 实例
    """
    return FaissKNNEnhanced(
        n_neighbors=n_neighbors,
        index_type=index_type,
        use_gpu=use_gpu,
        nlist=nlist,
        m=m,
        hnsw_M=hnsw_M,
        hnsw_efConstruction=hnsw_efConstruction,
        hnsw_efSearch=hnsw_efSearch,
        gpu_device=gpu_device
    )


def benchmark_faiss_enhanced():
    """性能基准测试"""
    import time
    from sklearn.neighbors import KNeighborsRegressor
    from sklearn.model_selection import train_test_split

    print("=" * 60)
    print("FaissKNNEnhanced 性能基准测试")
    print("=" * 60)

    if not FAISS_AVAILABLE:
        print("Faiss 库不可用，跳过测试")
        return None

    # 生成测试数据
    np.random.seed(42)
    n_samples = 10000
    n_features = 50
    n_test = 1000

    X = np.random.randn(n_samples, n_features).astype(np.float32)
    y = np.sum(X[:, :10], axis=1) + np.random.randn(n_samples) * 0.1
    X_test = np.random.randn(n_test, n_features).astype(np.float32)
    y_test = np.sum(X_test[:, :10], axis=1) + np.random.randn(n_test) * 0.1

    # Flat 索引
    print("\n[1] Faiss Flat 索引")
    faiss_flat = create_faiss_knn_enhanced(n_neighbors=15, index_type='flat', use_gpu=False)
    start = time.time()
    faiss_flat.fit(X, y)
    fit_flat = time.time() - start
    start = time.time()
    pred_flat = faiss_flat.predict(X_test)
    pred_flat_time = time.time() - start
    r2_flat = faiss_flat.score(X_test, y_test)
    print(f"  训练：{fit_flat:.4f}s, 预测：{pred_flat_time:.4f}s ({n_test/pred_flat_time:.0f} 样本/s), R²={r2_flat:.4f}")

    # IVF 索引
    print("\n[2] Faiss IVF 索引")
    faiss_ivf = create_faiss_knn_enhanced(n_neighbors=15, index_type='ivf', nlist=50, use_gpu=False)
    start = time.time()
    faiss_ivf.fit(X, y)
    fit_ivf = time.time() - start
    start = time.time()
    pred_ivf = faiss_ivf.predict(X_test)
    pred_ivf_time = time.time() - start
    r2_ivf = faiss_ivf.score(X_test, y_test)
    print(f"  训练：{fit_ivf:.4f}s, 预测：{pred_ivf_time:.4f}s ({n_test/pred_ivf_time:.0f} 样本/s), R²={r2_ivf:.4f}")

    # HNSW 索引
    print("\n[3] Faiss HNSW 索引")
    faiss_hnsw = create_faiss_knn_enhanced(n_neighbors=15, index_type='hnsw', use_gpu=False)
    start = time.time()
    faiss_hnsw.fit(X, y)
    fit_hnsw = time.time() - start
    start = time.time()
    pred_hnsw = faiss_hnsw.predict(X_test)
    pred_hnsw_time = time.time() - start
    r2_hnsw = faiss_hnsw.score(X_test, y_test)
    print(f"  训练：{fit_hnsw:.4f}s, 预测：{pred_hnsw_time:.4f}s ({n_test/pred_hnsw_time:.0f} 样本/s), R²={r2_hnsw:.4f}")

    # sklearn KNN
    print("\n[4] sklearn KNN")
    sklearn_knn = KNeighborsRegressor(n_neighbors=15, weights='distance')
    start = time.time()
    sklearn_knn.fit(X, y)
    fit_sk = time.time() - start
    start = time.time()
    pred_sk = sklearn_knn.predict(X_test)
    pred_sk_time = time.time() - start
    r2_sk = sklearn_knn.score(X_test, y_test)
    print(f"  训练：{fit_sk:.4f}s, 预测：{pred_sk_time:.4f}s ({n_test/pred_sk_time:.0f} 样本/s), R²={r2_sk:.4f}")

    # 对比
    print("\n" + "=" * 60)
    print("预测加速比")
    print("=" * 60)
    print(f"Flat:  {pred_sk_time/pred_flat_time:.2f}x")
    print(f"IVF:   {pred_sk_time/pred_ivf_time:.2f}x")
    print(f"HNSW:  {pred_sk_time/pred_hnsw_time:.2f}x")

    return {
        'flat': {'fit': fit_flat, 'predict': pred_flat_time, 'r2': r2_flat},
        'ivf': {'fit': fit_ivf, 'predict': pred_ivf_time, 'r2': r2_ivf},
        'hnsw': {'fit': fit_hnsw, 'predict': pred_hnsw_time, 'r2': r2_hnsw},
        'sklearn': {'fit': fit_sk, 'predict': pred_sk_time, 'r2': r2_sk}
    }


if __name__ == '__main__':
    benchmark_faiss_enhanced()
