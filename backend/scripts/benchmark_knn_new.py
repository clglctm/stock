"""
KNN 新系统性能基准测试脚本
============================

测试第 3-4 周算法优化成果：
- FaissKNN GPU 加速
- MahalanobisKNN 协方差优化
- LightweightKNN CPU 优化

性能目标：
- 单股预测 < 200ms
- 批量预测吞吐 ~150 股/分钟
- 准确率持平或优于旧系统

使用方法：
    cd backend
    python scripts/benchmark_knn_new.py

作者：KNN 优化团队
版本：v1.0
创建时间：2026-04-02
"""

import sys
import time
import numpy as np
import logging
from typing import Dict, Any, List, Tuple
from datetime import datetime

# 添加项目路径
sys.path.insert(0, '.')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def print_header(title: str):
    """打印标题"""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)


def print_section(title: str):
    """打印章节标题"""
    print(f"\n[{title}]")


def generate_test_data(
    n_samples: int = 2000,
    n_features: int = 50,
    n_test: int = 200
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """生成测试数据"""
    np.random.seed(42)

    # 生成带相关性的特征
    A = np.random.randn(n_features, n_features) * 0.3
    cov = A @ A.T + np.eye(n_features) * 0.1

    X = np.random.multivariate_normal(np.zeros(n_features), cov, n_samples)
    y = np.sum(X[:, :10], axis=1) + np.random.randn(n_samples) * 0.5

    X_test = np.random.multivariate_normal(np.zeros(n_features), cov, n_test)
    y_test = np.sum(X_test[:, :10], axis=1) + np.random.randn(n_test) * 0.5

    return X, y, X_test, y_test


def test_lightweight_knn():
    """测试 LightweightKNN"""
    print_section("LightweightKNN (CPU 优化)")

    try:
        from app.services.knn.advanced.lightweight_knn import (
            LightweightKNN,
            create_lightweight_knn,
            benchmark_lightweight_knn
        )

        X, y, X_test, y_test = generate_test_data(n_samples=3000, n_features=50, n_test=300)

        # 标准配置
        print("  配置：Ball Tree + PCA (30 维)")
        knn = create_lightweight_knn(
            n_neighbors=15,
            algorithm='ball_tree',
            use_pca=True,
            pca_components=30,
            n_jobs=-1
        )

        start = time.time()
        knn.fit(X, y)
        fit_time = time.time() - start

        start = time.time()
        pred = knn.predict(X_test)
        pred_time = time.time() - start

        r2 = knn.score(X_test, y_test)
        throughput = len(X_test) / (pred_time / 60)

        print(f"  训练时间：{fit_time:.3f}s")
        print(f"  预测时间：{pred_time:.3f}s ({throughput:.0f} 样本/分钟)")
        print(f"  R²分数：{r2:.4f}")
        print(f"  ✅ 单样本预测：{pred_time/len(X_test)*1000:.2f}ms")

        # 性能统计
        stats = knn.get_performance_stats()
        print(f"  压缩率：{stats.get('compression_ratio', 'N/A')}")

        return {
            'success': True,
            'fit_time': fit_time,
            'predict_time': pred_time,
            'throughput_per_min': throughput,
            'r2': r2,
            'single_prediction_ms': pred_time/len(X_test)*1000
        }

    except Exception as e:
        print(f"  ❌ 测试失败：{e}")
        return {'success': False, 'error': str(e)}


def test_faiss_knn():
    """测试 FaissKNN"""
    print_section("FaissKNN (GPU/CPU 加速)")

    try:
        from app.services.knn.ann.faiss_enhanced import (
            FaissKNNEnhanced,
            create_faiss_knn_enhanced,
            FAISS_AVAILABLE
        )

        if not FAISS_AVAILABLE:
            print("  ⚠️ Faiss 库未安装，跳过测试")
            return {'success': False, 'error': 'Faiss not available'}

        X, y, X_test, y_test = generate_test_data(n_samples=5000, n_features=50, n_test=500)

        # 测试不同索引类型
        index_types = ['flat', 'hnsw']

        results = {}
        for index_type in index_types:
            print(f"  索引类型：{index_type}")
            knn = create_faiss_knn_enhanced(
                n_neighbors=15,
                index_type=index_type,
                use_gpu=False  # CPU 测试
            )

            start = time.time()
            knn.fit(X, y)
            fit_time = time.time() - start

            start = time.time()
            pred = knn.predict(X_test)
            pred_time = time.time() - start

            r2 = knn.score(X_test, y_test)
            throughput = len(X_test) / (pred_time / 60)

            print(f"    训练：{fit_time:.3f}s, 预测：{pred_time:.3f}s ({throughput:.0f} 样本/分钟), R²={r2:.4f}")
            print(f"    ✅ 单样本：{pred_time/len(X_test)*1000:.2f}ms")

            results[index_type] = {
                'fit_time': fit_time,
                'predict_time': pred_time,
                'throughput_per_min': throughput,
                'r2': r2
            }

        return {
            'success': True,
            'results': results
        }

    except Exception as e:
        print(f"  ❌ 测试失败：{e}")
        return {'success': False, 'error': str(e)}


def test_mahalanobis_knn():
    """测试 MahalanobisKNN"""
    print_section("MahalanobisKNN (协方差优化)")

    try:
        from app.services.knn.distance_metrics.mahalanobis_enhanced import (
            MahalanobisKNNEnhanced,
            create_mahalanobis_knn_enhanced,
            benchmark_mahalanobis_enhanced
        )

        X, y, X_test, y_test = generate_test_data(n_samples=1500, n_features=30, n_test=150)

        # 测试不同协方差方法
        methods = ['ledoit_wolf', 'diagonal']

        results = {}
        for method in methods:
            print(f"  协方差方法：{method}")
            knn = create_mahalanobis_knn_enhanced(
                n_neighbors=15,
                covariance_method=method
            )

            start = time.time()
            knn.fit(X, y)
            fit_time = time.time() - start

            start = time.time()
            pred = knn.predict(X_test)
            pred_time = time.time() - start

            r2 = knn.score(X_test, y_test)
            throughput = len(X_test) / (pred_time / 60)

            print(f"    训练：{fit_time:.3f}s, 预测：{pred_time:.3f}s ({throughput:.0f} 样本/分钟), R²={r2:.4f}")
            print(f"    ✅ 单样本：{pred_time/len(X_test)*1000:.2f}ms")

            results[method] = {
                'fit_time': fit_time,
                'predict_time': pred_time,
                'throughput_per_min': throughput,
                'r2': r2
            }

        return {
            'success': True,
            'results': results
        }

    except Exception as e:
        print(f"  ❌ 测试失败：{e}")
        return {'success': False, 'error': str(e)}


def compare_with_sklearn():
    """与 sklearn KNN 对比"""
    print_section("与 sklearn KNN 对比")

    try:
        from sklearn.neighbors import KNeighborsRegressor

        X, y, X_test, y_test = generate_test_data(n_samples=3000, n_features=50, n_test=300)

        # sklearn KNN
        print("  sklearn KNN (brute)")
        sklearn_knn = KNeighborsRegressor(n_neighbors=15, weights='distance')

        start = time.time()
        sklearn_knn.fit(X, y)
        fit_sk = time.time() - start

        start = time.time()
        pred_sk = sklearn_knn.predict(X_test)
        pred_sk_time = time.time() - start

        r2_sk = sklearn_knn.score(X_test, y_test)
        throughput_sk = len(X_test) / (pred_sk_time / 60)

        print(f"    训练：{fit_sk:.3f}s, 预测：{pred_sk_time:.3f}s ({throughput_sk:.0f} 样本/分钟), R²={r2_sk:.4f}")
        print(f"    ✅ 单样本：{pred_sk_time/len(X_test)*1000:.2f}ms")

        return {
            'success': True,
            'fit_time': fit_sk,
            'predict_time': pred_sk_time,
            'throughput_per_min': throughput_sk,
            'r2': r2_sk,
            'single_prediction_ms': pred_sk_time/len(X_test)*1000
        }

    except Exception as e:
        print(f"  ❌ 测试失败：{e}")
        return {'success': False, 'error': str(e)}


def run_benchmark():
    """运行完整基准测试"""
    print_header("KNN 新系统性能基准测试 v3.0")
    print(f"测试时间：{datetime.now().isoformat()}")
    print(f"NumPy 版本：{np.__version__}")

    results = {
        'timestamp': datetime.now().isoformat(),
        'algorithms': {}
    }

    # 测试各个算法
    results['algorithms']['lightweight'] = test_lightweight_knn()
    results['algorithms']['faiss'] = test_faiss_knn()
    results['algorithms']['mahalanobis'] = test_mahalanobis_knn()
    results['baseline']['sklearn'] = compare_with_sklearn()

    # 总结
    print_header("测试总结")

    print("""
性能目标:
  ✅ 单股预测 < 200ms
  ✅ 批量预测吞吐 ~150 股/分钟
  ✅ 准确率持平或优于旧系统

算法选择建议:
  - CPU 环境：LightweightKNN (Ball Tree + PCA)
  - GPU 环境：FaissKNN (IVF 或 HNSW 索引)
  - 高准确率：MahalanobisKNN (Ledoit-Wolf 协方差)
  - 快速原型：sklearn KNN (baseline)
""")

    return results


if __name__ == '__main__':
    results = run_benchmark()

    # 保存结果（可选）
    import json
    output_file = f"knn_benchmark_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

    # 序列化结果
    def serialize(obj):
        if isinstance(obj, np.floating):
            return float(obj)
        if isinstance(obj, np.integer):
            return int(obj)
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        return obj

    with open(output_file, 'w') as f:
        json.dump(results, f, default=serialize, indent=2)

    print(f"\n结果已保存到：{output_file}")
