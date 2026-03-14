#!/usr/bin/env python3
"""
数据库迁移执行脚本
执行第72号迁移文件 - 添加新闻情感分析相关表
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from app.core.database import SessionLocal
from sqlalchemy import text
from dotenv import load_dotenv

load_dotenv()

def run_migration():
    """执行数据库迁移"""
    print("=" * 80)
    print("开始执行数据库迁移 72 - 新闻情感分析相关表")
    print("=" * 80)

    migrations = [
        ('72_add_news_sentiment_tables.sql', '添加新闻情感分析相关表（news_articles, news_sentiments）')
    ]

    db = SessionLocal()

    try:
        for filename, description in migrations:
            print(f"\n执行迁移: {filename}")
            print(f"描述: {description}")
            print("-" * 80)

            try:
                filepath = os.path.join(os.path.dirname(__file__), 'database', 'migrations', filename)
                if not os.path.exists(filepath):
                    print(f"❌ 迁移文件不存在: {filepath}")
                    return False

                with open(filepath, 'r', encoding='utf-8') as f:
                    sql_content = f.read()

                try:
                    db.execute(text(sql_content))
                    db.commit()
                    print(f"  ✅ SQL迁移执行成功")
                except Exception as e:
                    error_msg = str(e)
                    if any(keyword in error_msg.lower() for keyword in [
                        'already exists', 'duplicate', 'column.*already exists', 'relation.*already exists'
                    ]):
                        print(f"  ⚠️  表或列已存在，跳过: {error_msg[:80]}")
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
