#!/usr/bin/env python3
"""
KNN预测系统检查脚本
==================

检查KNN预测系统的依赖、数据库和配置

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-14
"""

import sys
import importlib
from sqlalchemy import create_engine, text, inspect
import os

def check_dependencies():
    """检查Python依赖"""
    print("=" * 50)
    print("1. 检查Python依赖")
    print("=" * 50)
    
    dependencies = [
        ('sklearn', 'scikit-learn'),
        ('joblib', 'joblib'),
        ('numpy', 'numpy'),
        ('pandas', 'pandas'),
    ]
    
    all_ok = True
    for module_name, package_name in dependencies:
        try:
            module = importlib.import_module(module_name)
            version = getattr(module, '__version__', 'unknown')
            print(f"✓ {package_name}: {version}")
        except ImportError:
            print(f"✗ {package_name}: 未安装")
            all_ok = False
    
    return all_ok


def check_database():
    """检查数据库表"""
    print("\n" + "=" * 50)
    print("2. 检查数据库表")
    print("=" * 50)
    
    try:
        # 使用环境变量或默认配置
        db_url = os.getenv('DATABASE_URL', 'postgresql://chenli:011235@localhost:5432/stock_analysis')
        engine = create_engine(db_url)
        
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        
        required_tables = [
            'knn_predictions',
            'knn_prediction_feedbacks',
            'prediction_validation_tasks'
        ]
        
        all_ok = True
        for table in required_tables:
            if table in tables:
                # 获取列信息
                columns = inspector.get_columns(table)
                print(f"✓ {table}: {len(columns)} 列")
            else:
                print(f"✗ {table}: 不存在")
                all_ok = False
        
        # 检查K线数据表
        if 'stock_kline_data' in tables:
            with engine.connect() as conn:
                result = conn.execute(text("SELECT COUNT(*) FROM stock_kline_data"))
                count = result.scalar()
                print(f"✓ stock_kline_data: {count} 条记录")
        else:
            print("⚠ stock_kline_data: 不存在（需要K线数据进行预测）")
            all_ok = False
        
        engine.dispose()
        return all_ok
        
    except Exception as e:
        print(f"✗ 数据库连接失败: {e}")
        return False


def check_files():
    """检查关键文件"""
    print("\n" + "=" * 50)
    print("3. 检查关键文件")
    print("=" * 50)
    
    files = [
        'app/services/knn_prediction_service.py',
        'app/services/feature_engineering_service.py',
        'app/services/prediction_validation_service.py',
        'app/api/v1/knn_prediction.py',
        'app/models/knn_prediction.py',
        'app/schemas/knn_prediction.py',
        'app/tasks/prediction_validation_task.py'
    ]
    
    all_ok = True
    for file_path in files:
        if os.path.exists(file_path):
            size = os.path.getsize(file_path)
            print(f"✓ {file_path}: {size} bytes")
        else:
            print(f"✗ {file_path}: 不存在")
            all_ok = False
    
    return all_ok


def check_api_registration():
    """检查API路由注册"""
    print("\n" + "=" * 50)
    print("4. 检查API路由注册")
    print("=" * 50)
    
    try:
        api_file = 'app/api/v1/api.py'
        with open(api_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        checks = [
            ('knn_prediction导入', 'from app.api.v1 import knn_prediction'),
            ('路由注册', 'knn_prediction.router'),
            ('prefix设置', '/knn-prediction')
        ]
        
        all_ok = True
        for name, pattern in checks:
            if pattern in content:
                print(f"✓ {name}: 已配置")
            else:
                print(f"✗ {name}: 未配置")
                all_ok = False
        
        return all_ok
        
    except Exception as e:
        print(f"✗ 检查失败: {e}")
        return False


def main():
    """主函数"""
    print("\n" + "=" * 60)
    print("KNN股票价格预测系统 - 系统检查")
    print("=" * 60 + "\n")
    
    results = {
        '依赖检查': check_dependencies(),
        '数据库检查': check_database(),
        '文件检查': check_files(),
        'API检查': check_api_registration()
    }
    
    print("\n" + "=" * 60)
    print("检查总结")
    print("=" * 60)
    
    all_passed = True
    for name, result in results.items():
        status = "✓ 通过" if result else "✗ 失败"
        print(f"{name}: {status}")
        if not result:
            all_passed = False
    
    print("\n" + "=" * 60)
    if all_passed:
        print("🎉 系统检查完成，所有检查通过！")
        print("可以启动服务器并使用KNN预测功能。")
        print("\n启动命令:")
        print("  cd backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000")
    else:
        print("⚠️ 部分检查未通过，请修复后再启动服务。")
        print("\n修复建议:")
        if not results['依赖检查']:
            print("  - 安装缺失的依赖: pip install -r requirements.txt")
        if not results['数据库检查']:
            print("  - 执行数据库迁移: psql -d stock_analysis -f database/migrations/add_knn_prediction_tables.sql")
        if not results['文件检查']:
            print("  - 检查文件是否正确创建")
        if not results['API检查']:
            print("  - 检查API路由注册是否正确")
    
    print("=" * 60 + "\n")
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())

