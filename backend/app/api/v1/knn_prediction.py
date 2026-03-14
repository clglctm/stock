"""
KNN预测API接口
==============

提供KNN股票价格预测相关的API端点：
- 创建预测
- 查询预测详情
- 提交反馈
- 预测历史
- 准确率统计

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-14
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional, Dict, Any, Union
import logging
import uuid

from app.core.deps import get_db
from app.schemas.knn_prediction import (
    PredictionRequest,
    PredictionResponse,
    MultiplePredictionResponse,
    FeedbackRequest,
    FeedbackResponse,
    PredictionHistoryResponse,
    PredictionHistoryItem,
    AccuracyStatistics
)
from app.services.knn_prediction_service import knn_prediction_service
# from app.services.knn.enhanced_knn_v2_service import enhanced_knn_service_v2  # 已禁用：依赖模块已被删除
from app.services.prediction_validation_service import prediction_validation_service
from app.models.knn_prediction import KNNPrediction, KNNPredictionFeedback

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/predict", response_model=Union[PredictionResponse, MultiplePredictionResponse])
async def create_prediction(
    request: PredictionRequest,
    db: Session = Depends(get_db)
):
    """
    创建股票价格预测
    
    Args:
        request: 预测请求参数
        - stock_code: 股票代码
        - stock_name: 股票名称
        - prediction_days: 预测天数（1-10天，支持单个或多个）
        - k_value: KNN的K值（可选，默认自动优化）
    
    Returns:
        预测结果，包含预测价格、置信度、相似案例等
        如果传入多个prediction_days，返回MultiplePredictionResponse
    """
    try:
        logger.info(f"收到预测请求: {request.stock_code}, {request.prediction_days}天")
        
        # 如果stock_name为空，使用stock_code作为默认值
        stock_name = request.stock_name if request.stock_name and request.stock_name.strip() else request.stock_code
        
        # 检查是单个天数还是多个天数
        if isinstance(request.prediction_days, list):
            # 多天数预测
            predictions = []
            current_price = None
            
            for days in request.prediction_days:
                # 执行预测
                prediction_result = await knn_prediction_service.predict_stock_price(
                    stock_code=request.stock_code,
                    stock_name=stock_name,
                    prediction_days=days,
                    k_value=request.k_value,
                    db=db
                )
                
                # 保存预测结果
                prediction_id = await knn_prediction_service.save_prediction(
                    prediction_result, db
                )
                
                # 记录当前价格（所有预测应该相同）
                if current_price is None:
                    current_price = prediction_result['current_price']
                
                # 构建单个预测响应
                pred_response = PredictionResponse(
                    prediction_id=prediction_result['prediction_id'],
                    stock_code=prediction_result['stock_code'],
                    stock_name=prediction_result['stock_name'],
                    prediction_days=prediction_result['prediction_days'],
                    k_value=prediction_result['k_value'],
                    predicted_price=prediction_result['predicted_price'],
                    predicted_change_percent=prediction_result['predicted_change_percent'],
                    confidence_score=prediction_result['confidence_score'],
                    price_range_low=prediction_result['price_range_low'],
                    price_range_high=prediction_result['price_range_high'],
                    current_price=prediction_result['current_price'],
                    similar_cases=prediction_result['similar_cases'],
                    feature_importance=prediction_result['feature_importance'],
                    validation_date=prediction_result['validation_date'],
                    is_validated=False,
                    created_at=prediction_result.get('created_at', None) or db.query(KNNPrediction).filter(
                        KNNPrediction.prediction_id == prediction_id
                    ).first().created_at
                )
                predictions.append(pred_response)
            
            # 返回多预测响应
            response = MultiplePredictionResponse(
                stock_code=request.stock_code,
                stock_name=stock_name,
                predictions=predictions,
                current_price=current_price
            )
            
            logger.info(f"多天数预测成功: {request.stock_code}, {len(predictions)}个预测")
            return response
        else:
            # 单天数预测（保持向后兼容）
            prediction_result = await knn_prediction_service.predict_stock_price(
                stock_code=request.stock_code,
                stock_name=stock_name,
                prediction_days=request.prediction_days,
                k_value=request.k_value,
                db=db
            )
            
            # 保存预测结果
            prediction_id = await knn_prediction_service.save_prediction(
                prediction_result, db
            )
            
            # 构建响应
            response = PredictionResponse(
                prediction_id=prediction_result['prediction_id'],
                stock_code=prediction_result['stock_code'],
                stock_name=prediction_result['stock_name'],
                prediction_days=prediction_result['prediction_days'],
                k_value=prediction_result['k_value'],
                predicted_price=prediction_result['predicted_price'],
                predicted_change_percent=prediction_result['predicted_change_percent'],
                confidence_score=prediction_result['confidence_score'],
                price_range_low=prediction_result['price_range_low'],
                price_range_high=prediction_result['price_range_high'],
                current_price=prediction_result['current_price'],
                similar_cases=prediction_result['similar_cases'],
                feature_importance=prediction_result['feature_importance'],
                validation_date=prediction_result['validation_date'],
                is_validated=False,
                created_at=prediction_result.get('created_at', None) or db.query(KNNPrediction).filter(
                    KNNPrediction.prediction_id == prediction_id
                ).first().created_at
            )
            
            logger.info(f"预测成功: {prediction_id}")
            return response
        
    except ValueError as e:
        logger.error(f"预测请求参数错误: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"创建预测失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"预测失败: {str(e)}"
        )


@router.get("/prediction/{prediction_id}", response_model=PredictionResponse)
async def get_prediction(
    prediction_id: str,
    db: Session = Depends(get_db)
):
    """
    获取预测详情
    
    Args:
        prediction_id: 预测ID
    
    Returns:
        预测详情，包含所有预测信息
    """
    try:
        prediction = db.query(KNNPrediction).filter(
            KNNPrediction.prediction_id == prediction_id
        ).first()
        
        if not prediction:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"预测记录不存在: {prediction_id}"
            )
        
        response = PredictionResponse(
            prediction_id=prediction.prediction_id,
            stock_code=prediction.stock_code,
            stock_name=prediction.stock_name,
            prediction_days=prediction.prediction_days,
            k_value=prediction.k_value,
            predicted_price=float(prediction.predicted_price),
            predicted_change_percent=float(prediction.predicted_change_percent),
            confidence_score=float(prediction.confidence_score),
            price_range_low=float(prediction.price_range_low),
            price_range_high=float(prediction.price_range_high),
            current_price=float(prediction.current_price),
            similar_cases=prediction.similar_cases,
            feature_importance=prediction.feature_importance,
            validation_date=prediction.validation_date,
            is_validated=prediction.is_validated,
            actual_price=float(prediction.actual_price) if prediction.actual_price else None,
            actual_change_percent=float(prediction.actual_change_percent) if prediction.actual_change_percent else None,
            prediction_error=float(prediction.prediction_error) if prediction.prediction_error else None,
            created_at=prediction.created_at
        )
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取预测详情失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取预测详情失败: {str(e)}"
        )


@router.post("/feedback", response_model=Dict[str, Any])
async def submit_feedback(
    request: FeedbackRequest,
    db: Session = Depends(get_db)
):
    """
    提交预测反馈
    
    Args:
        request: 反馈请求参数
        - prediction_id: 预测ID
        - user_rating: 用户评分（1-5星）
        - is_helpful: 是否有帮助
        - feedback_text: 反馈文字
    
    Returns:
        反馈提交结果
    """
    try:
        # 验证预测记录存在
        prediction = db.query(KNNPrediction).filter(
            KNNPrediction.prediction_id == request.prediction_id
        ).first()
        
        if not prediction:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"预测记录不存在: {request.prediction_id}"
            )
        
        # 创建反馈记录
        feedback_id = f"fb_{request.prediction_id}_{int(uuid.uuid4().int >> 64)}"
        
        feedback = KNNPredictionFeedback(
            feedback_id=feedback_id,
            prediction_id=request.prediction_id,
            user_rating=request.user_rating,
            is_helpful=request.is_helpful,
            feedback_text=request.feedback_text
        )
        
        # 如果预测已验证，计算准确性评分
        if prediction.is_validated and prediction.actual_price:
            from app.services.prediction_validation_service import prediction_validation_service
            
            price_acc, trend_acc = prediction_validation_service._calculate_accuracy_scores(
                float(prediction.predicted_price),
                float(prediction.actual_price),
                float(prediction.predicted_change_percent),
                float(prediction.actual_change_percent)
            )
            
            feedback.price_accuracy_score = price_acc
            feedback.trend_accuracy_score = trend_acc
        
        db.add(feedback)
        db.commit()
        db.refresh(feedback)
        
        logger.info(f"反馈提交成功: {feedback_id}")
        
        return {
            "success": True,
            "message": "反馈提交成功",
            "feedback_id": feedback_id,
            "data": feedback.to_dict()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"提交反馈失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"提交反馈失败: {str(e)}"
        )


@router.get("/history", response_model=PredictionHistoryResponse)
async def get_prediction_history(
    stock_code: Optional[str] = None,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """
    获取预测历史
    
    Args:
        stock_code: 股票代码（可选，不传则返回所有股票）
        limit: 返回数量限制
    
    Returns:
        预测历史列表
    """
    try:
        history = await prediction_validation_service.get_prediction_history(
            stock_code=stock_code,
            limit=limit,
            db=db
        )
        
        history_items = [
            PredictionHistoryItem(**item) for item in history
        ]
        
        return PredictionHistoryResponse(
            total=len(history_items),
            predictions=history_items
        )
        
    except Exception as e:
        logger.error(f"获取预测历史失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取预测历史失败: {str(e)}"
        )


@router.get("/statistics", response_model=AccuracyStatistics)
async def get_statistics(
    stock_code: Optional[str] = None,
    days: int = 30,
    db: Session = Depends(get_db)
):
    """
    获取预测准确率统计
    
    Args:
        stock_code: 股票代码（可选）
        days: 统计时间范围（天数）
    
    Returns:
        准确率统计数据
    """
    try:
        statistics = await prediction_validation_service.get_accuracy_statistics(
            stock_code=stock_code,
            days=days,
            db=db
        )
        
        # 构建响应
        response = AccuracyStatistics(
            stock_code=statistics.get('stock_code'),
            total_predictions=statistics['total_predictions'],
            validated_predictions=statistics['validated_predictions'],
            average_price_accuracy=statistics['average_price_accuracy'],
            average_trend_accuracy=statistics['average_trend_accuracy'],
            average_error_percent=statistics['average_error_percent'],
            accuracy_by_days=statistics['accuracy_by_days'],
            start_date=statistics['start_date'],
            end_date=statistics['end_date'],
            best_prediction=PredictionHistoryItem(**{
                'prediction_id': statistics['best_prediction']['prediction_id'],
                'stock_code': statistics['best_prediction']['stock_code'],
                'stock_name': '',
                'prediction_days': 0,
                'predicted_price': 0,
                'predicted_change_percent': 0,
                'confidence_score': 0,
                'is_validated': True,
                'actual_price': 0,
                'actual_change_percent': 0,
                'prediction_error': statistics['best_prediction']['error'],
                'validation_date': statistics['start_date'],
                'created_at': statistics['start_date']
            }) if statistics.get('best_prediction') else None,
            worst_prediction=PredictionHistoryItem(**{
                'prediction_id': statistics['worst_prediction']['prediction_id'],
                'stock_code': statistics['worst_prediction']['stock_code'],
                'stock_name': '',
                'prediction_days': 0,
                'predicted_price': 0,
                'predicted_change_percent': 0,
                'confidence_score': 0,
                'is_validated': True,
                'actual_price': 0,
                'actual_change_percent': 0,
                'prediction_error': statistics['worst_prediction']['error'],
                'validation_date': statistics['start_date'],
                'created_at': statistics['start_date']
            }) if statistics.get('worst_prediction') else None
        )
        
        return response
        
    except Exception as e:
        logger.error(f"获取统计数据失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取统计数据失败: {str(e)}"
        )


@router.post("/validate", response_model=Dict[str, Any])
async def trigger_validation(
    db: Session = Depends(get_db)
):
    """
    手动触发验证任务执行
    
    Returns:
        执行结果
    """
    try:
        executed_count = await prediction_validation_service.execute_validation_tasks(db)
        
        return {
            "success": True,
            "message": f"验证任务执行完成",
            "executed_count": executed_count
        }
        
    except Exception as e:
        logger.error(f"执行验证任务失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"执行验证任务失败: {str(e)}"
        )


# ============ v2.0 增强版API端点 ============


# @router.post("/v2/predict", response_model=Dict[str, Any])
# async def create_prediction_v2(
#     request: PredictionRequest,
#     distance_metric: str = "mahalanobis",
#     use_advanced_features: bool = True,
#     db: Session = Depends(get_db)
# ):
#     """
#     创建股票价格预测（v2.0增强版）
# 
#     Args:
#         request: 预测请求参数
#         distance_metric: 距离度量 (mahalanobis, pearson, adaptive)
#         use_advanced_features: 是否使用高级特征
# 
#     Returns:
#         增强版预测结果，包含预测区间和更详细的模型信息
#     """
#     try:
#         logger.info(f"[v2]收到预测请求: {request.stock_code}, 距离度量={distance_metric}")
# 
#         stock_name = request.stock_name if request.stock_name and request.stock_name.strip() else request.stock_code
# 
#         # 使用增强服务进行预测
#         prediction_result = await enhanced_knn_service_v2.predict_stock_price(
#             stock_code=request.stock_code,
#             stock_name=stock_name,
#             prediction_days=request.prediction_days,
#             k_value=request.k_value,
#             distance_metric=distance_metric,
#             use_advanced_features=use_advanced_features,
#             db=db
#         )
# 
#         logger.info(f"[v2]预测成功: {prediction_result['prediction_id']}")
#         return {
#             "success": True,
#             "message": "预测成功",
#             "data": prediction_result
#         }
# 
#     except ValueError as e:
#         logger.error(f"[v2]预测请求参数错误: {e}")
#         raise HTTPException(
#             status_code=status.HTTP_400_BAD_REQUEST,
#             detail=str(e)
#         )
#     except Exception as e:
#         logger.error(f"[v2]创建预测失败: {e}")
#         raise HTTPException(
#             status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
#             detail=f"预测失败: {str(e)}"
#         )
# 
# 
# @router.get("/v2/config", response_model=Dict[str, Any])
# async def get_v2_config():
#     """
#     获取v2.0增强版的配置信息
# 
#     Returns:
#         配置信息，包括可用距离度量、特征信息等
#     """
#     return {
#         "version": "2.0",
#         "available_distance_metrics": enhanced_knn_service_v2.get_available_distance_metrics(),
#         "feature_info": enhanced_knn_service_v2.get_feature_info(),
#         "default_config": enhanced_knn_service_v2.default_config,
#         "enhancements": [
#             {
#                 "name": "马氏距离",
#                 "description": "考虑特征协方差结构，适合相关性强的金融数据",
#                 "expected_improvement": "5-8%"
#             },
#             {
#                 "name": "Pearson相关距离",
#                 "description": "捕捉趋势方向相似性，对幅度变化不敏感",
#                 "expected_improvement": "4-6%"
#             },
#             {
#                 "name": "金融时序特征",
#                 "description": "Hurst指数、DFA、自相关等专属特征",
#                 "expected_improvement": "5-10%"
#             },
#             {
#                 "name": "预测区间",
#                 "description": "提供置信区间，量化预测不确定性",
#                 "expected_improvement": "4-7%"
#             }
#         ]
#     }
# 
# 
# @router.get("/v2/compare", response_model=Dict[str, Any])
# async def compare_models(
#     stock_code: str,
#     prediction_days: int = 3,
#     db: Session = Depends(get_db)
# ):
#     """
#     比较不同距离度量的预测结果
# 
#     Args:
#         stock_code: 股票代码
#         prediction_days: 预测天数
# 
#     Returns:
#         各距离度量的预测结果对比
#     """
#     try:
#         logger.info(f"[v2]模型比较: {stock_code}")
# 
#         metrics = ['mahalanobis', 'pearson', 'adaptive']
#         results = {}
# 
#         for metric in metrics:
#             try:
#                 result = await enhanced_knn_service_v2.predict_stock_price(
#                     stock_code=stock_code,
#                     stock_name=stock_code,
#                     prediction_days=prediction_days,
#                     distance_metric=metric,
#                     use_advanced_features=True,
#                     db=db
#                 )
#                 results[metric] = {
#                     'predicted_price': result['predicted_price'],
#                     'predicted_change_percent': result['predicted_change_percent'],
#                     'confidence_score': result['confidence_score'],
#                     'prediction_interval': result['prediction_interval'],
#                     'execution_time': result['execution_time']
#                 }
#             except Exception as e:
#                 logger.warning(f"[v2]模型{metric}预测失败: {e}")
#                 results[metric] = {'error': str(e)}
# 
#         return {
#             "success": True,
#             "stock_code": stock_code,
#             "prediction_days": prediction_days,
#             "comparison": results
#         }
# 
#     except Exception as e:
#         logger.error(f"[v2]模型比较失败: {e}")
#         raise HTTPException(
#             status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
#             detail=f"模型比较失败: {str(e)}"
#         )
# 