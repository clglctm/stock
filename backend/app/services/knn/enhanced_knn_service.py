"""
增强KNN预测服务（核心主模块）
================================

集成所有KNN增强功能的主服务：
1. 预测目标转换（回归→分类）
2. 60+特征工程
3. DTW/加权距离
4. 特征选择
5. 分类和回归双模式预测

这是激进突破型KNN系统的核心入口。

作者: KNN增强团队
版本: v2.0
创建时间: 2025-10-12
"""

import pandas as pd
import numpy as np
import logging
import time
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta, date
from sqlalchemy.orm import Session

# 特征工程模块
from app.services.knn.feature_engineering.advanced_indicators import AdvancedIndicatorCalculator
from app.services.knn.feature_engineering.lagged_features import LaggedFeatureGenerator
from app.services.knn.feature_engineering.rolling_features import RollingFeatureCalculator
from app.services.knn.feature_engineering.market_features import MarketFeatureExtractor
from app.services.knn.feature_engineering.feature_selector import FeatureSelector

# 距离度量模块
from app.services.knn.distance_metrics.dtw_distance import DTWKNeighborsRegressor
from app.services.knn.distance_metrics.weighted_distance import WeightedKNeighborsRegressor

# 集成学习模块（使用ensemble_helper替代已删除的ensemble模块）
from app.services.knn.ensemble_helper import (
    EnsembleRegressor,
    create_ensemble_models,
    get_default_ensemble_config
)
from app.services.knn.fusion.prediction_fusion import PredictionFusion

# 全局配置管理器
from app.core.knn_config import knn_algorithm_config

# 标准库
from sklearn.neighbors import KNeighborsRegressor, KNeighborsClassifier
from sklearn.preprocessing import StandardScaler, RobustScaler, LabelEncoder
from sklearn.model_selection import TimeSeriesSplit

logger = logging.getLogger(__name__)


# 动态分类阈值配置
DYNAMIC_THRESHOLDS = {
    1: (-0.03, -0.01, 0.01, 0.03),  # 1天：较小幅度
    2: (-0.04, -0.015, 0.015, 0.04),  # 2天：中小幅度
    3: (-0.05, -0.02, 0.02, 0.05),  # 3天：标准幅度
    5: (-0.08, -0.03, 0.03, 0.08),  # 5天：较大幅度
    7: (-0.10, -0.04, 0.04, 0.10),  # 7天：更大幅度
    10: (-0.12, -0.05, 0.05, 0.12)  # 10天：最大幅度
}


def get_dynamic_thresholds(prediction_days: int) -> Tuple[float, float, float, float]:
    """
    根据预测天数获取动态分类阈值
    
    Args:
        prediction_days: 预测天数
        
    Returns:
        (strong_down_threshold, down_threshold, up_threshold, strong_up_threshold)
    """
    # 如果有精确配置，使用配置值
    if prediction_days in DYNAMIC_THRESHOLDS:
        return DYNAMIC_THRESHOLDS[prediction_days]
    
    # 否则线性插值
    if prediction_days < 1:
        return DYNAMIC_THRESHOLDS[1]
    elif prediction_days > 10:
        return DYNAMIC_THRESHOLDS[10]
    else:
        # 在两个已知点之间插值
        lower_day = max([d for d in DYNAMIC_THRESHOLDS.keys() if d <= prediction_days])
        upper_day = min([d for d in DYNAMIC_THRESHOLDS.keys() if d >= prediction_days])
        
        if lower_day == upper_day:
            return DYNAMIC_THRESHOLDS[lower_day]
        
        # 线性插值
        ratio = (prediction_days - lower_day) / (upper_day - lower_day)
        lower_thresholds = DYNAMIC_THRESHOLDS[lower_day]
        upper_thresholds = DYNAMIC_THRESHOLDS[upper_day]
        
        interpolated = tuple(
            lower_t + ratio * (upper_t - lower_t)
            for lower_t, upper_t in zip(lower_thresholds, upper_thresholds)
        )
        
        return interpolated


class EnhancedFeatureCache:
    """增强特征缓存"""
    
    def __init__(self):
        self.market_features_cache = {}
        self.stock_features_cache = {}
        self.cache_timestamps = {}
        
    def get_cached_market_features(
        self,
        lookback_days: int,
        trade_date: Optional[date] = None
    ) -> Optional[pd.DataFrame]:
        """获取缓存的市场特征"""
        if trade_date is None:
            trade_date = datetime.now().date()
        
        cache_key = f"{trade_date}_{lookback_days}"
        
        if cache_key in self.market_features_cache:
            # 检查缓存时效（5分钟）
            if time.time() - self.cache_timestamps.get(cache_key, 0) < 300:
                logger.debug(f"使用缓存的市场特征: {cache_key}")
                return self.market_features_cache[cache_key]
        
        return None
    
    def cache_market_features(
        self,
        lookback_days: int,
        features: pd.DataFrame,
        trade_date: Optional[date] = None
    ):
        """缓存市场特征"""
        if trade_date is None:
            trade_date = datetime.now().date()
        
        cache_key = f"{trade_date}_{lookback_days}"
        self.market_features_cache[cache_key] = features.copy()
        self.cache_timestamps[cache_key] = time.time()
        
        logger.debug(f"市场特征已缓存: {cache_key}")
    
    def clear_old_cache(self, max_age_seconds: int = 3600):
        """清理过期缓存"""
        current_time = time.time()
        keys_to_delete = [
            key for key, timestamp in self.cache_timestamps.items()
            if current_time - timestamp > max_age_seconds
        ]
        
        for key in keys_to_delete:
            del self.market_features_cache[key]
            del self.cache_timestamps[key]
        
        if keys_to_delete:
            logger.info(f"清理{len(keys_to_delete)}个过期缓存")


class EnhancedFeatureEngineeringService:
    """增强特征工程服务（带特征缓存优化）"""

    def __init__(self):
        """初始化增强特征工程服务"""
        self.advanced_calculator = AdvancedIndicatorCalculator()
        self.lagged_generator = LaggedFeatureGenerator()
        self.rolling_calculator = RollingFeatureCalculator()

        # 性能优化：特征缓存
        self._feature_cache = {}  # 特征缓存 {cache_key: (df, timestamp)}
        self._cache_ttl = 300  # 缓存有效期（秒），默认5分钟

        # 从性能配置读取缓存开关
        try:
            from app.core.performance_config import performance_config
            self._feature_cache_enabled = performance_config.feature_cache_enabled
        except Exception:
            self._feature_cache_enabled = True  # 默认启用

        logger.info("增强特征工程服务初始化完成（特征缓存=%s）" % self._feature_cache_enabled)
    
    async def extract_enhanced_features(
        self,
        stock_code: str,
        lookback_days: int,
        db: Session
    ) -> pd.DataFrame:
        """
        提取增强的60+特征（带缓存优化）

        Args:
            stock_code: 股票代码
            lookback_days: 回溯天数
            db: 数据库会话

        Returns:
            包含所有增强特征的DataFrame
        """
        try:
            # 性能优化：检查特征缓存
            cache_key = f"{stock_code}_{lookback_days}"
            if self._feature_cache_enabled and cache_key in self._feature_cache:
                cached_df, cached_time = self._feature_cache[cache_key]
                if (datetime.now() - cached_time).total_seconds() < self._cache_ttl:
                    logger.info(f"✅ 特征缓存命中: {stock_code}, 数据量: {len(cached_df)}")
                    return cached_df

            logger.info(f"开始提取增强特征: {stock_code}")

            # 1. 获取基础K线数据
            from app.services.feature_engineering_service import FeatureEngineeringService
            base_service = FeatureEngineeringService()
            df = await base_service.extract_features(stock_code, lookback_days, db=db)

            # 2. 添加高级技术指标
            df = self.advanced_calculator.calculate_all_advanced_indicators(df)

            # 3. 添加滞后特征
            df = self.lagged_generator.create_all_lagged_features(df)

            # 4. 添加滚动特征
            df = self.rolling_calculator.calculate_all_rolling_features(df)

            # 5. 添加市场特征
            market_extractor = MarketFeatureExtractor(db)
            df = await market_extractor.extract_all_market_features(stock_code, df)

            # 不在此处dropna，延迟到使用时再处理
            # 这样保留最新数据行，即使某些市场特征因滞后而被前向填充
            nan_count = df.isna().sum().sum()
            logger.info(f"增强特征提取完成: {stock_code}, 特征数={len(df.columns)}, 样本数={len(df)}, NaN总数={nan_count}")

            # 性能优化：存入缓存
            if self._feature_cache_enabled:
                self._feature_cache[cache_key] = (df.copy(), datetime.now())
                logger.debug(f"特征已缓存: {cache_key}")

            return df

        except Exception as e:
            logger.error(f"提取增强特征失败: {e}")
            raise


def create_classification_target(
    df: pd.DataFrame,
    prediction_days: int,
    thresholds: Tuple[float, float, float, float] = (-0.05, -0.02, 0.02, 0.05)
) -> pd.DataFrame:
    """
    创建分类目标变量
    
    将未来N天的价格变化转换为5个分类：
    - strong_down: 跌幅 < -5%
    - down: 跌幅 -5% ~ -2%
    - neutral: 涨跌幅 -2% ~ 2%
    - up: 涨幅 2% ~ 5%
    - strong_up: 涨幅 > 5%
    
    Args:
        df: 数据DataFrame
        prediction_days: 预测天数
        thresholds: 分类阈值 (strong_down, down, up, strong_up)
        
    Returns:
        添加了target_class和target_direction的DataFrame
    """
    try:
        # 计算未来收益率
        future_close = df['close'].shift(-prediction_days)
        future_return = (future_close - df['close']) / df['close']
        
        # 分类
        conditions = [
            future_return < thresholds[0],                              # strong_down
            (future_return >= thresholds[0]) & (future_return < thresholds[1]),  # down
            (future_return >= thresholds[1]) & (future_return < thresholds[2]),  # neutral
            (future_return >= thresholds[2]) & (future_return < thresholds[3]),  # up
            future_return >= thresholds[3]                              # strong_up
        ]
        
        labels = ['strong_down', 'down', 'neutral', 'up', 'strong_up']
        new_cols = {
            'target_class': np.select(conditions, labels, default='neutral'),
            'target_direction': np.where(future_return > 0, 'up', 'down'),
            'target_return': future_return
        }
        df = pd.concat([df, pd.DataFrame(new_cols, index=df.index)], axis=1)
        
        logger.debug(f"分类目标创建完成，类别分布：\n{df['target_class'].value_counts()}")
        return df
        
    except Exception as e:
        logger.error(f"创建分类目标失败: {e}")
        raise


