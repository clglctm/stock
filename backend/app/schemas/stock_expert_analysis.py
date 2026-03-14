"""
个股分析专家Schema
==================

定义个股分析专家预测结果的Pydantic Schema：
- StockExpertAnalysisRequest: 请求Schema
- StockExpertAnalysisResponse: 响应Schema
- PredictionResult: 预测结果Schema

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-14
"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import date


class PredictionResult(BaseModel):
    """单个预测结果Schema"""
    price: Optional[float] = Field(None, description="预测价格")
    change_percent: Optional[float] = Field(None, description="预测涨跌幅（小数形式，如0.05表示5%）")
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0, description="置信度（0-1）")


class PredictionsDict(BaseModel):
    """预测结果字典Schema（1d、2d、3d）"""
    d1: Optional[PredictionResult] = Field(None, alias="1d", description="1天预测结果")
    d2: Optional[PredictionResult] = Field(None, alias="2d", description="2天预测结果")
    d3: Optional[PredictionResult] = Field(None, alias="3d", description="3天预测结果")
    
    class Config:
        populate_by_name = True


class StockExpertAnalysisRequest(BaseModel):
    """个股分析专家预测请求Schema"""
    stock_code: str = Field(..., max_length=10, description="股票代码")
    stock_name: Optional[str] = Field(None, max_length=100, description="股票名称（可选）")
    force_query: bool = Field(False, description="强制直接查询，不判断日期")
    force_repredict: bool = Field(False, description="强制重新预测")


class StockExpertAnalysisResponse(BaseModel):
    """个股分析专家预测响应Schema"""
    stock_code: str = Field(..., description="股票代码")
    stock_name: str = Field(..., description="股票名称")
    analysis_date: date = Field(..., description="分析日期（自然日）")
    current_price: float = Field(..., description="当前价格")
    current_trade_date: Optional[date] = Field(None, description="当前价格所在的交易日期")
    knn_predictions: Dict[str, Any] = Field(..., description="KNN预测结果（1d、2d、3d）")
    lstm_predictions: Dict[str, Any] = Field(..., description="LSTM-KNN预测结果（1d、2d、3d）")
    is_cached: bool = Field(..., description="是否为缓存结果（True=从数据库读取，False=新预测）")
    
    class Config:
        json_schema_extra = {
            "example": {
                "stock_code": "000001",
                "stock_name": "平安银行",
                "analysis_date": "2025-01-14",
                "current_price": 12.50,
                "current_trade_date": "2025-01-13",
                "is_cached": False,
                "knn_predictions": {
                    "1d": {"price": 12.60, "change_percent": 0.008},
                    "2d": {"price": 12.70, "change_percent": 0.016},
                    "3d": {"price": 12.80, "change_percent": 0.024, "confidence": 0.75}
                },
                "lstm_predictions": {
                    "1d": {"price": 12.55, "change_percent": 0.004},
                    "2d": {"price": 12.65, "change_percent": 0.012},
                    "3d": {"price": 12.75, "change_percent": 0.020, "confidence": 0.70}
                }
            }
        }
