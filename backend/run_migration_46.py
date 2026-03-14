#!/usr/bin/env python3
"""
执行AI KNN报告表创建迁移脚本
创建ai_knn_report表，包含序号、创建时间和AI报告字段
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
    migration_file = project_root / "database" / "migrations" / "46_create_ai_knn_report_table.sql"
    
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
        print("📊 创建内容:")
        print("   - 表名: ai_knn_report")
        print("   - 字段: id (BIGSERIAL PRIMARY KEY)")
        print("   - 字段: created_at (TIMESTAMP WITH TIME ZONE)")
        print("   - 字段: ai_report (TEXT)")
        print("   - 索引: created_at DESC, id")
        
        return True
        
    except Exception as e:
        print(f"❌ 迁移执行失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = run_migration()
    sys.exit(0 if success else 1)

