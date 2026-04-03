# 加载环境变量（必须在导入其他模块之前）
from dotenv import load_dotenv
load_dotenv()

"""
股票分析大师系统 - 主应用入口
=====================================

这是股票分析大师系统的FastAPI主应用入口文件，负责：
1. 初始化FastAPI应用实例
2. 配置CORS中间件和异常处理
3. 注册API路由
4. 管理应用生命周期事件（启动/关闭）
5. 提供系统健康检查接口

技术栈：
- FastAPI: 现代Python Web框架
- SQLAlchemy: ORM数据库操作
- PostgreSQL: 主数据库
- Redis: 缓存系统
- AkShare: 主要数据源
- DeepSeek: AI分析模型

作者: 股票分析大师团队
版本: v3.0
创建时间: 2025-01-14
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging
import asyncio

from app.core.config import settings
from app.api.v1.api import api_router
from app.core.exceptions import (
    StockAnalysisException, stock_analysis_exception_handler
)
from app.core.service_manager import service_manager
from app.core.logging import setup_logging, APILoggerMiddleware
from app.services.data_source_manager import data_source_manager, DataSourceType

# 导入调度管理器
from app.services.scheduler_manager import scheduler_manager
from app.tasks.progressive_data_update import run_progressive_update_sync

# 初始化日志系统
setup_logging()
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="股票智能分析系统 API - 为个人投资者提供AI驱动的专业股票分析服务",
    openapi_url=f"{settings.API_V1_STR}/openapi.json"
)

# 设置CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册异常处理器
@app.exception_handler(StockAnalysisException)
async def handle_stock_analysis_exception(request: Request, exc: StockAnalysisException):
    return await stock_analysis_exception_handler(request, exc)

# 添加API访问日志中间件
app.add_middleware(APILoggerMiddleware)

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """全局异常处理器"""
    logger.error(f"未处理的异常: {type(exc).__name__} - {str(exc)}", exc_info=True)
    
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "INTERNAL_SERVER_ERROR",
                "message": "系统内部错误",
                "details": "请稍后重试或联系技术支持"
            }
        }
    )

# 注册API路由
app.include_router(api_router, prefix=settings.API_V1_STR)

@app.on_event("startup")
async def startup_event():
    """应用启动事件"""
    logger.info("启动股票智能分析系统...")
    
    try:
        # 初始化服务管理器
        await service_manager.initialize()
        logger.info("服务初始化完成")
        
        # 加载KNN算法配置
        from app.core.knn_config import knn_algorithm_config
        from app.core.database import SessionLocal
        
        db = SessionLocal()
        try:
            await knn_algorithm_config.load_from_db(db)
            logger.info("✅ KNN算法配置已加载")
        except Exception as e:
            logger.error(f"❌ 加载KNN配置失败: {e}")
        finally:
            db.close()
        
        # 系统健康检查
        health_status = await service_manager.health_check()
        logger.info(f"系统健康状态: {health_status['overall']}")
        
        # 注册真实数据源并启动健康监控（确保批量更新走外部源）
        try:
            from app.services.akshare_service import AkShareService
            from app.services.eastmoney_service import eastmoney_service
            from app.services.sina_service import sina_service
            from app.services.yfinance_service import YFinanceService
            from app.services.tencent_service import tencent_service
            from app.services.local_cache_service import local_cache_service

            # AkShare 可能没有全局实例，这里创建一个实例用于注册
            akshare_service = AkShareService()
            data_source_manager.register_data_source(akshare_service)
            data_source_manager.register_data_source(eastmoney_service)
            data_source_manager.register_data_source(sina_service)
            
            # 注册YFinance服务
            yfinance_service = YFinanceService()
            data_source_manager.register_data_source(yfinance_service)
            
            data_source_manager.register_data_source(tencent_service)
            data_source_manager.register_data_source(local_cache_service)

            # 启动健康监控（异步）
            try:
                await data_source_manager.start_health_monitoring()
            except Exception as e:
                logger.warning(f"数据源健康监控启动失败: {e}")

            # 输出一次数据源状态摘要
            try:
                status_summary = data_source_manager.get_source_status()
                logger.info(f"数据源注册完成: {list(status_summary.keys())}")
            except Exception:
                pass
        except Exception as e:
            logger.error(f"数据源注册失败: {e}")

        # 创建启动任务（异步后台执行）
        from app.services.startup_task_service import startup_task_service
        import os
        
        # 检查是否跳过启动任务
        if os.getenv('SKIP_STARTUP_TASKS', '').lower() != 'true':
            # 完全跳过启动任务：不执行任何数据库操作
            logger.info("检测到 SKIP_STARTUP_TASKS=true，跳过启动任务")
        else:
            logger.info("启动任务将在后台运行")
            # 加载KNN算法配置
            from app.core.knn_config import knn_algorithm_config
            from app.core.database import SessionLocal

            db = SessionLocal()
            try:
                await knn_algorithm_config.load_from_db(db)
                logger.info("✅ KNN算法配置已加载")
            except Exception as e:
                logger.error(f"❌ 加载KNN配置失败: {e}")
            finally:
                db.close()
        # 启动调度器
        scheduler_manager.start()
        
        # 注册渐进式更新任务（每小时执行一次）
        scheduler_manager.add_interval_job(
            func=run_progressive_update_sync,
            job_id='progressive_data_update',
            hours=1,
            minutes=0
        )
        
        logger.info("渐进式数据更新任务已注册（每小时执行一次）")

    except Exception as e:
        logger.error(f"系统启动失败: {e}")
        raise

@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭事件"""
    logger.info("关闭股票智能分析系统...")
    
    try:
        await service_manager.shutdown()
        logger.info("服务关闭完成")
        # 停止调度器
        scheduler_manager.stop()
        logger.info("调度器已停止")
    except Exception as e:
        logger.error(f"服务关闭失败: {e}")

@app.get("/")
async def root():
    """根路径 - 系统信息"""
    return {
        "message": "股票智能分析系统 API", 
        "version": settings.VERSION,
        "environment": settings.ENVIRONMENT,
        "docs_url": "/docs"
    }

@app.get("/health")
async def health_check():
    """系统健康检查"""
    try:
        # 获取系统健康状态
        health_status = await service_manager.health_check()
        
        return {
            "status": "healthy" if health_status['overall'] == 'healthy' else "degraded",
            "system": "股票智能分析系统",
            "version": settings.VERSION,
            "environment": settings.ENVIRONMENT,
            "services": health_status.get('services', {}),
            "initialized": health_status.get('initialized', False)
        }
    except Exception as e:
        logger.error(f"健康检查失败: {e}")
        return {
            "status": "unhealthy",
            "system": "股票智能分析系统",
            "version": settings.VERSION,
            "error": str(e)
        }