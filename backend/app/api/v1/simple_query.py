"""
简化股票查询API
=================

极简的股票财务数据查询接口
- 完全从外部数据源获取（AkShare）
- 股票名称从stocks映射表获取
- 无缓存机制
- 零存储

作者: 股票分析大师团队
版本: v1.0 (纯外部数据源版)
"""

import logging
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from typing import Dict, Any

from app.services.akshare_service import AkShareService

logger = logging.getLogger(__name__)

router = APIRouter()


class SimpleQueryRequest(BaseModel):
    """简单查询请求"""
    stock_code: str
    
    class Config:
        json_schema_extra = {
            "example": {
                "stock_code": "000001"
            }
        }


class SimpleQueryResponse(BaseModel):
    """简单查询响应"""
    success: bool
    data: Dict[str, Any] | None
    message: str


@router.post("/simple-query", response_model=SimpleQueryResponse)
async def simple_query(request: SimpleQueryRequest):
    """
    极简股票数据查询（纯外部数据源）- 简化版
    
    - **stock_code**: 股票代码（如：000001）
    
    数据来源：
    - 股票名称：从stocks映射表获取
    - 所有财务数据：从AkShare实时获取
    - 交易数据：从AkShare实时获取
    
    返回完整的19项财务数据：
    - 交易数据(4项)：收盘价、最高价、最低价、成交量
    - 基础财务(3项)：市值、净利润、固定资产
    - 流动资产(4项)：应收账款、其他应收款、预付账款、存货
    - 流动负债(3项)：流动负债、短期借债、一年内到期非流动负债
    - 长期负债(3项)：应付票据、长期借款、应付债券
    - 现金资产(2项)：货币资金、交易性金融资产
    """
    try:
        # 验证股票代码
        if not request.stock_code or len(request.stock_code) != 6:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="股票代码格式错误，请输入6位股票代码"
            )
        
        logger.info(f"查询股票数据: {request.stock_code}")
        
        # 调用简化的AkShare服务
        akshare_service = AkShareService()
        financial_data = await akshare_service.get_financial_data(request.stock_code)
        
        # 检查是否获取到任何有效数据
        data_count = sum(1 for k, v in financial_data.items() 
                        if k not in ['stock_code', 'stock_name', 'data_source', 'timestamp'] 
                        and v is not None)
        
        if data_count == 0:
            logger.warning(f"未获取到股票 {request.stock_code} 的任何数据")
            return SimpleQueryResponse(
                success=False,
                data=None,
                message=f"未能获取股票 {request.stock_code} 的任何数据，请检查股票代码是否正确或稍后重试"
            )
        
        # 返回结果
        logger.info(f"查询成功: {request.stock_code}, 数据完整度: {data_count}/19")
        return SimpleQueryResponse(
            success=True,
            data=financial_data,
            message=f"成功获取 {financial_data.get('stock_name', request.stock_code)} 的 {data_count}/19 项数据"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"查询失败 {request.stock_code}: {e}")
        import traceback
        logger.error(f"详细错误: {traceback.format_exc()}")
        return SimpleQueryResponse(
            success=False,
            data=None,
            message=f"查询失败: {str(e)}"
        )

