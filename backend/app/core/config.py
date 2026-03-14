import os
from typing import List
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "股票智能分析系统"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    
    # 数据库配置
    DATABASE_URL: str = os.getenv("DATABASE_URL", "postgresql://chenli:password@localhost:5432/stock_analysis")
    
    # Redis配置
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379")
    
    # CORS配置
    BACKEND_CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:3001", "http://127.0.0.1:3001", "http://localhost:3002", "http://127.0.0.1:3002", "http://localhost:8000", "http://127.0.0.1:8000"]
    
    # AI服务配置
    DEEPSEEK_API_KEY: str = os.getenv("DEEPSEEK_API_KEY", "sk-82a91e5e3fda4dff95e51a64ff995f1d")
    DEEPSEEK_API_URL: str = os.getenv("DEEPSEEK_API_URL", "https://api.deepseek.com/v1")
    DEEPSEEK_MODEL: str = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
    
    QWEN_API_KEY: str = os.getenv("QWEN_API_KEY", "sk-test-key")
    QWEN_API_URL: str = os.getenv("QWEN_API_URL", "http://36.213.69.43:8000/v1")
    QWEN_MODEL: str = os.getenv("QWEN_MODEL", "llm")
    
    # AI模型选择配置
    AI_SELECTED_MODEL: str = os.getenv("AI_SELECTED_MODEL", "deepseek")  # 可选: deepseek, qwen
    
    # AI请求配置
    AI_REQUEST_TIMEOUT: int = int(os.getenv("AI_REQUEST_TIMEOUT", "60"))
    AI_MAX_RETRIES: int = int(os.getenv("AI_MAX_RETRIES", "3"))
    AI_RATE_LIMIT_PER_MINUTE: int = int(os.getenv("AI_RATE_LIMIT_PER_MINUTE", "20"))
    AI_CACHE_TTL: int = int(os.getenv("AI_CACHE_TTL", "1800"))  # 30分钟
    
    # 多模型融合配置
    FUSION_DEFAULT_DEEPSEEK_WEIGHT: float = float(os.getenv("FUSION_DEFAULT_DEEPSEEK_WEIGHT", "0.6"))
    FUSION_DEFAULT_QWEN_WEIGHT: float = float(os.getenv("FUSION_DEFAULT_QWEN_WEIGHT", "0.4"))
    FUSION_CONFIDENCE_THRESHOLD: float = float(os.getenv("FUSION_CONFIDENCE_THRESHOLD", "0.7"))
    
    # 安全配置
    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-secret-key-here-change-in-production")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # 缓存配置
    CACHE_TTL: int = 3600  # 1小时
    CACHE_MAX_SIZE: int = 1000
    
    # 神奇排序配置
    MAGIC_SORT_DATA_FRESHNESS_THRESHOLD: int = 3600  # 神奇排序数据时效性阈值（秒），默认1小时
    
    # API配置
    API_REQUEST_TIMEOUT: int = 30  # API请求超时时间(秒)
    API_RATE_LIMIT: int = 100  # API请求频率限制(每分钟)
    API_RATE_LIMIT_WINDOW: int = 60  # 频率限制时间窗口(秒)
    
    # 日志配置
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    LOG_FILE: str = "logs/stock_analysis.log"
    LOG_MAX_SIZE: int = 10 * 1024 * 1024  # 10MB
    LOG_BACKUP_COUNT: int = 5
    
    # 监控配置
    ENABLE_METRICS: bool = True
    METRICS_PORT: int = 9090
    HEALTH_CHECK_INTERVAL: int = 30  # 健康检查间隔(秒)
    
    # 应用配置
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    
    class Config:
        env_file = ".env"
        extra = "ignore"  # 忽略额外字段

settings = Settings()