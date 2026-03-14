"""
KNN算法优化服务
===============

提供预测准确率统计、参数优化、历史管理等功能。
核心功能：
- 批量预测统计分析
- 自适应权重调整
- 优化建议生成
- 优化历史管理

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-10-13
"""

import logging
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta, date
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func

from app.models.knn_batch_prediction import KNNBatchPrediction
from app.models.knn_optimization import (
    KNNAlgorithmConfig as KNNAlgorithmConfigModel,
    KNNOptimizationHistory,
    KNNModelPerformanceTracking
)
from app.core.knn_config import knn_algorithm_config

logger = logging.getLogger(__name__)


class KNNOptimizationService:
    """KNN优化服务"""
    
    def __init__(self):
        """初始化优化服务"""
        logger.info("KNN优化服务初始化完成")
    
    async def get_batch_prediction_statistics(
        self,
        db: Session,
        days: int = 30
    ) -> Dict[str, Any]:
        """
        获取批量预测的准确率统计
        
        Args:
            db: 数据库会话
            days: 统计最近N天的数据
            
        Returns:
            Dict包含各种统计指标
        """
        try:
            start_date = datetime.now().date() - timedelta(days=days)
            
            logger.info(f"获取最近{days}天的批量预测统计...")
            
            # 查询已验证的预测记录
            predictions = db.query(KNNBatchPrediction).filter(
                and_(
                    KNNBatchPrediction.batch_date >= start_date,
                    KNNBatchPrediction.validation_status == 'completed'
                )
            ).all()
            
            if not predictions:
                logger.warning(f"未找到已验证的预测记录")
                return self._empty_statistics(start_date, days)
            
            logger.info(f"找到{len(predictions)}条已验证记录")
            
            # 计算各项指标
            stats_1day = self._calculate_day_statistics(predictions, '1day')
            stats_2day = self._calculate_day_statistics(predictions, '2day')
            stats_3day = self._calculate_day_statistics(predictions, '3day')
            
            # 整体统计
            overall_stats = self._calculate_overall_statistics(predictions)
            
            # 趋势分析
            trend_data = await self._calculate_accuracy_trend(db, days)
            
            # 模型性能对比
            model_performance = await self._get_model_performance_comparison(db, days)
            
            result = {
                'period': {
                    'start_date': start_date.isoformat(),
                    'end_date': datetime.now().date().isoformat(),
                    'days': days
                },
                'total_predictions': len(predictions),
                'overall': overall_stats,
                'by_prediction_days': {
                    '1_day': stats_1day,
                    '2_day': stats_2day,
                    '3_day': stats_3day
                },
                'trend': trend_data,
                'model_performance': model_performance,
                'current_config': knn_algorithm_config.get_full_config()
            }
            
            logger.info(f"统计完成: 整体准确率={overall_stats.get('average_accuracy', 0):.2%}")
            
            return result
            
        except Exception as e:
            logger.error(f"获取统计数据失败: {e}", exc_info=True)
            raise
    
    def _calculate_day_statistics(
        self,
        predictions: List[KNNBatchPrediction],
        day_type: str
    ) -> Dict[str, Any]:
        """
        计算特定天数的统计指标
        
        Args:
            predictions: 预测记录列表
            day_type: '1day', '2day', '3day'
            
        Returns:
            统计指标字典
        """
        pred_field = f'prediction_{day_type}'
        actual_field = f'actual_price_{day_type}'
        change_pred_field = f'change_percent_{day_type}'
        change_actual_field = f'actual_change_percent_{day_type}'
        
        # 筛选有效数据
        valid_predictions = [
            p for p in predictions
            if getattr(p, actual_field) is not None
        ]
        
        if not valid_predictions:
            return self._empty_day_statistics()
        
        # 计算指标
        price_accurate_count = 0
        direction_correct_count = 0
        errors = []
        
        for pred in valid_predictions:
            predicted_price = float(getattr(pred, pred_field))
            actual_price = float(getattr(pred, actual_field))
            predicted_change = float(getattr(pred, change_pred_field))
            actual_change = float(getattr(pred, change_actual_field))
            
            # 价格误差
            error_percent = abs(predicted_price - actual_price) / actual_price
            errors.append(error_percent)
            
            # 价格准确率(±1%)
            if error_percent < 0.01:
                price_accurate_count += 1
            
            # 方向准确率
            if (predicted_change > 0 and actual_change > 0) or \
               (predicted_change < 0 and actual_change < 0) or \
               (abs(predicted_change) < 0.01 and abs(actual_change) < 0.01):
                direction_correct_count += 1
        
        total_count = len(valid_predictions)
        errors_array = np.array(errors)
        
        return {
            'total_predictions': total_count,
            'price_accuracy_1pct': price_accurate_count / total_count if total_count > 0 else 0,
            'direction_accuracy': direction_correct_count / total_count if total_count > 0 else 0,
            'mae': float(np.mean(errors_array)) if len(errors_array) > 0 else 0,
            'rmse': float(np.sqrt(np.mean(errors_array ** 2))) if len(errors_array) > 0 else 0,
            'mape': float(np.mean(errors_array) * 100) if len(errors_array) > 0 else 0,
            'max_error': float(np.max(errors_array)) if len(errors_array) > 0 else 0,
            'min_error': float(np.min(errors_array)) if len(errors_array) > 0 else 0
        }
    
    def _calculate_overall_statistics(
        self,
        predictions: List[KNNBatchPrediction]
    ) -> Dict[str, Any]:
        """
        计算整体统计
        
        Args:
            predictions: 预测记录列表
            
        Returns:
            整体统计指标
        """
        all_errors = []
        all_direction_results = []
        
        for pred in predictions:
            for day_type in ['1day', '2day', '3day']:
                actual_price = getattr(pred, f'actual_price_{day_type}')
                if actual_price is not None:
                    predicted_price = float(getattr(pred, f'prediction_{day_type}'))
                    actual_price = float(actual_price)
                    predicted_change = float(getattr(pred, f'change_percent_{day_type}'))
                    actual_change = float(getattr(pred, f'actual_change_percent_{day_type}'))
                    
                    error = abs(predicted_price - actual_price) / actual_price
                    all_errors.append(error)
                    
                    direction_correct = (
                        (predicted_change > 0 and actual_change > 0) or
                        (predicted_change < 0 and actual_change < 0) or
                        (abs(predicted_change) < 0.01 and abs(actual_change) < 0.01)
                    )
                    all_direction_results.append(1 if direction_correct else 0)
        
        if not all_errors:
            return {'total_samples': 0}
        
        errors_array = np.array(all_errors)
        
        return {
            'average_accuracy': float(1 - np.mean(errors_array)),
            'direction_accuracy': float(np.mean(all_direction_results)),
            'mae': float(np.mean(errors_array)),
            'rmse': float(np.sqrt(np.mean(errors_array ** 2))),
            'total_samples': len(all_errors)
        }
    
    async def _calculate_accuracy_trend(
        self,
        db: Session,
        days: int
    ) -> List[Dict[str, Any]]:
        """
        计算准确率趋势
        
        Args:
            db: 数据库会话
            days: 天数
            
        Returns:
            趋势数据列表
        """
        try:
            start_date = datetime.now().date() - timedelta(days=days)
            trend_data = []
            current_date = start_date
            
            while current_date <= datetime.now().date():
                day_predictions = db.query(KNNBatchPrediction).filter(
                    and_(
                        KNNBatchPrediction.batch_date == current_date,
                        KNNBatchPrediction.validation_status == 'completed'
                    )
                ).all()
                
                if day_predictions:
                    day_stats = self._calculate_overall_statistics(day_predictions)
                    if day_stats.get('total_samples', 0) > 0:
                        trend_data.append({
                            'date': current_date.isoformat(),
                            'accuracy': day_stats.get('average_accuracy', 0),
                            'direction_accuracy': day_stats.get('direction_accuracy', 0),
                            'sample_count': len(day_predictions)
                        })
                
                current_date += timedelta(days=1)
            
            return trend_data
            
        except Exception as e:
            logger.error(f"计算趋势失败: {e}")
            return []
    
    async def _get_model_performance_comparison(
        self,
        db: Session,
        days: int
    ) -> Optional[Dict[str, Any]]:
        """
        获取各模型性能对比
        
        Args:
            db: 数据库会话
            days: 天数
            
        Returns:
            模型性能对比数据
        """
        try:
            start_date = datetime.now().date() - timedelta(days=days)
            
            tracking_records = db.query(KNNModelPerformanceTracking).filter(
                KNNModelPerformanceTracking.tracking_date >= start_date
            ).all()
            
            if not tracking_records:
                return None
            
            knn_accs = [float(r.knn_accuracy) for r in tracking_records if r.knn_accuracy]
            rf_accs = [float(r.rf_accuracy) for r in tracking_records if r.rf_accuracy]
            xgb_accs = [float(r.xgb_accuracy) for r in tracking_records if r.xgb_accuracy]
            
            return {
                'knn': {
                    'average_accuracy': float(np.mean(knn_accs)) if knn_accs else 0,
                    'samples': len(knn_accs)
                },
                'random_forest': {
                    'average_accuracy': float(np.mean(rf_accs)) if rf_accs else 0,
                    'samples': len(rf_accs)
                },
                'xgboost': {
                    'average_accuracy': float(np.mean(xgb_accs)) if xgb_accs else 0,
                    'samples': len(xgb_accs)
                }
            }
            
        except Exception as e:
            logger.error(f"获取模型性能对比失败: {e}")
            return None
    
    async def optimize_parameters(
        self,
        db: Session,
        trigger_user: str = 'manual'
    ) -> Dict[str, Any]:
        """
        优化算法参数
        
        基于最近的预测表现，自适应调整集成权重
        
        Args:
            db: 数据库会话
            trigger_user: 触发用户
            
        Returns:
            优化结果字典
        """
        try:
            logger.info("开始参数优化分析...")
            
            # 获取当前配置
            current_config = knn_algorithm_config.get_full_config()
            current_weights = current_config['ensemble_weights']
            
            # 获取最近性能数据
            stats = await self.get_batch_prediction_statistics(db, days=30)
            
            if stats['total_predictions'] < 20:
                raise ValueError("样本数不足，需要至少20个已验证的预测")
            
            # 分析当前性能
            current_performance = stats['overall']
            
            # 计算新权重
            new_weights = await self._calculate_adaptive_weights(db, current_weights)
            
            # 模拟预期效果
            expected_performance = await self._simulate_performance(db, new_weights, days=30)
            
            # 计算预期提升
            current_accuracy = current_performance.get('average_accuracy', 0)
            expected_accuracy = expected_performance.get('accuracy', 0)
            improvement = expected_accuracy - current_accuracy
            
            optimization_record = {
                'old_weights': current_weights,
                'new_weights': new_weights,
                'current_performance': current_performance,
                'expected_performance': expected_performance,
                'expected_improvement': improvement,
                'optimization_method': 'adaptive_weight_adjustment',
                'sample_size': stats['total_predictions']
            }
            
            logger.info(f"优化分析完成: 预期提升 {improvement*100:.2f}%")
            
            return optimization_record
            
        except Exception as e:
            logger.error(f"参数优化失败: {e}", exc_info=True)
            raise
    
    async def _calculate_adaptive_weights(
        self,
        db: Session,
        current_weights: Dict[str, float]
    ) -> Dict[str, float]:
        """
        计算自适应权重
        
        Args:
            db: 数据库会话
            current_weights: 当前权重
            
        Returns:
            新权重
        """
        try:
            # 获取模型性能数据
            model_perf = await self._get_model_performance_comparison(db, days=14)
            
            if not model_perf:
                logger.warning("无模型性能数据，采用保守优化")
                return self._conservative_adjustment(current_weights)
            
            # 提取各模型准确率
            knn_acc = model_perf['knn']['average_accuracy']
            rf_acc = model_perf['random_forest']['average_accuracy']
            xgb_acc = model_perf['xgboost']['average_accuracy']
            
            # 计算理论最优权重
            total_acc = knn_acc + rf_acc + xgb_acc
            
            if total_acc == 0:
                return current_weights
            
            optimal_knn = knn_acc / total_acc
            optimal_rf = rf_acc / total_acc
            optimal_xgb = xgb_acc / total_acc
            
            # 应用保守调整
            max_change = 0.05  # 单次最大变化5%
            
            new_knn = self._bounded_adjust(
                current_weights['knn'], optimal_knn, max_change, 0.20, 0.50
            )
            new_rf = self._bounded_adjust(
                current_weights['random_forest'], optimal_rf, max_change, 0.20, 0.50
            )
            new_xgb = self._bounded_adjust(
                current_weights['xgboost'], optimal_xgb, max_change, 0.20, 0.50
            )
            
            # 归一化
            total = new_knn + new_rf + new_xgb
            new_knn /= total
            new_rf /= total
            new_xgb /= total
            
            return {
                'knn': round(new_knn, 4),
                'random_forest': round(new_rf, 4),
                'xgboost': round(new_xgb, 4)
            }
            
        except Exception as e:
            logger.error(f"计算自适应权重失败: {e}")
            return current_weights
    
    def _bounded_adjust(
        self,
        current: float,
        target: float,
        max_change: float,
        min_bound: float,
        max_bound: float
    ) -> float:
        """有界调整"""
        delta = target - current
        
        if abs(delta) > max_change:
            delta = max_change * (1 if delta > 0 else -1)
        
        new_value = current + delta
        return max(min_bound, min(max_bound, new_value))
    
    def _conservative_adjustment(
        self,
        current_weights: Dict[str, float]
    ) -> Dict[str, float]:
        """保守调整策略"""
        return current_weights
    
    async def _simulate_performance(
        self,
        db: Session,
        new_weights: Dict[str, float],
        days: int
    ) -> Dict[str, Any]:
        """模拟新权重的性能"""
        try:
            model_perf = await self._get_model_performance_comparison(db, days)
            
            if model_perf:
                estimated_accuracy = (
                    model_perf['knn']['average_accuracy'] * new_weights['knn'] +
                    model_perf['random_forest']['average_accuracy'] * new_weights['random_forest'] +
                    model_perf['xgboost']['average_accuracy'] * new_weights['xgboost']
                )
                
                return {
                    'accuracy': estimated_accuracy,
                    'method': 'weighted_average_simulation'
                }
            
            return {'accuracy': 0, 'method': 'no_data'}
            
        except Exception as e:
            logger.error(f"模拟性能失败: {e}")
            return {'accuracy': 0, 'method': 'error'}
    
    async def apply_optimization(
        self,
        db: Session,
        optimization_result: Dict[str, Any],
        trigger_user: str = 'manual'
    ) -> Dict[str, Any]:
        """
        应用优化结果
        
        Args:
            db: 数据库会话
            optimization_result: 优化结果
            trigger_user: 触发用户
            
        Returns:
            应用结果
        """
        try:
            new_weights = optimization_result['new_weights']
            
            logger.info(f"开始应用优化: {new_weights}")
            
            # 创建优化历史记录
            history = KNNOptimizationHistory(
                trigger_type='manual',
                trigger_user=trigger_user,
                old_performance=optimization_result['current_performance'],
                expected_performance=optimization_result['expected_performance'],
                optimization_method=optimization_result['optimization_method'],
                optimization_reason=f"基于最近{optimization_result['sample_size']}个样本的性能分析",
                parameter_changes={
                    'old_weights': optimization_result['old_weights'],
                    'new_weights': new_weights
                },
                expected_improvement=optimization_result['expected_improvement'],
                is_applied=False
            )
            
            db.add(history)
            db.flush()
            
            # 更新全局配置
            result = await knn_algorithm_config.update_weights(
                new_weights=new_weights,
                db=db,
                optimization_id=history.id,
                optimized_by=trigger_user
            )
            
            # 更新历史记录
            history.new_config_id = result['config_id']
            history.is_applied = True
            
            db.commit()
            
            logger.info("✅ 优化参数已成功应用")
            
            return {
                'success': True,
                'optimization_id': history.id,
                'config_version': result['new_version'],
                'message': '参数已更新，后续所有预测将使用新参数'
            }
            
        except Exception as e:
            db.rollback()
            logger.error(f"应用优化失败: {e}", exc_info=True)
            raise
    
    async def get_optimization_history(
        self,
        db: Session,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """获取优化历史"""
        try:
            histories = db.query(KNNOptimizationHistory).order_by(
                KNNOptimizationHistory.optimization_date.desc()
            ).limit(limit).all()
            
            return [h.to_dict() for h in histories]
            
        except Exception as e:
            logger.error(f"获取优化历史失败: {e}")
            return []
    
    async def should_suggest_optimization(
        self,
        db: Session
    ) -> Tuple[bool, Optional[str]]:
        """
        判断是否应该建议优化
        
        Returns:
            (是否建议, 建议原因)
        """
        try:
            # 规则1：距离上次优化时间
            last_optimization = db.query(KNNOptimizationHistory).filter(
                KNNOptimizationHistory.is_applied == True
            ).order_by(KNNOptimizationHistory.optimization_date.desc()).first()
            
            if last_optimization:
                days_since = (datetime.now() - last_optimization.optimization_date).days
                if days_since >= 7:
                    return True, f"距离上次优化已{days_since}天"
            else:
                return True, "系统尚未进行过优化"
            
            # 规则2：准确率下降趋势
            stats = await self.get_batch_prediction_statistics(db, days=7)
            if stats['total_predictions'] >= 10:
                trend = stats.get('trend', [])
                if len(trend) >= 5:
                    recent_acc = [t['accuracy'] for t in trend[-5:]]
                    if self._is_declining_trend(recent_acc):
                        return True, "准确率呈下降趋势"
            
            # 规则3：新验证样本积累
            recent_validated = db.query(KNNBatchPrediction).filter(
                and_(
                    KNNBatchPrediction.validation_status == 'completed',
                    KNNBatchPrediction.updated_at >= datetime.now() - timedelta(days=7)
                )
            ).count()
            
            if recent_validated >= 50:
                return True, f"已积累{recent_validated}个新验证样本"
            
            return False, None
            
        except Exception as e:
            logger.error(f"判断优化建议失败: {e}")
            return False, None
    
    def _is_declining_trend(self, values: List[float]) -> bool:
        """判断是否为下降趋势"""
        if len(values) < 3:
            return False
        
        x = np.arange(len(values))
        y = np.array(values)
        slope = np.polyfit(x, y, 1)[0]
        
        return slope < -0.01
    
    def _empty_statistics(self, start_date: date, days: int) -> Dict[str, Any]:
        """空统计数据"""
        return {
            'period': {
                'start_date': start_date.isoformat(),
                'end_date': datetime.now().date().isoformat(),
                'days': days
            },
            'total_predictions': 0,
            'overall': {},
            'by_prediction_days': {
                '1_day': self._empty_day_statistics(),
                '3_day': self._empty_day_statistics(),
                '5_day': self._empty_day_statistics()
            },
            'trend': [],
            'model_performance': None,
            'current_config': knn_algorithm_config.get_full_config(),
            'message': '暂无已验证的预测数据'
        }
    
    def _empty_day_statistics(self) -> Dict[str, Any]:
        """空的单日统计"""
        return {
            'total_predictions': 0,
            'price_accuracy_1pct': 0,
            'direction_accuracy': 0,
            'mae': 0,
            'rmse': 0,
            'mape': 0,
            'max_error': 0,
            'min_error': 0
        }


# 全局服务实例
knn_optimization_service = KNNOptimizationService()

