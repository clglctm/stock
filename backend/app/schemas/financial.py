"""
财务数据相关的Pydantic模型
支持19项财务指标的数据验证和序列化
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from decimal import Decimal


class FinancialDataRequest(BaseModel):
    """财务数据请求模型"""
    stock_code: str = Field(..., description="股票代码", min_length=1, max_length=10)
    stock_name: Optional[str] = Field(None, description="股票名称", max_length=100)
    data_source: str = Field("alpha_vantage", description="数据源", pattern="^(alpha_vantage|akshare)$")
    request_id: Optional[str] = Field(None, description="请求追踪ID", max_length=50)
    
    @validator('stock_code')
    def validate_stock_code(cls, v):
        if not v or not v.strip():
            raise ValueError('股票代码不能为空')
        return v.strip().upper()
    
    @validator('data_source')
    def validate_data_source(cls, v):
        allowed_sources = ['alpha_vantage', 'akshare']
        if v not in allowed_sources:
            raise ValueError(f'数据源必须是以下之一: {", ".join(allowed_sources)}')
        return v


class BatchFinancialDataRequest(BaseModel):
    """批量财务数据请求模型"""
    stock_codes: List[str] = Field(..., description="股票代码列表", min_items=1, max_items=50)
    data_source: str = Field("alpha_vantage", description="数据源", pattern="^(alpha_vantage|akshare)$")
    
    @validator('stock_codes')
    def validate_stock_codes(cls, v):
        if not v:
            raise ValueError('股票代码列表不能为空')
        
        # 验证每个股票代码
        validated_codes = []
        for code in v:
            if not code or not code.strip():
                continue
            validated_codes.append(code.strip().upper())
        
        if not validated_codes:
            raise ValueError('没有有效的股票代码')
        
        return validated_codes


class FinancialDataQuality(BaseModel):
    """财务数据质量模型"""
    score: float = Field(..., description="数据质量评分", ge=0.0, le=1.0)
    completeness: float = Field(..., description="数据完整性", ge=0.0, le=1.0)
    freshness: Optional[datetime] = Field(None, description="数据新鲜度")
    source: str = Field(..., description="数据源")
    last_updated: Optional[datetime] = Field(None, description="最后更新时间")


class FinancialDataResponse(BaseModel):
    """财务数据响应模型"""
    stock_code: str = Field(..., description="股票代码")
    stock_name: str = Field(..., description="股票名称")
    
    # 基础财务数据
    market_cap: float = Field(0.0, description="股票总市值")
    net_profit: float = Field(0.0, description="净利润")
    net_assets: float = Field(0.0, description="净资产")
    revenue: float = Field(0.0, description="营业收入")
    operating_cost: float = Field(0.0, description="营业成本")
    operating_cash_flow: float = Field(0.0, description="经营现金流")
    goodwill: float = Field(0.0, description="商誉")
    eps: float = Field(0.0, description="每股收益")
    bps: float = Field(0.0, description="每股净资产")
    roe: float = Field(0.0, description="净资产收益率")
    roa: float = Field(0.0, description="总资产报酬率")
    gross_margin: float = Field(0.0, description="毛利率")
    net_margin: float = Field(0.0, description="净利率")
    debt_ratio: float = Field(0.0, description="资产负债率")
    fixed_assets: float = Field(0.0, description="固定资产")
    
    # 流动资产
    accounts_receivable: float = Field(0.0, description="应收账款")
    other_receivables: float = Field(0.0, description="其他应收款")
    prepaid_expenses: float = Field(0.0, description="预付账款")
    inventory: float = Field(0.0, description="存货")
    
    # 流动负债
    current_liabilities: float = Field(0.0, description="流动负债")
    short_term_debt: float = Field(0.0, description="短期借债")
    non_current_liabilities: float = Field(0.0, description="一年内到期的非流动负债")
    
    # 长期负债
    notes_payable: float = Field(0.0, description="应付票据")
    long_term_debt: float = Field(0.0, description="长期借款")
    bonds_payable: float = Field(0.0, description="应付债券")
    
    # 现金资产
    cash_and_equivalents: float = Field(0.0, description="货币资金")
    trading_securities: float = Field(0.0, description="交易性金融资产")
    
    # 交易数据
    closing_price: float = Field(0.0, description="当天收盘价")
    highest_price: float = Field(0.0, description="当天最高价")
    lowest_price: float = Field(0.0, description="当天最低价")
    trading_volume: int = Field(0, description="当天成交量")
    
    # 数据质量信息
    data_source: str = Field(..., description="数据源")
    data_quality_score: float = Field(0.0, description="数据质量评分")
    data_freshness: Optional[datetime] = Field(None, description="数据新鲜度")
    
    # 时间戳
    created_at: Optional[datetime] = Field(None, description="创建时间")
    updated_at: Optional[datetime] = Field(None, description="更新时间")
    
    # 计算字段
    roc_value: Optional[float] = Field(None, description="有形资本回报率")
    roe_value: Optional[float] = Field(None, description="企业收益率")
    
    @validator('market_cap', 'net_profit', 'fixed_assets', 'accounts_receivable',
               'other_receivables', 'prepaid_expenses', 'inventory', 'current_liabilities',
               'short_term_debt', 'non_current_liabilities', 'notes_payable',
               'long_term_debt', 'bonds_payable', 'cash_and_equivalents',
               'trading_securities', 'closing_price', 'highest_price', 'lowest_price')
    def validate_financial_values(cls, v):
        if v is None:
            return 0.0
        if isinstance(v, (int, float, Decimal)):
            return float(v)
        return 0.0
    
    @validator('trading_volume')
    def validate_trading_volume(cls, v):
        if v is None:
            return 0
        if isinstance(v, (int, float, Decimal)):
            return int(v)
        return 0


class DataSourceStatus(BaseModel):
    """数据源状态模型"""
    source_name: str = Field(..., description="数据源名称")
    is_active: bool = Field(..., description="是否激活")
    success_rate: float = Field(0.0, description="成功率", ge=0.0, le=100.0)
    avg_response_time: float = Field(0.0, description="平均响应时间(毫秒)")
    last_success_at: Optional[datetime] = Field(None, description="最后成功时间")
    last_error_at: Optional[datetime] = Field(None, description="最后错误时间")
    error_count: int = Field(0, description="错误次数", ge=0)
    success_count: int = Field(0, description="成功次数", ge=0)
    created_at: Optional[datetime] = Field(None, description="创建时间")
    updated_at: Optional[datetime] = Field(None, description="更新时间")


class FinancialDataSummary(BaseModel):
    """财务数据摘要模型"""
    total_stocks: int = Field(0, description="总股票数", ge=0)
    high_quality_data: int = Field(0, description="高质量数据数量", ge=0)
    recent_data: int = Field(0, description="最近数据数量", ge=0)
    data_quality_rate: float = Field(0.0, description="数据质量率", ge=0.0, le=100.0)


class ROCRanking(BaseModel):
    """ROC排名模型"""
    sequence_number: int = Field(..., description="序号", ge=1)
    stock_code: str = Field(..., description="股票代码")
    stock_name: str = Field(..., description="股票名称")
    roc_value: float = Field(..., description="有形资本回报率")
    created_at: Optional[datetime] = Field(None, description="创建时间")
    updated_at: Optional[datetime] = Field(None, description="更新时间")


class ROERanking(BaseModel):
    """ROE排名模型"""
    sequence_number: int = Field(..., description="序号", ge=1)
    stock_code: str = Field(..., description="股票代码")
    stock_name: str = Field(..., description="股票名称")
    roe_value: float = Field(..., description="企业收益率")
    created_at: Optional[datetime] = Field(None, description="创建时间")
    updated_at: Optional[datetime] = Field(None, description="更新时间")


class MagicSortRanking(BaseModel):
    """神奇排序模型"""
    sequence_number: int = Field(..., description="序号", ge=1)
    stock_code: str = Field(..., description="股票代码")
    stock_name: str = Field(..., description="股票名称")
    magic_score: int = Field(..., description="神奇得分", ge=0)
    roc_rank: Optional[int] = Field(None, description="ROC排名")
    roe_rank: Optional[int] = Field(None, description="ROE排名")
    created_at: Optional[datetime] = Field(None, description="创建时间")
    updated_at: Optional[datetime] = Field(None, description="更新时间")


class RankingCalculationResult(BaseModel):
    """排序计算结果模型"""
    roc_ranking: Dict[str, Any] = Field(..., description="ROC排名结果")
    roe_ranking: Dict[str, Any] = Field(..., description="ROE排名结果")
    magic_sort: Dict[str, Any] = Field(..., description="神奇排序结果")


class BatchFinancialDataResponse(BaseModel):
    """批量财务数据响应模型"""
    results: List[Dict[str, Any]] = Field(..., description="批量处理结果")
    summary: Dict[str, int] = Field(..., description="处理摘要")
    
    class Config:
        json_schema_extra = {
            "example": {
                "results": [
                    {
                        "success": True,
                        "stock_code": "000001",
                        "data": {...}
                    }
                ],
                "summary": {
                    "total": 10,
                    "success": 8,
                    "error": 2
                }
            }
        }


class FinancialDataQualityResponse(BaseModel):
    """财务数据质量响应模型"""
    stock_code: str = Field(..., description="股票代码")
    data_quality_score: float = Field(..., description="数据质量评分", ge=0.0, le=1.0)
    data_source: str = Field(..., description="数据源")
    data_freshness: Optional[datetime] = Field(None, description="数据新鲜度")
    completeness: float = Field(..., description="数据完整性", ge=0.0, le=1.0)
    last_updated: Optional[datetime] = Field(None, description="最后更新时间")


# 用于API文档的示例数据
FINANCIAL_DATA_EXAMPLE = {
    "stock_code": "000001",
    "stock_name": "平安银行",
    "market_cap": 1000000000.00,
    "net_profit": 50000000.00,
    "fixed_assets": 200000000.00,
    "accounts_receivable": 10000000.00,
    "other_receivables": 5000000.00,
    "prepaid_expenses": 2000000.00,
    "inventory": 1000000.00,
    "current_liabilities": 50000000.00,
    "short_term_debt": 20000000.00,
    "non_current_liabilities": 10000000.00,
    "notes_payable": 5000000.00,
    "long_term_debt": 30000000.00,
    "bonds_payable": 10000000.00,
    "cash_and_equivalents": 80000000.00,
    "trading_securities": 20000000.00,
    "closing_price": 12.50,
    "highest_price": 12.80,
    "lowest_price": 12.20,
    "trading_volume": 1000000,
    "data_source": "alpha_vantage",
    "data_quality_score": 0.95,
    "data_freshness": "2025-01-14T10:30:00Z",
    "roc_value": 0.15,
    "roe_value": 0.08
}
