"""
预测验证服务
============

提供预测结果验证功能：
- 执行到期的验证任务
- 计算预测准确率
- 更新预测记录
- 统计分析

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-14
"""

import logging
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta, date
from sqlalchemy.orm import Session
from sqlalchemy import text, func

from app.models.knn_prediction import (
    KNNPrediction, 
    KNNPredictionFeedback,
    PredictionValidationTask
)

logger = logging.getLogger(__name__)


class PredictionValidationService:
    """预测验证服务"""
    
    def __init__(self):
        """初始化预测验证服务"""
        logger.info("预测验证服务初始化完成")
    
    async def create_validation_task(
        self,
        prediction_id: str,
        validation_date: date,
        db: Session
    ) -> str:
        """创建验证任务"""
        try:
            task_id = f"task_{prediction_id}"
            
            task = PredictionValidationTask(
                task_id=task_id,
                prediction_id=prediction_id,
                validation_date=validation_date,
                status='pending'
            )
            
            db.add(task)
            db.commit()
            db.refresh(task)
            
            logger.info(f"验证任务已创建: {task_id}, 验证日期: {validation_date}")
            return task_id
            
        except Exception as e:
            db.rollback()
            logger.error(f"创建验证任务失败: {e}")
            raise
    
    async def execute_validation_tasks(self, db: Session) -> int:
        """执行到期的验证任务，返回执行数量"""
        try:
            today = datetime.now().date()
            
            # 查询到期的待执行任务
            tasks = db.query(PredictionValidationTask).filter(
                PredictionValidationTask.validation_date <= today,
                PredictionValidationTask.status == 'pending'
            ).all()
            
            executed_count = 0
            
            for task in tasks:
                try:
                    await self._validate_prediction(task.prediction_id, db)
                    
                    # 更新任务状态
                    task.status = 'completed'
                    task.executed_at = datetime.now()
                    db.commit()
                    
                    executed_count += 1
                    logger.info(f"验证任务执行成功: {task.task_id}")
                    
                except Exception as e:
                    task.status = 'failed'
                    task.executed_at = datetime.now()
                    task.error_message = str(e)
                    db.commit()
                    
                    logger.error(f"验证任务执行失败: {task.task_id}, 错误: {e}")
            
            logger.info(f"批量验证完成: 执行{executed_count}/{len(tasks)}个任务")
            return executed_count
            
        except Exception as e:
            logger.error(f"执行验证任务失败: {e}")
            raise
    
    async def _validate_prediction(
        self,
        prediction_id: str,
        db: Session
    ) -> Dict[str, Any]:
        """验证单个预测结果"""
        try:
            # 查询预测记录
            prediction = db.query(KNNPrediction).filter(
                KNNPrediction.prediction_id == prediction_id
            ).first()
            
            if not prediction:
                raise ValueError(f"预测记录不存在: {prediction_id}")
            
            if prediction.is_validated:
                logger.info(f"预测已验证过: {prediction_id}")
                return prediction.to_dict()
            
            # 获取实际价格
            actual_price = await self._get_actual_price(
                prediction.stock_code,
                prediction.validation_date,
                db
            )
            
            if actual_price is None:
                raise ValueError(f"无法获取实际价格: {prediction.stock_code} at {prediction.validation_date}")
            
            # 计算实际涨跌幅
            actual_change_percent = ((actual_price - float(prediction.current_price)) 
                                    / float(prediction.current_price)) * 100
            
            # 计算预测误差
            prediction_error = abs(float(prediction.predicted_price) - actual_price) / actual_price
            
            # 计算准确率分数
            price_accuracy, trend_accuracy = self._calculate_accuracy_scores(
                float(prediction.predicted_price),
                actual_price,
                float(prediction.predicted_change_percent),
                actual_change_percent
            )
            
            # 更新预测记录
            prediction.actual_price = actual_price
            prediction.actual_change_percent = actual_change_percent
            prediction.prediction_error = prediction_error
            prediction.is_validated = True
            prediction.updated_at = datetime.now()
            
            db.commit()
            db.refresh(prediction)
            
            logger.info(f"预测验证完成: {prediction_id}, 价格准确率={price_accuracy:.2%}, 趋势准确率={trend_accuracy:.2%}")
            
            return {
                'prediction_id': prediction_id,
                'actual_price': actual_price,
                'actual_change_percent': actual_change_percent,
                'prediction_error': prediction_error,
                'price_accuracy': price_accuracy,
                'trend_accuracy': trend_accuracy
            }
            
        except Exception as e:
            db.rollback()
            logger.error(f"验证预测失败 {prediction_id}: {e}")
            raise
    
    async def _get_actual_price(
        self,
        stock_code: str,
        target_date: date,
        db: Session
    ) -> Optional[float]:
        """获取指定日期的实际价格"""
        try:
            # 查询最接近目标日期的K线数据
            query = text("""
                SELECT close_price, trade_date
                FROM stock_kline_data
                WHERE stock_code = :stock_code
                AND period = 'daily'
                AND trade_date >= :start_date
                AND trade_date <= :end_date
                ORDER BY ABS(EXTRACT(EPOCH FROM (trade_date - :target_date)))
                LIMIT 1
            """)
            
            # 允许前后3天的容差
            start_date = target_date - timedelta(days=3)
            end_date = target_date + timedelta(days=3)
            
            result = db.execute(query, {
                'stock_code': stock_code,
                'start_date': start_date,
                'end_date': end_date,
                'target_date': target_date
            })
            
            row = result.fetchone()
            if row:
                actual_price = float(row[0])
                actual_date = row[1]
                logger.debug(f"获取实际价格: {stock_code} at {actual_date} = {actual_price}")
                return actual_price
            
            logger.warning(f"未找到实际价格: {stock_code} around {target_date}")
            return None
            
        except Exception as e:
            logger.error(f"获取实际价格失败: {e}")
            return None
    
    def _calculate_accuracy_scores(
        self,
        predicted_price: float,
        actual_price: float,
        predicted_change: float,
        actual_change: float
    ) -> Tuple[float, float]:
        """计算价格准确性和趋势准确性分数"""
        try:
            # 1. 价格准确性：误差越小，分数越高
            price_error = abs(predicted_price - actual_price) / actual_price
            price_accuracy = max(0, 1 - price_error * 5)  # 误差20%以上则为0
            
            # 2. 趋势准确性：方向是否一致
            predicted_direction = 1 if predicted_change > 0 else -1
            actual_direction = 1 if actual_change > 0 else -1
            
            if predicted_direction == actual_direction:
                # 方向一致，根据幅度接近程度打分
                change_error = abs(predicted_change - actual_change) / max(abs(actual_change), 1)
                trend_accuracy = max(0, 1 - change_error * 0.5)
            else:
                # 方向不一致，给较低分数
                trend_accuracy = 0.0
            
            return price_accuracy, trend_accuracy
            
        except Exception as e:
            logger.warning(f"计算准确率分数失败: {e}")
            return 0.5, 0.5
    
    async def get_prediction_history(
        self,
        stock_code: Optional[str] = None,
        limit: int = 50,
        db: Session = None
    ) -> List[Dict[str, Any]]:
        """获取预测历史记录"""
        try:
            query = db.query(KNNPrediction)
            
            if stock_code:
                query = query.filter(KNNPrediction.stock_code == stock_code)
            
            predictions = query.order_by(
                KNNPrediction.created_at.desc()
            ).limit(limit).all()
            
            history = []
            for pred in predictions:
                item = {
                    'prediction_id': pred.prediction_id,
                    'stock_code': pred.stock_code,
                    'stock_name': pred.stock_name,
                    'prediction_days': pred.prediction_days,
                    'predicted_price': float(pred.predicted_price),
                    'predicted_change_percent': float(pred.predicted_change_percent),
                    'confidence_score': float(pred.confidence_score),
                    'is_validated': pred.is_validated,
                    'actual_price': float(pred.actual_price) if pred.actual_price else None,
                    'actual_change_percent': float(pred.actual_change_percent) if pred.actual_change_percent else None,
                    'prediction_error': float(pred.prediction_error) if pred.prediction_error else None,
                    'validation_date': pred.validation_date.isoformat() if pred.validation_date else None,
                    'created_at': pred.created_at.isoformat() if pred.created_at else None
                }
                history.append(item)
            
            return history
            
        except Exception as e:
            logger.error(f"获取预测历史失败: {e}")
            raise
    
    async def get_accuracy_statistics(
        self,
        stock_code: Optional[str] = None,
        days: int = 30,
        db: Session = None
    ) -> Dict[str, Any]:
        """获取准确率统计数据"""
        try:
            start_date = datetime.now() - timedelta(days=days)
            
            # 构建查询
            query = db.query(KNNPrediction).filter(
                KNNPrediction.created_at >= start_date,
                KNNPrediction.is_validated == True
            )
            
            if stock_code:
                query = query.filter(KNNPrediction.stock_code == stock_code)
            
            predictions = query.all()
            
            if not predictions:
                return {
                    'stock_code': stock_code,
                    'total_predictions': 0,
                    'validated_predictions': 0,
                    'average_price_accuracy': 0,
                    'average_trend_accuracy': 0,
                    'average_error_percent': 0,
                    'accuracy_by_days': {},
                    'start_date': start_date.date().isoformat(),
                    'end_date': datetime.now().date().isoformat()
                }
            
            # 计算统计数据
            total = len(predictions)
            errors = [float(p.prediction_error) for p in predictions if p.prediction_error]
            avg_error = sum(errors) / len(errors) if errors else 0
            
            # 计算价格和趋势准确率
            price_accuracies = []
            trend_accuracies = []
            
            for pred in predictions:
                if pred.actual_price and pred.actual_change_percent:
                    price_acc, trend_acc = self._calculate_accuracy_scores(
                        float(pred.predicted_price),
                        float(pred.actual_price),
                        float(pred.predicted_change_percent),
                        float(pred.actual_change_percent)
                    )
                    price_accuracies.append(price_acc)
                    trend_accuracies.append(trend_acc)
            
            avg_price_accuracy = sum(price_accuracies) / len(price_accuracies) if price_accuracies else 0
            avg_trend_accuracy = sum(trend_accuracies) / len(trend_accuracies) if trend_accuracies else 0
            
            # 按预测天数分组统计
            accuracy_by_days = {}
            for pred in predictions:
                days_key = str(pred.prediction_days)
                if days_key not in accuracy_by_days:
                    accuracy_by_days[days_key] = {
                        'count': 0,
                        'errors': [],
                        'price_accuracies': [],
                        'trend_accuracies': []
                    }
                
                accuracy_by_days[days_key]['count'] += 1
                if pred.prediction_error:
                    accuracy_by_days[days_key]['errors'].append(float(pred.prediction_error))
                
                if pred.actual_price and pred.actual_change_percent:
                    price_acc, trend_acc = self._calculate_accuracy_scores(
                        float(pred.predicted_price),
                        float(pred.actual_price),
                        float(pred.predicted_change_percent),
                        float(pred.actual_change_percent)
                    )
                    accuracy_by_days[days_key]['price_accuracies'].append(price_acc)
                    accuracy_by_days[days_key]['trend_accuracies'].append(trend_acc)
            
            # 计算每组的平均值
            for days_key in accuracy_by_days:
                group = accuracy_by_days[days_key]
                group['average_error'] = sum(group['errors']) / len(group['errors']) if group['errors'] else 0
                group['average_price_accuracy'] = sum(group['price_accuracies']) / len(group['price_accuracies']) if group['price_accuracies'] else 0
                group['average_trend_accuracy'] = sum(group['trend_accuracies']) / len(group['trend_accuracies']) if group['trend_accuracies'] else 0
                # 清理临时数据
                del group['errors']
                del group['price_accuracies']
                del group['trend_accuracies']
            
            # 找出最佳和最差预测
            best_prediction = min(predictions, key=lambda p: float(p.prediction_error) if p.prediction_error else float('inf'))
            worst_prediction = max(predictions, key=lambda p: float(p.prediction_error) if p.prediction_error else 0)
            
            statistics = {
                'stock_code': stock_code,
                'total_predictions': total,
                'validated_predictions': total,
                'average_price_accuracy': avg_price_accuracy,
                'average_trend_accuracy': avg_trend_accuracy,
                'average_error_percent': avg_error * 100,
                'accuracy_by_days': accuracy_by_days,
                'start_date': start_date.date().isoformat(),
                'end_date': datetime.now().date().isoformat(),
                'best_prediction': {
                    'prediction_id': best_prediction.prediction_id,
                    'stock_code': best_prediction.stock_code,
                    'error': float(best_prediction.prediction_error) if best_prediction.prediction_error else 0
                } if best_prediction.prediction_error else None,
                'worst_prediction': {
                    'prediction_id': worst_prediction.prediction_id,
                    'stock_code': worst_prediction.stock_code,
                    'error': float(worst_prediction.prediction_error) if worst_prediction.prediction_error else 0
                } if worst_prediction.prediction_error else None
            }
            
            return statistics
            
        except Exception as e:
            logger.error(f"获取准确率统计失败: {e}")
            raise


# 全局服务实例
prediction_validation_service = PredictionValidationService()

