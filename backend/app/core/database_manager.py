"""
简化的数据库管理器
提供基本的数据库连接管理功能
"""
import logging
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from typing import Optional

logger = logging.getLogger(__name__)

class DatabaseManager:
    """简化的数据库管理器"""
    
    def __init__(self):
        self._engine: Optional[object] = None
        self._session_factory: Optional[object] = None
        self._base = declarative_base()
        self._initialize_database()
    
    def _initialize_database(self):
        """初始化数据库连接"""
        try:
            from app.core.config_manager import config_manager
            database_url = config_manager.get_database_url()
            self._create_engine(database_url)
            logger.info("数据库管理器初始化成功")
        except Exception as e:
            logger.error(f"数据库管理器初始化失败: {e}")
            raise
    
    def _create_engine(self, database_url: str):
        """创建数据库引擎"""
        try:
            # 将 postgresql:// 替换为 postgresql+psycopg:// 以使用 psycopg3
            if database_url.startswith('postgresql://'):
                database_url = 'postgresql+psycopg://' + database_url[len('postgresql://'):]
            self._engine = create_engine(
                database_url,
                pool_pre_ping=True,
                pool_recycle=300,
                pool_size=30,  # 恢复连接池大小
                max_overflow=20,  # 恢复最大溢出连接数
                pool_timeout=120,  # 连接超时时间
                echo=False
            )
            self._session_factory = sessionmaker(
                autocommit=False, 
                autoflush=False, 
                bind=self._engine
            )
            logger.info(f"数据库引擎创建成功")
        except Exception as e:
            logger.error(f"创建数据库引擎失败: {e}")
            raise
    
    def get_engine(self):
        """获取数据库引擎"""
        if not self._engine:
            raise RuntimeError("数据库引擎未初始化")
        return self._engine
    
    def get_session_factory(self):
        """获取会话工厂"""
        if not self._session_factory:
            raise RuntimeError("数据库会话工厂未初始化")
        return self._session_factory
    
    def get_base(self):
        """获取Base类"""
        return self._base
    
    def test_connection(self) -> bool:
        """测试数据库连接"""
        try:
            if not self._engine:
                return False
            
            from sqlalchemy import text
            with self._engine.connect() as conn:
                result = conn.execute(text("SELECT 1"))
                result.fetchone()
            
            logger.info("数据库连接测试成功")
            return True
            
        except Exception as e:
            logger.error(f"数据库连接测试失败: {e}")
            return False
    
    def health_check(self) -> dict:
        """数据库健康检查"""
        try:
            is_connected = self.test_connection()
            return {
                "status": "healthy" if is_connected else "unhealthy",
                "connected": is_connected,
                "engine_info": str(self._engine.url) if self._engine else None
            }
        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
                "connected": False
            }

# 创建全局数据库管理器实例
database_manager = DatabaseManager()