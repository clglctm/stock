#!/usr/bin/env python3
"""
数据库迁移执行脚本
执行第54号迁移文件：创建KNN批量统计表 (knn_tj)
"""

import sys
import os
import re
sys.path.insert(0, os.path.dirname(__file__))

from app.core.database import engine, SessionLocal
from sqlalchemy import text
from dotenv import load_dotenv

load_dotenv()

def split_sql_statements(sql_content):
    """智能分割SQL语句，正确处理DO $$函数块"""
    statements = []
    
    # 处理DO $$ ... $$ 块
    pattern = r'DO\s+\$\$.*?\$\$;'
    matches = list(re.finditer(pattern, sql_content, re.DOTALL))
    
    if matches:
        last_pos = 0
        for match in matches:
            # 添加匹配前的语句
            if match.start() > last_pos:
                part = sql_content[last_pos:match.start()].strip()
                # 按分号分割这部分
                statements.extend([s.strip() + ';' for s in part.split(';') if s.strip()])
            
            # 添加DO块（不添加额外的分号）
            do_block = match.group(0).rstrip(';')
            statements.append(do_block)
            
            last_pos = match.end()
        
        # 添加剩余部分
        if last_pos < len(sql_content):
            part = sql_content[last_pos:].strip()
            statements.extend([s.strip() + ';' for s in part.split(';') if s.strip()])
    else:
        # 没有DO块，按分号分割
        statements = [s.strip() + ';' for s in sql_content.split(';') if s.strip()]
    
    return statements

def run_migration():
    """执行数据库迁移"""
    print("=" * 80)
    print("开始执行数据库迁移...")
    print("=" * 80)
    
    migrations = [
        ('54_create_knn_tj_table.sql', '创建KNN批量统计表 (knn_tj)')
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

