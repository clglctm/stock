"""
KNN优化v2功能测试脚本
=========================

测试阶段二新增的所有功能：
1. ANN加速预测
2. 贝叶斯预测（带置信区间）
3. 参数优化
4. 模型比较

作者: 股票分析大师团队
版本: v1.0
创建时间: 2026-02-18
"""

import asyncio
import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import requests
import json
from datetime import datetime

# 测试配置
API_BASE_URL = "http://localhost:8000/api/v1"
TEST_STOCK_CODE = "600519"  # 使用测试股票代码


def print_section(title: str):
    """打印测试区块标题"""
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")


def test_ann_prediction():
    """测试ANN加速预测"""
    print_section("测试1: ANN加速预测")

    try:
        response = requests.post(
            f"{API_BASE_URL}/knn-optimization/predict",
            json={
                "stock_code": TEST_STOCK_CODE,
                "prediction_days": 3,
                "use_faiss": True
            },
            timeout=30
        )

        print(f"  状态码: {response.status_code}")
        print(f"  响应: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")

        if response.status_code == 200:
            result = response.json()
            print(f"  ✓ 预测成功")
            print(f"    股票代码: {result.get('stock_code', 'N/A')}")
            print(f"    预测价格: {result.get('predicted_price', 'N/A')}")
            print(f"    置信度: {result.get('confidence_score', 'N/A')}")
            print(f"    模型类型: {result.get('model_type', 'N/A')}")
            print(f"    加速倍数: {result.get('speedup', 'N/A')}x")
            return True
        else:
            print(f"  ✗ 请求失败")
            return False

    except requests.exceptions.Timeout:
        print("  ✗ 请求超时")
        return False
    except Exception as e:
        print(f"  ✗ 请求异常: {e}")
        return False


def test_bayesian_prediction():
    """测试贝叶斯预测"""
    print_section("测试2: 贝叶斯预测（带置信区间）")

    try:
        response = requests.post(
            f"{API_BASE_URL}/knn-optimization/predict",
            json={
                "stock_code": TEST_STOCK_CODE,
                "prediction_days": 3,
                "use_bayesian": True,
                "confidence_level": 0.8
            },
            timeout=30
        )

        print(f"  状态码: {response.status_code}")
        print(f"  响应: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")

        if response.status_code == 200:
            result = response.json()
            print(f"  ✓ 预测成功")
            print(f"    股票代码: {result.get('stock_code', 'N/A')}")
            print(f"    预测价格: {result.get('predicted_price', 'N/A')}")
            print(f"    置信度: {result.get('confidence_score', 'N/A')}")
            print(f"    模型类型: {result.get('model_type', 'N/A')}")
            print(f"    置信下界: {result.get('lower_bound', 'N/A')}")
            print(f"    置信上界: {result.get('upper_bound', 'N/A')}")
            print(f"    置信水平: {result.get('confidence_level', 'N/A')}")
            return True
        else:
            print(f"  ✗ 请求失败")
            return False

    except requests.exceptions.Timeout:
        print("  ✗ 请求超时")
        return False
    except Exception as e:
        print(f"  ✗ 请求异常: {e}")
        return False


def test_parameter_optimization():
    """测试参数优化"""
    print_section("测试3: 参数优化")

    try:
        response = requests.post(
            f"{API_BASE_URL}/knn-optimization/optimize",
            json={
                "stock_code": TEST_STOCK_CODE,
                "prediction_days": 3,
                "use_ann": True
            },
            timeout=30
        )

        print(f"  状态码: {response.status_code}")
        print(f"  响应: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")

        if response.status_code == 200:
            result = response.json()
            print(f"  ✓ 优化成功")
            print(f"    股票代码: {result.get('stock_code', 'N/A')}")
            print(f"    最佳K值: {result.get('best_k_value', 'N/A')}")
            print(f"    最佳误差: {result.get('best_error', 'N/A')}")

            all_results = result.get('all_results', [])
            if all_results:
                print(f"    所有结果:")
                for r in all_results[:5]:
                    print(f"      K={r.get('k_value', 'N/A')}, 误差={r.get('error', 'N/A')}")
            return True
        else:
            print(f"  ✗ 请求失败")
            return False

    except requests.exceptions.Timeout:
        print("  ✗ 请求超时")
        return False
    except Exception as e:
        print(f"  ✗ 请求异常: {e}")
        return False


def test_model_comparison():
    """测试模型比较"""
    print_section("测试4: 模型比较")

    try:
        response = requests.get(
            f"{API_BASE_URL}/knn-optimization/model-comparison",
            params={"stock_code": TEST_STOCK_CODE},
            timeout=30
        )

        print(f"  状态码: {response.status_code}")
        print(f"  响应: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")

        if response.status_code == 200:
            result = response.json()
            print(f"  ✓ 比较成功")
            print(f"    股票代码: {result.get('stock_code', 'N/A')}")

            models = result.get('models', [])
            print(f"    模型数量: {len(models)}")

            for i, model in enumerate(models[:5]):
                print(f"    模型 {i+1}:")
                print(f"      名称: {model.get('model_name', 'N/A')}")
                print(f"      MSE: {model.get('mse', 'N/A')}")
                print(f"      MAE: {model.get('mae', 'N/A')}")
            return True
        else:
            print(f"  ✗ 请求失败")
            return False

    except requests.exceptions.Timeout:
        print("  ✗ 请求超时")
        return False
    except Exception as e:
        print(f"  ✗ 请求异常: {e}")
        return False


def test_optimization_status():
    """测试优化状态"""
    print_section("测试5: 优化状态查询")

    try:
        response = requests.get(
            f"{API_BASE_URL}/knn-optimization/status",
            timeout=10
        )

        print(f"  状态码: {response.status_code}")
        print(f"  响应: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")

        if response.status_code == 200:
            result = response.json()
            print(f"  ✓ 状态查询成功")
            print(f"    状态: {result.get('status', 'N/A')}")

            features = result.get('completed_features', [])
            print(f"    已完成功能: {', '.join(features)}")

            metrics = result.get('performance_metrics', {})
            print(f"    性能指标:")
            for key, value in metrics.items():
                print(f"      {key}: {value}")
            return True
        else:
            print(f"  ✗ 请求失败")
            return False

    except requests.exceptions.Timeout:
        print("  ✗ 请求超时")
        return False
    except Exception as e:
        print(f"  ✗ 请求异常: {e}")
        return False


def run_all_tests():
    """运行所有测试"""
    print("="*60)
    print("KNN优化v2功能测试套件")
    print("="*60)
    print(f"  测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  API地址: {API_BASE_URL}")
    print(f"  测试股票: {TEST_STOCK_CODE}")
    print()

    results = {
        "ann_prediction": test_ann_prediction(),
        "bayesian_prediction": test_bayesian_prediction(),
        "parameter_optimization": test_parameter_optimization(),
        "model_comparison": test_model_comparison(),
        "optimization_status": test_optimization_status()
    }

    # 统计结果
    passed = sum(results.values())
    total = len(results)

    print()
    print("="*60)
    print("测试结果汇总")
    print("="*60)
    print(f"  通过: {passed}/{total}")
    print(f"  失败: {total - passed}/{total}")
    print(f"  通过率: {passed/total*100:.1f}%")
    print()

    return passed == total


if __name__ == "__main__":
    import warnings
    warnings.filterwarnings('ignore', category=UserWarning)

    success = run_all_tests()

    if success:
        print("  所有测试通过！")
        sys.exit(0)
    else:
        print("  部分测试失败，请检查后端服务是否正常运行")
        sys.exit(1)
