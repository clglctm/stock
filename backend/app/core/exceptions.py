from fastapi import HTTPException, status
from typing import Optional, Dict, Any, List
import logging

logger = logging.getLogger(__name__)

class StockAnalysisException(Exception):
    """股票分析系统基础异常类"""
    
    def __init__(
        self, 
        message: str, 
        error_code: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        suggestions: Optional[List[str]] = None
    ):
        self.message = message
        self.error_code = error_code or "UNKNOWN_ERROR"
        self.details = details or {}
        self.suggestions = suggestions or []
        super().__init__(self.message)

class StockCodeValidationError(StockAnalysisException):
    """股票代码验证错误"""
    
    def __init__(self, stock_code: str, message: str = None):
        default_message = f"股票代码格式错误: {stock_code}"
        super().__init__(
            message=message or default_message,
            error_code="INVALID_STOCK_CODE",
            details={"stock_code": stock_code},
            suggestions=[
                "检查股票代码是否正确",
                "确保格式为6位数字或SH/SZ前缀",
                "尝试使用搜索功能查找正确代码"
            ]
        )

class DataSourceError(StockAnalysisException):
    """数据源错误"""
    
    def __init__(self, source: str, message: str = None):
        default_message = f"数据源 {source} 暂时不可用"
        super().__init__(
            message=message or default_message,
            error_code="DATA_SOURCE_ERROR",
            details={"source": source},
            suggestions=[
                "稍后重试",
                "检查网络连接",
                "联系技术支持"
            ]
        )

class TechnicalAnalysisError(StockAnalysisException):
    """技术分析错误"""
    
    def __init__(self, indicator: str, message: str = None):
        default_message = f"技术指标 {indicator} 计算失败"
        super().__init__(
            message=message or default_message,
            error_code="TECHNICAL_ANALYSIS_ERROR",
            details={"indicator": indicator},
            suggestions=[
                "检查数据是否充足",
                "确认技术指标参数正确",
                "尝试其他技术指标"
            ]
        )

class CacheError(StockAnalysisException):
    """缓存错误"""
    
    def __init__(self, operation: str, message: str = None):
        default_message = f"缓存操作失败: {operation}"
        super().__init__(
            message=message or default_message,
            error_code="CACHE_ERROR",
            details={"operation": operation},
            suggestions=[
                "系统将降级为直接数据访问",
                "如果问题持续，请联系技术支持"
            ]
        )

class RateLimitError(StockAnalysisException):
    """请求频率限制错误"""
    
    def __init__(self, limit: int, window: str, message: str = None):
        default_message = f"请求频率超限: {limit}次/{window}"
        super().__init__(
            message=message or default_message,
            error_code="RATE_LIMIT_EXCEEDED",
            details={"limit": limit, "window": window},
            suggestions=[
                "减少请求频率",
                "稍后重试",
                "考虑使用批量接口"
            ]
        )

class IPBannedException(StockAnalysisException):
    """IP封禁异常"""
    
    def __init__(self, source: str = "akshare", message: str = None):
        default_message = f"IP已被 {source} 封禁，系统将自动切换到备用数据源"
        super().__init__(
            message=message or default_message,
            error_code="IP_BANNED",
            details={"source": source},
            suggestions=[
                "系统已自动切换到备用数据源",
                "等待一段时间后IP封禁可能自动解除",
                "如需使用代理，请配置代理池"
            ]
        )

class AIServiceError(StockAnalysisException):
    """AI服务错误"""
    
    def __init__(self, message: str, model: str = "unknown"):
        super().__init__(
            message=message,
            error_code="AI_SERVICE_ERROR",
            details={"model": model},
            suggestions=[
                "稍后重试",
                "尝试其他AI模型",
                "使用传统技术分析"
            ]
        )

class StartupTaskError(StockAnalysisException):
    """启动任务执行错误"""
    
    def __init__(self, message: str, task: str = "unknown"):
        super().__init__(
            message=message,
            error_code="STARTUP_TASK_ERROR",
            details={"task": task},
            suggestions=[
                "检查系统日志",
                "重启系统",
                "联系技术支持"
            ]
        )

class KlineDataDownloadError(StockAnalysisException):
    """K线数据下载错误"""
    
    def __init__(self, stock_code: str, message: str = None):
        default_message = f"下载股票{stock_code}的K线数据失败"
        super().__init__(
            message=message or default_message,
            error_code="KLINE_DOWNLOAD_ERROR",
            details={"stock_code": stock_code},
            suggestions=[
                "检查股票代码是否正确",
                "稍后重试",
                "检查网络连接"
            ]
        )

class BatchPredictionError(StockAnalysisException):
    """批量预测错误"""
    
    def __init__(self, message: str, failed_count: int = 0):
        super().__init__(
            message=message,
            error_code="BATCH_PREDICTION_ERROR",
            details={"failed_count": failed_count},
            suggestions=[
                "检查系统日志获取详细错误",
                "确保有足够的历史数据",
                "尝试单个股票预测"
            ]
        )

