"""
DQN清理API
==========
提供DQN数据清理相关的API端点
"""

import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.dqn_schema import CleanupResponse
from app.services.dqn.cleanup_service import DQNCleanupService

logger = logging.getLogger(__name__)

router = APIRouter()


def get_cleanup_service(db: Session = Depends(get_db)) -> DQNCleanupService:
    """获取清理服务实例"""
    return DQNCleanupService(db=db)


@router.delete("/cleanup/clear-all/{stock_code}", response_model=CleanupResponse)
async def clear_all_data(
    stock_code: str,
    cleanup_service: DQNCleanupService = Depends(get_cleanup_service)
):
    """
    清除指定股票的所有DQN数据
    
    包括：
    - 所有模型版本及其文件
    - 所有交易信号
    - 所有训练配置
    
    注意：此操作不可逆，会删除所有数据，不保留最新版本
    """
    try:
        logger.info(f"收到清除所有数据请求: {stock_code}")
        
        result = await cleanup_service.clear_all_for_stock(stock_code=stock_code)
        
        if not result.get("success"):
            raise HTTPException(
                status_code=500,
                detail=result.get("error", "清除数据失败")
            )
        
        return CleanupResponse(
            success=True,
            stock_code=stock_code,
            deleted_models=result.get("deleted_models", 0),
            deleted_signals=result.get("deleted_signals", 0),
            deleted_configs=result.get("deleted_configs", 0),
            message=result.get("message", "清除完成")
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"清除数据失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"清除数据失败: {str(e)}")
