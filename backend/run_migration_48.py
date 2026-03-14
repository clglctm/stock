#!/usr/bin/env python3
"""
数据库迁移执行脚本
执行第48号迁移文件 - 重命名或创建 stock_date 表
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
    print("开始执行数据库迁移 48: 重命名或创建 stock_date 表")
    print("=" * 80)
    
    db = SessionLocal()
    
    try:
        filename = '48_rename_stock_data_detail_to_stock_date.sql'
        description = '重命名或创建 stock_date 表'
        
        print(f"\n执行迁移: {filename}")
        print(f"描述: {description}")
        print("-" * 80)
        
        try:
            # 读取SQL文件
            filepath = os.path.join(os.path.dirname(__file__), 'database', 'migrations', filename)
            with open(filepath, 'r', encoding='utf-8') as f:
                sql_content = f.read()
            
            # 移除行注释（但保留DO块中的注释）
            lines = sql_content.split('\n')
            sql_lines = []
            in_do_block = False
            for line in lines:
                if 'DO $$' in line:
                    in_do_block = True
                    sql_lines.append(line)
                elif '$$;' in line or 'END $$;' in line:
                    in_do_block = False
                    sql_lines.append(line)
                elif in_do_block:
                    # DO块内保留所有行
                    sql_lines.append(line)
                else:
                    # DO块外移除注释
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
                        'already exists', 'duplicate', 'relation ".*" already exists'
                    ]):
                        print(f"  ⚠️  语句 {i} 跳过: {error_msg[:80]}")
                        db.rollback()
                    else:
                        print(f"  ❌ 语句 {i} 执行失败: {error_msg[:100]}")
                        # 打印SQL语句的前150个字符
                        print(f"     SQL: {sql[:150]}...")
                        raise
            
            print(f"✅ {filename} 迁移完成\n")
            
            # 验证表是否存在
            result = db.execute(text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_name = 'stock_date'
            """))
            if result.fetchone():
                print("✅ 验证成功: stock_date 表已创建/重命名")
            else:
                print("⚠️  警告: 未找到 stock_date 表，请检查迁移是否成功")
            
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