def create_http_exception(
    exc: StockAnalysisException,
    status_code: int = status.HTTP_400_BAD_REQUEST
) -> HTTPException:
    """将自定义异常转换为HTTP异常"""
    
    detail = {
        "error": {
            "code": exc.error_code,
            "message": exc.message,
            "details": exc.details,
            "suggestions": exc.suggestions,
            "documentation": "https://docs.stockapi.com/errors"
        }
    }
    
    return HTTPException(status_code=status_code, detail=detail)

def map_exception_to_http_status(exc: StockAnalysisException) -> int:
    """将自定义异常映射到HTTP状态码"""
    
    mapping = {
        "INVALID_STOCK_CODE": status.HTTP_400_BAD_REQUEST,
        "DATA_SOURCE_ERROR": status.HTTP_503_SERVICE_UNAVAILABLE,
        "TECHNICAL_ANALYSIS_ERROR": status.HTTP_422_UNPROCESSABLE_ENTITY,
        "CACHE_ERROR": status.HTTP_500_INTERNAL_SERVER_ERROR,
        "RATE_LIMIT_EXCEEDED": status.HTTP_429_TOO_MANY_REQUESTS,
        "AI_SERVICE_ERROR": status.HTTP_503_SERVICE_UNAVAILABLE,
    }
    
    return mapping.get(exc.error_code, status.HTTP_500_INTERNAL_SERVER_ERROR)

from fastapi import Request
from fastapi.responses import JSONResponse

async def stock_analysis_exception_handler(request: Request, exc: StockAnalysisException) -> JSONResponse:
    """股票分析异常处理器"""
    
    # 记录异常日志
    logger.error(
        f"股票分析异常: {exc.error_code} - {exc.message}",
        extra={
            "error_code": exc.error_code,
            "details": exc.details,
            "path": str(request.url)
        }
    )
    
    # 转换为HTTP响应
    status_code = map_exception_to_http_status(exc)
    
    detail = {
        "error": {
            "code": exc.error_code,
            "message": exc.message,
            "details": exc.details,
            "suggestions": exc.suggestions,
            "documentation": "https://docs.stockapi.com/errors"
        }
    }
    
    return JSONResponse(
        status_code=status_code,
        content=detail
    )

class ExceptionLogger:
    """异常日志记录器"""
    
    @staticmethod
    def log_exception(
        exc: Exception,
        context: str = "unknown",
        extra_info: Optional[Dict[str, Any]] = None
    ):
        """记录异常信息"""
        
        logger.error(
            f"异常发生 [{context}]: {type(exc).__name__} - {str(exc)}",
            extra={
                "exception_type": type(exc).__name__,
                "context": context,
                "extra_info": extra_info or {},
            },
            exc_info=True
        )
    
    @staticmethod
    def log_warning(
        message: str,
        context: str = "unknown",
        extra_info: Optional[Dict[str, Any]] = None
    ):
        """记录警告信息"""
        
        logger.warning(
            f"警告 [{context}]: {message}",
            extra={
                "context": context,
                "extra_info": extra_info or {},
            }
        )


# 财务数据相关异常类
class FinancialDataError(StockAnalysisException):
    """财务数据错误"""
    
    def __init__(self, message: str = None, stock_code: str = None):
        default_message = "财务数据获取失败"
        super().__init__(
            message=message or default_message,
            error_code="FINANCIAL_DATA_ERROR",
            details={"stock_code": stock_code} if stock_code else {},
            suggestions=[
                "检查股票代码是否正确",
                "稍后重试",
                "尝试使用其他数据源"
            ]
        )


class DataQualityError(StockAnalysisException):
    """数据质量错误"""
    
    def __init__(self, message: str = None, quality_score: float = None):
        default_message = "财务数据质量不符合要求"
        super().__init__(
            message=message or default_message,
            error_code="DATA_QUALITY_ERROR",
            details={"quality_score": quality_score} if quality_score else {},
            suggestions=[
                "数据质量较低，建议使用其他数据源",
                "稍后重试获取更新数据",
                "联系管理员检查数据源状态"
            ]
        )


class FinancialCalculationError(StockAnalysisException):
    """财务计算错误"""
    
    def __init__(self, calculation_type: str, message: str = None):
        default_message = f"{calculation_type} 计算失败"
        super().__init__(
            message=message or default_message,
            error_code="FINANCIAL_CALCULATION_ERROR",
            details={"calculation_type": calculation_type},
            suggestions=[
                "检查财务数据是否完整",
                "确保数据格式正确",
                "稍后重试计算"
            ]
        )


class BatchProcessingError(StockAnalysisException):
    """批量处理错误"""
    
    def __init__(self, message: str = None, success_count: int = 0, error_count: int = 0):
        default_message = f"批量处理完成，成功{success_count}个，失败{error_count}个"
        super().__init__(
            message=message or default_message,
            error_code="BATCH_PROCESSING_ERROR",
            details={
                "success_count": success_count,
                "error_count": error_count
            },
            suggestions=[
                "检查失败的股票代码",
                "部分成功的数据已保存",
                "可以单独处理失败的股票"
            ]
        )