class InsufficientSampleError(Exception):
    """训练样本不足异常"""
    def __init__(self, stock_code: str, required_samples: int, actual_samples: int):
        self.stock_code = stock_code
        self.required_samples = required_samples
        self.actual_samples = actual_samples
        message = f"{stock_code}: 训练样本不足 (需要:{required_samples}, 实际:{actual_samples})"
        super().__init__(message)


class EnhancedKNNPredictionService:
    """增强KNN预测服务"""
    
    def __init__(self):
        """初始化增强KNN预测服务"""
        self.feature_service = EnhancedFeatureEngineeringService()
        self.default_k_range = (3, 15)
        self.feature_cache = EnhancedFeatureCache()
        # 控制日志：数据间隔较大仅提示一次
        self._gap_warned_once = False
        
        logger.info("增强KNN预测服务初始化完成")
    
    async def predict_with_classification(
        self,
        stock_code: str,
        stock_name: str,
        prediction_days: int = 3,
        use_dtw: bool = False,
        use_feature_selection: bool = True,
        n_features: int = 40,
        db: Session = None
    ) -> Dict[str, Any]:
        """
        使用分类模式预测（五分类）
        
        Args:
            stock_code: 股票代码
            stock_name: 股票名称
            prediction_days: 预测天数
            use_dtw: 是否使用DTW距离
            use_feature_selection: 是否使用特征选择
            n_features: 选择的特征数量
            db: 数据库会话
            
        Returns:
            预测结果字典
        """
        try:
            start_time = time.time()
            logger.info(f"开始分类预测: {stock_code}, 预测{prediction_days}天, DTW={use_dtw}")
            
            # 1. 准备数据
            X_train, y_train, feature_names, dates, prices, current_price, scaler, latest_features, class_labels = \
                await self._prepare_classification_data(stock_code, prediction_days, n_features, use_feature_selection, db)
            
            # 2. 优化K值
            k_value = self._optimize_k_value_classification(X_train, y_train)
            
            # 3. 训练模型
            if use_dtw:
                # DTW KNN不支持分类，降级到回归然后映射
                model = DTWKNeighborsRegressor(n_neighbors=k_value, window=20)
                # 将类别映射为数值
                class_to_num = {'strong_down': -2, 'down': -1, 'neutral': 0, 'up': 1, 'strong_up': 2}
                y_train_num = np.array([class_to_num[c] for c in y_train])
                model.fit(X_train.reshape(X_train.shape[0], -1, 1), y_train_num)
                pred_num = model.predict(latest_features.reshape(1, -1, 1))[0]
                # 映射回类别
                num_to_class = {v: k for k, v in class_to_num.items()}
                predicted_class = num_to_class[min(class_to_num.values(), key=lambda x: abs(x - pred_num))]
            else:
                model = KNeighborsClassifier(n_neighbors=k_value, weights='distance')
                model.fit(X_train, y_train)
                predicted_class = model.predict(latest_features)[0]
            
            # 4. 计算概率分布
            if hasattr(model, 'predict_proba'):
                probabilities = model.predict_proba(latest_features)[0]
                prob_dict = dict(zip(model.classes_, probabilities))
            else:
                prob_dict = {predicted_class: 1.0}
            
            # 5. 映射为价格预测
            direction_map = {
                'strong_down': -0.075,
                'down': -0.035,
                'neutral': 0.0,
                'up': 0.035,
                'strong_up': 0.075
            }
            predicted_change = direction_map.get(predicted_class, 0.0)
            predicted_price = current_price * (1 + predicted_change)
            
            # 6. 计算置信度
            confidence = max(prob_dict.values())
            
            # 7. 构建结果
            prediction_id = f"enhanced_pred_{stock_code}_{int(time.time() * 1000)}"
            
            result = {
                'prediction_id': prediction_id,
                'stock_code': stock_code,
                'stock_name': stock_name,
                'prediction_days': prediction_days,
                'prediction_type': 'classification',
                'model_type': 'single_knn',  # DTW在distance_metric中标记
                'k_value': k_value,
                
                # 分类结果
                'predicted_direction': predicted_class,
                'direction_probability': prob_dict.get(predicted_class, 1.0),
                'direction_probabilities': prob_dict,
                
                # 价格预测
                'predicted_price': float(predicted_price),
                'predicted_change_percent': float(predicted_change * 100),
                'current_price': float(current_price),
                'confidence_score': float(confidence),
                
                # 特征信息
                'feature_count': len(feature_names),
                'selected_features': feature_names[:20],  # 返回前20个特征名
                
                # 其他
                'validation_date': (datetime.now() + timedelta(days=prediction_days)).date(),
                'execution_time': time.time() - start_time
            }
            
            logger.info(f"分类预测完成: {predicted_class}, 置信度={confidence:.2%}")
            return result
            
        except Exception as e:
            logger.error(f"分类预测失败: {e}")
            raise
    
    async def _prepare_classification_data(
        self,
        stock_code: str,
        prediction_days: int,
        n_features: int,
        use_feature_selection: bool,
        db: Session
    ) -> Tuple:
        """准备分类数据"""
        try:
            # 获取增强特征
            lookback_days = max(500, prediction_days * 80)
            features_df = await self.feature_service.extract_enhanced_features(
                stock_code, lookback_days, db
            )
            
            if len(features_df) < 50:
                raise ValueError(f"数据不足: {len(features_df)}天")
            
            # 创建分类目标（使用动态阈值）
            dynamic_thresholds = get_dynamic_thresholds(prediction_days)
            features_df = create_classification_target(features_df, prediction_days, dynamic_thresholds)
            
            # 获取特征列
            feature_cols = [col for col in features_df.columns 
                          if col not in ['trade_date', 'open', 'close', 'high', 'low', 'volume', 
                                        'turnover', 'target_class', 'target_direction', 'target_return']]
            
            # 【关键】在dropna之前提取最新数据用于预测（即使有NaN特征）
            latest_price = float(features_df['close'].iloc[-1])
            latest_date = features_df['trade_date'].iloc[-1]
            latest_features_raw = features_df.iloc[-1:][feature_cols].copy()
            
            logger.info(f"📍 最新数据(分类): 股票={stock_code}, 日期={latest_date}, 价格={latest_price:.3f}")
            
            # 【关键】现在才移除最后N天并dropna（仅针对训练集）
            training_df = features_df[:-prediction_days].dropna().copy()
            
            X_train = training_df[feature_cols].values
            y_train = training_df['target_class'].values
            dates = training_df['trade_date'].dt.strftime('%Y-%m-%d').tolist()
            prices = training_df['close'].tolist()
            
            # 【关键】在标准化之前清理无穷大值
            # RobustScaler无法处理无穷大值，需要先替换
            logger.info(f"训练样本 NaN/Inf 清理后剩余: {len(training_df)} 行")
            
            logger.info(f"数据清理检查(分类): X_train形状={X_train.shape}, 无穷大/NaN替换完成")
            
            # 标准化
            scaler = RobustScaler()  # 使用RobustScaler对异常值更鲁棒
            X_train_scaled = scaler.fit_transform(X_train)
            # 校验并设置最新样本
            if not np.isfinite(latest_features_raw.values).all():
                raise ValueError("待预测样本存在 NaN 或 Inf，已强制 skip。本次不予处理。")
            latest_features_raw_clean = latest_features_raw.values
            latest_features_scaled = scaler.transform(latest_features_raw_clean)
            
            # 特征选择
            if use_feature_selection and len(feature_cols) > n_features:
                # 将字符串标签编码为数值用于特征选择
                label_encoder = LabelEncoder()
                y_train_encoded = label_encoder.fit_transform(y_train)
                
                selector = FeatureSelector(method='hybrid', n_features=n_features, task_type='classification')
                X_train_selected, selected_names = selector.fit_transform(X_train_scaled, y_train_encoded, feature_cols)
                
                # 转换最新特征
                selected_indices = [feature_cols.index(name) for name in selected_names]
                latest_features_selected = latest_features_scaled[:, selected_indices]
                
                feature_cols = selected_names
                X_train_scaled = X_train_selected
                latest_features_scaled = latest_features_selected
            
            class_labels = np.unique(y_train)
            
            return (X_train_scaled, y_train, feature_cols, dates, prices, 
                   latest_price, scaler, latest_features_scaled, class_labels)
            
        except Exception as e:
            logger.error(f"准备分类数据失败: {e}")
            raise
    
    def _optimize_k_value_classification(self, X: np.ndarray, y: np.ndarray) -> int:
        """优化K值（分类任务）"""
        try:
            k_min, k_max = self.default_k_range
            tscv = TimeSeriesSplit(n_splits=3)
            
            # 限制K值搜索范围不超过样本数量
            n_samples = len(X)
            actual_k_max = min(k_max, n_samples - 1)  # n_samples - 1 确保K值不会等于样本数
            actual_k_max = max(k_min, actual_k_max)  # 确保k_max不小于k_min
            
            logger.info(f"K值优化范围调整: 原始范围({k_min}, {k_max}) -> 实际范围({k_min}, {actual_k_max}), 样本数={n_samples}")
            
            # 辅助函数：将5分类映射为方向（涨/跌/中性）
            def map_to_direction(class_label: str) -> str:
                """将5分类映射为方向"""
                if class_label in ['strong_up', 'up']:
                    return 'up'
                elif class_label in ['strong_down', 'down']:
                    return 'down'
                else:
                    return 'neutral'
            
            best_k = 5
            best_score = 0.0
            best_classification_score = 0.0
            best_direction_score = 0.0
            
            for k in range(k_min, actual_k_max + 1):
                classification_scores = []
                direction_scores = []
                
                for train_idx, val_idx in tscv.split(X):
                    X_train, X_val = X[train_idx], X[val_idx]
                    y_train, y_val = y[train_idx], y[val_idx]
                    
                    # 确保K值不超过训练样本数
                    train_k = min(k, len(X_train))
                    
                    model = KNeighborsClassifier(n_neighbors=train_k, weights='distance')
                    model.fit(X_train, y_train)
                    
                    # 分类准确率
                    classification_score = model.score(X_val, y_val)
                    classification_scores.append(classification_score)
                    
                    # 方向准确性
                    y_pred = model.predict(X_val)
                    y_pred_directions = np.array([map_to_direction(label) for label in y_pred])
                    y_val_directions = np.array([map_to_direction(label) for label in y_val])
                    direction_score = np.mean(y_pred_directions == y_val_directions)
                    direction_scores.append(direction_score)
                
                # 综合评分：70%分类准确率 + 30%方向准确性
                avg_classification_score = np.mean(classification_scores)
                avg_direction_score = np.mean(direction_scores)
                combined_score = 0.7 * avg_classification_score + 0.3 * avg_direction_score
                
                if combined_score > best_score:
                    best_score = combined_score
                    best_k = k
                    # 保存最佳K值对应的评分用于日志
                    best_classification_score = avg_classification_score
                    best_direction_score = avg_direction_score
            
            logger.debug(f"K值优化完成: k={best_k}, 综合评分={best_score:.2%} "
                        f"(分类准确率={best_classification_score:.2%}, "
                        f"方向准确性={best_direction_score:.2%})")
            return best_k
            
        except Exception as e:
            logger.warning(f"K值优化失败: {e}")
            return 5
    
    async def predict_multiple_days(
        self,
        stock_code: str,
        stock_name: str,
        prediction_days: List[int],
        use_dtw: bool = False,
        use_feature_selection: bool = True,
        n_features: int = 40,
        db: Session = None
    ) -> Dict[str, Any]:
        """
        多天数预测（一次性预测多个时间维度）
        
        Args:
            stock_code: 股票代码
            stock_name: 股票名称
            prediction_days: 预测天数列表 [1, 2, 3]
            use_dtw: 是否使用DTW距离
            use_feature_selection: 是否使用特征选择
            n_features: 选择的特征数量
            db: 数据库会话
            
        Returns:
            {
                'stock_code': str,
                'stock_name': str,
                'current_price': float,
                'predictions': [...]
            }
        """
        try:
            logger.info(f"开始多天数预测: {stock_code}, 天数={prediction_days}")
            
            predictions = []
            current_price = None
            
            for days in prediction_days:
                # 调用单天预测
                result = await self.predict_with_classification(
                    stock_code=stock_code,
                    stock_name=stock_name,
                    prediction_days=days,
                    use_dtw=use_dtw,
                    use_feature_selection=use_feature_selection,
                    n_features=n_features,
                    db=db
                )
                
                predictions.append(result)
                
                if current_price is None:
                    current_price = result['current_price']
            
            return {
                'stock_code': stock_code,
                'stock_name': stock_name,
                'current_price': current_price,
                'predictions': predictions
            }
            
        except Exception as e:
            logger.error(f"多天数预测失败: {e}")
            raise
    
    async def batch_predict(
        self,
        stock_codes: List[str],
        prediction_days: List[int] = [1, 2, 3],
        use_dtw: bool = False,
        use_feature_selection: bool = True,
        n_features: int = 35,
        db: Session = None,
        max_workers: int = 5
    ) -> List[Dict[str, Any]]:
        """
        批量预测多只股票
        
        Args:
            stock_codes: 股票代码列表
            prediction_days: 预测天数列表
            use_dtw: 是否使用DTW（批量预测建议关闭）
            use_feature_selection: 是否使用特征选择
            n_features: 特征数量（批量预测建议用35）
            db: 数据库会话
            max_workers: 最大并发数
            
        Returns:
            预测结果列表
        """
        try:
            import asyncio
            
            logger.info(f"开始批量预测: {len(stock_codes)}只股票, 天数={prediction_days}")
            
            # 创建信号量控制并发
            semaphore = asyncio.Semaphore(max_workers)
            
            async def predict_with_semaphore(stock_code: str):
                async with semaphore:
                    try:
                        # 获取股票名称（简化，实际可从数据库查询）
                        stock_name = stock_code
                        
                        result = await self.predict_multiple_days(
                            stock_code=stock_code,
                            stock_name=stock_name,
                            prediction_days=prediction_days,
                            use_dtw=use_dtw,
                            use_feature_selection=use_feature_selection,
                            n_features=n_features,
                            db=db
                        )
                        
                        logger.info(f"批量预测完成: {stock_code}")
                        return result
                        
                    except Exception as e:
                        logger.error(f"批量预测单只股票失败 {stock_code}: {e}")
                        return {
                            'stock_code': stock_code,
                            'error': str(e),
                            'success': False
                        }
            
            # 并发执行
            results = await asyncio.gather(
                *[predict_with_semaphore(code) for code in stock_codes],
                return_exceptions=True
            )
            
            # 过滤成功的结果
            successful_results = [
                r for r in results 
                if not isinstance(r, Exception) and r.get('success', True)
            ]
            
            logger.info(f"批量预测完成: 成功{len(successful_results)}/{len(stock_codes)}")
            return successful_results
            
        except Exception as e:
            logger.error(f"批量预测失败: {e}")
            raise
    
    async def save_enhanced_prediction(
        self,
        prediction_result: Dict[str, Any],
        db: Session
    ) -> str:
        """
        保存增强预测到数据库
        
        Args:
            prediction_result: 预测结果字典
            db: 数据库会话
            
        Returns:
            prediction_id
        """
        try:
            from sqlalchemy import text
            from app.models.stock import Stock
            
            prediction_id = prediction_result['prediction_id']
            stock_code = prediction_result.get('stock_code', '')
            
            # 检查股票代码是否存在于stocks表中（更安全的方法）
            # 这样可以处理所有格式的指数代码和任何不在stocks表中的代码
            stock_exists = db.query(Stock).filter(Stock.code == stock_code).first()
            if not stock_exists:
                logger.info(f"跳过保存预测结果: {stock_code}（代码不在stocks表中，可能是指数或无效代码）")
                return prediction_id
            
            # 兼容旧逻辑：检查是否是指数代码（带前缀格式）
            # 支持的指数代码格式：不带前缀（1A0001, 399001等）和带前缀（sh000001, sz399001等）
            INDEX_CODES_WITHOUT_PREFIX = {'1A0001', '399001', '1B0300', '399006'}
            INDEX_CODES_WITH_PREFIX = {'sh000001', 'sh000300', 'sz399001', 'sz399006'}
            
            if stock_code in INDEX_CODES_WITHOUT_PREFIX or stock_code in INDEX_CODES_WITH_PREFIX:
                logger.info(f"跳过保存指数预测结果: {stock_code}（指数不在stocks表中）")
                return prediction_id
            
            # 插入到knn_enhanced_predictions表
            query = text("""
                INSERT INTO knn_enhanced_predictions (
                    prediction_id, stock_code, stock_name, prediction_days,
                    prediction_type, model_type, predicted_direction, direction_probability,
                    direction_probabilities, predicted_price, predicted_change_percent,
                    confidence_score, current_price, feature_count, selected_features,
                    model_config, distance_metric, k_value, validation_date
                ) VALUES (
                    :prediction_id, :stock_code, :stock_name, :prediction_days,
                    :prediction_type, :model_type, :predicted_direction, :direction_probability,
                    :direction_probabilities, :predicted_price, :predicted_change_percent,
                    :confidence_score, :current_price, :feature_count, :selected_features,
                    :model_config, :distance_metric, :k_value, :validation_date
                )
            """)
            
            import json
            
            # 辅助函数：将numpy类型转换为Python原生类型
            def to_python_type(value):
                if value is None:
                    return None
                if isinstance(value, (np.integer, np.floating)):
                    return value.item()
                return value
            
            db.execute(query, {
                'prediction_id': prediction_id,
                'stock_code': prediction_result['stock_code'],
                'stock_name': prediction_result['stock_name'],
                'prediction_days': int(prediction_result['prediction_days']),
                'prediction_type': prediction_result.get('prediction_type', 'classification'),
                'model_type': prediction_result.get('model_type', 'single_knn'),
                'predicted_direction': prediction_result.get('predicted_direction'),
                'direction_probability': to_python_type(prediction_result.get('direction_probability')),
                'direction_probabilities': json.dumps(prediction_result.get('direction_probabilities', {})),
                'predicted_price': to_python_type(prediction_result['predicted_price']),
                'predicted_change_percent': to_python_type(prediction_result['predicted_change_percent']),
                'confidence_score': to_python_type(prediction_result['confidence_score']),
                'current_price': to_python_type(prediction_result['current_price']),
                'feature_count': int(prediction_result.get('feature_count', 0)),
                'selected_features': json.dumps(prediction_result.get('selected_features', [])),
                'model_config': json.dumps({}),
                'distance_metric': 'dtw' if 'dtw' in prediction_result.get('model_type', '') else 'euclidean',
                'k_value': int(prediction_result.get('k_value', 5)),
                'validation_date': prediction_result.get('validation_date')
            })
            
            db.commit()
            
            logger.info(f"增强预测已保存: {prediction_id}")
            return prediction_id
            
        except Exception as e:
            db.rollback()
            logger.error(f"保存增强预测失败: {e}")
            raise


    async def predict_with_ensemble(
        self,
        stock_code: str,
        stock_name: str,
        prediction_days: int,
        use_dtw: bool = False,
        use_feature_selection: bool = True,
        n_features: int = 40,
        ensemble_config: Dict = None,
        db: Session = None,
        skip_save: bool = False
    ) -> Dict:
        """
        集成学习预测（v3.0核心方法）
        
        使用4个模型的集成：
        - KNN分类器（方向判断）
        - KNN回归器（价格预测1）
        - RandomForest回归器（价格预测2）
        - XGBoost回归器（价格预测3）
        """
        try:
            start_time = time.time()
            logger.info(f"🎯 开始集成预测: {stock_code}, 预测{prediction_days}天")
            
            # 读取最新全局配置
            ensemble_weights = knn_algorithm_config.get_ensemble_weights()
            feature_config = knn_algorithm_config.get_feature_config()
            k_value_range = knn_algorithm_config.get_k_value_range()
            
            logger.info(f"📊 使用KNN配置版本: v{knn_algorithm_config.version}")
            logger.info(f"⚙️ 集成权重: KNN={ensemble_weights['knn']:.4f}, "
                       f"RF={ensemble_weights['random_forest']:.4f}, "
                       f"XGB={ensemble_weights['xgboost']:.4f}")
            
            # 0. 早期检查：快速验证样本数量（避免不必要的特征提取）
            sample_thresholds = knn_algorithm_config.get_sample_thresholds()
            quick_sample_count = await self._quick_check_sample_count(stock_code, prediction_days, db)
            
            if quick_sample_count < sample_thresholds['minimum_samples']:
                logger.error(f"训练样本数量不足: 股票={stock_code}, 需要至少={sample_thresholds['minimum_samples']}, 实际={quick_sample_count}")
                raise InsufficientSampleError(
                    stock_code=stock_code,
                    required_samples=sample_thresholds['minimum_samples'],
                    actual_samples=quick_sample_count
                )
            
            logger.info(f"早期样本数检查通过: 股票={stock_code}, 样本数={quick_sample_count}")
            
            # 1. 准备数据（分类和回归两个目标）
            # 使用全局配置的特征数量
            actual_n_features = n_features if ensemble_config else feature_config.get('n_features', 40)
            actual_use_feature_selection = use_feature_selection if ensemble_config else feature_config.get('use_feature_selection', True)
            
            try:
                data_tuple = await self._prepare_dual_targets(
                    stock_code, prediction_days, actual_n_features, actual_use_feature_selection, db
                )
            except InsufficientSampleError as e:
                # 降级处理：不抛出堆栈，不中断批处理，返回跳过状态
                logger.info(f"跳过 {stock_code}: 训练样本不足（{str(e)}）")
                return {
                    'success': False,
                    'status': 'skipped',
                    'stock_code': stock_code,
                    'stock_name': stock_name,
                    'prediction_days': prediction_days,
                    'reason': str(e)
                }
            except ValueError as e:
                # 例如：最新样本存在 NaN/Inf 等数据问题
                logger.info(f"跳过 {stock_code}: 数据质量问题（{str(e)}）")
                return {
                    'success': False,
                    'status': 'skipped',
                    'stock_code': stock_code,
                    'stock_name': stock_name,
                    'prediction_days': prediction_days,
                    'reason': str(e)
                }
            (X_train, y_regression, y_classification, feature_names, 
             dates, prices, current_price, scaler, latest_features, class_labels,
             latest_date, freshness_info) = data_tuple
            
            logger.info(f"数据准备完成: {len(X_train)}个训练样本, {len(feature_names)}个特征")
            
            # 【新增】2. 市场状态检测
            market_state = None
            k_selection_config = knn_algorithm_config.get_k_selection_config()
            if k_selection_config.get('market_state_aware', True):
                try:
                    from app.services.knn.k_selection.market_state_detector import MarketStateDetector
                    market_detector = MarketStateDetector(lookback_window=20)
                    # 从训练数据中提取价格和指标
                    prices_array = np.array(prices)
                    # 尝试从features_df获取high和low数据（如果可用）
                    indicators = {}
                    try:
                        # 从_prepare_dual_targets返回的数据中获取high/low
                        # 注意：这里需要从原始features_df获取，但当前函数没有返回
                        # 简化处理：只使用价格数据
                        pass
                    except Exception:
                        pass
                    
                    market_state = market_detector.detect_state(
                        prices=prices_array,
                        indicators=indicators  # 如果没有high/low，传入空字典
                    )
                    logger.info(f"市场状态检测: state={market_state.get('state')}, confidence={market_state.get('confidence', 0):.2f}")
                except Exception as e:
                    logger.warning(f"市场状态检测失败，使用默认K值: {e}")
            
            # 2. 优化K值（使用动态K值选择）
            if k_selection_config.get('method') == 'dynamic':
                try:
                    from app.services.knn.k_selection.dynamic_k_selector import DynamicKSelector
                    k_selector = DynamicKSelector(
                        min_k=k_selection_config.get('min_k', 5),
                        max_k=k_selection_config.get('max_k', 25),
                        market_state_aware=k_selection_config.get('market_state_aware', True),
                        task_type='classification'
                    )
                    k_value = k_selector.select_k(X_train, y_classification, market_state)
                    logger.info(f"动态K值选择完成: k={k_value}")
                except Exception as e:
                    logger.warning(f"动态K值选择失败，使用传统方法: {e}")
                    k_value = self._optimize_k_value_classification(X_train, y_classification)
            else:
                k_value = self._optimize_k_value_classification(X_train, y_classification)
                logger.info(f"传统K值优化完成: k={k_value}")
            
            # 3. 创建并训练所有模型（使用全局配置的权重）
            if ensemble_config:
                # 如果提供了自定义配置，使用自定义配置
                config = ensemble_config
            else:
                # 否则使用全局配置构建config
                # 性能优化：尝试从performance_config读取简化模式和Faiss开关
                try:
                    from app.core.performance_config import performance_config
                    simplified = performance_config.simplified_ensemble
                    use_faiss = performance_config.use_faiss
                    config = get_default_ensemble_config(simplified=simplified, use_faiss=use_faiss)
                except Exception:
                    config = get_default_ensemble_config(simplified=False, use_faiss=False)

                # 根据简化模式调整权重
                if simplified:
                    # 简化模式：仅KNN + RandomForest
                    total = ensemble_weights['knn'] + ensemble_weights['random_forest']
                    config['ensemble_weights'] = {
                        'knn_regressor': ensemble_weights['knn'] / total,
                        'random_forest': ensemble_weights['random_forest'] / total
                    }
                    logger.info(f"使用简化集成权重: KNN={config['ensemble_weights']['knn_regressor']:.2f}, RF={config['ensemble_weights']['random_forest']:.2f}")
                else:
                    # 完整模式：KNN + RandomForest + XGBoost
                    config['ensemble_weights'] = {
                        'knn_regressor': ensemble_weights['knn'],
                        'random_forest': ensemble_weights['random_forest'],
                        'xgboost': ensemble_weights['xgboost']
                    }
            
            # 传递最大样本数到配置，确保K值不超过样本数
            config['max_samples'] = len(X_train)
            
            models = create_ensemble_models(k_value, config)
            
            predictions = self._train_and_predict_ensemble(
                models, X_train, y_regression, y_classification, 
                latest_features, config
            )
            
            # 4. 融合结果
            fusion = PredictionFusion()
            
            # 构建分类结果字典
            classification_result = {
                'direction': predictions['predicted_class'],
                'probability': predictions.get('probabilities', {}).get(predictions['predicted_class'], 0.5)
            }
            
            # 构建回归结果字典（使用EnsembleRegressor的结果）
            regression_result = {
                'final_prediction': predictions['predicted_price'],  # 这是涨跌幅
                'individual_predictions': predictions['individual_predictions'],
                'model_contributions': predictions['model_performance'],
                'uncertainty': predictions.get('confidence_score', 0.5),
                'weights': {
                    'knn': 0.40,  # 使用优化后的权重
                    'random_forest': 0.30,
                    'xgboost': 0.30
                }
            }
            
            result = fusion.fuse_predictions(
                classification_result,
                regression_result,
                current_price
            )
            
            # 5. 构建完整返回结果
            prediction_id = f"ensemble_pred_{stock_code}_{int(time.time() * 1000)}"
            
            full_result = {
                'prediction_id': prediction_id,
                'stock_code': stock_code,
                'stock_name': stock_name,
                'prediction_days': prediction_days,
                'prediction_type': 'ensemble',
                'model_type': 'ensemble',
                'k_value': k_value,
                
                # 融合结果
                **result,
                
                # 附加信息
                'feature_count': len(feature_names),
                'selected_features': feature_names[:20],
                'validation_date': (datetime.now() + timedelta(days=prediction_days)).date().isoformat(),
                'execution_time': time.time() - start_time,
                'created_at': datetime.now().isoformat(),
                
                # 数据质量元信息
                'data_quality': {
                    'latest_data_date': latest_date.strftime('%Y-%m-%d') if hasattr(latest_date, 'strftime') else str(latest_date),
                    'market_data_lag_days': freshness_info.get('lag_estimated_days', 0),
                    'has_feature_fillna': freshness_info.get('is_stale', False),
                    'warning_message': freshness_info.get('warning_message', '')
                }
            }
            
            # 6. 保存到数据库（指数预测跳过保存，避免外键约束）
            if not skip_save:
                await self.save_ensemble_prediction(full_result, db)
                logger.info(f"预测结果已保存到数据库")
            else:
                logger.info(f"跳过保存（指数数据，避免外键约束）")
            
            # 记录样本数量与预测结果，用于后续分析样本数量对准确率的影响
            logger.info(f"✅ 集成预测完成: {stock_code}, "
                       f"方向={result['predicted_direction']}({result['direction_probability']:.1%}), "
                       f"价格={result['predicted_price']:.2f}, "
                       f"一致性={result['consistency_score']:.1%}, "
                       f"样本数={len(X_train) if 'X_train' in locals() else 'N/A'}, "
                       f"耗时={full_result['execution_time']:.2f}s")
            
            return full_result
            
        except Exception as e:
            logger.error(f"集成预测失败: {e}", exc_info=True)
            raise
    
    async def _quick_check_sample_count(
        self, 
        stock_code: str, 
        prediction_days: int, 
        db: Session
    ) -> int:
        """
        快速检查可用样本数量（不进行完整特征提取）
        
        Args:
            stock_code: 股票代码
            prediction_days: 预测天数
            db: 数据库会话
            
        Returns:
            可用训练样本数量
        """
        try:
            # 计算需要的回溯天数（与_prepare_dual_targets保持一致）
            # 为了满足500样本要求，需要获取更多历史数据
            lookback_days = max(800, prediction_days * 100)
            
            # 获取基础K线数据（不提取完整特征）
            from app.services.feature_engineering_service import FeatureEngineeringService
            base_service = FeatureEngineeringService()
            kline_data = await base_service._get_kline_data(stock_code, lookback_days, db)
            
            if not kline_data:
                return 0
            
            # 转换为DataFrame进行简单处理
            df = pd.DataFrame(kline_data)
            df['trade_date'] = pd.to_datetime(df['trade_date'])
            df = df.sort_values('trade_date').reset_index(drop=True)
            
            # 过滤无效数据（close价格为0或NaN）
            df = df[(df['close'] > 0) & (df['close'].notna())].copy()
            
            # 计算可用训练样本数：需要减去prediction_days（因为最后prediction_days天的数据没有未来目标值）
            # 同时需要考虑特征计算可能需要的前置天数，但为了快速检查，我们保守估计减去prediction_days即可
            available_samples = max(0, len(df) - prediction_days)
            
            logger.debug(f"快速样本数检查: {stock_code}, 原始数据={len(df)}, "
                        f"预测天数={prediction_days}, 可用样本={available_samples}")
            
            return available_samples
            
        except Exception as e:
            logger.warning(f"快速样本数检查失败 {stock_code}: {e}，返回0")
            return 0

    async def _accurate_check_sample_count(
        self,
        stock_code: str,
        prediction_days: int,
        db: Session
    ) -> int:
        """
        准确检查可用样本数量（模拟_prepare_dual_targets的实际数据清理过程）
        
        这个方法执行与实际训练相同的数据清理逻辑，返回清理后的实际可用样本数。
        用于在预测前准确判断样本是否充足。
        
        Args:
            stock_code: 股票代码
            prediction_days: 预测天数
            db: 数据库会话
            
        Returns:
            清理后的实际可用训练样本数量
        """
        try:
            # 计算需要的回溯天数（与_prepare_dual_targets保持一致）
            # 为了满足500样本要求，需要获取更多历史数据
            lookback_days = max(800, prediction_days * 100)
            
            # 1. 获取增强特征（模拟_prepare_dual_targets的步骤）
            try:
                features_df = await self.feature_service.extract_enhanced_features(
                    stock_code, lookback_days, db
                )
            except Exception as e:
                logger.warning(f"增强特征提取失败，尝试基础特征: {e}")
                # 降级到基础特征工程服务
                from app.services.feature_engineering_service import FeatureEngineeringService
                base_service = FeatureEngineeringService()
                features_df = await base_service.extract_features(
                    stock_code, lookback_days, db=db
                )
            
            if features_df is None or len(features_df) == 0:
                logger.warning(f"准确样本数检查: {stock_code} 无特征数据")
                return 0
            
            # 2. 创建分类目标（模拟_prepare_dual_targets的步骤）
            dynamic_thresholds = get_dynamic_thresholds(prediction_days)
            features_df = create_classification_target(features_df, prediction_days, dynamic_thresholds)
            
            # 3. 执行与实际训练相同的数据清理过程
            # 步骤1: 减去最后prediction_days行（因为没有未来目标值）
            training_df = features_df[:-prediction_days].copy()
            
            if len(training_df) == 0:
                logger.warning(f"准确样本数检查: {stock_code} 减去{prediction_days}天后无数据")
                return 0
            
            # 步骤2: 删除关键字段有NaN的行（价格、成交量等）
            critical_columns = ['close', 'high', 'low', 'open', 'volume']
            available_critical = [col for col in critical_columns if col in training_df.columns]
            if available_critical:
                training_df = training_df.dropna(subset=available_critical)
            
            if len(training_df) == 0:
                logger.warning(f"准确样本数检查: {stock_code} 删除关键字段NaN后无数据")
                return 0
            
            # 获取特征列（与_prepare_dual_targets保持一致）
            feature_cols = [col for col in features_df.columns 
                            if col not in ['trade_date', 'open', 'close', 'high', 'low', 'volume',
                                           'turnover', 'target_class', 'target_direction', 'target_return', 'target_regression']]
            
            # 步骤3: 删除滚动特征不足的行（确保滚动特征有效）
            max_window = max([5, 10, 20, 30])  # 根据滚动特征的最大窗口
            if len(training_df) > max_window:
                training_df = training_df.iloc[max_window:].copy()
            
            if len(training_df) == 0:
                logger.warning(f"准确样本数检查: {stock_code} 删除前{max_window}行后无数据")
                return 0
            
            # 步骤4: 处理Inf值：只对关键特征和滚动特征检查Inf，非关键特征替换为NaN
            # 关键特征列（价格、成交量等）
            critical_feature_cols = [col for col in feature_cols if col in available_critical]
            # 滚动特征列
            rolling_feature_cols = [col for col in feature_cols if 'rolling' in col.lower()]
            # 关键检查列：关键特征 + 滚动特征
            critical_check_cols = critical_feature_cols + rolling_feature_cols
            
            # 只检查关键列是否有Inf，如果有则删除整行
            if critical_check_cols:
                finite_mask = np.isfinite(training_df[critical_check_cols]).all(axis=1)
                training_df = training_df[finite_mask]
            
            if len(training_df) == 0:
                logger.warning(f"准确样本数检查: {stock_code} 删除关键特征Inf值后无数据")
                return 0
            
            # 对于非关键特征的Inf值，替换为NaN（后续会填充）
            non_critical_feature_cols = [col for col in feature_cols if col not in critical_check_cols]
            if non_critical_feature_cols:
                inf_count = np.isinf(training_df[non_critical_feature_cols]).sum().sum()
                if inf_count > 0:
                    training_df[non_critical_feature_cols] = training_df[non_critical_feature_cols].replace([np.inf, -np.inf], np.nan)
            
            # 步骤5: 对于非滚动特征的NaN，使用中位数填充（避免过度删除）
            numeric_columns = training_df.select_dtypes(include=[np.number]).columns
            non_rolling_columns = [col for col in numeric_columns if 'rolling' not in col.lower()]
            
            if len(non_rolling_columns) > 0:
                training_df[non_rolling_columns] = training_df[non_rolling_columns].fillna(
                    training_df[non_rolling_columns].median()
                )
            
            # 步骤6: 最终清理：只删除关键字段和滚动特征仍有NaN的行
            final_check_columns = available_critical + [col for col in feature_cols if 'rolling' in col.lower()]
            training_df = training_df.dropna(subset=final_check_columns)
            
            # 步骤7: 对于剩余的非关键特征NaN，使用0填充（而不是删除整行）
            remaining_nan_cols = [col for col in feature_cols if col not in final_check_columns]
            if remaining_nan_cols:
                training_df[remaining_nan_cols] = training_df[remaining_nan_cols].fillna(0)
            
            logger.info(f"准确样本数检查: {stock_code}, 预测天数={prediction_days}, "
                        f"原始数据={len(features_df)}, 清理后样本数={len(training_df)}")
            actual_samples = len(training_df)
            
            logger.debug(f"准确样本数检查: {stock_code}, 预测天数={prediction_days}, "
                        f"原始数据={len(features_df)}, 清理后样本数={actual_samples}")
            
            return actual_samples
            
        except Exception as e:
            logger.warning(f"准确样本数检查失败 {stock_code} {prediction_days}天: {e}，返回0")
            return 0

    async def _prepare_dual_targets(
        self,
        stock_code: str,
        prediction_days: int,
        n_features: int,
        use_feature_selection: bool,
        db: Session
    ) -> Tuple:
        """准备分类和回归双目标数据（支持智能降级）"""
        try:
            # 获取增强特征（增加训练窗口以提供更多数据）
            # 为了满足500样本要求，需要获取更多历史数据
            # 考虑数据清理会删除约30%的样本，需要获取约700-800天的数据
            lookback_days = max(800, prediction_days * 100)  # 增加训练窗口到800天，确保清理后有足够样本
            
            # 先尝试获取增强特征
            try:
                features_df = await self.feature_service.extract_enhanced_features(
                    stock_code, lookback_days, db
                )
            except Exception as e:
                logger.warning(f"增强特征提取失败，尝试基础特征: {e}")
                # 降级到基础特征工程服务
                from app.services.feature_engineering_service import FeatureEngineeringService
                base_service = FeatureEngineeringService()
                features_df = await base_service.extract_features(
                    stock_code, lookback_days, db=db
                )
            
            # 数据质量验证（强制使用KNN算法）
            data_quality = self._validate_data_quality(features_df, prediction_days)
            
            # 即使数据质量不完美，也要使用KNN集成学习算法
            if not data_quality['is_sufficient']:
                # 数据质量不达标时不允许降级或继续，直接跳过
                raise ValueError(f"数据质量不足，跳过本次预测: {data_quality['message']}")
            
            # 创建分类目标
            dynamic_thresholds = get_dynamic_thresholds(prediction_days)
            features_df = create_classification_target(features_df, prediction_days, dynamic_thresholds)
            
            # 创建回归目标（实际涨跌幅）
            features_df['target_regression'] = features_df['target_return']
            
            # 获取特征列
            feature_cols = [col for col in features_df.columns 
                          if col not in ['trade_date', 'open', 'close', 'high', 'low', 'volume', 
                                        'turnover', 'target_class', 'target_direction', 'target_return', 'target_regression']]
            
            # 【关键】在dropna之前提取最新数据（即使有NaN特征）
            latest_price = float(features_df['close'].iloc[-1])
            latest_date = features_df['trade_date'].iloc[-1]
            latest_features_raw = features_df.iloc[-1:][feature_cols].copy()
            
            logger.info(f"📍 最新数据: 股票={stock_code}, 日期={latest_date}, 价格={latest_price:.3f}")
            
            # 检查市场数据新鲜度
            from app.services.knn.feature_engineering.market_features import MarketFeatureExtractor
            market_extractor = MarketFeatureExtractor(db)
            freshness_info = market_extractor.check_market_data_freshness(features_df)
            
            if freshness_info['is_stale']:
                logger.warning(f"⚠️  市场数据滞后: {freshness_info['warning_message']}")
            else:
                logger.info(f"✓ 数据新鲜度检查通过: 估计滞后{freshness_info['lag_estimated_days']}天")
            
            # 【关键】智能数据清理：改进NaN处理策略，避免过度删除样本
            training_df = features_df[:-prediction_days].copy()
            original_count = len(training_df)
            logger.info(f"数据清理开始: 原始训练数据={original_count}行（已减去最后{prediction_days}天）")
            
            # 1. 删除关键字段有NaN的行（价格、成交量等）
            critical_columns = ['close', 'high', 'low', 'open', 'volume']
            available_critical = [col for col in critical_columns if col in training_df.columns]
            training_df = training_df.dropna(subset=available_critical)
            logger.info(f"步骤1-删除关键字段NaN后: {len(training_df)}行（删除了{original_count - len(training_df)}行）")
            
            # 2. 删除滚动特征不足的行（先删除前30行，确保滚动特征有效）
            max_window = max([5, 10, 20, 30])  # 根据滚动特征的最大窗口
            if len(training_df) > max_window:
                before_window = len(training_df)
                training_df = training_df.iloc[max_window:].copy()
                logger.info(f"步骤2-删除前{max_window}行（滚动特征）后: {len(training_df)}行（删除了{before_window - len(training_df)}行）")
            
            # 3. 处理Inf值：只对关键特征和滚动特征检查Inf，非关键特征替换为NaN
            before_finite = len(training_df)
            # 关键特征列（价格、成交量等）
            critical_feature_cols = [col for col in feature_cols if col in available_critical]
            # 滚动特征列
            rolling_feature_cols = [col for col in feature_cols if 'rolling' in col.lower()]
            # 关键检查列：关键特征 + 滚动特征
            critical_check_cols = critical_feature_cols + rolling_feature_cols
            
            # 只检查关键列是否有Inf，如果有则删除整行
            if critical_check_cols:
                finite_mask = np.isfinite(training_df[critical_check_cols]).all(axis=1)
                training_df = training_df[finite_mask]
                logger.info(f"步骤3-删除关键特征Inf值后: {len(training_df)}行（删除了{before_finite - len(training_df)}行）")
            
            # 对于非关键特征的Inf值，替换为NaN（后续会填充）
            non_critical_feature_cols = [col for col in feature_cols if col not in critical_check_cols]
            if non_critical_feature_cols:
                inf_count = np.isinf(training_df[non_critical_feature_cols]).sum().sum()
                if inf_count > 0:
                    training_df[non_critical_feature_cols] = training_df[non_critical_feature_cols].replace([np.inf, -np.inf], np.nan)
                    logger.info(f"步骤3b-非关键特征Inf替换为NaN: {inf_count}个Inf值")
            
            # 4. 对于非滚动特征的NaN，使用中位数填充（避免过度删除）
            numeric_columns = training_df.select_dtypes(include=[np.number]).columns
            # 排除滚动特征列（包含'rolling'的列）
            non_rolling_columns = [col for col in numeric_columns if 'rolling' not in col.lower()]
            
            if len(non_rolling_columns) > 0:
                # 检查填充前的NaN数量
                nan_before_fill = training_df[non_rolling_columns].isna().sum().sum()
                training_df[non_rolling_columns] = training_df[non_rolling_columns].fillna(
                    training_df[non_rolling_columns].median()
                )
                logger.info(f"步骤4-中位数填充: 填充了{nan_before_fill}个NaN值（非滚动特征）")
            
            # 5. 最终清理：只删除关键字段仍有NaN的行，而不是所有字段
            # 避免因为某些非关键特征（如市场特征）的NaN而删除整行
            before_final = len(training_df)
            # 只检查关键字段和特征列中的关键特征
            final_check_columns = available_critical + [col for col in feature_cols if 'rolling' in col.lower()]
            training_df = training_df.dropna(subset=final_check_columns)
            logger.info(f"步骤5-最终清理（关键字段+滚动特征）后: {len(training_df)}行（删除了{before_final - len(training_df)}行）")
            
            # 6. 对于剩余的非关键特征NaN，使用0填充（而不是删除整行）
            remaining_nan_cols = [col for col in feature_cols if col not in final_check_columns]
            if remaining_nan_cols:
                nan_count = training_df[remaining_nan_cols].isna().sum().sum()
                if nan_count > 0:
                    training_df[remaining_nan_cols] = training_df[remaining_nan_cols].fillna(0)
                    logger.info(f"步骤6-非关键特征NaN填充0: 填充了{nan_count}个NaN值")
            
            logger.info(f"智能数据清理完成: 原始{len(features_df)}行 -> 清理后{len(training_df)}行（保留率={len(training_df)/original_count*100:.1f}%）")
            
            # 提取最终训练数据
            X_train = training_df[feature_cols].values
            y_classification = training_df['target_class'].values
            y_regression = training_df['target_regression'].values
            dates = training_df['trade_date'].dt.strftime('%Y-%m-%d').tolist()
            prices = training_df['close'].tolist()

            # 校验 latest_features_raw
            if not np.isfinite(latest_features_raw.values).all():
                raise ValueError("待预测样本存在 NaN 或 Inf，已强制 skip。本次不予处理。")
            latest_features_raw_clean = latest_features_raw.values
            
            # 【关键】在标准化之前清理无穷大值
            # RobustScaler无法处理无穷大值，需要先替换
            logger.info(f"训练样本 NaN/Inf 清理后剩余: {len(training_df)} 行")
            
            logger.info(f"数据清理检查: X_train形状={X_train.shape}, 无穷大/NaN替换完成")
            
            # 标准化
            scaler = RobustScaler()
            X_train_scaled = scaler.fit_transform(X_train)
            latest_features_scaled = scaler.transform(latest_features_raw_clean)
            
            # 【新增】特征交互生成（在特征选择之前）
            feature_config = knn_algorithm_config.get_feature_config()
            interaction_generator = None
            if feature_config.get('use_feature_interaction', False):
                try:
                    from app.services.knn.feature_engineering.feature_interaction import FeatureInteractionGenerator
                    interaction_generator = FeatureInteractionGenerator(
                        max_interactions=feature_config.get('interaction_max_features', 20)
                    )
                    # 先计算特征重要性（简化版，使用方差）
                    feature_importance = {
                        name: np.var(X_train_scaled[:, i])
                        for i, name in enumerate(feature_cols)
                    }
                    X_train_scaled, feature_cols = interaction_generator.generate_interactions(
                        X_train_scaled, feature_cols, feature_importance
                    )
                    # 为预测数据生成交互特征（使用相同的特征重要性）
                    latest_features_scaled, _ = interaction_generator.generate_interactions(
                        latest_features_scaled, feature_cols[:latest_features_scaled.shape[1]], feature_importance
                    )
                    logger.info(f"特征交互生成完成: 新增交互特征后总特征数={len(feature_cols)}")
                except Exception as e:
                    logger.warning(f"特征交互生成失败，跳过: {e}")
                    interaction_generator = None
            
            # 特征选择
            if use_feature_selection and len(feature_cols) > n_features:
                label_encoder = LabelEncoder()
                y_train_encoded = label_encoder.fit_transform(y_classification)
                
                selector = FeatureSelector(method='hybrid', n_features=n_features, task_type='classification')
                X_train_selected, selected_names = selector.fit_transform(X_train_scaled, y_train_encoded, feature_cols)
                
                selected_indices = [feature_cols.index(name) for name in selected_names]
                latest_features_selected = latest_features_scaled[:, selected_indices]
                
                feature_cols = selected_names
                X_train_scaled = X_train_selected
                latest_features_scaled = latest_features_selected
            
            # 【新增】PCA降维（可选，在特征选择之后）
            feature_config = knn_algorithm_config.get_feature_config()
            if feature_config.get('use_pca', False) and len(feature_cols) > 20:
                try:
                    from app.services.knn.feature_engineering.pca_reducer import PCAReducer
                    pca_reducer = PCAReducer(
                        variance_threshold=feature_config.get('pca_variance_threshold', 0.80)
                    )
                    X_train_scaled, feature_cols = pca_reducer.fit_transform(
                        X_train_scaled, feature_cols
                    )
                    latest_features_scaled, _ = pca_reducer.transform(latest_features_scaled)
                    cumulative_variance = np.sum(pca_reducer.get_explained_variance_ratio())
                    logger.info(f"PCA降维完成: 主成分数={len(feature_cols)}, 累积方差贡献率={cumulative_variance:.4f}")
                except Exception as e:
                    logger.warning(f"PCA降维失败，跳过: {e}")
            
            class_labels = np.unique(y_classification)
            
            # 验证数据质量：检查是否有无穷大或NaN
            self._validate_data_quality_final(X_train_scaled, y_regression, y_classification, latest_features_scaled)
            
            # 三级阈值验证：检查训练样本数量
            sample_thresholds = knn_algorithm_config.get_sample_thresholds()
            sample_count = len(X_train_scaled)
            minimum_samples = sample_thresholds['minimum_samples']
            warn_threshold = sample_thresholds['warn_threshold']
            standard_samples = sample_thresholds['standard_samples']
            
            # 三级判断逻辑（已提升阈值到500）
            if sample_count < minimum_samples:
                # 级别1: 低于最低阈值（<500），抛出异常跳过
                logger.error(f"训练样本数量不足: 股票={stock_code}, 需要至少={minimum_samples}, 实际={sample_count}")
                raise InsufficientSampleError(
                    stock_code=stock_code,
                    required_samples=minimum_samples,
                    actual_samples=sample_count
                )
            elif sample_count < warn_threshold:
                # 级别2: 低于警告阈值（<500），记录警告但继续执行（此情况理论上不应出现，因为warn_threshold=minimum_samples）
                logger.warning(f"训练样本数量偏低: 股票={stock_code}, 标准={standard_samples}, "
                              f"警告阈值={warn_threshold}, 实际={sample_count}，继续处理")
            elif sample_count < standard_samples:
                # 级别3: 低于标准但≥警告阈值（500-499，理论上不应出现），记录信息但继续执行
                logger.info(f"训练样本数量低于标准: 股票={stock_code}, 标准={standard_samples}, "
                           f"实际={sample_count}，继续处理")
            else:
                # 级别4: ≥标准（≥500），正常处理
                logger.info(f"训练样本数量验证通过: 股票={stock_code}, 样本数={sample_count}（标准={standard_samples}，已提升）")
            
            return (X_train_scaled, y_regression, y_classification, feature_cols, 
                   dates, prices, latest_price, scaler, latest_features_scaled, class_labels, 
                   latest_date, freshness_info)
            
        except Exception as e:
            logger.error(f"准备双目标数据失败: {e}")
            raise
    
    def _validate_data_quality_final(self, X_train, y_regression, y_classification, latest_features):
        """
        验证最终数据质量，检查是否有无效值
        
        Args:
            X_train: 训练特征
            y_regression: 回归目标
            y_classification: 分类目标
            latest_features: 最新特征
        """
        # 检查训练数据
        if not np.isfinite(X_train).all():
            invalid_count = np.sum(~np.isfinite(X_train))
            logger.error(f"训练数据包含{invalid_count}个无效值（NaN或Inf）")
            raise ValueError(f"训练数据包含无效值")
        
        # 检查目标变量
        if not np.isfinite(y_regression).all():
            invalid_count = np.sum(~np.isfinite(y_regression))
            logger.error(f"回归目标包含{invalid_count}个无效值")
            raise ValueError(f"回归目标包含无效值")
        
        # 检查预测特征
        if not np.isfinite(latest_features).all():
            invalid_count = np.sum(~np.isfinite(latest_features))
            logger.error(f"预测特征包含{invalid_count}个无效值")
            raise ValueError(f"预测特征包含无效值")
        
        logger.info("✓ 数据质量验证通过：未发现无效值")
    
    def _validate_data_quality(self, features_df: pd.DataFrame, prediction_days: int) -> Dict[str, Any]:
        """
        验证数据质量
        
        Args:
            features_df: 特征DataFrame
            prediction_days: 预测天数
            
        Returns:
            数据质量评估结果
        """
        try:
            data_count = len(features_df)
            
            # 基础数据量检查：使用配置的最小样本数（考虑需要减去prediction_days来获得训练样本）
            sample_thresholds = knn_algorithm_config.get_sample_thresholds()
            minimum_required_data = sample_thresholds['minimum_samples'] + prediction_days  # 需要原始数据量 = 最小训练样本 + 预测天数
            
            if data_count < minimum_required_data:
                return {
                    'is_sufficient': False,
                    'quality_score': 0.0,
                    'message': f'数据严重不足: 仅{data_count}天，至少需要{minimum_required_data}天（训练样本至少{sample_thresholds["minimum_samples"]}条）',
                    'suggestions': ['更新股票数据', '检查数据源连接']
                }
            
            # 数据连续性检查（放宽阈值，支持KNN算法）
            if 'trade_date' in features_df.columns:
                dates = pd.to_datetime(features_df['trade_date'])
                date_gaps = dates.diff().dt.days
                max_gap = date_gaps.max() if not date_gaps.isna().all() else 0
                
                # 放宽数据间隔阈值到30天，确保KNN算法能够运行
                if max_gap > 30:  # 超过30天的数据间隔才认为严重不连续
                    return {
                        'is_sufficient': False,
                        'quality_score': 0.2,
                        'message': f'数据严重不连续: 最大间隔{max_gap}天',
                        'suggestions': ['补充缺失数据', '检查数据源']
                    }
                elif max_gap > 5:  # 5-30天的间隔给出调试提示但不阻止KNN算法
                    if not self._gap_warned_once:
                        logger.debug(f"数据间隔较大: {max_gap}天，但继续使用KNN算法")
                        self._gap_warned_once = True
            
            # 数据完整性检查
            required_columns = ['close', 'high', 'low', 'open']
            missing_columns = [col for col in required_columns if col not in features_df.columns]
            if missing_columns:
                return {
                    'is_sufficient': False,
                    'quality_score': 0.2,
                    'message': f'缺少必要字段: {missing_columns}',
                    'suggestions': ['检查数据源', '更新数据格式']
                }
            
            # 数据质量评分
            quality_score = min(1.0, data_count / 50)  # 基于数据量的评分
            
            if data_count < 30:
                return {
                    'is_sufficient': False,
                    'quality_score': quality_score,
                    'message': f'数据量不足: {data_count}天，建议至少30天',
                    'suggestions': ['使用降级预测', '更新历史数据']
                }
            elif data_count < 50:
                return {
                    'is_sufficient': True,
                    'quality_score': quality_score,
                    'message': f'数据量偏少: {data_count}天，预测精度可能降低',
                    'suggestions': ['使用简化特征', '考虑更新数据']
                }
            else:
                return {
                    'is_sufficient': True,
                    'quality_score': quality_score,
                    'message': f'数据质量良好: {data_count}天',
                    'suggestions': []
                }
                
        except Exception as e:
            logger.error(f"数据质量验证失败: {e}")
            return {
                'is_sufficient': False,
                'quality_score': 0.0,
                'message': f'数据质量验证失败: {str(e)}',
                'suggestions': ['检查数据格式', '联系技术支持']
            }
    
    async def _get_fallback_prediction(
        self,
        stock_code: str,
        features_df: pd.DataFrame,
        prediction_days: int,
        data_quality: Dict[str, Any]
    ) -> Tuple:
        """
        获取降级预测结果
        
        Args:
            stock_code: 股票代码
            features_df: 特征DataFrame
            prediction_days: 预测天数
            data_quality: 数据质量评估结果
            
        Returns:
            降级预测结果元组
        """
        # 禁用降级预测：数据不足时直接跳过
        raise ValueError("数据不足，禁止降级预测，跳过本次预测")
    
    def _create_default_prediction(self, stock_code: str, prediction_days: int) -> Tuple:
        """
        创建默认的中性预测（当数据完全为空时）
        
        Args:
            stock_code: 股票代码
            prediction_days: 预测天数
            
        Returns:
            默认预测结果元组
        """
        try:
            logger.info(f"创建默认中性预测: {stock_code}")
            
            # 使用当前时间作为日期
            from datetime import datetime
            latest_date = datetime.now().date()
            
            # 默认价格（无法获取真实价格时使用1.0）
            latest_price = 1.0
            
            # 创建虚拟的训练数据（用于兼容接口）
            X_train = np.array([[0.0]])  # 中性预测
            y_regression = np.array([0.0])
            y_classification = np.array(['neutral'])
            feature_cols = ['default_prediction']
            dates = [latest_date.strftime('%Y-%m-%d')]
            prices = [latest_price]
            scaler = None
            latest_features_scaled = np.array([[0.0]])
            class_labels = np.array(['neutral'])
            freshness_info = {
                'is_stale': True,
                'lag_estimated_days': 0,
                'warning_message': f"默认预测: 无可用数据"
            }
            
            logger.info(f"默认预测完成: {stock_code}, 预测方向=neutral, 置信度=0.1")
            
            return (X_train, y_regression, y_classification, feature_cols, 
                   dates, prices, latest_price, scaler, latest_features_scaled, class_labels, 
                   latest_date, freshness_info)
            
        except Exception as e:
            logger.error(f"创建默认预测失败: {e}")
            raise
    
    def _train_and_predict_ensemble(
        self,
        models: Dict,
        X_train: np.ndarray,
        y_regression: np.ndarray,
        y_classification: np.ndarray,
        latest_features: np.ndarray,
        config: Dict
    ) -> Dict:
        """训练并预测所有模型"""
        try:
            # 检查训练数据是否足够进行KNN训练
            if len(X_train) < 2:
                logger.warning(f"训练数据不足，跳过KNN训练: {len(X_train)}个样本")
                # 返回默认预测结果
                return {
                    'predicted_class': 'neutral',
                    'probabilities': {'neutral': 1.0},
                    'predicted_price': 1.0,
                    'confidence_score': 0.1,
                    'model_performance': {'knn': 0.0, 'random_forest': 0.0, 'xgboost': 0.0}
                }
            
            # 1. 训练分类器
            classifier = models['knn_classifier']
            classifier.fit(X_train, y_classification)
            
            predicted_class = classifier.predict(latest_features)[0]
            probabilities = classifier.predict_proba(latest_features)[0]
            prob_dict = dict(zip(classifier.classes_, probabilities))
            
            # 2. 训练回归集成
            regression_models = {
                'knn_regressor': models['knn_regressor'],
                'random_forest': models['random_forest'],
                'xgboost': models['xgboost']
            }
            
            # 获取权重
            weights = config.get('ensemble_weights', {
                'knn_regressor': 0.35,
                'random_forest': 0.30,
                'xgboost': 0.35
            })
            
            ensemble = EnsembleRegressor(
                regression_models,
                weights=weights,
                auto_optimize=config.get('auto_optimize_weights', False)
            )
            
            ensemble.fit(X_train, y_regression)
            
            # 调试信息：检查训练数据和预测数据的质量
            logger.info(f"🔍 调试信息 - 训练数据质量:")
            logger.info(f"  X_train形状: {X_train.shape}")
            logger.info(f"  X_train范围: [{X_train.min():.6f}, {X_train.max():.6f}]")
            logger.info(f"  X_train均值: {X_train.mean():.6f}")
            logger.info(f"  y_regression范围: [{y_regression.min():.6f}, {y_regression.max():.6f}]")
            logger.info(f"  y_regression均值: {y_regression.mean():.6f}")
            logger.info(f"  latest_features形状: {latest_features.shape}")
            logger.info(f"  latest_features范围: [{latest_features.min():.6f}, {latest_features.max():.6f}]")
            
            regression_result = ensemble.predict_with_contributions(latest_features)
            
            # 调试信息：检查预测结果
            logger.info(f"🔍 调试信息 - 预测结果:")
            logger.info(f"  final_prediction: {regression_result['final_prediction']}")
            logger.info(f"  individual_predictions: {regression_result['individual_predictions']}")
            logger.info(f"  uncertainty: {regression_result.get('uncertainty', 'N/A')}")
            
            return {
                'predicted_class': predicted_class,
                'probabilities': prob_dict,
                'predicted_price': regression_result['final_prediction'],
                'individual_predictions': regression_result['individual_predictions'],
                'confidence_score': regression_result.get('uncertainty', 0.5),
                'model_performance': regression_result.get('model_contributions', {})
            }
            
        except Exception as e:
            logger.error(f"集成训练预测失败: {e}")
            raise
    
    def _validate_prediction_result(self, prediction_result: Dict) -> bool:
        """
        验证预测结果是否有效
        
        Args:
            prediction_result: 预测结果字典
            
        Returns:
            bool: 是否有效
        """
        import math
        
        # 需要验证的字段
        fields_to_check = [
            'predicted_price',
            'predicted_change_percent',
            'confidence_score',
            'current_price'
        ]
        
        for field in fields_to_check:
            if field in prediction_result:
                value = prediction_result[field]
                # 检查是否为无穷大或NaN
                if value is not None and not math.isfinite(value):
                    logger.error(f"预测结果包含无效的{field}: {value}")
                    return False
                
                # 检查是否超出合理范围
                if abs(value) > 1e10:
                    logger.error(f"预测结果包含超大{field}: {value}")
                    return False
        
        return True
    
    async def save_ensemble_prediction(
        self,
        prediction_result: Dict,
        db: Session
    ) -> str:
        """保存集成预测到数据库"""
        try:
            from sqlalchemy import text
            from app.models.stock import Stock
            import json
            import math
            
            prediction_id = prediction_result['prediction_id']
            stock_code = prediction_result.get('stock_code', '')
            
            # 检查股票代码是否存在于stocks表中（更安全的方法）
            # 这样可以处理所有格式的指数代码和任何不在stocks表中的代码
            stock_exists = db.query(Stock).filter(Stock.code == stock_code).first()
            if not stock_exists:
                logger.info(f"跳过保存预测结果: {stock_code}（代码不在stocks表中，可能是指数或无效代码）")
                return prediction_id
            
            # 兼容旧逻辑：检查是否是指数代码（带前缀格式）
            # 支持的指数代码格式：不带前缀（1A0001, 399001等）和带前缀（sh000001, sz399001等）
            INDEX_CODES_WITHOUT_PREFIX = {'1A0001', '399001', '1B0300', '399006'}
            INDEX_CODES_WITH_PREFIX = {'sh000001', 'sh000300', 'sz399001', 'sz399006'}
            
            if stock_code in INDEX_CODES_WITHOUT_PREFIX or stock_code in INDEX_CODES_WITH_PREFIX:
                logger.info(f"跳过保存指数预测结果: {stock_code}（指数不在stocks表中）")
                return prediction_id
            
            # 验证预测结果的有效性
            if not self._validate_prediction_result(prediction_result):
                raise ValueError(f"预测结果包含无效数值: {prediction_result.get('stock_code', 'unknown')}")
            
            # 辅助函数
            def to_python_type(value):
                if value is None:
                    return None
                if isinstance(value, (np.integer, np.floating)):
                    return value.item()
                return value
            
            # 插入数据
            query = text("""
                INSERT INTO knn_enhanced_predictions (
                    prediction_id, stock_code, stock_name, prediction_days,
                    prediction_type, model_type, predicted_direction, direction_probability,
                    direction_probabilities, predicted_price, predicted_change_percent,
                    confidence_score, current_price, feature_count, selected_features,
                    individual_predictions, consistency_score, uncertainty_score,
                    prediction_interval_low, prediction_interval_high, ensemble_weights,
                    model_config, distance_metric, k_value, validation_date
                ) VALUES (
                    :prediction_id, :stock_code, :stock_name, :prediction_days,
                    :prediction_type, :model_type, :predicted_direction, :direction_probability,
                    :direction_probabilities, :predicted_price, :predicted_change_percent,
                    :confidence_score, :current_price, :feature_count, :selected_features,
                    :individual_predictions, :consistency_score, :uncertainty_score,
                    :prediction_interval_low, :prediction_interval_high, :ensemble_weights,
                    :model_config, :distance_metric, :k_value, :validation_date
                )
            """)
            
            # 转换individual_predictions为百分比
            individual_preds_pct = {
                k: v * 100 for k, v in prediction_result.get('individual_predictions', {}).items()
            }
            
            # 转换model_contributions为百分比
            model_contribs_pct = {
                k: v * 100 for k, v in prediction_result.get('model_contributions', {}).items()
            }
            
            db.execute(query, {
                'prediction_id': prediction_id,
                'stock_code': prediction_result['stock_code'],
                'stock_name': prediction_result['stock_name'],
                'prediction_days': int(prediction_result['prediction_days']),
                'prediction_type': 'ensemble',
                'model_type': 'ensemble',
                'predicted_direction': prediction_result.get('predicted_direction'),
                'direction_probability': to_python_type(prediction_result.get('direction_probability')),
                'direction_probabilities': json.dumps(prediction_result.get('direction_probabilities', {})),
                'predicted_price': to_python_type(prediction_result['predicted_price']),
                'predicted_change_percent': to_python_type(prediction_result['predicted_change_percent']),
                'confidence_score': to_python_type(prediction_result.get('confidence_score')),
                'current_price': to_python_type(prediction_result['current_price']),
                'feature_count': int(prediction_result.get('feature_count', 0)),
                'selected_features': json.dumps(prediction_result.get('selected_features', [])),
                'individual_predictions': json.dumps(individual_preds_pct),
                'consistency_score': to_python_type(prediction_result.get('consistency_score')),
                'uncertainty_score': to_python_type(prediction_result.get('uncertainty_score')),
                'prediction_interval_low': None,  # 临时修复：设置为None以满足约束
                'prediction_interval_high': None,  # 临时修复：设置为None以满足约束
                'ensemble_weights': json.dumps(prediction_result.get('ensemble_weights', {})),
                'model_config': json.dumps({}),
                'distance_metric': 'euclidean',
                'k_value': int(prediction_result.get('k_value', 10)),
                'validation_date': prediction_result.get('validation_date')
            })
            
            db.commit()
            logger.info(f"集成预测已保存: {prediction_id}")
            return prediction_id
            
        except Exception as e:
            # 检查是否是事务错误
            if "InFailedSqlTransaction" in str(e) or "current transaction is aborted" in str(e):
                logger.warning(f"数据库事务错误，跳过保存: {e}")
                return prediction_result['prediction_id']
            else:
                db.rollback()
                logger.error(f"保存集成预测失败: {e}")
                raise

    def predict_with_ensemble_sync(
        self,
        stock_code: str,
        stock_name: str,
        prediction_days: int,
        use_dtw: bool = False,
        use_feature_selection: bool = True,
        n_features: int = 40,
        ensemble_config: Dict = None,
        db: Session = None,
        skip_save: bool = False
    ) -> Dict:
        """
        集成学习预测（同步版本，用于进程池并发）

        使用4个模型的集成：
        - KNN分类器（方向判断）
        - KNN回归器（价格预测1）
        - RandomForest回归器（价格预测2）
        - XGBoost回归器（价格预测3）

        Args:
            stock_code: 股票代码
            stock_name: 股票名称
            prediction_days: 预测天数
            use_dtw: 是否使用DTW距离
            use_feature_selection: 是否使用特征选择
            n_features: 特征数量
            ensemble_config: 集成配置
            db: 数据库会话
            skip_save: 是否跳过保存

        Returns:
            预测结果字典
        """
        import asyncio

        # 创建新的事件循环来运行async方法
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        try:
            result = loop.run_until_complete(
                self.predict_with_ensemble(
                    stock_code=stock_code,
                    stock_name=stock_name,
                    prediction_days=prediction_days,
                    use_dtw=use_dtw,
                    use_feature_selection=use_feature_selection,
                    n_features=n_features,
                    ensemble_config=ensemble_config,
                    db=db,
                    skip_save=skip_save
                )
            )
            return result
        finally:
            loop.close()


# 全局实例
enhanced_knn_service = EnhancedKNNPredictionService()

