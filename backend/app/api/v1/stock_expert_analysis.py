"""
个股分析专家API
================

提供个股分析专家页面的API接口：
- POST /predict: 获取或执行预测

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-14
"""

import logging
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.stock_expert_analysis import (
    StockExpertAnalysisRequest,
    StockExpertAnalysisResponse
)
from app.services.stock_expert_analysis_service import stock_expert_analysis_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/predict", response_model=StockExpertAnalysisResponse)
async def get_or_predict(
    request: StockExpertAnalysisRequest,
    db: Session = Depends(get_db)
):
    """
    获取或执行个股分析专家预测
    
    逻辑：
    1. 如果force_query=True，直接查询数据库最新记录，不判断日期，无记录返回404
    2. 如果force_repredict=True，删除所有历史记录后执行新预测
    3. 否则，检查今天是否有预测记录，有则返回，无则执行预测
    
    Args:
        request: 预测请求（包含股票代码和名称）
        db: 数据库会话
        
    Returns:
        预测结果（包含KNN和LSTM-KNN的1、2、3天预测），如果force_query=True且无记录则返回404
    """
    try:
        logger.info(f"收到个股分析专家预测请求: {request.stock_code}, force_query={request.force_query}, force_repredict={request.force_repredict}")
        
        # 调用服务层
        result = await stock_expert_analysis_service.get_or_predict(
            stock_code=request.stock_code,
            stock_name=request.stock_name,
            db=db,
            force_query=request.force_query,
            force_repredict=request.force_repredict
        )
        
        # 如果force_query=True且无记录，返回404
        if request.force_query and result is None:
            raise HTTPException(status_code=404, detail=f"未找到股票{request.stock_code}的预测结果")
        
        if result is None:
            raise HTTPException(status_code=500, detail="预测失败，未返回结果")
        
        logger.info(f"个股分析专家预测完成: {request.stock_code}, 是否缓存={result.get('is_cached', False)}")
        
        # 调试：检查LSTM预测结果是否包含error字段
        logger.info(f"🔍 API层检查LSTM预测结果(predict): {request.stock_code}")
        if result.get('lstm_predictions'):
            logger.info(f"🔍 lstm_predictions类型: {type(result.get('lstm_predictions'))}, keys: {list(result.get('lstm_predictions', {}).keys())}")
            for key in ['1d', '2d', '3d']:
                lstm_pred = result['lstm_predictions'].get(key, {})
                logger.info(f"🔍 LSTM {key}预测数据: {lstm_pred}, 类型: {type(lstm_pred)}, keys: {list(lstm_pred.keys()) if isinstance(lstm_pred, dict) else 'N/A'}")
                if 'error' in lstm_pred:
                    logger.info(f"✅ LSTM {key}预测包含error字段: {lstm_pred.get('error')}")
                else:
                    logger.warning(f"⚠️ LSTM {key}预测缺少error字段: {lstm_pred}")
        else:
            logger.warning(f"⚠️ lstm_predictions为空或不存在")
        
        return StockExpertAnalysisResponse(**result)
        
    except HTTPException:
        raise
    except ValueError as e:
        logger.error(f"参数错误: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"个股分析专家预测失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"预测失败: {str(e)}")


@router.post("/repredict", response_model=StockExpertAnalysisResponse)
async def repredict(
    request: StockExpertAnalysisRequest,
    db: Session = Depends(get_db)
):
    """
    强制重新预测
    
    逻辑：
    1. 删除该股票的所有历史记录
    2. 执行KNN和LSTM-KNN预测（1、2、3天）
    3. 保存新结果并返回
    
    Args:
        request: 预测请求（包含股票代码和名称）
        db: 数据库会话
        
    Returns:
        预测结果（包含KNN和LSTM-KNN的1、2、3天预测）
    """
    try:
        logger.info(f"收到重新预测请求: {request.stock_code}")
        
        # 调用服务层，强制重新预测
        result = await stock_expert_analysis_service.get_or_predict(
            stock_code=request.stock_code,
            stock_name=request.stock_name,
            db=db,
            force_query=False,
            force_repredict=True
        )
        
        if result is None:
            raise HTTPException(status_code=500, detail="重新预测失败，未返回结果")
        
        logger.info(f"重新预测完成: {request.stock_code}")
        
        # 调试：检查LSTM预测结果是否包含error字段
        logger.info(f"🔍 API层检查LSTM预测结果(repredict): {request.stock_code}")
        if result.get('lstm_predictions'):
            logger.info(f"🔍 lstm_predictions类型: {type(result.get('lstm_predictions'))}, keys: {list(result.get('lstm_predictions', {}).keys())}")
            for key in ['1d', '2d', '3d']:
                lstm_pred = result['lstm_predictions'].get(key, {})
                logger.info(f"🔍 LSTM {key}预测数据: {lstm_pred}, 类型: {type(lstm_pred)}, keys: {list(lstm_pred.keys()) if isinstance(lstm_pred, dict) else 'N/A'}")
                if 'error' in lstm_pred:
                    logger.info(f"✅ LSTM {key}预测包含error字段: {lstm_pred.get('error')}")
                else:
                    logger.warning(f"⚠️ LSTM {key}预测缺少error字段: {lstm_pred}")
        else:
            logger.warning(f"⚠️ lstm_predictions为空或不存在")
        
        return StockExpertAnalysisResponse(**result)
        
    except HTTPException:
        raise
    except ValueError as e:
        logger.error(f"参数错误: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"重新预测失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"重新预测失败: {str(e)}")
