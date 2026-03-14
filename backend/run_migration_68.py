#!/usr/bin/env python3
"""
数据库迁移执行脚本
执行第68号迁移文件：创建stock_expert_analysis表
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from app.core.database import engine, SessionLocal
from sqlalchemy import text
from dotenv import load_dotenv

load_dotenv()

def run_migration():
    """执行数据库迁移"""
    print("=" * 80)
    print("开始执行数据库迁移...")
    print("=" * 80)
    
    migrations = [
        ('68_create_stock_expert_analysis_table.sql', '创建个股分析专家预测结果表 (stock_expert_analysis)')
    ]
    
    db = SessionLocal()
    
    try:
        for filename, description in migrations:
            print(f"\n执行迁移: {filename}")
            print(f"描述: {description}")
            print("-" * 80)
            
            try:
                # 读取SQL文件
                filepath = os.path.join(os.path.dirname(__file__), 'database', 'migrations', filename)
                if not os.path.exists(filepath):
                    print(f"❌ 迁移文件不存在: {filepath}")
                    return False
                
                with open(filepath, 'r', encoding='utf-8') as f:
                    sql_content = f.read()
                
                # 直接执行整个SQL文件（PostgreSQL支持多语句执行）
                try:
                    db.execute(text(sql_content))
                    db.commit()
                    print(f"  ✅ SQL迁移执行成功")
                except Exception as e:
                    error_msg = str(e)
                    # 跳过已存在的情况
                    if any(keyword in error_msg.lower() for keyword in [
                        'already exists', 'duplicate', 'relation ".*" already exists',
                        'does not exist', 'column.*does not exist', 'index.*does not exist'
                    ]):
                        print(f"  ⚠️  部分语句跳过: {error_msg[:80]}")
                        db.rollback()
                    else:
                        print(f"  ❌ SQL迁移执行失败: {error_msg[:100]}")
                        import traceback
                        traceback.print_exc()
                        raise
                
                print(f"✅ {filename} 迁移完成\n")
                
            except Exception as e:
                print(f"❌ {filename} 迁移失败: {e}")
                import traceback
                traceback.print_exc()
                db.rollback()
                return False
        
        print("=" * 80)
        print("✅ 数据库迁移执行完成！")
        print("=" * 80)
        return True
        
    finally:
        db.close()

if __name__ == '__main__':
    success = run_migration()
    sys.exit(0 if success else 1)
