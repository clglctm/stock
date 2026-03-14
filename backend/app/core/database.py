from sqlalchemy.orm import Session
from app.core.database_manager import database_manager

# 使用数据库管理器
engine = database_manager.get_engine()
SessionLocal = database_manager.get_session_factory()
Base = database_manager.get_base()

def get_db():
    """数据库会话依赖"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()