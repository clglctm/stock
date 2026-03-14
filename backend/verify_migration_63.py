#!/usr/bin/env python3
"""
验证第63号迁移是否成功
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from app.core.database import SessionLocal
from sqlalchemy import text
from dotenv import load_dotenv

load_dotenv()

def verify_migration():
    """验证迁移是否成功"""
    db = SessionLocal()
    try:
        # 检查表是否存在
        result = db.execute(text("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public' 
            AND table_name = 'month_zdtj';
        """))
        table_exists = result.fetchone() is not None
        print(f'表 month_zdtj 是否存在: {table_exists}')
        
        if table_exists:
            # 检查记录数量
            result = db.execute(text('SELECT COUNT(*) FROM month_zdtj'))
            count = result.fetchone()[0]
            print(f'表 month_zdtj 中的记录数: {count}')
            
            # 显示所有记录
            result = db.execute(text('SELECT month, up_probability, down_probability, total_trading_days FROM month_zdtj ORDER BY month'))
            print('\n所有记录:')
            for row in result:
                print(f'  月份: {row[0]}, 上涨概率: {row[1]}, 下跌概率: {row[2]}, 总交易天数: {row[3]}')
            
            # 检查索引
            result = db.execute(text("""
                SELECT indexname 
                FROM pg_indexes 
                WHERE tablename = 'month_zdtj';
            """))
            indexes = [row[0] for row in result]
            print(f'\n索引: {indexes}')
            
            return True
        else:
            print('❌ 表 month_zdtj 不存在！')
            return False
    except Exception as e:
        print(f'❌ 验证失败: {e}')
        import traceback
        traceback.print_exc()
        return False
    finally:
        db.close()

if __name__ == '__main__':
    success = verify_migration()
    sys.exit(0 if success else 1)
