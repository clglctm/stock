#!/usr/bin/env python3
"""
数据库初始化脚本
创建所有必要的数据库表
"""
import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

# 设置数据库URL
os.environ["DATABASE_URL"] = "postgresql://chenli:011235@localhost:5432/stockdb"

# 导入所有模型以确保它们被注册
from app.models.stock import Stock, StockData
from app.models.analysis import AnalysisRecord
from app.models.ai_models import AIAnalysisRecord, AILearningFeedback
from app.core.database import Base, engine

def init_database():
    """初始化数据库"""
    try:
        print("正在创建数据库表...")
        
        # 创建所有表
        Base.metadata.create_all(bind=engine)
        
        print("✅ 数据库表创建成功！")
        
        # 验证表是否创建成功
        with engine.connect() as conn:
            result = conn.execute(text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public'
                ORDER BY table_name;
            """))
            
            tables = [row[0] for row in result]
            print(f"📋 已创建的表: {', '.join(tables)}")
            
        return True
        
    except Exception as e:
        print(f"❌ 数据库初始化失败: {e}")
        return False

if __name__ == "__main__":
    success = init_database()
    sys.exit(0 if success else 1)
