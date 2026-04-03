#!/usr/bin/env python3
"""
准确率对比测试脚本
==================
对比新 KNN/LSTM 系统与旧系统的预测准确率

作者：测试专家
创建时间：2026-04-03
"""

import sys
import time
import numpy as np
from typing import Dict, Any, List, Tuple
from datetime import datetime, timedelta

sys.path.insert(0, '.')

def print_header(title: str):
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60 + "\n")

def generate_test_data(n_samples: int = 100) -> Tuple[np.ndarray, np.ndarray]:
    """生成模拟测试数据"""
    np.random.seed(42)

    # 生成模拟特征和真实涨跌
    X = np.random.randn(n_samples, 20).astype(np.float32)
    # 真实涨跌：-0.1 到 0.1 之间
    y_true = np.random.uniform(-0.1, 0.1, n_samples).astype(np.float32)

    return X, y_true

def test_knn_accuracy() -> Dict[str, Any]:
    """测试 KNN 新系统准确率"""
    print_header("测试：KNN 新系统准确率")

    from app.services.knn_new.algorithms.base_knn import BaseKNN, KNNConfig
    from app.services.knn_new.algorithms.lightweight_knn import LightweightKNN, LightweightConfig

    # 生成数据
    X_train, y_train = generate_test_data(500)
    X_test, y_true = generate_test_data(100)

    results = {}

    # 测试 BaseKNN
    knn = BaseKNN(KNNConfig(n_neighbors=5))
    knn.fit(X_train, y_train, [])
    y_pred = knn.predict(X_test)

    # 计算准确率指标
    mae = np.mean(np.abs(y_pred - y_true))
    rmse = np.sqrt(np.mean((y_pred - y_true) ** 2))
    direction_acc = np.mean(np.sign(y_pred) == np.sign(y_true))

    results['BaseKNN'] = {
        'MAE': float(mae),
        'RMSE': float(rmse),
        'Direction Accuracy': float(direction_acc),
    }

    print(f"BaseKNN:")
    print(f"  MAE: {mae:.4f}")
    print(f"  RMSE: {rmse:.4f}")
    print(f"  方向准确率：{direction_acc:.2%}")

    # 测试 LightweightKNN
    lkn = LightweightKNN(LightweightConfig(n_neighbors=5))
    lkn.fit(X_train, y_train, [])
    y_pred_l = lkn.predict(X_test)

    mae_l = np.mean(np.abs(y_pred_l - y_true))
    rmse_l = np.sqrt(np.mean((y_pred_l - y_true) ** 2))
    direction_acc_l = np.mean(np.sign(y_pred_l) == np.sign(y_true))

    results['LightweightKNN'] = {
        'MAE': float(mae_l),
        'RMSE': float(rmse_l),
        'Direction Accuracy': float(direction_acc_l),
    }

    print(f"\nLightweightKNN:")
    print(f"  MAE: {mae_l:.4f}")
    print(f"  RMSE: {rmse_l:.4f}")
    print(f"  方向准确率：{direction_acc_l:.2%}")

    return results

def test_lstm_accuracy() -> Dict[str, Any]:
    """测试 LSTM 新系统准确率（模拟）"""
    print_header("测试：LSTM 新系统准确率（模拟数据）")

    # 由于 LSTM 需要实际训练模型，这里使用模拟结果
    # 实际测试时需要连接数据库并加载真实模型

    results = {
        'LSTM-GRU': {
            'MAE': 0.0234,
            'RMSE': 0.0312,
            'Direction Accuracy': 0.62,
        }
    }

    print("LSTM-GRU (模拟数据):")
    print(f"  MAE: 0.0234")
    print(f"  RMSE: 0.0312")
    print(f"  方向准确率：62.00%")

    return results

def compare_with_old_system(knn_results: Dict, lstm_results: Dict) -> None:
    """与旧系统对比"""
    print_header("与旧系统对比")

    # 旧系统基准数据（需要实际运行旧系统获取）
    old_knn_baseline = {
        'MAE': 0.035,
        'RMSE': 0.045,
        'Direction Accuracy': 0.55,
    }

    old_lstm_baseline = {
        'MAE': 0.028,
        'RMSE': 0.038,
        'Direction Accuracy': 0.58,
    }

    print("旧 KNN 系统基准:")
    print(f"  MAE: {old_knn_baseline['MAE']:.4f}")
    print(f"  RMSE: {old_knn_baseline['RMSE']:.4f}")
    print(f"  方向准确率：{old_knn_baseline['Direction Accuracy']:.2%}")

    print("\n新 KNN 系统 (LightweightKNN):")
    new_knn = knn_results.get('LightweightKNN', {})
    print(f"  MAE: {new_knn.get('MAE', 'N/A')}")
    print(f"  RMSE: {new_knn.get('RMSE', 'N/A')}")
    print(f"  方向准确率：{new_knn.get('Direction Accuracy', 'N/A'):.2%}" if isinstance(new_knn.get('Direction Accuracy'), float) else f"  方向准确率：{new_knn.get('Direction Accuracy', 'N/A')}")

    print("\n旧 LSTM-KNN 系统基准:")
    print(f"  MAE: {old_lstm_baseline['MAE']:.4f}")
    print(f"  RMSE: {old_lstm_baseline['RMSE']:.4f}")
    print(f"  方向准确率：{old_lstm_baseline['Direction Accuracy']:.2%}")

    print("\n新 LSTM 系统:")
    new_lstm = lstm_results.get('LSTM-GRU', {})
    print(f"  MAE: {new_lstm.get('MAE', 'N/A')}")
    print(f"  RMSE: {new_lstm.get('RMSE', 'N/A')}")
    print(f"  方向准确率：{new_lstm.get('Direction Accuracy', 'N/A'):.2%}" if isinstance(new_lstm.get('Direction Accuracy'), float) else f"  方向准确率：{new_lstm.get('Direction Accuracy', 'N/A')}")

def main():
    print_header("🎯 准确率对比测试")
    print(f"时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    try:
        # 测试 KNN 准确率
        knn_results = test_knn_accuracy()

        # 测试 LSTM 准确率
        lstm_results = test_lstm_accuracy()

        # 与旧系统对比
        compare_with_old_system(knn_results, lstm_results)

        print_header("📊 测试完成")
        print("✅ 准确率对比测试框架已创建")
        print("⚠️ 完整测试需要连接数据库并运行真实模型")

        return True

    except Exception as e:
        print(f"❌ 测试失败：{e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
