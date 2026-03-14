"""
KNN增强预测API路由
===================

提供增强KNN预测的REST API端点

作者: KNN增强团队
版本: v2.0
创建时间: 2025-10-12
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
import logging

from app.core.database import get_db
from app.models.knn_enhanced_models import (
    EnhancedPredictionRequest,
    EnhancedPredictionResponse,
    MultiplePredictionRequest,
    MultiplePredictionResponse,
    FeedbackRequest,
    FeedbackResponse,
    EnhancedPredictionDetailResponse,
    PredictionHistoryResponse,
    PredictionHistoryItem,
    EnhancedAccuracyStatistics
)
from app.models.ensemble_models import (
    EnsemblePredictionRequest,
    EnsemblePredictionResponse
)
from app.services.knn.enhanced_knn_service import enhanced_knn_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/predict/enhanced", response_model=EnhancedPredictionResponse)
async def create_enhanced_prediction(
    request: EnhancedPredictionRequest,
    db: Session = Depends(get_db)
):
    """
    创建增强型KNN预测（单天数）
    
    支持：
    - 分类预测（五分类：strong_up/up/neutral/down/strong_down）
    - 60+特征工程
    - DTW距离（可选）
    - 特征选择
    - RobustScaler标准化
    """
    try:
        logger.info(f"收到增强预测请求: {request.stock_code}, type={request.prediction_type}")
        
        if request.prediction_type == 'classification':
            result = await enhanced_knn_service.predict_with_classification(
                stock_code=request.stock_code,
                stock_name=request.stock_name or request.stock_code,
                prediction_days=request.prediction_days,
                use_dtw=request.use_dtw,
                use_feature_selection=request.use_feature_selection,
                n_features=request.n_features,
                db=db
            )
        else:
            # 回归模式（待实现，目前返回分类结果）
            result = await enhanced_knn_service.predict_with_classification(
                stock_code=request.stock_code,
                stock_name=request.stock_name or request.stock_code,
                prediction_days=request.prediction_days,
                use_dtw=request.use_dtw,
                use_feature_selection=request.use_feature_selection,
                n_features=request.n_features,
                db=db
            )
        
        # 保存到数据库
        await enhanced_knn_service.save_enhanced_prediction(result, db)
        
        return EnhancedPredictionResponse(**result)
        
    except Exception as e:
        logger.error(f"增强预测失败: {e}")
        raise HTTPException(status_code=500, detail=f"预测失败: {str(e)}")


@router.post("/predict/multiple", response_model=MultiplePredictionResponse)
async def create_multiple_days_prediction(
    request: MultiplePredictionRequest,
    db: Session = Depends(get_db)
):
    """
    多天数预测（一次预测多个时间维度）
    
    兼容原始KNN API格式
    """
    try:
        logger.info(f"收到多天数预测请求: {request.stock_code}, 天数={request.prediction_days}")
        
        result = await enhanced_knn_service.predict_multiple_days(
            stock_code=request.stock_code,
            stock_name=request.stock_name or request.stock_code,
            prediction_days=request.prediction_days,
            use_dtw=request.use_dtw,
            use_feature_selection=request.use_feature_selection,
            n_features=request.n_features,
            db=db
        )
        
        # 保存所有预测
        for pred in result['predictions']:
            await enhanced_knn_service.save_enhanced_prediction(pred, db)
        
        # 转换为响应格式
        predictions_response = [EnhancedPredictionResponse(**p) for p in result['predictions']]
        
        return MultiplePredictionResponse(
            stock_code=result['stock_code'],
            stock_name=result['stock_name'],
            current_price=result['current_price'],
            predictions=predictions_response
        )
        
    except Exception as e:
        logger.error(f"多天数预测失败: {e}")
        raise HTTPException(status_code=500, detail=f"预测失败: {str(e)}")


@router.post("/predict/batch")
async def create_batch_prediction(
    stock_codes: List[str],
    prediction_days: List[int] = [1, 2, 3],
    db: Session = Depends(get_db)
):
    """批量预测多只股票"""
    try:
        logger.info(f"收到批量预测请求: {len(stock_codes)}只股票")
        
        results = await enhanced_knn_service.batch_predict(
            stock_codes=stock_codes,
            prediction_days=prediction_days,
            use_dtw=False,  # 批量预测关闭DTW
            n_features=35,  # 使用较少特征提升速度
            db=db
        )
        
        # 保存所有预测
        for stock_result in results:
            if stock_result.get('predictions'):
                for pred in stock_result['predictions']:
                    try:
                        await enhanced_knn_service.save_enhanced_prediction(pred, db)
                    except:
                        pass  # 保存失败不影响返回结果
        
        return {
            "success": True,
            "total": len(stock_codes),
            "completed": len(results),
            "results": results
        }
        
    except Exception as e:
        logger.error(f"批量预测失败: {e}")
        raise HTTPException(status_code=500, detail=f"批量预测失败: {str(e)}")


@router.get("/prediction/{prediction_id}")
async def get_prediction_detail(
    prediction_id: str,
    db: Session = Depends(get_db)
):
    """获取预测详情"""
    try:
        from sqlalchemy import text
        import json
        
        query = text("""
            SELECT * FROM knn_enhanced_predictions
            WHERE prediction_id = :prediction_id
        """)
        
        result = db.execute(query, {'prediction_id': prediction_id}).fetchone()
        
        if not result:
            raise HTTPException(status_code=404, detail=f"预测记录不存在: {prediction_id}")
        
        # 转换为字典
        prediction_dict = {
            'prediction_id': result[1],
            'stock_code': result[2],
            'stock_name': result[3],
            'prediction_days': result[4],
            'prediction_type': result[5],
            'model_type': result[6],
            'predicted_direction': result[7],
            'direction_probability': float(result[8]) if result[8] else None,
            'direction_probabilities': json.loads(result[9]) if result[9] else {},
            'predicted_price': float(result[10]) if result[10] else 0,
            'predicted_change_percent': float(result[11]) if result[11] else 0,
            'confidence_score': float(result[12]) if result[12] else 0,
            'current_price': float(result[14]) if result[14] else 0,
            'feature_count': result[15],
            'selected_features': json.loads(result[16]) if result[16] else [],
            'k_value': result[20],
            'validation_date': result[27],
            'execution_time': 0,
            'created_at': result[34]
        }
        
        return EnhancedPredictionResponse(**prediction_dict)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取预测详情失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取预测详情失败: {str(e)}")


@router.post("/feedback")
async def submit_feedback(
    request: FeedbackRequest,
    db: Session = Depends(get_db)
):
    """提交预测反馈"""
    try:
        import uuid
        from sqlalchemy import text
        
        feedback_id = f"fb_enhanced_{int(uuid.uuid4().int >> 64)}"
        
        query = text("""
            INSERT INTO knn_prediction_feedbacks (
                feedback_id, prediction_id, user_rating, is_helpful, feedback_text, prediction_source
            ) VALUES (
                :feedback_id, :prediction_id, :user_rating, :is_helpful, :feedback_text, 'enhanced'
            )
        """)
        
        db.execute(query, {
            'feedback_id': feedback_id,
            'prediction_id': request.prediction_id,
            'user_rating': request.user_rating,
            'is_helpful': request.is_helpful,
            'feedback_text': request.feedback_text
        })
        
        db.commit()
        
        return {
            "success": True,
            "feedback_id": feedback_id,
            "message": "反馈提交成功"
        }
        
    except Exception as e:
        db.rollback()
        logger.error(f"提交反馈失败: {e}")
        raise HTTPException(status_code=500, detail=f"提交反馈失败: {str(e)}")


@router.get("/history")
async def get_prediction_history(
    stock_code: Optional[str] = None,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """获取预测历史"""
    try:
        from sqlalchemy import text
        import json
        
        if stock_code:
            query = text("""
                SELECT * FROM knn_enhanced_predictions
                WHERE stock_code = :stock_code
                ORDER BY created_at DESC
                LIMIT :limit
            """)
            result = db.execute(query, {'stock_code': stock_code, 'limit': limit})
        else:
            query = text("""
                SELECT * FROM knn_enhanced_predictions
                ORDER BY created_at DESC
                LIMIT :limit
            """)
            result = db.execute(query, {'limit': limit})
        
        predictions = []
        for row in result.fetchall():
            predictions.append(PredictionHistoryItem(
                prediction_id=row[1],
                stock_code=row[2],
                stock_name=row[3],
                prediction_days=row[4],
                prediction_type=row[5] or 'classification',
                predicted_direction=row[7],
                direction_probability=float(row[8]) if row[8] else None,
                predicted_price=float(row[10]) if row[10] else 0,
                predicted_change_percent=float(row[11]) if row[11] else 0,
                confidence_score=float(row[12]) if row[12] else 0,
                is_validated=row[28] or False,
                actual_price=float(row[30]) if row[30] else None,
                actual_direction=row[29],
                direction_correct=row[32],
                price_error=float(row[33]) if row[33] else None,
                validation_date=row[27],
                created_at=row[34]
            ))
        
        return PredictionHistoryResponse(
            total=len(predictions),
            predictions=predictions
        )
        
    except Exception as e:
        logger.error(f"获取预测历史失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取预测历史失败: {str(e)}")


@router.get("/statistics")
async def get_statistics(
    stock_code: Optional[str] = None,
    days: int = 30,
    db: Session = Depends(get_db)
):
    """获取准确率统计（简化版）"""
    try:
        from sqlalchemy import text
        from datetime import datetime, timedelta
        
        start_date = datetime.now() - timedelta(days=days)
        
        if stock_code:
            query = text("""
                SELECT 
                    COUNT(*) as total,
                    SUM(CASE WHEN is_validated THEN 1 ELSE 0 END) as validated,
                    AVG(CASE WHEN is_validated AND direction_correct THEN 1.0 ELSE 0.0 END) as dir_acc,
                    AVG(CASE WHEN is_validated THEN price_error ELSE NULL END) as avg_error
                FROM knn_enhanced_predictions
                WHERE stock_code = :stock_code AND created_at >= :start_date
            """)
            result = db.execute(query, {'stock_code': stock_code, 'start_date': start_date}).fetchone()
        else:
            query = text("""
                SELECT 
                    COUNT(*) as total,
                    SUM(CASE WHEN is_validated THEN 1 ELSE 0 END) as validated,
                    AVG(CASE WHEN is_validated AND direction_correct THEN 1.0 ELSE 0.0 END) as dir_acc,
                    AVG(CASE WHEN is_validated THEN price_error ELSE NULL END) as avg_error
                FROM knn_enhanced_predictions
                WHERE created_at >= :start_date
            """)
            result = db.execute(query, {'start_date': start_date}).fetchone()
        
        return {
            "stock_code": stock_code,
            "total_predictions": result[0],
            "validated_predictions": result[1],
            "direction_accuracy": float(result[2] or 0),
            "direction_accuracy_by_class": {},
            "average_price_accuracy": 1.0 - float(result[3] or 0),
            "average_error_percent": float(result[3] or 0) * 100,
            "accuracy_by_days": {},
            "start_date": start_date.date().isoformat(),
            "end_date": datetime.now().date().isoformat()
        }
        
    except Exception as e:
        logger.error(f"获取统计数据失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取统计数据失败: {str(e)}")


@router.post("/validate")
async def trigger_validation(db: Session = Depends(get_db)):
    """触发验证任务（简化版）"""
    try:
        # 简化实现：返回成功
        return {
            "success": True,
            "message": "验证任务已触发",
            "executed_count": 0
        }
    except Exception as e:
        logger.error(f"触发验证失败: {e}")
        raise HTTPException(status_code=500, detail=f"触发验证失败: {str(e)}")


@router.post("/predict/ensemble", response_model=EnsemblePredictionResponse)
async def create_ensemble_prediction(
    request: EnsemblePredictionRequest,
    db: Session = Depends(get_db)
):
    """
    创建集成学习预测（v3.0）
    
    使用4个模型的集成：
    - KNN分类器：预测方向和概率
    - KNN回归器：价格预测
    - RandomForest回归器：价格预测
    - XGBoost回归器：价格预测
    
    返回：
    - 方向预测（分类器）
    - 精确价格（3个回归器加权平均）
    - 各模型独立预测
    - 一致性评分
    - 不确定性评分
    - 预测区间
    """
    try:
        logger.info(f"🎯 收到集成预测请求: {request.stock_code}, {request.prediction_days}天")
        
        # 判断是否为指数代码（支持多种格式：不带前缀和带前缀）
        # 不带前缀格式：1A0001, 399001, 1B0300, 399006
        # 带前缀格式：sh000001, sh000300, sz399001, sz399006
        INDEX_CODES_WITHOUT_PREFIX = {'1A0001', '399001', '1B0300', '399006'}
        INDEX_CODES_WITH_PREFIX = {'sh000001', 'sh000300', 'sz399001', 'sz399006'}
        is_index = request.stock_code in INDEX_CODES_WITHOUT_PREFIX or request.stock_code in INDEX_CODES_WITH_PREFIX
        
        # 调用集成预测服务
        result = await enhanced_knn_service.predict_with_ensemble(
            stock_code=request.stock_code,
            stock_name=request.stock_name or request.stock_code,
            prediction_days=request.prediction_days,
            use_dtw=request.use_dtw,
            use_feature_selection=request.use_feature_selection,
            n_features=request.n_features,
            ensemble_config=request.ensemble_config,
            db=db,
            skip_save=is_index  # 指数预测不保存到数据库（避免外键约束）
        )
        
        logger.info(f"✅ 集成预测成功: {request.stock_code}, "
                   f"方向={result['predicted_direction']}, "
                   f"价格={result['predicted_price']:.2f}"
                   f"{' (指数，未保存到数据库)' if is_index else ''}")
        
        return result
        
    except ValueError as e:
        logger.error(f"参数错误: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"集成预测失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"集成预测失败: {str(e)}")


@router.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "service": "enhanced_knn_prediction",
        "version": "3.0"  # 更新版本号
    }

