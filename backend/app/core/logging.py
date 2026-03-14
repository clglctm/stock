import logging
import os
from logging.handlers import RotatingFileHandler
from app.core.config import settings

def setup_logging():
    """配置应用日志系统"""
    
    # 创建日志目录
    log_dir = os.path.dirname(settings.LOG_FILE)
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
    
    # 创建根日志器
    logger = logging.getLogger()
    logger.setLevel(getattr(logging, settings.LOG_LEVEL))
    
    # 清除现有处理器
    logger.handlers.clear()
    
    # 文件处理器（带轮转）
    file_handler = RotatingFileHandler(
        filename=settings.LOG_FILE,
        maxBytes=settings.LOG_MAX_SIZE,
        backupCount=settings.LOG_BACKUP_COUNT,
        encoding='utf-8'
    )
    file_formatter = logging.Formatter(settings.LOG_FORMAT)
    file_handler.setFormatter(file_formatter)
    file_handler.setLevel(logging.INFO)
    
    # 控制台处理器
    console_handler = logging.StreamHandler()
    console_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    console_handler.setFormatter(console_formatter)
    console_handler.setLevel(getattr(logging, settings.LOG_LEVEL))
    
    # 添加处理器
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    # 设置第三方库日志级别
    logging.getLogger("uvicorn").setLevel(logging.INFO)
    logging.getLogger("sqlalchemy").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    
    return logger

def get_logger(name: str = __name__) -> logging.Logger:
    """获取日志器"""
    return logging.getLogger(name)

# API访问日志记录器
class APILoggerMiddleware:
    """API访问日志中间件"""
    
    def __init__(self, app):
        self.app = app
        self.logger = get_logger("api_access")
    
    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            # 记录请求开始
            method = scope["method"]
            path = scope["path"]
            client_ip = scope.get("client", ["unknown", None])[0]
            
            self.logger.info(f"API Request: {method} {path} from {client_ip}")
            
            # 调用下一个中间件
            await self.app(scope, receive, send)
        else:
            await self.app(scope, receive, send)