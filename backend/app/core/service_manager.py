import logging
from typing import Dict, Any, Optional
from app.services.stock_service import StockDataService
from app.services.technical_service import technical_service
from app.core.database_manager import database_manager
from app.ai.ai_manager import ai_manager

logger = logging.getLogger(__name__)

class ServiceManager:
    """简化的服务管理器"""
    
    def __init__(self):
        self._services: Dict[str, Any] = {}
        self._initialized = False
        logger.info("简化服务管理器初始化...")
    
    async def initialize(self):
        """初始化核心服务"""
        if self._initialized:
            logger.warning("服务管理器已初始化，跳过重复初始化")
            return
        
        try:
            # 初始化核心服务
            self._services['stock_service'] = StockDataService()
            self._services['technical_service'] = technical_service
            self._services['database_manager'] = database_manager
            self._services['ai_manager'] = ai_manager
            
            self._initialized = True
            logger.info("核心服务初始化完成")
            
        except Exception as e:
            logger.error(f"服务初始化失败: {e}")
            raise
    
    def get_service(self, service_name: str) -> Optional[Any]:
        """获取服务实例"""
        return self._services.get(service_name)
    
    def get_all_services(self) -> Dict[str, Any]:
        """获取所有服务"""
        return self._services.copy()
    
    def is_initialized(self) -> bool:
        """检查是否已初始化"""
        return self._initialized
    
    async def reinitialize_service(self, service_name: str):
        """重新初始化指定服务"""
        try:
            if service_name == 'ai_manager':
                # 重新初始化AI管理器
                ai_manager = self._services.get('ai_manager')
                if ai_manager:
                    ai_manager.reload_config()
                    logger.info("AI管理器重新初始化完成")
            elif service_name == 'database_manager':
                # 重新初始化数据库管理器
                db_manager = self._services.get('database_manager')
                if db_manager:
                    db_manager.reload_config()
                    logger.info("数据库管理器重新初始化完成")
            else:
                logger.warning(f"不支持的服务重新初始化: {service_name}")
        except Exception as e:
            logger.error(f"服务重新初始化失败 {service_name}: {e}")
            raise
    
    async def health_check(self) -> Dict[str, Any]:
        """系统健康检查"""
        health_status = {
            "overall": "healthy",
            "services": {},
            "timestamp": None
        }
        
        try:
            # 检查各个服务的健康状态
            for service_name, service in self._services.items():
                try:
                    # 这里可以根据具体服务添加健康检查逻辑
                    health_status["services"][service_name] = "healthy"
                except Exception as e:
                    health_status["services"][service_name] = f"unhealthy: {str(e)}"
                    health_status["overall"] = "degraded"
            
            # 如果有任何服务不健康，整体状态为degraded
            if any(status != "healthy" for status in health_status["services"].values()):
                health_status["overall"] = "degraded"
                
        except Exception as e:
            health_status["overall"] = "unhealthy"
            health_status["error"] = str(e)
        
        return health_status
    
    async def shutdown(self):
        """关闭服务管理器"""
        try:
            logger.info("开始关闭服务管理器...")
            
            # 关闭各个服务
            for service_name, service in self._services.items():
                try:
                    if hasattr(service, 'shutdown'):
                        await service.shutdown()
                        logger.info(f"服务 {service_name} 关闭成功")
                    elif hasattr(service, 'close'):
                        service.close()
                        logger.info(f"服务 {service_name} 关闭成功")
                except Exception as e:
                    logger.warning(f"关闭服务 {service_name} 时出错: {e}")
            
            # 清空服务字典
            self._services.clear()
            self._initialized = False
            
            logger.info("服务管理器关闭完成")
            
        except Exception as e:
            logger.error(f"关闭服务管理器失败: {e}")
            raise

# 全局服务管理器实例
service_manager = ServiceManager()