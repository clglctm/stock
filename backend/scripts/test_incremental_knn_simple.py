"""
独立测试增量式KNN
"""

import sys
import os
import numpy as np

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.knn.advanced.incremental_knn import create_incremental_knn

# 创建测试数据
np.random.seed(42)
X_train = np.random.randn(200, 10)
y_train = np.random.randn(200)
X_test = np.random.randn(10, 10)

print("=" * 60)
print("测试增量式KNN")
print("=" * 60)

# 创建增量式KNN
incremental_knn = create_incremental_knn(n_neighbors=5, max_samples=150)
print(f"✓ 创建增量式KNN成功")

# 训练
incremental_knn.fit(X_train, y_train)
print(f"✓ 训练完成")

# 预测
predictions = incremental_knn.predict(X_test)
print(f"✓ 预测完成，形状: {predictions.shape}")

# 获取统计信息
stats = incremental_knn.get_stats()
print(f"\nstats 内容:")
for key, value in stats.items():
    print(f"  {key}: {value} (type: {type(value).__name__})")

# 测试格式化
print(f"\n测试格式化:")
try:
    print(f"  样本数={stats['n_samples']}")
    print(f"  max_samples={stats['max_samples']}")
    print(f"  n_neighbors={stats['n_neighbors']}")
    print(f"  update_strategy={stats['update_strategy']}")
    print(f"  scaler_fitted={stats['scaler_fitted']}")
except Exception as e:
    print(f"  格式化错误: {e}")
    import traceback
    traceback.print_exc()

print("\n✓ 测试完成")
