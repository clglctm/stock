"""
KNN预测验证服务
================

验证KNN预测结果，对比预测值与实际市场数据

功能：
1. 处理待验证的预测任务
2. 获取实际股票价格
3. 计算预测误差
4. 更新预测记录的验证状态

作者: 股票分析大师团队
版本: v1.0
创建时间: 2026-02-19
"""

import logging
from datetime import datetime, timedelta, date
from typing import Dict, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_

from app.models.knn_prediction import KNNPrediction, PredictionValidationTask
from app.models.stock import Stock, StockData, StockKlineData

logger = logging.getLogger(__name__)


class KNNValidationService:
    """KNN预测验证服务"""

    def __init__(self):
        """初始化验证服务"""
        logger.info("KNN预测验证服务初始化完成")

    async def process_pending_validations(self, db: Session) -> Dict:
        """
        处理所有待验证的预测任务

        Returns:
            处理结果统计
        """
        try:
            # 查询待验证的任务
            # 条件：状态为pending，且验证日期已过
            today = datetime.now().date()
            pending_tasks = db.query(PredictionValidationTask).filter(
                PredictionValidationTask.status == 'pending',
                PredictionValidationTask.validation_date <= today
            ).all()

            if not pending_tasks:
                return {
                    'processed': 0,
                    'success': 0,
                    'failed': 0,
                    'skipped': 0,
                    'message': '没有待验证的任务'
                }

            logger.info(f"发现 {len(pending_tasks)} 个待验证任务")

            processed = 0
            success = 0
            failed = 0
            skipped = 0

            for task in pending_tasks:
                try:
                    # 查找对应的预测记录
                    prediction = db.query(KNNPrediction).filter(
                        KNNPrediction.prediction_id == task.prediction_id
                    ).first()

                    if not prediction:
                        logger.warning(f"预测记录不存在: {task.prediction_id}")
                        task.status = 'failed'
                        task.error_message = '预测记录不存在'
                        db.add(task)
                        failed += 1
                        continue

                    # 跳过已验证的记录
                    if prediction.is_validated:
                        task.status = 'completed'
                        db.add(task)
                        skipped += 1
                        continue

                    # 获取实际股票价格
                    actual_data = await self._get_actual_price(
                        db, prediction.stock_code, prediction.validation_date
                    )

                    if actual_data is None:
                        logger.warning(
                            f"无法获取实际价格: {prediction.stock_code}, "
                            f"日期: {prediction.validation_date}"
                        )
                        # 跳过这个任务，下次重试
                        skipped += 1
                        continue

                    # 计算预测误差
                    validation_result = self._calculate_prediction_error(
                        prediction, actual_data
                    )

                    # 更新预测记录
                    prediction.actual_price = validation_result['actual_price']
                    prediction.actual_change_percent = validation_result['actual_change_percent']
                    prediction.prediction_error = validation_result['prediction_error']
                    prediction.validation_date = actual_data['trade_date']
                    prediction.is_validated = True

                    # 更新验证任务状态
                    task.status = 'completed'
                    task.processed_at = datetime.now()
                    db.add(task)
                    db.add(prediction)

                    processed += 1
                    success += 1

                    logger.info(
                        f"验证完成: {prediction.stock_code}, "
                        f"预测={prediction.predicted_price:.2f}, "
                        f"实际={validation_result['actual_price']:.2f}, "
                        f"误差={validation_result['prediction_error']*100:.2f}%"
                    )

                except Exception as e:
                    logger.error(f"验证任务失败 {task.task_id}: {e}")
                    task.status = 'failed'
                    task.error_message = str(e)
                    db.add(task)
                    failed += 1
                    processed += 1

            # 提交所有更新
            db.commit()

            return {
                'processed': processed,
                'success': success,
                'failed': failed,
                'skipped': skipped,
                'message': f'处理了 {processed} 个验证任务'
            }

        except Exception as e:
            logger.error(f"处理验证任务失败: {e}", exc_info=True)
            db.rollback()
            return {
                'processed': 0,
                'success': 0,
                'failed': 0,
                'skipped': 0,
                'error': str(e)
            }

    def _is_index_code(self, stock_code: str) -> bool:
        """检查是否是指数代码（带市场前缀的6位代码）"""
        # 指数代码通常格式: sh000001, sz399001 等
        # 个股代码通常格式: 000001, 600000 等
        code = stock_code.lower()
        # 带市场前缀的6位代码通常是指数
        if len(code) == 8 and (code.startswith('sh') or code.startswith('sz') or code.startswith('bj')):
            return True
        return False

    async def _get_actual_price(
        self,
        db: Session,
        stock_code: str,
        validation_date: date
    ) -> Optional[Dict]:
        """
        获取指定股票在指定日期的实际价格

        Returns:
            包含实际价格和交易日期的字典，或None
        """
        try:
            # 跳过指数代码的验证（股票数据表中没有指数数据）
            if self._is_index_code(stock_code):
                logger.debug(f"跳过指数验证: {stock_code}")
                return None

            # 先尝试从 StockKlineData 表获取（它有直接的 stock_code 列）
            stock_kline = db.query(StockKlineData).filter(
                StockKlineData.stock_code == stock_code,
                StockKlineData.period == 'daily',
                StockKlineData.trade_date == validation_date
            ).first()

            if stock_kline:
                return {
                    'trade_date': stock_kline.trade_date,
                    'open_price': float(stock_kline.open_price) if stock_kline.open_price else None,
                    'close_price': float(stock_kline.close_price) if stock_kline.close_price else None,
                    'high': float(stock_kline.high_price) if stock_kline.high_price else None,
                    'low': float(stock_kline.low_price) if stock_kline.low_price else None
                }

            # 如果没有精确匹配，尝试查找最近日期
            stock_kline = db.query(StockKlineData).filter(
                StockKlineData.stock_code == stock_code,
                StockKlineData.period == 'daily',
                StockKlineData.trade_date >= validation_date - timedelta(days=3),
                StockKlineData.trade_date <= validation_date + timedelta(days=3)
            ).order_by(
                StockKlineData.trade_date
            ).first()

            if stock_kline:
                logger.debug(
                    f"使用近似日期: {stock_code}, "
                    f"预期={validation_date}, 实际={stock_kline.trade_date}"
                )
                return {
                    'trade_date': stock_kline.trade_date,
                    'open_price': float(stock_kline.open_price) if stock_kline.open_price else None,
                    'close_price': float(stock_kline.close_price) if stock_kline.close_price else None,
                    'high': float(stock_kline.high_price) if stock_kline.high_price else None,
                    'low': float(stock_kline.low_price) if stock_kline.low_price else None
                }

            return None

        except Exception as e:
            logger.error(f"获取实际价格失败 {stock_code} {validation_date}: {e}")
            return None

    def _calculate_prediction_error(
        self,
        prediction: KNNPrediction,
        actual_data: Dict
    ) -> Dict:
        """
        计算预测误差

        Args:
            prediction: 预测记录
            actual_data: 实际价格数据

        Returns:
            误差计算结果
        """
        try:
            predicted_price = float(prediction.predicted_price) if prediction.predicted_price else 0
            actual_price = actual_data['close_price']

            # 计算价格误差（绝对误差）
            price_error = (actual_price - predicted_price) / predicted_price if predicted_price > 0 else 0

            # 计算实际涨跌幅
            actual_change_percent = 0
            if actual_data['open_price'] and actual_data['open_price'] > 0:
                actual_change_percent = (actual_price - actual_data['open_price']) / actual_data['open_price'] * 100

            return {
                'actual_price': actual_price,
                'actual_change_percent': actual_change_percent,
                'prediction_error': price_error
            }

        except Exception as e:
            logger.error(f"计算预测误差失败: {e}")
            return {
                'actual_price': 0,
                'actual_change_percent': 0,
                'prediction_error': 1.0  # 100%误差表示失败
            }

    async def validate_single_prediction(
        self,
        prediction_id: str,
        db: Session
    ) -> Dict:
        """
        验证单个预测

        Args:
            prediction_id: 预测ID
            db: 数据库会话

        Returns:
            验证结果
        """
        try:
            # 查找预测记录
            prediction = db.query(KNNPrediction).filter(
                KNNPrediction.prediction_id == prediction_id
            ).first()

            if not prediction:
                return {
                    'success': False,
                    'message': '预测记录不存在'
                }

            # 如果已经验证过，返回现有结果
            if prediction.is_validated:
                return {
                    'success': True,
                    'message': '预测已验证',
                    'prediction': prediction.to_dict()
                }

            # 获取实际价格
            actual_data = await self._get_actual_price(
                db, prediction.stock_code, prediction.validation_date
            )

            if actual_data is None:
                return {
                    'success': False,
                    'message': '无法获取实际价格，可能日期未到或无数据'
                }

            # 计算误差并更新
            validation_result = self._calculate_prediction_error(
                prediction, actual_data
            )

            prediction.actual_price = validation_result['actual_price']
            prediction.actual_change_percent = validation_result['actual_change_percent']
            prediction.prediction_error = validation_result['prediction_error']
            prediction.validation_date = actual_data['trade_date']
            prediction.is_validated = True

            db.add(prediction)
            db.commit()

            logger.info(
                f"单预测验证完成: {prediction_id}, "
                f"预测={prediction.predicted_price:.2f}, "
                f"实际={validation_result['actual_price']:.2f}"
            )

            return {
                'success': True,
                'message': '验证完成',
                'prediction': prediction.to_dict()
            }

        except Exception as e:
            logger.error(f"验证单个预测失败 {prediction_id}: {e}")
            db.rollback()
            return {
                'success': False,
                'message': str(e)
            }

    async def get_validation_stats(self, db: Session) -> Dict:
        """
        获取验证统计信息

        Returns:
            统计信息
        """
        try:
            total = db.query(KNNPrediction).count()
            validated = db.query(KNNPrediction).filter(
                KNNPrediction.is_validated == True
            ).count()
            pending_tasks = db.query(PredictionValidationTask).filter(
                PredictionValidationTask.status == 'pending'
            ).count()

            # 计算平均误差
            validated_predictions = db.query(KNNPrediction).filter(
                KNNPrediction.is_validated == True,
                KNNPrediction.prediction_error.isnot(None)
            ).all()

            avg_error = 0
            if validated_predictions:
                errors = [float(p.prediction_error) for p in validated_predictions]
                avg_error = sum(errors) / len(errors)

            # 计算方向准确率
            direction_correct = 0
            for p in validated_predictions:
                predicted_dir = 'up' if p.predicted_change_percent and float(p.predicted_change_percent) > 0 else 'down'
                actual_dir = 'up' if p.actual_change_percent and float(p.actual_change_percent) > 0 else 'down'
                if predicted_dir == actual_dir:
                    direction_correct += 1

            direction_accuracy = direction_correct / validated if validated > 0 else 0

            return {
                'total_predictions': total,
                'validated_predictions': validated,
                'pending_validations': pending_tasks,
                'validation_rate': validated / total if total > 0 else 0,
                'average_error_pct': avg_error * 100,
                'direction_accuracy_pct': direction_accuracy * 100
            }

        except Exception as e:
            logger.error(f"获取验证统计失败: {e}")
            return {
                'total_predictions': 0,
                'validated_predictions': 0,
                'pending_validations': 0,
                'validation_rate': 0,
                'error': str(e)
            }


# 全局服务实例
knn_validation_service = KNNValidationService()
