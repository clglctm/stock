from fastapi import Depends
from sqlalchemy.orm import Session
from app.core.database import get_db

# 通用依赖注入
def get_current_db(db: Session = Depends(get_db)) -> Session:
    """获取当前数据库会话"""
    return db