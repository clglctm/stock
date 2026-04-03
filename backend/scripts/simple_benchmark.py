#!/usr/bin/env python3
"""
简化性能基准测试脚本
======================
测试 KNN 新系统和 LSTM 新系统的基本性能

作者：测试专家
创建时间：2026-04-03
"""

import sys
import time
import numpy as np
from typing import Dict, Any

sys.path.insert(0, '.')

def print_header(title: str):
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60 + "\n")

def test_knn_new_import():
    """测试 KNN 新系统导入"""
    print_header("测试 1: KNN 新系统导入")
    start = time.time()
    try:
        from app.services.knn_new import (
            KNNEngine, get_knn_engine,
            FeaturePipeline, ModelRegistry, PredictionCache,
            BaseKNN, FaissKNN, MahalanobisKNN, LightweightKNN
        )
        elapsed = (time.time() - start) * 1000
        print(f"✅ KNN 新系统导入成功：{elapsed:.1f}ms")
        return True
    except Exception as e:
        print(f"❌ KNN 新系统导入失败：{e}")
        return False

def test_lstm_new_import():
    """测试 LSTM 新系统导入"""
    print_header("测试 2: LSTM 新系统导入")
    start = time.time()
    try:
        from app.services.lstm_new import (
            GRUPredictor, LSTMDataLoader, FeatureEngineer,
            LSTMTrainer, LSTMPredictor
        )
        elapsed = (time.time() - start) * 1000
        print(f"✅ LSTM 新系统导入成功：{elapsed:.1f}ms")
        return True
    except Exception as e:
        print(f"❌ LSTM 新系统导入失败：{e}")
        return False

def test_knn_algorithms():
    """测试 KNN 算法性能"""
    print_header("测试 3: KNN 算法性能测试")

    # 生成测试数据
    np.random.seed(42)
    X_train = np.random.randn(1000, 20).astype(np.float32)
    y_train = np.random.randn(1000).astype(np.float32)
    X_test = np.random.randn(10, 20).astype(np.float32)

    # 测试 BaseKNN
    from app.services.knn_new.algorithms.base_knn import BaseKNN, KNNConfig
    start = time.time()
    knn = BaseKNN(KNNConfig(n_neighbors=5))
    knn.fit(X_train, y_train, [])
    fit_time = (time.time() - start) * 1000

    start = time.time()
    _ = knn.predict(X_test)
    predict_time = (time.time() - start) * 1000

    print(f"BaseKNN: 训练={fit_time:.1f}ms, 预测={predict_time:.1f}ms/10 样本")

    # 测试 LightweightKNN
    from app.services.knn_new.algorithms.lightweight_knn import LightweightKNN, LightweightConfig
    start = time.time()
    lkn = LightweightKNN(LightweightConfig(n_neighbors=5))
    lkn.fit(X_train, y_train, [])
    lfit_time = (time.time() - start) * 1000

    start = time.time()
    _ = lkn.predict(X_test)
    lpredict_time = (time.time() - start) * 1000

    print(f"LightweightKNN: 训练={lfit_time:.1f}ms, 预测={lpredict_time:.1f}ms/10 样本")

    return True

def test_api_routes():
    """测试 API 路由导入"""
    print_header("测试 4: API 路由测试")
    start = time.time()
    try:
        from app.api.v1.knn_new import prediction as knn_pred
        from app.api.v1.lstm_new import prediction as lstm_pred
        elapsed = (time.time() - start) * 1000
        print(f"✅ API 路由导入成功：{elapsed:.1f}ms")
        return True
    except Exception as e:
        print(f"❌ API 路由导入失败：{e}")
        return False

def main():
    print_header("🚀 新系统性能基准测试 (简化版)")
    print(f"时间：{time.strftime('%Y-%m-%d %H:%M:%S')}")

    results = {
        "KNN 新系统导入": test_knn_new_import(),
        "LSTM 新系统导入": test_lstm_new_import(),
        "KNN 算法性能": test_knn_algorithms(),
        "API 路由测试": test_api_routes(),
    }

    print_header("📊 测试结果汇总")
    for test, passed in results.items():
        status = "✅ 通过" if passed else "❌ 失败"
        print(f"{test}: {status}")

    total_passed = sum(results.values())
    total_tests = len(results)
    print(f"\n总计：{total_passed}/{total_tests} 测试通过")

    if total_passed == total_tests:
        print("\n🎉 所有测试通过！")
    else:
        print(f"\n⚠️ 有 {total_tests - total_passed} 个测试失败")

    return total_passed == total_tests

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
