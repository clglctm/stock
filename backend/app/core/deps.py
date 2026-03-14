from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.core.config import settings
from app.services.stock_service import StockDataService
from app.services.technical_service import technical_service
import logging

logger = logging.getLogger(__name__)

def get_db() -> Session:
    """获取数据库会话依赖"""
    db = SessionLocal()
    try:
        yield db
    except Exception as e:
        logger.error(f"数据库会话错误: {type(e).__name__}: {e}")
        logger.error(f"异常详细信息: {repr(e)}")
        try:
            db.rollback()
        except Exception as rollback_error:
            logger.error(f"数据库回滚失败: {rollback_error}")
        
        # 如果异常本身就是HTTPException，直接重新抛出
        if isinstance(e, HTTPException):
            logger.error(f"重新抛出HTTPException: {e.detail}")
            raise e
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"数据库连接错误: {type(e).__name__}: {str(e)}"
        )
    finally:
        db.close()

def get_stock_service() -> StockDataService:
    """获取股票数据服务依赖"""
    try:
        return StockDataService()
    except Exception as e:
        logger.error(f"股票服务初始化失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="股票数据服务不可用"
        )

def get_technical_service():
    """获取技术分析服务依赖"""
    try:
        return technical_service
    except Exception as e:
        logger.error(f"技术分析服务错误: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="技术分析服务暂时不可用"
        )

def validate_stock_code_dependency(stock_code: str) -> str:
    """股票代码验证依赖"""
    from app.utils.helpers import validate_stock_code, normalize_stock_code
    
    normalized_code = normalize_stock_code(stock_code)
    if not validate_stock_code(normalized_code):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "INVALID_STOCK_CODE",
                "message": "股票代码格式错误",
                "details": "期望格式: 6位数字或'SH/SZ'前缀",
                "examples": ["000001", "SH600519", "SZ000002"]
            }
        )
    return normalized_code

class CommonDeps:
    """简化的公共依赖集合"""
    
    def __init__(
        self,
        db: Session = Depends(get_db),
        stock_service: StockDataService = Depends(get_stock_service)
    ):
        self.db = db
        self.stock_service = stock_service

def get_common_deps(
    db: Session = Depends(get_db),
    stock_service: StockDataService = Depends(get_stock_service)
) -> CommonDeps:
    """获取简化的公共依赖"""
    return CommonDeps(db=db, stock_service=stock_service)