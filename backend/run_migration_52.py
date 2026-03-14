#!/usr/bin/env python3
"""
数据库迁移执行脚本
执行第52号迁移文件 - 删除 knn_batch_predict 表中的 sequence_number 和 magic_score 字段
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
        ('52_remove_knn_batch_predict_magic_fields.sql', '删除 knn_batch_predict 表中的 sequence_number 和 magic_score 字段')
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
                with open(filepath, 'r', encoding='utf-8') as f:
                    sql_content = f.read()
                
                # 移除行注释
                lines = sql_content.split('\n')
                sql_lines = []
                for line in lines:
                    # 移除以--开头的注释
                    if '--' in line:
                        line = line[:line.index('--')]
                    if line.strip():
                        sql_lines.append(line)
                
                sql_content_clean = '\n'.join(sql_lines)
                
                # 使用智能分割
                sql_statements = split_sql_statements(sql_content_clean)
                
                # 执行每个SQL语句
                for i, sql in enumerate(sql_statements, 1):
                    if not sql:
                        continue
                    
                    # 移除末尾的分号（如果存在）以兼容 DO $$ 块
                    if sql.endswith(';') and not sql.strip().startswith('DO'):
                        sql = sql.rstrip(';')
                    
                    try:
                        db.execute(text(sql))
                        db.commit()
                        print(f"  ✅ 语句 {i} 执行成功")
                    except Exception as e:
                        error_msg = str(e)
                        # 跳过已存在的情况
                        if any(keyword in error_msg.lower() for keyword in [
                            'already exists', 'duplicate', 'relation ".*" already exists',
                            'does not exist', 'column.*does not exist', 'index.*does not exist'
                        ]):
                            print(f"  ⚠️  语句 {i} 跳过: {error_msg[:80]}")
                            db.rollback()
                        else:
                            print(f"  ❌ 语句 {i} 执行失败: {error_msg[:100]}")
                            # 打印SQL语句的前150个字符
                            print(f"     SQL: {sql[:150]}...")
                            raise
                
                print(f"✅ {filename} 迁移完成\n")
                
            except Exception as e:
                print(f"❌ {filename} 迁移失败: {e}")
                import traceback
                traceback.print_exc()
                db.rollback()
                break
        
        print("=" * 80)
        print("✅ 数据库迁移执行完成！")
        print("=" * 80)
        
    finally:
        db.close()

if __name__ == '__main__':
    run_migration()

