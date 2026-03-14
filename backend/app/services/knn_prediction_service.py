"""
KNN预测服务
============

提供股票价格预测核心功能：
- 基于K近邻算法的价格预测
- K值自动优化
- 置信度计算
- 相似案例查找

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-14
"""

import numpy as np
import pandas as pd
import logging
import time
import uuid
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta, date
from sklearn.neighbors import KNeighborsRegressor
from sklearn.model_selection import TimeSeriesSplit
from sqlalchemy.orm import Session

from app.services.feature_engineering_service import FeatureEngineeringService
from app.models.knn_prediction import KNNPrediction, PredictionValidationTask
from app.core.knn_config import knn_algorithm_config

logger = logging.getLogger(__name__)


class KNNPredictionService:
    """KNN预测服务"""
    
    def __init__(self):
        """初始化KNN预测服务"""
        self.feature_service = FeatureEngineeringService()
        self.default_k_range = (3, 15)  # K值搜索范围
        logger.info("KNN预测服务初始化完成")
    
    async def predict_stock_price(
        self,
        stock_code: str,
        stock_name: str,
        prediction_days: int = 3,
        k_value: Optional[int] = None,
        db: Session = None
    ) -> Dict[str, Any]:
        """
        预测股票价格
        
        Args:
            stock_code: 股票代码
            stock_name: 股票名称
            prediction_days: 预测天数（1, 2, 3）
            k_value: KNN的K值，None则自动优化
            db: 数据库会话
            
        Returns:
            预测结果字典
        """
        try:
            start_time = time.time()
            logger.info(f"开始KNN预测: {stock_code}, 预测{prediction_days}天")
            
            # 1. 准备训练数据
            X_train, y_train, feature_names, dates, prices, current_price, scaler, latest_features = await self._prepare_training_data(
                stock_code, prediction_days, db
            )
            
            logger.info(f"训练数据准备完成: 样本数={len(X_train)}, 特征数={len(feature_names)}")
            
            # 2. 确定K值：请求指定 > 全局配置 > 自动优化
            if k_value is None:
                global_k = knn_algorithm_config.get_global_k_value()
                if global_k is not None:
                    k_value = max(self.default_k_range[0], min(global_k, self.default_k_range[1]))
                    logger.info(f"使用全局K值: k={k_value}")
                else:
                    k_value = self._optimize_k_value(X_train, y_train)
                    logger.info(f"K值优化完成: k={k_value}")
            else:
                # 验证K值范围
                k_value = max(self.default_k_range[0], min(k_value, self.default_k_range[1]))
            
            # 3. 训练和预测
            prediction_result = self._train_and_predict(
                X_train, y_train, latest_features, k_value
            )
            
            # 4. 计算置信度
            confidence = self._calculate_confidence(
                prediction_result['model'], 
                X_train, 
                y_train,
                prediction_result['predicted_change'],
                latest_features
            )
            
            # 5. 找出相似案例
            similar_cases = self._find_similar_cases(
                prediction_result['model'],
                X_train,
                y_train,
                latest_features,
                dates,
                prices,
                k_value
            )
            
            # 6. 计算特征重要性（基于邻居距离的变化）
            feature_importance = self._calculate_feature_importance(
                prediction_result['model'],
                X_train,
                latest_features,
                feature_names
            )
            
            # 7. 计算价格区间
            predicted_price = current_price * (1 + prediction_result['predicted_change'])
            price_range = self._calculate_price_range(
                predicted_price, 
                confidence, 
                similar_cases
            )
            
            # 8. 计算验证日期
            validation_date = self._calculate_validation_date(prediction_days)
            
            # 9. 构建预测结果
            prediction_id = f"pred_{stock_code}_{int(time.time() * 1000)}"
            
            result = {
                'prediction_id': prediction_id,
                'stock_code': stock_code,
                'stock_name': stock_name,
                'prediction_days': prediction_days,
                'k_value': k_value,
                'predicted_price': float(predicted_price),
                'predicted_change_percent': float(prediction_result['predicted_change'] * 100),
                'confidence_score': float(confidence),
                'price_range_low': float(price_range['low']),
                'price_range_high': float(price_range['high']),
                'current_price': float(current_price),
                'similar_cases': similar_cases,
                'feature_importance': feature_importance,
                'validation_date': validation_date,
                'feature_config': self.feature_service.default_feature_config,
                'execution_time': time.time() - start_time
            }
            
            logger.info(f"KNN预测完成: {stock_code}, 预测价格={predicted_price:.3f}, 置信度={confidence:.2%}")
            return result
            
        except Exception as e:
            logger.error(f"KNN预测失败 {stock_code}: {e}")
            raise
    
    async def _prepare_training_data(
        self,
        stock_code: str,
        prediction_days: int,
        db: Session
    ) -> Tuple[np.ndarray, np.ndarray, List[str], List[str], List[float], float, Any, np.ndarray]:
        """准备训练数据（特征矩阵X和目标值y）"""
        try:
            # 获取足够的历史数据（至少需要100天）
            lookback_days = max(200, prediction_days * 50)
            
            # 提取特征
            features_df = await self.feature_service.extract_features(
                stock_code, lookback_days, db=db
            )
            
            if len(features_df) < 50:
                raise ValueError(f"历史数据不足: 需要至少50天，实际{len(features_df)}天")
            
            # 获取特征列名
            feature_names = self.feature_service.get_feature_names(features_df)
            
            # 重要：先保存真正的最新数据（用于预测），再进行训练数据处理
            latest_price = float(features_df['close'].iloc[-1])
            latest_date = features_df['trade_date'].iloc[-1]
            latest_features_raw = features_df.iloc[-1:][feature_names].copy()
            
            # 创建目标变量：未来N天的价格变化率
            # 计算公式：(未来第N天收盘价 - 当前收盘价) / 当前收盘价
            # 例如：prediction_days=3时，计算从今天到第3天后的收益率
            features_df['target'] = features_df['close'].shift(-prediction_days) / features_df['close'] - 1
            
            # 删除最后N天（没有目标值）和含NaN的行 - 这仅用于训练集
            training_df = features_df[:-prediction_days].dropna().copy()
            
            # 分离训练特征和目标
            X_train = training_df[feature_names].values
            y_train = training_df['target'].values
            dates = training_df['trade_date'].dt.strftime('%Y-%m-%d').tolist()
            prices = training_df['close'].tolist()
            
            # 特征标准化（训练集）
            normalized_train_df, scaler = self.feature_service.normalize_features(
                training_df, feature_names
            )
            X_train_normalized = normalized_train_df[feature_names].values
            
            # 标准化最新特征（用于预测）
            latest_features_normalized = scaler.transform(latest_features_raw.values)
            
            return X_train_normalized, y_train, feature_names, dates, prices, latest_price, scaler, latest_features_normalized
            
        except Exception as e:
            logger.error(f"准备训练数据失败: {e}")
            raise
    
    def _optimize_k_value(
        self,
        X: np.ndarray,
        y: np.ndarray
    ) -> int:
        """使用交叉验证优化K值"""
        try:
            k_min, k_max = self.default_k_range
            tscv = TimeSeriesSplit(n_splits=3)
            
            best_k = 5
            best_score = float('-inf')
            
            for k in range(k_min, k_max + 1):
                scores = []
                for train_idx, val_idx in tscv.split(X):
                    X_train, X_val = X[train_idx], X[val_idx]
                    y_train, y_val = y[train_idx], y[val_idx]
                    
                    model = KNeighborsRegressor(n_neighbors=k, weights='distance')
                    model.fit(X_train, y_train)
                    score = model.score(X_val, y_val)
                    scores.append(score)
                
                avg_score = np.mean(scores)
                if avg_score > best_score:
                    best_score = avg_score
                    best_k = k
            
            logger.debug(f"K值优化: best_k={best_k}, best_score={best_score:.4f}")
            return best_k
            
        except Exception as e:
            logger.warning(f"K值优化失败，使用默认值5: {e}")
            return 5
    
    def _train_and_predict(
        self,
        X_train: np.ndarray,
        y_train: np.ndarray,
        X_test: np.ndarray,
        k_value: int
    ) -> Dict[str, Any]:
        """训练KNN模型并预测"""
        try:
            # 创建并训练模型
            model = KNeighborsRegressor(n_neighbors=k_value, weights='distance')
            model.fit(X_train, y_train)
            
            # 预测
            predicted_change = model.predict(X_test)[0]
            
            return {
                'model': model,
                'predicted_change': predicted_change
            }
            
        except Exception as e:
            logger.error(f"训练和预测失败: {e}")
            raise
    
    def _calculate_confidence(
        self,
        model: KNeighborsRegressor,
        X_train: np.ndarray,
        y_train: np.ndarray,
        predicted_change: float,
        X_test: np.ndarray = None
    ) -> float:
        """计算预测置信度"""
        try:
            # 使用传入的测试特征，如果没有则使用训练集最后一个
            X_for_neighbors = X_test if X_test is not None else X_train[-1:]
            # 获取最近邻的距离和索引
            distances, indices = model.kneighbors(X_for_neighbors)
            
            # 1. 基于距离的置信度（距离越小越可信）
            avg_distance = np.mean(distances[0])
            max_distance = np.max(distances[0])
            distance_confidence = 1.0 / (1.0 + avg_distance)
            
            # 2. 基于邻居一致性的置信度
            neighbor_changes = y_train[indices[0]]
            neighbor_std = np.std(neighbor_changes)
            consistency_confidence = 1.0 / (1.0 + neighbor_std * 10)
            
            # 3. 基于历史准确率的置信度（简化版，使用R²分数）
            r2_score = model.score(X_train, y_train)
            historical_confidence = max(0, r2_score)
            
            # 综合置信度
            confidence = (
                distance_confidence * 0.4 +
                consistency_confidence * 0.3 +
                historical_confidence * 0.3
            )
            
            # 限制在0-1之间
            confidence = max(0.0, min(1.0, confidence))
            
            return confidence
            
        except Exception as e:
            logger.warning(f"计算置信度失败: {e}")
            return 0.5
    
    def _find_similar_cases(
        self,
        model: KNeighborsRegressor,
        X_train: np.ndarray,
        y_train: np.ndarray,
        X_test: np.ndarray,
        dates: List[str],
        prices: List[float],
        k: int
    ) -> List[Dict[str, Any]]:
        """找出K个最相似的历史案例"""
        try:
            distances, indices = model.kneighbors(X_test, n_neighbors=k)
            
            similar_cases = []
            for i, (dist, idx) in enumerate(zip(distances[0], indices[0])):
                # 计算相似度分数（距离越小，相似度越高）
                similarity_score = 1.0 / (1.0 + dist)
                
                case = {
                    'rank': i + 1,
                    'date': dates[idx],
                    'price': float(prices[idx]),  # 添加价格字段
                    'change_percent': float(y_train[idx] * 100),
                    'similarity_score': float(similarity_score),
                    'distance': float(dist)
                }
                similar_cases.append(case)
            
            return similar_cases
            
        except Exception as e:
            logger.warning(f"查找相似案例失败: {e}")
            return []
    
    def _calculate_feature_importance(
        self,
        model: KNeighborsRegressor,
        X_train: np.ndarray,
        X_test: np.ndarray,
        feature_names: List[str]
    ) -> Dict[str, float]:
        """计算特征重要性（基于排列重要性的简化版）"""
        try:
            # 获取基准预测
            base_prediction = model.predict(X_test)[0]
            
            importance_scores = {}
            
            # 对每个特征，计算扰动后的预测变化
            for i, feature_name in enumerate(feature_names[:10]):  # 限制前10个特征以提高速度
                # 创建扰动的测试数据（将该特征置零）
                X_test_permuted = X_test.copy()
                X_test_permuted[0, i] = 0
                
                # 预测
                permuted_prediction = model.predict(X_test_permuted)[0]
                
                # 计算重要性（预测变化的绝对值）
                importance = abs(base_prediction - permuted_prediction)
                importance_scores[feature_name] = float(importance)
            
            # 归一化到0-1
            max_importance = max(importance_scores.values()) if importance_scores else 1.0
            if max_importance > 0:
                importance_scores = {
                    k: v / max_importance 
                    for k, v in importance_scores.items()
                }
            
            # 按重要性排序
            importance_scores = dict(
                sorted(importance_scores.items(), key=lambda x: x[1], reverse=True)
            )
            
            return importance_scores
            
        except Exception as e:
            logger.warning(f"计算特征重要性失败: {e}")
            return {}
    
    def _calculate_price_range(
        self,
        predicted_price: float,
        confidence: float,
        similar_cases: List[Dict[str, Any]]
    ) -> Dict[str, float]:
        """计算价格区间"""
        try:
            # 基于置信度计算区间宽度
            # 置信度越低，区间越宽
            range_width = (1 - confidence) * 0.1  # 最大10%的宽度
            
            # 如果有相似案例，根据案例的标准差调整
            if similar_cases:
                changes = [case['change_percent'] / 100 for case in similar_cases]
                std = np.std(changes)
                range_width = max(range_width, std)
            
            # 计算区间
            price_low = predicted_price * (1 - range_width)
            price_high = predicted_price * (1 + range_width)
            
            return {
                'low': price_low,
                'high': price_high
            }
            
        except Exception as e:
            logger.warning(f"计算价格区间失败: {e}")
            return {
                'low': predicted_price * 0.95,
                'high': predicted_price * 1.05
            }
    
    def _calculate_validation_date(self, prediction_days: int) -> date:
        """计算验证日期"""
        # 验证日期 = 当前日期 + 预测天数
        # 注意：实际应该考虑交易日，这里简化处理
        return (datetime.now() + timedelta(days=prediction_days)).date()
    
    async def save_prediction(
        self,
        prediction_result: Dict[str, Any],
        db: Session
    ) -> str:
        """保存预测结果到数据库，返回prediction_id"""
        try:
            # 创建预测记录
            prediction = KNNPrediction(
                prediction_id=prediction_result['prediction_id'],
                stock_code=prediction_result['stock_code'],
                stock_name=prediction_result['stock_name'],
                prediction_days=prediction_result['prediction_days'],
                k_value=prediction_result['k_value'],
                feature_config=prediction_result['feature_config'],
                predicted_price=prediction_result['predicted_price'],
                predicted_change_percent=prediction_result['predicted_change_percent'],
                confidence_score=prediction_result['confidence_score'],
                price_range_low=prediction_result['price_range_low'],
                price_range_high=prediction_result['price_range_high'],
                current_price=prediction_result['current_price'],
                similar_cases=prediction_result['similar_cases'],
                feature_importance=prediction_result['feature_importance'],
                validation_date=prediction_result['validation_date'],
                is_validated=False
            )
            
            db.add(prediction)
            db.commit()
            db.refresh(prediction)
            
            # 创建验证任务
            task = PredictionValidationTask(
                task_id=f"task_{prediction_result['prediction_id']}",
                prediction_id=prediction_result['prediction_id'],
                validation_date=prediction_result['validation_date'],
                status='pending'
            )
            
            db.add(task)
            db.commit()
            
            logger.info(f"预测结果已保存: {prediction_result['prediction_id']}")
            return prediction_result['prediction_id']
            
        except Exception as e:
            db.rollback()
            logger.error(f"保存预测结果失败: {e}")
            raise


# 全局服务实例
knn_prediction_service = KNNPredictionService()

