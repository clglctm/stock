"""
SQL迁移执行脚本
==================

执行数据库迁移文件

使用方法:
    python scripts/run_migration.py <migration_file>

作者: 股票分析大师团队
"""

import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from sqlalchemy import text
from app.core.database_manager import database_manager


def execute_migration(migration_file: str):
    """
    执行SQL迁移文件

    Args:
        migration_file: SQL迁移文件路径
    """
    print(f"读取迁移文件: {migration_file}")

    with open(migration_file, 'r', encoding='utf-8') as f:
        sql_content = f.read()

    print(f"SQL内容 ({len(sql_content)} 字符)")
    print("-" * 50)

    # 获取数据库引擎
    engine = database_manager.get_engine()

    # 执行迁移
    with engine.connect() as connection:
        try:
            # 分割SQL语句（按分号分隔）
            statements = [s.strip() for s in sql_content.split(';') if s.strip()]

            for i, statement in enumerate(statements, 1):
                if statement:
                    print(f"执行语句 {i}/{len(statements)}...")
                    result = connection.execute(text(statement))
                    connection.commit()
                    print(f"  ✓ 完成")

            print("-" * 50)
            print("✅ 迁移执行成功!")
            return True

        except Exception as e:
            print(f"❌ 迁移执行失败: {e}")
            connection.rollback()
            return False


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("用法: python scripts/run_migration.py <migration_file>")
        print("示例: python scripts/run_migration.py database/migrations/77_create_stock_feature_cache.sql")
        sys.exit(1)

    migration_file = sys.argv[1]

    # 检查文件是否存在
    if not os.path.exists(migration_file):
        print(f"❌ 文件不存在: {migration_file}")
        sys.exit(1)

    # 执行迁移
    success = execute_migration(migration_file)
    sys.exit(0 if success else 1)
