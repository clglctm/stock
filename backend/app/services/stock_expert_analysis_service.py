"""
个股分析专家服务
================

提供个股分析专家页面的预测功能：
- 检查今天是否有预测结果（缓存）
- 执行KNN和LSTM-KNN预测
- 保存预测结果到数据库
- 返回格式化的预测结果

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-14
"""

import logging
from datetime import date, datetime
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_, desc

from app.models.stock_expert_analysis import StockExpertAnalysis
from app.models.stock import StockKlineData
from app.models.lstm_knn import LstmKnnTrainingConfig, LstmKnnModelVersion
from app.services.knn.enhanced_knn_service import EnhancedKNNPredictionService
from app.services.lstm_knn.service import LstmKnnService, LstmStateMismatchError
from app.schemas.lstm_knn_schema import PredictionRequest, PredictionResponse, TrainingRequest

logger = logging.getLogger(__name__)

# 快速训练参数（用于模型不存在时自动训练）
FAST_TRAINING_LSTM_PARAMS = {
    "hidden_size": 128,
    "num_layers": 2,
    "dropout": 0.2,
    "use_bidirectional": False,
    "use_attention": True,
    "attention_dim": None,
    "loss_type": "hybrid",
    "mse_weight": 0.7,
    "direction_weight": 0.3,
    "direction_margin": 0.1,
    "warmup_epochs": 2,  # 减少预热轮数
    "use_lr_scheduler": True,
    "scheduler_type": "cosine",
    "early_stopping_metric": "loss",
    "epochs": 15,  # 快速训练：从默认30减少到15
    "early_stopping_patience": 3,  # 快速停止：从默认5减少到3
    "batch_size": 32,  # 可以根据需要调整
    "learning_rate": 5e-4,
    "validation_ratio": 0.2,
    "min_validation_samples": 80,
    "gradient_clip": 1.0,
    "early_stopping_min_delta": 1e-4,
}

# 初始化服务实例
enhanced_knn_service = EnhancedKNNPredictionService()
# LstmKnnService需要在调用时初始化（需要db参数）


