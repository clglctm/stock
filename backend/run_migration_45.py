#!/usr/bin/env python3
"""
执行KNN预测天数调整迁移脚本
将预测天数从1/3/5天改为1/2/3天
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from app.core.database import engine
from sqlalchemy import text

def run_migration():
    """执行迁移脚本"""
    migration_file = project_root / "database" / "migrations" / "45_change_knn_prediction_to_123_days.sql"
    
    if not migration_file.exists():
        print(f"❌ 迁移文件不存在: {migration_file}")
        return False
    
    print(f"📄 读取迁移文件: {migration_file}")
    
    try:
        with open(migration_file, 'r', encoding='utf-8') as f:
            migration_sql = f.read()
        
        print("🔄 开始执行数据库迁移...")
        
        with engine.connect() as conn:
            # 执行迁移SQL
            conn.execute(text(migration_sql))
            conn.commit()
        
        print("✅ 数据库迁移执行成功！")
        print("📊 变更内容:")
        print("   - 删除字段: prediction_5day, change_percent_5day, actual_price_5day, actual_change_percent_5day")
        print("   - 添加字段: prediction_2day, change_percent_2day, actual_price_2day, actual_change_percent_2day")
        print("   - 历史数据: prediction_2day设置为0，5天数据已丢弃")
        
        return True
        
    except Exception as e:
        print(f"❌ 迁移执行失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = run_migration()
    sys.exit(0 if success else 1)