class StockExpertAnalysisService:
    """个股分析专家服务类"""
    
    async def get_or_predict(
        self,
        stock_code: str,
        stock_name: Optional[str],
        db: Session,
        force_query: bool = False,
        force_repredict: bool = False
    ) -> Optional[Dict[str, Any]]:
        """
        获取或执行预测
        
        逻辑：
        1. 如果force_query=True，直接查询数据库最新记录，不判断日期，无记录返回None
        2. 如果force_repredict=True，删除所有历史记录后执行新预测
        3. 否则，检查今天是否有预测记录，有则返回，无则执行预测
        
        Args:
            stock_code: 股票代码
            stock_name: 股票名称（可选）
            db: 数据库会话
            force_query: 强制直接查询，不判断日期
            force_repredict: 强制重新预测
            
        Returns:
            格式化的预测结果字典，如果force_query=True且无记录则返回None
        """
        try:
            # 强制直接查询模式
            if force_query:
                record = await self._get_latest_prediction_by_stock_code(stock_code, db)
                if record:
                    logger.info(f"✅ 直接查询到预测结果: {stock_code}")
                    logger.info(f"   记录ID: {record.id}, 分析日期: {record.analysis_date}")
                    logger.info(f"   数据库中的current_price: {record.current_price}, 类型: {type(record.current_price)}")
                    
                    # 确保current_price有效，如果为空或0，从stock_kline_data获取
                    current_price_value = float(record.current_price) if record.current_price is not None else 0.0
                    if current_price_value == 0:
                        logger.warning(f"⚠️ 记录中的current_price为0或None，从stock_kline_data获取: {stock_code}")
                        current_price, current_trade_date = await self._get_current_price_info(stock_code, db)
                        logger.info(f"   从stock_kline_data获取的价格: {current_price}, 交易日期: {current_trade_date}")
                        if current_price and current_price > 0:
                            record.current_price = current_price
                            record.current_trade_date = current_trade_date
                            try:
                                db.commit()
                                db.refresh(record)
                                logger.info(f"✅ 已更新记录的current_price: {stock_code}, price={current_price}")
                            except Exception as e:
                                logger.warning(f"⚠️ 更新current_price失败，但继续返回: {stock_code}, 错误: {e}")
                                db.rollback()
                        else:
                            logger.error(f"❌ 从stock_kline_data获取价格失败: {stock_code}, price={current_price}")
                    else:
                        logger.info(f"✅ 使用记录中的current_price: {stock_code}, price={current_price_value}")
                    
                    formatted_response = self._format_response(record, is_cached=True)
                    logger.info(f"   格式化后的current_price: {formatted_response.get('current_price')}, 类型: {type(formatted_response.get('current_price'))}")
                    return formatted_response
                else:
                    logger.warning(f"❌ 未找到预测结果: {stock_code}")
                    return None
            
            # 强制重新预测模式
            if force_repredict:
                # 删除所有历史记录
                deleted_count = await self._delete_all_predictions_by_stock_code(stock_code, db)
                logger.info(f"删除历史记录: {stock_code}, 删除{deleted_count}条")
            
            # 获取今天的日期（自然日）
            today = date.today()
            
            # 如果不是强制重新预测，检查今天是否有预测记录
            if not force_repredict:
                cached_record = await self._check_today_prediction(stock_code, today, db)
                if cached_record:
                    logger.info(f"找到今天的缓存预测结果: {stock_code}")
                    return self._format_response(cached_record, is_cached=True)
            
            # 没有缓存或强制重新预测，执行预测
            logger.info(f"开始执行新预测: {stock_code}")
            
            # 获取股票名称（如果未提供）
            if not stock_name:
                stock_name = await self._get_stock_name(stock_code, db)
            
            # 执行KNN预测（1、2、3天）
            knn_results = await self._execute_knn_prediction(stock_code, stock_name, db)
            
            # 执行LSTM-KNN预测（1、2、3天）
            lstm_results = await self._execute_lstm_prediction(stock_code, stock_name, db)
            
            # 获取当前价格和交易日期
            current_price, current_trade_date = await self._get_current_price_info(stock_code, db)
            
            # 保存预测结果（error字段不保存到数据库）
            saved_record = await self._save_prediction_results(
                stock_code=stock_code,
                stock_name=stock_name,
                analysis_date=today,
                current_price=current_price,
                current_trade_date=current_trade_date,
                knn_results=knn_results,
                lstm_results=lstm_results,
                db=db,
                delete_existing=False  # 已经在force_repredict时删除过了
            )
            
            logger.info(f"预测完成并保存: {stock_code}")
            
            # 直接返回包含error字段的原始结果，而不是从数据库格式化
            # 这样可以保留LSTM预测的错误信息
            return {
                'stock_code': stock_code,
                'stock_name': stock_name,
                'analysis_date': today.isoformat(),
                'current_price': float(current_price) if current_price else 0.0,
                'current_trade_date': current_trade_date.isoformat() if current_trade_date else None,
                'knn_predictions': knn_results,
                'lstm_predictions': lstm_results,  # 包含error字段
                'is_cached': False
            }
            
        except Exception as e:
            logger.error(f"获取或执行预测失败: {stock_code}, 错误: {e}", exc_info=True)
            raise
    
    async def _check_today_prediction(
        self,
        stock_code: str,
        analysis_date: date,
        db: Session
    ) -> Optional[StockExpertAnalysis]:
        """检查今天是否有预测记录"""
        try:
            record = db.query(StockExpertAnalysis).filter(
                and_(
                    StockExpertAnalysis.stock_code == stock_code,
                    StockExpertAnalysis.analysis_date == analysis_date
                )
            ).first()
            
            return record
            
        except Exception as e:
            logger.error(f"查询预测记录失败: {stock_code}, 错误: {e}")
            return None
    
    async def _get_latest_prediction_by_stock_code(
        self,
        stock_code: str,
        db: Session
    ) -> Optional[StockExpertAnalysis]:
        """根据股票代码查询最新预测记录（不判断日期）"""
        try:
            record = db.query(StockExpertAnalysis).filter(
                StockExpertAnalysis.stock_code == stock_code
            ).order_by(StockExpertAnalysis.created_at.desc()).first()
            
            return record
            
        except Exception as e:
            logger.error(f"查询最新预测记录失败: {stock_code}, 错误: {e}")
            return None
    
    async def _delete_all_predictions_by_stock_code(
        self,
        stock_code: str,
        db: Session
    ) -> int:
        """删除指定股票的所有预测记录，返回删除的记录数"""
        try:
            deleted_count = db.query(StockExpertAnalysis).filter(
                StockExpertAnalysis.stock_code == stock_code
            ).delete()
            
            db.commit()
            logger.info(f"删除股票{stock_code}的所有预测记录，共{deleted_count}条")
            return deleted_count
            
        except Exception as e:
            db.rollback()
            logger.error(f"删除预测记录失败: {stock_code}, 错误: {e}")
            raise
    
    async def _get_stock_name(self, stock_code: str, db: Session) -> str:
        """获取股票名称"""
        try:
            from app.models.stock import Stock
            stock = db.query(Stock).filter(Stock.code == stock_code).first()
            if stock:
                return stock.name
            return stock_code
        except Exception as e:
            logger.warning(f"获取股票名称失败: {stock_code}, 错误: {e}")
            return stock_code
    
    async def _get_current_price_info(
        self,
        stock_code: str,
        db: Session
    ) -> tuple[float, Optional[date]]:
        """获取当前价格和交易日期"""
        try:
            latest_kline = db.query(StockKlineData).filter(
                StockKlineData.stock_code == stock_code,
                StockKlineData.period == 'daily'
            ).order_by(StockKlineData.trade_date.desc()).first()
            
            if latest_kline:
                current_price = float(latest_kline.close_price)
                current_trade_date = latest_kline.trade_date
                logger.info(f"✅ 从stock_kline_data获取价格成功: {stock_code}, price={current_price}, date={current_trade_date}")
                return current_price, current_trade_date
            
            # 如果数据库中没有数据，返回默认值
            logger.warning(f"❌ 无法获取当前价格: {stock_code}, stock_kline_data表中无数据")
            return 0.0, None
            
        except Exception as e:
            logger.error(f"❌ 获取当前价格失败: {stock_code}, 错误: {e}", exc_info=True)
            return 0.0, None
    
    async def _execute_knn_prediction(
        self,
        stock_code: str,
        stock_name: str,
        db: Session
    ) -> Dict[str, Any]:
        """执行KNN预测（1、2、3天）"""
        try:
            results = {}
            
            # 分别预测1、2、3天
            for days in [1, 2, 3]:
                try:
                    # 调用KNN集成学习v3.0 API
                    result = await enhanced_knn_service.predict_with_ensemble(
                        stock_code=stock_code,
                        stock_name=stock_name,
                        prediction_days=days,
                        use_dtw=False,
                        use_feature_selection=True,
                        n_features=40,
                        ensemble_config=None,
                        db=db,
                        skip_save=False
                    )
                    
                    # 提取预测结果
                    # 注意：predict_with_ensemble返回的字段：
                    # - predicted_price: 预测价格
                    # - predicted_change_percent: 涨跌幅百分比形式（如5.0表示5%）
                    # - current_price: 当前价格
                    # - confidence_score: 置信度
                    predicted_price = result.get('predicted_price')
                    predicted_change_percent = result.get('predicted_change_percent')  # 百分比形式（如5.0表示5%）
                    current_price = result.get('current_price', 0.0)
                    confidence = result.get('confidence_score')
                    
                    logger.debug(f"KNN {days}天预测原始数据: {stock_code}, "
                               f"predicted_price={predicted_price}, "
                               f"predicted_change_percent={predicted_change_percent}, "
                               f"current_price={current_price}, "
                               f"confidence={confidence}")
                    
                    # 如果predicted_price为None或0，尝试从predicted_change_percent计算
                    if not predicted_price or predicted_price == 0.0:
                        if current_price and current_price > 0 and predicted_change_percent is not None:
                            # 将百分比转换为小数（5.0 -> 0.05）
                            predicted_change_decimal = predicted_change_percent / 100.0
                            predicted_price = current_price * (1 + predicted_change_decimal)
                            logger.debug(f"从涨跌幅计算价格: {current_price} * (1 + {predicted_change_decimal}) = {predicted_price}")
                        else:
                            predicted_price = None
                            logger.warning(f"无法计算预测价格: current_price={current_price}, predicted_change_percent={predicted_change_percent}")
                    
                    # 将百分比转换为小数形式存储（前端期望小数形式，如0.05表示5%）
                    predicted_change_decimal = None
                    if predicted_change_percent is not None:
                        predicted_change_decimal = predicted_change_percent / 100.0
                    
                    # 存储结果
                    results[str(days) + 'd'] = {
                        'price': float(predicted_price) if predicted_price else None,
                        'change_percent': predicted_change_decimal,
                        'confidence': float(confidence) if days == 3 and confidence is not None else None  # 只有3天预测有置信度
                    }
                    
                    logger.info(f"KNN {days}天预测完成: {stock_code}, 价格={predicted_price}, 涨跌幅={predicted_change_decimal}, 置信度={confidence}")
                    
                except Exception as e:
                    logger.error(f"KNN {days}天预测失败: {stock_code}, 错误: {e}")
                    # 设置默认值
                    results[str(days) + 'd'] = {
                        'price': None,
                        'change_percent': None,
                        'confidence': None
                    }
            
            return results
            
        except Exception as e:
            logger.error(f"执行KNN预测失败: {stock_code}, 错误: {e}", exc_info=True)
            # 返回空结果
            return {
                '1d': {'price': None, 'change_percent': None, 'confidence': None},
                '2d': {'price': None, 'change_percent': None, 'confidence': None},
                '3d': {'price': None, 'change_percent': None, 'confidence': None}
            }
    
    async def _ensure_lstm_model_exists_and_train(
        self,
        stock_code: str,
        stock_name: str,
        period: str,
        lookahead_days: int,
        lstm_service: LstmKnnService,
        db: Session
    ) -> bool:
        """
        确保LSTM-KNN模型存在，如果不存在则自动训练
        
        Args:
            stock_code: 股票代码
            stock_name: 股票名称
            period: 数据周期（'daily'）
            lookahead_days: 预测天数（1、2或3）
            lstm_service: LstmKnnService实例
            db: 数据库会话
            
        Returns:
            True: 训练成功，模型已就绪
            False: 训练失败（数据不足等）
        """
        try:
            logger.info(f"🔄 开始自动训练LSTM-KNN模型: {stock_code}, lookahead_days={lookahead_days}")
            
            # 1. 确保训练配置存在（为特定的lookahead_days创建或获取配置）
            
            # 查找或创建对应lookahead_days的配置
            config = db.query(LstmKnnTrainingConfig).filter(
                LstmKnnTrainingConfig.stock_code == stock_code,
                LstmKnnTrainingConfig.period == period,
                LstmKnnTrainingConfig.lookahead_days == lookahead_days
            ).first()
            
            if not config:
                # 创建新的配置，使用默认参数但指定lookahead_days
                # 使用UTC时间，与LstmKnnService中的实现保持一致
                now = datetime.utcnow()
                config = LstmKnnTrainingConfig(
                    stock_code=stock_code,
                    period=period,
                    config_name=f"default_{lookahead_days}d",
                    window_size=100,
                    lookahead_days=lookahead_days,
                    lstm_params={},
                    knn_params={},
                    batch_threshold_seconds=600,
                    is_active=True,
                    created_at=now,
                    updated_at=now,
                )
                db.add(config)
                db.commit()
                db.refresh(config)
                logger.info(f"✅ 创建新的训练配置: {stock_code}, lookahead_days={lookahead_days}, config_id={config.id}")
            else:
                logger.info(f"✅ 使用现有训练配置: {stock_code}, lookahead_days={lookahead_days}, config_id={config.id}")
            
            # 3. 准备快速训练参数（更新配置中的lstm_params）
            original_lstm_params = config.lstm_params or {}
            # 合并快速训练参数，保留原始配置中不冲突的参数
            fast_training_params = {**original_lstm_params, **FAST_TRAINING_LSTM_PARAMS}
            # 更新配置的lstm_params（临时使用，训练后会恢复）
            config.lstm_params = fast_training_params
            db.commit()
            logger.info(f"✅ 快速训练参数已设置: epochs={fast_training_params.get('epochs')}, patience={fast_training_params.get('early_stopping_patience')}")
            
            # 4. 创建训练请求
            training_request = TrainingRequest(
                stock_code=stock_code,
                period=period,
                config_id=config.id,
                client_id=None  # 不使用WebSocket进度推送
            )
            
            # 5. 执行训练
            logger.info(f"🚀 开始训练LSTM-KNN模型: {stock_code}, lookahead_days={lookahead_days}")
            training_start_time = datetime.now()
            
            try:
                training_response = await lstm_service.train_model(training_request)
                training_duration = (datetime.now() - training_start_time).total_seconds()
                
                logger.info(f"✅ LSTM-KNN模型训练完成: {stock_code}, lookahead_days={lookahead_days}, "
                          f"版本={training_response.version}, 耗时={training_duration:.2f}秒")
                
                # 6. 验证训练结果
                # 检查模型版本状态是否为completed，并验证config_id和lookahead_days匹配
                model_version = db.query(LstmKnnModelVersion).filter(
                    LstmKnnModelVersion.stock_code == stock_code,
                    LstmKnnModelVersion.period == period,
                    LstmKnnModelVersion.version == training_response.version
                ).first()
                
                if model_version and model_version.status == "completed":
                    # 验证模型版本的config_id对应的config的lookahead_days是否匹配
                    if model_version.config_id == config.id:
                        logger.info(f"✅ 模型验证通过: {stock_code}, version={training_response.version}, "
                                  f"status={model_version.status}, config_id={config.id}, lookahead_days={config.lookahead_days}")
                        
                        # 恢复配置的原始lstm_params（如果原始有值）
                        if original_lstm_params:
                            config.lstm_params = original_lstm_params
                            db.commit()
                        
                        return True
                    else:
                        logger.warning(f"⚠️ 模型版本config_id不匹配: {stock_code}, version={training_response.version}, "
                                     f"expected_config_id={config.id}, actual_config_id={model_version.config_id}")
                        return False
                else:
                    logger.warning(f"⚠️ 模型训练完成但状态异常: {stock_code}, version={training_response.version}, "
                                 f"status={model_version.status if model_version else 'None'}")
                    return False
                    
            except ValueError as e:
                error_msg = str(e)
                if '历史数据不足' in error_msg or 'insufficient' in error_msg.lower() or '样本' in error_msg:
                    logger.warning(f"⚠️ 数据不足，无法训练模型: {stock_code}, lookahead_days={lookahead_days}, 错误: {error_msg}")
                    return False
                else:
                    logger.error(f"❌ 训练过程异常: {stock_code}, lookahead_days={lookahead_days}, 错误: {error_msg}", exc_info=True)
                    return False
            except Exception as e:
                logger.error(f"❌ 训练失败: {stock_code}, lookahead_days={lookahead_days}, 错误: {e}", exc_info=True)
                return False
                
        except Exception as e:
            logger.error(f"❌ 自动训练模型过程异常: {stock_code}, lookahead_days={lookahead_days}, 错误: {e}", exc_info=True)
            return False
    
    async def _execute_lstm_prediction(
        self,
        stock_code: str,
        stock_name: str,
        db: Session
    ) -> Dict[str, Any]:
        """
        执行LSTM-KNN预测（1、2、3天）
        
        返回格式：
        {
            '1d': {'price': float|None, 'change_percent': float|None, 'confidence': float|None, 'error': str|None},
            '2d': {...},
            '3d': {...}
        }
        """
        try:
            results = {}
            
            # 初始化LSTM-KNN服务（需要传入db）
            try:
                lstm_service = LstmKnnService(db=db)
                logger.info(f"LSTM-KNN服务初始化成功: {stock_code}")
            except Exception as e:
                logger.error(f"LSTM-KNN服务初始化失败: {stock_code}, 错误: {e}", exc_info=True)
                # 返回所有天数的错误结果
                return {
                    '1d': {'price': None, 'change_percent': None, 'confidence': None, 'error': f'服务初始化失败: {str(e)}'},
                    '2d': {'price': None, 'change_percent': None, 'confidence': None, 'error': f'服务初始化失败: {str(e)}'},
                    '3d': {'price': None, 'change_percent': None, 'confidence': None, 'error': f'服务初始化失败: {str(e)}'}
                }
            
            # 分别预测1、2、3天
            for days in [1, 2, 3]:
                try:
                    logger.info(f"开始LSTM-KNN {days}天预测: {stock_code}")
                    
                    # 先尝试查找对应lookahead_days的配置和模型版本
                    # 如果找不到，predict方法会抛出"找不到已完成的模型版本"异常，然后触发自动训练
                    
                    # 尝试根据lookahead_days查找对应的模型版本
                    # 先查找对应lookahead_days的配置
                    target_config = db.query(LstmKnnTrainingConfig).filter(
                        LstmKnnTrainingConfig.stock_code == stock_code,
                        LstmKnnTrainingConfig.period == 'daily',
                        LstmKnnTrainingConfig.lookahead_days == days,
                        LstmKnnTrainingConfig.is_active.is_(True)
                    ).order_by(LstmKnnTrainingConfig.updated_at.desc()).first()
                    
                    # 如果找到了对应lookahead_days的配置，尝试查找对应的模型版本
                    model_version_to_use = None
                    if target_config:
                        target_model_version = db.query(LstmKnnModelVersion).filter(
                            LstmKnnModelVersion.stock_code == stock_code,
                            LstmKnnModelVersion.period == 'daily',
                            LstmKnnModelVersion.config_id == target_config.id,
                            LstmKnnModelVersion.status == "completed"
                        ).order_by(desc(LstmKnnModelVersion.created_at)).first()
                        
                        if target_model_version:
                            model_version_to_use = target_model_version.version
                            logger.info(f"✅ 找到对应lookahead_days={days}的模型版本: {model_version_to_use}, config_id={target_config.id}")
                        else:
                            # 如果配置存在但没有对应的模型版本，抛出错误触发自动训练
                            logger.warning(f"⚠️ 找到对应lookahead_days={days}的配置但无模型版本，将触发自动训练: {stock_code}, config_id={target_config.id}")
                            raise ValueError(f"找不到已完成的模型版本: {stock_code}, lookahead_days={days}, config_id={target_config.id}")
                    else:
                        # 如果连配置都找不到，抛出错误触发自动训练
                        logger.warning(f"⚠️ 未找到对应lookahead_days={days}的配置，将触发自动训练: {stock_code}")
                        raise ValueError(f"找不到已完成的模型版本: {stock_code}, lookahead_days={days}")
                    
                    # 创建预测请求
                    request = PredictionRequest(
                        stock_code=stock_code,
                        period='daily',
                        model_version=model_version_to_use,  # 使用找到的对应lookahead_days的模型版本
                        lookahead_days=days
                    )
                    
                    response: PredictionResponse = await lstm_service.predict(request)
                    
                    # 提取预测结果
                    # 注意：LSTM-KNN返回的是predicted_change_percent（百分比形式，如5.0表示5%）
                    # 修复：使用 is not None 判断，避免 0.0 被误判为 None
                    predicted_price = response.predicted_price if hasattr(response, 'predicted_price') and response.predicted_price is not None else None
                    predicted_change_percent = response.predicted_change_percent if hasattr(response, 'predicted_change_percent') and response.predicted_change_percent is not None else None
                    confidence = response.confidence if hasattr(response, 'confidence') and response.confidence is not None else None
                    
                    logger.info(f"LSTM-KNN {days}天预测原始响应: {stock_code}, "
                               f"response.predicted_price={getattr(response, 'predicted_price', 'N/A')}, "
                               f"response.predicted_change_percent={getattr(response, 'predicted_change_percent', 'N/A')}, "
                               f"response.confidence={getattr(response, 'confidence', 'N/A')}")
                    logger.info(f"LSTM-KNN {days}天预测提取后数据: {stock_code}, "
                               f"predicted_price={predicted_price} (type: {type(predicted_price)}), "
                               f"predicted_change_percent={predicted_change_percent} (type: {type(predicted_change_percent)}), "
                               f"confidence={confidence} (type: {type(confidence)})")
                    
                    # 将百分比转换为小数形式存储（前端期望小数形式，如0.05表示5%）
                    predicted_change_decimal = None
                    if predicted_change_percent is not None:
                        predicted_change_decimal = predicted_change_percent / 100.0
                    
                    # 如果predicted_price为None，尝试从predicted_change_percent计算
                    # 修复：移除对 0.0 的判断，因为 0.0 可能是有效价格
                    if predicted_price is None:
                        if predicted_change_percent is not None and predicted_change_decimal is not None:
                            current_price, _ = await self._get_current_price_info(stock_code, db)
                            if current_price and current_price > 0:
                                # 从涨跌幅计算价格
                                predicted_price = current_price * (1 + predicted_change_decimal)
                                logger.debug(f"从涨跌幅计算价格: {current_price} * (1 + {predicted_change_decimal}) = {predicted_price}")
                            else:
                                logger.warning(f"无法获取当前价格计算预测价格: {stock_code}")
                    
                    # 检查预测结果是否有效
                    logger.info(f"🔍 LSTM-KNN {days}天预测结果检查: {stock_code}, predicted_price={predicted_price}, predicted_change_percent={predicted_change_percent}, predicted_change_decimal={predicted_change_decimal}")
                    
                    # 修复：移除 predicted_price == 0.0 的判断，因为 0.0 可能是有效价格（如退市股票）
                    # 只检查是否为 None，以及是否有有效的涨跌幅
                    if predicted_price is None or predicted_change_decimal is None:
                        # 预测结果无效，设置错误信息
                        error_msg = "预测结果无效：价格或涨跌幅为空"
                        logger.warning(f"⚠️ LSTM-KNN {days}天预测结果无效: {stock_code}, predicted_price={predicted_price}, predicted_change_percent={predicted_change_percent}, predicted_change_decimal={predicted_change_decimal}")
                        result_dict = {
                            'price': None,
                            'change_percent': None,
                            'confidence': None,
                            'error': error_msg
                        }
                        logger.info(f"📝 设置错误结果: {result_dict}")
                        results[str(days) + 'd'] = result_dict
                    else:
                        # 存储结果
                        result_dict = {
                            'price': float(predicted_price) if predicted_price else None,
                            'change_percent': predicted_change_decimal,
                            'confidence': float(confidence) if days == 3 and confidence is not None else None,  # 只有3天预测有置信度
                            'error': None
                        }
                        logger.info(f"✅ LSTM-KNN {days}天预测完成: {stock_code}, 价格={predicted_price}, 涨跌幅={predicted_change_decimal}, 置信度={confidence}")
                        logger.info(f"📝 设置成功结果: {result_dict}")
                        results[str(days) + 'd'] = result_dict
                    
                except LstmStateMismatchError as e:
                    error_type = 'model_mismatch'
                    error_msg = f"模型结构不匹配: {str(e)}"
                    logger.error(f"❌ LSTM-KNN {days}天预测失败 ({error_type}): {stock_code}, 错误: {error_msg}", exc_info=True)
                    results[str(days) + 'd'] = {
                        'price': None,
                        'change_percent': None,
                        'confidence': None,
                        'error': error_msg
                    }
                except FileNotFoundError as e:
                    error_type = 'model_not_found'
                    error_msg = f"模型文件不存在: {str(e)}"
                    logger.error(f"❌ LSTM-KNN {days}天预测失败 ({error_type}): {stock_code}, 错误: {error_msg}", exc_info=True)
                    results[str(days) + 'd'] = {
                        'price': None,
                        'change_percent': None,
                        'confidence': None,
                        'error': error_msg
                    }
                except ValueError as e:
                    error_msg = str(e)
                    # 特殊处理"找不到已完成的模型版本"或"lookahead_days不匹配"错误 - 尝试自动训练
                    if '找不到已完成的模型版本' in error_msg or 'lookahead_days' in error_msg and '不匹配' in error_msg:
                        logger.info(f"🔄 检测到模型不存在或lookahead_days不匹配，尝试自动训练: {stock_code}, lookahead_days={days}, 错误: {error_msg}")
                        
                        # 尝试自动训练模型
                        training_success = await self._ensure_lstm_model_exists_and_train(
                            stock_code=stock_code,
                            stock_name=stock_name,
                            period='daily',
                            lookahead_days=days,
                            lstm_service=lstm_service,
                            db=db
                        )
                        
                        if training_success:
                            logger.info(f"✅ 模型训练成功，重试预测: {stock_code}, lookahead_days={days}")
                            try:
                                # 重试预测：查找刚训练完成的模型版本
                                target_config_after_training = db.query(LstmKnnTrainingConfig).filter(
                                    LstmKnnTrainingConfig.stock_code == stock_code,
                                    LstmKnnTrainingConfig.period == 'daily',
                                    LstmKnnTrainingConfig.lookahead_days == days,
                                    LstmKnnTrainingConfig.is_active.is_(True)
                                ).order_by(LstmKnnTrainingConfig.updated_at.desc()).first()
                                
                                retry_model_version = None
                                if target_config_after_training:
                                    target_model_version_after_training = db.query(LstmKnnModelVersion).filter(
                                        LstmKnnModelVersion.stock_code == stock_code,
                                        LstmKnnModelVersion.period == 'daily',
                                        LstmKnnModelVersion.config_id == target_config_after_training.id,
                                        LstmKnnModelVersion.status == "completed"
                                    ).order_by(desc(LstmKnnModelVersion.created_at)).first()
                                    
                                    if target_model_version_after_training:
                                        retry_model_version = target_model_version_after_training.version
                                        logger.info(f"✅ 找到刚训练的模型版本用于重试: {retry_model_version}")
                                
                                # 创建新的预测请求，使用刚训练的模型版本
                                retry_request = PredictionRequest(
                                    stock_code=stock_code,
                                    period='daily',
                                    model_version=retry_model_version,  # 使用刚训练的模型版本
                                    lookahead_days=days
                                )
                                
                                # 重试预测
                                response: PredictionResponse = await lstm_service.predict(retry_request)
                                
                                # 提取预测结果（使用相同的逻辑）
                                predicted_price = response.predicted_price if hasattr(response, 'predicted_price') and response.predicted_price is not None else None
                                predicted_change_percent = response.predicted_change_percent if hasattr(response, 'predicted_change_percent') and response.predicted_change_percent is not None else None
                                confidence = response.confidence if hasattr(response, 'confidence') and response.confidence is not None else None
                                
                                logger.info(f"LSTM-KNN {days}天预测原始响应（自动训练后）: {stock_code}, "
                                           f"response.predicted_price={getattr(response, 'predicted_price', 'N/A')}, "
                                           f"response.predicted_change_percent={getattr(response, 'predicted_change_percent', 'N/A')}, "
                                           f"response.confidence={getattr(response, 'confidence', 'N/A')}")
                                
                                # 将百分比转换为小数形式存储
                                predicted_change_decimal = None
                                if predicted_change_percent is not None:
                                    predicted_change_decimal = predicted_change_percent / 100.0
                                
                                # 如果predicted_price为None，尝试从predicted_change_percent计算
                                if predicted_price is None:
                                    if predicted_change_percent is not None and predicted_change_decimal is not None:
                                        current_price, _ = await self._get_current_price_info(stock_code, db)
                                        if current_price and current_price > 0:
                                            predicted_price = current_price * (1 + predicted_change_decimal)
                                            logger.debug(f"从涨跌幅计算价格: {current_price} * (1 + {predicted_change_decimal}) = {predicted_price}")
                                
                                # 检查预测结果是否有效
                                if predicted_price is None or predicted_change_decimal is None:
                                    error_msg = "预测结果无效：价格或涨跌幅为空"
                                    logger.warning(f"⚠️ LSTM-KNN {days}天预测结果无效（自动训练后）: {stock_code}")
                                    result_dict = {
                                        'price': None,
                                        'change_percent': None,
                                        'confidence': None,
                                        'error': error_msg
                                    }
                                    results[str(days) + 'd'] = result_dict
                                else:
                                    # 存储成功结果
                                    result_dict = {
                                        'price': float(predicted_price) if predicted_price else None,
                                        'change_percent': predicted_change_decimal,
                                        'confidence': float(confidence) if days == 3 and confidence is not None else None,
                                        'error': None
                                    }
                                    logger.info(f"✅ LSTM-KNN {days}天预测完成（自动训练后）: {stock_code}, 价格={predicted_price}, 涨跌幅={predicted_change_decimal}")
                                    results[str(days) + 'd'] = result_dict
                                    
                            except Exception as retry_error:
                                logger.error(f"❌ 自动训练后重试预测失败: {stock_code}, lookahead_days={days}, 错误: {retry_error}", exc_info=True)
                                error_msg = f"模型训练成功但预测失败: {str(retry_error)}"
                                result_dict = {
                                    'price': None,
                                    'change_percent': None,
                                    'confidence': None,
                                    'error': error_msg
                                }
                                results[str(days) + 'd'] = result_dict
                        else:
                            # 训练失败
                            error_type = 'training_failed'
                            error_msg = "LSTM-KNN模型不存在且自动训练失败（可能是历史数据不足）"
                            logger.error(f"❌ LSTM-KNN {days}天预测失败 ({error_type}): {stock_code}, 错误: {error_msg}")
                            result_dict = {
                                'price': None,
                                'change_percent': None,
                                'confidence': None,
                                'error': error_msg
                            }
                            results[str(days) + 'd'] = result_dict
                    elif '样本' in error_msg or '数据' in error_msg or 'insufficient' in error_msg.lower():
                        error_type = 'insufficient_data'
                        error_msg = f"数据不足: {str(e)}"
                        logger.error(f"❌ LSTM-KNN {days}天预测失败 ({error_type}): {stock_code}, 错误: {error_msg}", exc_info=True)
                        result_dict = {
                            'price': None,
                            'change_percent': None,
                            'confidence': None,
                            'error': error_msg
                        }
                        logger.info(f"📝 设置ValueError错误结果 ({days}d): {result_dict}")
                        results[str(days) + 'd'] = result_dict
                    else:
                        error_type = 'prediction_failed'
                        error_msg = f"预测失败: {str(e)}"
                        logger.error(f"❌ LSTM-KNN {days}天预测失败 ({error_type}): {stock_code}, 错误: {error_msg}", exc_info=True)
                        result_dict = {
                            'price': None,
                            'change_percent': None,
                            'confidence': None,
                            'error': error_msg
                        }
                        logger.info(f"📝 设置ValueError错误结果 ({days}d): {result_dict}")
                        results[str(days) + 'd'] = result_dict
                except Exception as e:
                    error_type = 'unknown_error'
                    error_msg = f"未知错误: {str(e)}"
                    logger.error(f"❌ LSTM-KNN {days}天预测失败 ({error_type}): {stock_code}, 错误: {error_msg}", exc_info=True)
                    results[str(days) + 'd'] = {
                        'price': None,
                        'change_percent': None,
                        'confidence': None,
                        'error': error_msg
                    }
            
            # 确保所有结果都包含error字段（即使为None）
            logger.info(f"🔍 开始检查error字段: {stock_code}, results keys: {list(results.keys())}")
            for key in ['1d', '2d', '3d']:
                if key not in results:
                    logger.warning(f"⚠️ {key}不在results中，添加默认错误结果")
                    results[key] = {'price': None, 'change_percent': None, 'confidence': None, 'error': '预测未执行'}
                elif 'error' not in results[key]:
                    # 如果结果中没有error字段，根据price和change_percent判断
                    logger.warning(f"⚠️ {key}缺少error字段，当前内容: {results[key]}")
                    if results[key].get('price') is None and results[key].get('change_percent') is None:
                        results[key]['error'] = '预测结果无效：价格或涨跌幅为空'
                        logger.info(f"📝 为{key}添加error字段: {results[key]['error']}")
                    else:
                        results[key]['error'] = None
                else:
                    logger.info(f"✅ {key}已包含error字段: {results[key].get('error')}")
            
            logger.info(f"📤 LSTM-KNN预测结果返回: {stock_code}")
            logger.info(f"📤 results详情: {results}")
            # 验证每个结果都包含error字段
            for key in ['1d', '2d', '3d']:
                if 'error' not in results.get(key, {}):
                    logger.error(f"❌ 严重错误: {key}仍然缺少error字段! 内容: {results.get(key)}")
            return results
            
        except Exception as e:
            error_msg = f'执行失败: {str(e)}'
            logger.error(f"❌ 执行LSTM-KNN预测失败: {stock_code}, 错误: {error_msg}", exc_info=True)
            # 返回空结果，包含error字段
            return {
                '1d': {'price': None, 'change_percent': None, 'confidence': None, 'error': error_msg},
                '2d': {'price': None, 'change_percent': None, 'confidence': None, 'error': error_msg},
                '3d': {'price': None, 'change_percent': None, 'confidence': None, 'error': error_msg}
            }
    
    async def _save_prediction_results(
        self,
        stock_code: str,
        stock_name: str,
        analysis_date: date,
        current_price: float,
        current_trade_date: Optional[date],
        knn_results: Dict[str, Any],
        lstm_results: Dict[str, Any],
        db: Session,
        delete_existing: bool = False
    ) -> StockExpertAnalysis:
        """保存预测结果到数据库"""
        try:
            # 如果需要删除现有记录
            if delete_existing:
                await self._delete_all_predictions_by_stock_code(stock_code, db)
            
            # 创建新记录
            record = StockExpertAnalysis.from_prediction_results(
                stock_code=stock_code,
                stock_name=stock_name,
                analysis_date=analysis_date,
                current_price=current_price,
                current_trade_date=current_trade_date,
                knn_results=knn_results,
                lstm_results=lstm_results
            )
            
            db.add(record)
            db.commit()
            db.refresh(record)
            
            logger.info(f"预测结果已保存: {stock_code}, 日期={analysis_date}")
            return record
            
        except Exception as e:
            db.rollback()
            logger.error(f"保存预测结果失败: {stock_code}, 错误: {e}", exc_info=True)
            raise
    
    def _format_response(
        self,
        record: StockExpertAnalysis,
        is_cached: bool
    ) -> Dict[str, Any]:
        """格式化响应结果"""
        def safe_float(value) -> Optional[float]:
            """安全转换为float"""
            if value is None:
                return None
            try:
                return float(value)
            except (ValueError, TypeError):
                return None
        
        # 获取current_price
        current_price = safe_float(record.current_price)
        if current_price is None or current_price == 0:
            current_price = 0.0
            logger.warning(f"记录中的current_price无效: {record.stock_code}, current_price={record.current_price}")
        
        return {
            'stock_code': record.stock_code,
            'stock_name': record.stock_name,
            'analysis_date': record.analysis_date.isoformat(),
            'current_price': current_price,
            'current_trade_date': record.current_trade_date.isoformat() if record.current_trade_date else None,
            'knn_predictions': {
                '1d': {
                    'price': safe_float(record.knn_prediction_1d_price),
                    'change_percent': safe_float(record.knn_change_percent_1d),
                },
                '2d': {
                    'price': safe_float(record.knn_prediction_2d_price),
                    'change_percent': safe_float(record.knn_change_percent_2d),
                },
                '3d': {
                    'price': safe_float(record.knn_prediction_3d_price),
                    'change_percent': safe_float(record.knn_change_percent_3d),
                    'confidence': safe_float(record.knn_confidence_3d),
                },
            },
            'lstm_predictions': {
                '1d': {
                    'price': safe_float(record.lstm_prediction_1d_price),
                    'change_percent': safe_float(record.lstm_change_percent_1d),
                    'error': None if (record.lstm_prediction_1d_price is not None or record.lstm_change_percent_1d is not None) else 'LSTM-KNN模型未训练或预测失败',
                },
                '2d': {
                    'price': safe_float(record.lstm_prediction_2d_price),
                    'change_percent': safe_float(record.lstm_change_percent_2d),
                    'error': None if (record.lstm_prediction_2d_price is not None or record.lstm_change_percent_2d is not None) else 'LSTM-KNN模型未训练或预测失败',
                },
                '3d': {
                    'price': safe_float(record.lstm_prediction_3d_price),
                    'change_percent': safe_float(record.lstm_change_percent_3d),
                    'confidence': safe_float(record.lstm_confidence_3d),
                    'error': None if (record.lstm_prediction_3d_price is not None or record.lstm_change_percent_3d is not None) else 'LSTM-KNN模型未训练或预测失败',
                },
            },
            'is_cached': is_cached
        }


# 创建服务实例
stock_expert_analysis_service = StockExpertAnalysisService()
