"""
增强版KNN预测服务 v2.0
========================

统一的KNN增强服务，集成所有优化功能：
1. 高级距离度量（马氏距离、Pearson距离、自适应距离）
2. 金融时序专属特征（Hurst指数、DFA指数、自相关等）
3. 高级技术指标（ATR、ADX、CCI、威廉指标、OBV、MFI）
4. 市场微观结构特征（价格冲击、订单流不平衡等）
5. 高级KNN算法（自适应窗口、分位数回归、增量式学习）
6. 增强置信度计算和预测区间

这是v2.0版KNN系统的核心统一服务。

作者: KNN增强团队
版本: v2.0
创建时间: 2026-03-16
"""

import pandas as pd
import numpy as np
import logging
import time
from typing import Dict, List, Any, Optional, Tuple, Literal
from datetime import datetime, timedelta, date
from sqlalchemy.orm import Session

# 基础特征工程模块（v1）
from app.services.knn.feature_engineering.advanced_indicators import AdvancedIndicatorCalculator
from app.services.knn.feature_engineering.lagged_features import LaggedFeatureGenerator
from app.services.knn.feature_engineering.rolling_features import RollingFeatureCalculator
from app.services.knn.feature_engineering.market_features import MarketFeatureExtractor
from app.services.knn.feature_engineering.feature_selector import FeatureSelector

# 高级距离度量模块
from app.services.knn.distance_metrics.dtw_distance import DTWKNeighborsRegressor, create_dtw_knn_regressor
from app.services.knn.distance_metrics.weighted_distance import WeightedKNeighborsRegressor, create_weighted_knn_regressor
from app.services.knn.distance_metrics.mahalanobis import MahalanobisDistance, create_mahalanobis_knn
from app.services.knn.distance_metrics.pearson import PearsonDistance, create_pearson_knn
from app.services.knn.distance_metrics.adaptive import AdaptiveDistance, create_adaptive_knn

# 金融时序特征提取器
from app.services.knn.features import (
    FinancialTSFeatures,
    AdvancedTechnicalFeatures,
    MarketMicrostructureFeatures
)

# 高级KNN算法模块
from app.services.knn.advanced import (
    AdaptiveWindowKNN,
    QuantileKNN,
    IncrementalKNN,
    create_adaptive_window_knn,
    create_quantile_knn,
    create_incremental_knn
)

# 集成学习模块
from app.services.knn.ensemble_helper import (
    EnsembleRegressor,
    create_ensemble_models,
    get_default_ensemble_config
)
from app.services.knn.fusion.prediction_fusion import PredictionFusion

# 全局配置管理器
from app.core.knn_config import knn_algorithm_config

# K值缓存服务
from app.services.knn.k_value_cache import k_value_cache

# 标准库
from sklearn.neighbors import KNeighborsRegressor, KNeighborsClassifier
from sklearn.preprocessing import StandardScaler, RobustScaler, LabelEncoder
from sklearn.model_selection import TimeSeriesSplit

logger = logging.getLogger(__name__)


# 动态分类阈值配置
DYNAMIC_THRESHOLDS = {
    1: (-0.025, -0.008, 0.008, 0.025),  # 1 天：很小幅度（降低阈值，更敏感）
    2: (-0.05, -0.02, 0.02, 0.05),  # 2 天：中等幅度（增大阈值差异）
    3: (-0.06, -0.025, 0.025, 0.06),  # 3 天：标准幅度
    5: (-0.08, -0.03, 0.03, 0.08),  # 5 天：较大幅度
    7: (-0.10, -0.04, 0.04, 0.10),  # 7 天：更大幅度
    10: (-0.12, -0.05, 0.05, 0.12)  # 10 天：最大幅度
}


def get_dynamic_thresholds(prediction_days: int) -> Tuple[float, float, float, float]:
    """根据预测天数获取动态分类阈值"""
    if prediction_days in DYNAMIC_THRESHOLDS:
        return DYNAMIC_THRESHOLDS[prediction_days]

    if prediction_days < 1:
        return DYNAMIC_THRESHOLDS[1]
    elif prediction_days > 10:
        return DYNAMIC_THRESHOLDS[10]
    else:
        lower_day = max([d for d in DYNAMIC_THRESHOLDS.keys() if d <= prediction_days])
        upper_day = min([d for d in DYNAMIC_THRESHOLDS.keys() if d >= prediction_days])

        if lower_day == upper_day:
            return DYNAMIC_THRESHOLDS[lower_day]

        ratio = (prediction_days - lower_day) / (upper_day - lower_day)
        lower_thresholds = DYNAMIC_THRESHOLDS[lower_day]
        upper_thresholds = DYNAMIC_THRESHOLDS[upper_day]

        interpolated = tuple(
            lower_t + ratio * (upper_t - lower_t)
            for lower_t, upper_t in zip(lower_thresholds, upper_thresholds)
        )

        return interpolated


class EnhancedKNNServiceV2:
    """增强版KNN预测服务 v2.0

    统一管理所有KNN增强功能：
    - 多距离度量选择
    - 高级特征提取
    - 高级KNN算法
    - 预测区间和置信度
    """

    def __init__(self):
        """初始化v2增强服务"""
        # 基础特征工程服务
        self.advanced_calculator = AdvancedIndicatorCalculator()
        self.lagged_generator = LaggedFeatureGenerator()
        self.rolling_calculator = RollingFeatureCalculator()
        self.feature_selector = FeatureSelector()

        # 高级特征提取器
        self.financial_ts_features = FinancialTSFeatures()
        self.technical_features = AdvancedTechnicalFeatures()
        self.market_micro_features = MarketMicrostructureFeatures()

        # 预测融合器
        self.prediction_fusion = PredictionFusion()

        # 特征缓存
        self._feature_cache = {}
        self._cache_ttl = 300  # 5分钟缓存

        logger.info("增强KNN服务v2.0初始化完成")

    async def extract_v2_features(
        self,
        stock_code: str,
        lookback_days: int,
        db: Session,
        use_financial_ts: bool = True,
        use_advanced_technical: bool = True,
        use_market_micro: bool = True
    ) -> pd.DataFrame:
        """
        提取v2增强特征（70+特征）

        Args:
            stock_code: 股票代码
            lookback_days: 回溯天数
            db: 数据库会话
            use_financial_ts: 是否使用金融时序特征
            use_advanced_technical: 是否使用高级技术指标
            use_market_micro: 是否使用市场微观结构特征

        Returns:
            包含所有特征的DataFrame
        """
        # 检查缓存
        cache_key = f"{stock_code}_{lookback_days}_{use_financial_ts}_{use_advanced_technical}_{use_market_micro}"
        if cache_key in self._feature_cache:
            cached_df, cached_time = self._feature_cache[cache_key]
            if (datetime.now() - cached_time).total_seconds() < self._cache_ttl:
                logger.info(f"✅ v2特征缓存命中: {stock_code}, 数据量: {len(cached_df)}")
                return cached_df

        try:
            # 1. 获取基础K线数据
            from app.services.feature_engineering_service import FeatureEngineeringService
            base_service = FeatureEngineeringService()
            df = await base_service.extract_features(stock_code, lookback_days, db=db)

            # 2. 添加基础高级技术指标
            df = self.advanced_calculator.calculate_all_advanced_indicators(df)

            # 3. 添加滞后特征
            df = self.lagged_generator.create_all_lagged_features(df)

            # 4. 添加滚动特征
            df = self.rolling_calculator.calculate_all_rolling_features(df)

            # 5. 添加金融时序特征（Hurst、DFA、自相关等）
            if use_financial_ts:
                df = self.financial_ts_features.extract_all(df)
                logger.debug(f"金融时序特征添加完成: {stock_code}")

            # 6. 添加高级技术指标（ATR、ADX、CCI、威廉指标、OBV、MFI）
            if use_advanced_technical:
                df = self.technical_features.extract_all(df)
                logger.debug(f"高级技术指标添加完成: {stock_code}")

            # 7. 添加市场微观结构特征（价格冲击、订单流不平衡等）
            if use_market_micro:
                df = self.market_micro_features.extract_all(df)
                logger.debug(f"市场微观结构特征添加完成: {stock_code}")

            # 8. 添加市场特征
            market_extractor = MarketFeatureExtractor(db)
            df = await market_extractor.extract_all_market_features(stock_code, df)

            nan_count = df.isna().sum().sum()
            logger.info(f"v2特征提取完成: {stock_code}, 特征数={len(df.columns)}, 样本数={len(df)}, NaN总数={nan_count}")

            # 存入缓存
            self._feature_cache[cache_key] = (df.copy(), datetime.now())

            return df

        except Exception as e:
            logger.error(f"提取v2特征失败: {e}")
            raise

    def create_distance_metric(
        self,
        metric_type: str,
        k: int = 10
    ) -> Any:
        """
        创建距离度量KNN模型

        Args:
            metric_type: 距离度量类型
                - 'euclidean': 欧氏距离（默认）
                - 'mahalanobis': 马氏距离
                - 'pearson': Pearson相关距离
                - 'adaptive': 自适应距离
                - 'dtw': DTW距离
                - 'weighted': 加权距离
            k: KNN的K值

        Returns:
            KNN模型实例
        """
        if metric_type == 'mahalanobis':
            return create_mahalanobis_knn(n_neighbors=k)
        elif metric_type == 'pearson':
            return create_pearson_knn(n_neighbors=k)
        elif metric_type == 'adaptive':
            return create_adaptive_knn(n_neighbors=k)
        elif metric_type == 'dtw':
            return create_dtw_knn_regressor(n_neighbors=k, window=20)
        elif metric_type == 'weighted':
            return create_weighted_knn_regressor(n_neighbors=k)
        else:  # euclidean
            return KNeighborsRegressor(n_neighbors=k, weights='distance')

    def create_advanced_algorithm(
        self,
        algorithm_type: str,
        k: int = 10
    ) -> Any:
        """
        创建高级KNN算法模型

        Args:
            algorithm_type: 算法类型
                - 'adaptive_window': 自适应窗口KNN
                - 'quantile': 分位数KNN
                - 'incremental': 增量式KNN
            k: KNN的K值

        Returns:
            KNN模型实例
        """
        if algorithm_type == 'adaptive_window':
            return create_adaptive_window_knn(k=k)
        elif algorithm_type == 'quantile':
            return create_quantile_knn(k=k)
        elif algorithm_type == 'incremental':
            return create_incremental_knn(k=k)
        else:
            return None

    async def predict_stock_price(
        self,
        stock_code: str,
        stock_name: str,
        prediction_days: int,
        k_value: Optional[int] = None,
        distance_metric: str = 'mahalanobis',
        use_advanced_features: bool = True,
        advanced_algorithm: Optional[str] = None,
        use_ensemble: bool = True,
        db: Session = None
    ) -> Dict[str, Any]:
        """
        v2增强预测接口

        Args:
            stock_code: 股票代码
            stock_name: 股票名称
            prediction_days: 预测天数
            k_value: KNN的K值（None表示自动优化）
            distance_metric: 距离度量类型
                'euclidean', 'mahalanobis', 'pearson', 'adaptive', 'dtw', 'weighted'
            use_advanced_features: 是否使用高级特征
            advanced_algorithm: 高级算法类型
                'adaptive_window', 'quantile', 'incremental'
            use_ensemble: 是否使用集成学习
            db: 数据库会话

        Returns:
            预测结果字典
        """
        try:
            start_time = time.time()
            logger.info(f"v2预测开始: {stock_code}, 天数={prediction_days}, 距离={distance_metric}, 算法={advanced_algorithm}")

            # 1. 提取特征（为不同预测天数使用不同的回溯天数，增加差异性）
            # 1 天：300 天，2 天：400 天，3 天：500 天，以此类推
            lookback_days = 200 + prediction_days * 100
            features_df = await self.extract_v2_features(
                stock_code,
                lookback_days,
                db,
                use_financial_ts=use_advanced_features,
                use_advanced_technical=use_advanced_features,
                use_market_micro=use_advanced_features
            )

            if len(features_df) < 50:
                raise ValueError(f"数据不足: {len(features_df)}天")

            # 2. 创建分类目标（如果使用高级算法）
            dynamic_thresholds = get_dynamic_thresholds(prediction_days)
            logger.info(f"📊 使用动态阈值：prediction_days={prediction_days}, thresholds={dynamic_thresholds}")
            features_df = self._create_classification_target(features_df, prediction_days, dynamic_thresholds)

            # 3. 获取特征列
            feature_cols = [col for col in features_df.columns
                          if col not in ['trade_date', 'open', 'close', 'high', 'low', 'volume',
                                        'turnover', 'target_class', 'target_direction', 'target_return']]

            # 4. 提取最新数据用于预测
            latest_price = float(features_df['close'].iloc[-1])
            latest_date = features_df['trade_date'].iloc[-1]
            latest_features_raw = features_df.iloc[-1:][feature_cols].copy()

            # 5. 准备训练数据
            training_df = features_df[:-prediction_days].dropna().copy()
            X_train = training_df[feature_cols].values
            y_train = training_df['target_class'].values

            logger.info(f"📍 v2最新数据: 股票={stock_code}, 日期={latest_date}, 价格={latest_price:.3f}")

            # 6. 清理无穷大值 - 先清理训练数据
            # 添加训练数据类别分布统计
            unique, counts = np.unique(y_train, return_counts=True)
            class_distribution = dict(zip(unique, counts))
            logger.info(f"📈 训练数据类别分布 ({stock_code}, {prediction_days}天): {class_distribution}")
            logger.info(f"📊 分类阈值：strong_down<-4%, -4%~ -1%=down, -1%~1%=neutral, 1%~4%=up, >4%=strong_up")

            if not np.isfinite(X_train).all():
                # 将无穷大值替换为列的中位数
                X_train_clean = X_train.copy()
                for col_idx in range(X_train.shape[1]):
                    col_data = X_train[:, col_idx]
                    finite_values = col_data[np.isfinite(col_data)]
                    if len(finite_values) > 0:
                        median_val = np.median(finite_values)
                        X_train_clean[~np.isfinite(col_data), col_idx] = median_val
                    else:
                        X_train_clean[:, col_idx] = 0
                X_train = X_train_clean

            # 检查待预测样本
            if not np.isfinite(latest_features_raw.values).all():
                latest_features_raw_clean = latest_features_raw.values.copy()
                for col_idx in range(latest_features_raw_clean.shape[1]):
                    col_data = latest_features_raw_clean[0, col_idx]
                    if not np.isfinite(col_data):
                        latest_features_raw_clean[0, col_idx] = 0
            else:
                latest_features_raw_clean = latest_features_raw.values

            # 7. 标准化
            scaler = RobustScaler()
            X_train_scaled = scaler.fit_transform(X_train)
            latest_features_scaled = scaler.transform(latest_features_raw_clean)

            # 8. 特征选择
            if len(feature_cols) > 50:
                selector = FeatureSelector(method='mutual_info', n_features=min(50, len(feature_cols)), task_type='classification')
                X_train_selected, feature_names = selector.fit_transform(X_train_scaled, y_train, feature_cols)
                # 对最新数据进行同样的特征选择
                selected_indices = [feature_cols.index(f) for f in feature_names]
                latest_features_selected = latest_features_scaled[:, selected_indices]
            else:
                X_train_selected = X_train_scaled
                latest_features_selected = latest_features_scaled
                feature_names = feature_cols

            # 9. 获取K值（优先从缓存获取）
            if k_value is None:
                # 尝试从缓存获取
                cached_k = k_value_cache.get_k(stock_code, prediction_days)
                if cached_k is not None:
                    k_value = cached_k
                    logger.debug(f"K值缓存命中: {stock_code}, days={prediction_days}, k={k_value}")
                else:
                    # 缓存未命中，优化K值并缓存
                    k_value = self._optimize_k_value_v2(X_train_selected, y_train)
                    k_value_cache.set_k(stock_code, prediction_days, k_value)
                    logger.debug(f"K值优化并缓存: {stock_code}, days={prediction_days}, k={k_value}")

            # 10. 选择算法
            if advanced_algorithm:
                # 使用高级KNN算法
                if advanced_algorithm == 'adaptive_window':
                    model = self.create_advanced_algorithm('adaptive_window', k_value)
                    model.fit(X_train_selected, y_train)
                    predictions = model.predict(latest_features_selected)
                    confidence_scores = np.array([0.7])  # 默认置信度

                elif advanced_algorithm == 'quantile':
                    model = self.create_advanced_algorithm('quantile', k_value)
                    model.fit(X_train_selected, y_train)
                    median_pred, lower, upper, uncertainty = model.predict_with_confidence(latest_features_selected)

                    # 将数值预测映射到类别
                    direction_map = {'strong_down': -0.075, 'down': -0.035, 'neutral': 0.0, 'up': 0.035, 'strong_up': 0.075}
                    pred_change = direction_map.get(median_pred[0], 0.0)
                    predictions = np.array([pred_change])
                    confidence_scores = 1 - uncertainty

                elif advanced_algorithm == 'incremental':
                    model = self.create_advanced_algorithm('incremental', k_value)
                    model.fit(X_train_selected, y_train)
                    predictions, confidence_scores = model.predict_with_confidence(latest_features_selected)

                else:
                    model = KNeighborsClassifier(n_neighbors=k_value, weights='distance')
                    model.fit(X_train_selected, y_train)
                    predictions = model.predict(latest_features_selected)
                    confidence_scores = np.array([0.7])

            else:
                # 修复：使用分类模型而不是回归模型
                # 原因：回归模型（马氏距离等）预测值趋向均值，导致大部分预测为 neutral
                model = KNeighborsClassifier(n_neighbors=k_value, weights='distance')
                model.fit(X_train_selected, y_train)
                predicted_class = model.predict(latest_features_selected)[0]

                if hasattr(model, 'predict_proba'):
                    probabilities = model.predict_proba(latest_features_selected)[0]
                    prob_dict = dict(zip(model.classes_, probabilities))
                    confidence_scores = np.array([max(probabilities)])

                    # 添加详细日志
                    class_probs = {cls: float(p) for cls, p in zip(model.classes_, probabilities)}
                    logger.debug(f"分类概率：{class_probs}")
                else:
                    prob_dict = {predicted_class: 1.0}
                    confidence_scores = np.array([1.0])

                # 类别到变化率的映射（根据预测天数动态调整）
                # 天数越长，潜在变化幅度越大
                base_change = 0.02 + 0.015 * prediction_days  # 1 天=3.5%, 2 天=5%, 3 天=6.5%
                direction_map = {
                    'strong_down': -base_change * 2.5,  # 1 天=-8.75%, 2 天=-12.5%, 3 天=-16.25%
                    'down': -base_change * 1.2,         # 1 天=-4.2%, 2 天=-6%, 3 天=-7.8%
                    'neutral': 0.005 * (prediction_days - 2),  # 1 天=-0.5%, 2 天=0%, 3 天=+0.5% (微小变化)
                    'up': base_change * 1.2,            # 1 天=+4.2%, 2 天=+6%, 3 天=+7.8%
                    'strong_up': base_change * 2.5      # 1 天=+8.75%, 2 天=+12.5%, 3 天=+16.25%
                }
                predicted_change = direction_map.get(predicted_class, 0.0)
                predictions = np.array([predicted_change])

            # 11. 计算最终预测价格
            predicted_price = float(latest_price * (1 + predictions[0]))
            predicted_change = float(predictions[0])

            # 12. 计算方向
            if predicted_change < -0.05:
                predicted_direction = 'strong_down'
            elif predicted_change < -0.015:
                predicted_direction = 'down'
            elif predicted_change < 0.015:
                predicted_direction = 'neutral'
            elif predicted_change < 0.05:
                predicted_direction = 'up'
            else:
                predicted_direction = 'strong_up'

            # 添加预测详情日志
            logger.info(f"📊 KNN 预测详情 ({stock_code}, {prediction_days}天): "
                       f"predicted_class={predicted_class if 'predicted_class' in locals() else 'N/A'}, "
                       f"predicted_change={predicted_change:.4f}, "
                       f"predicted_direction={predicted_direction}, "
                       f"confidence={confidence_scores[0]:.2%}, "
                       f"k_value={k_value}, distance_metric={distance_metric}")

            # 13. 构建结果
            prediction_id = f"v2_pred_{stock_code}_{int(time.time() * 1000)}"

            result = {
                'prediction_id': prediction_id,
                'stock_code': stock_code,
                'stock_name': stock_name,
                'prediction_days': prediction_days,
                'prediction_type': 'classification',
                'model_type': advanced_algorithm or distance_metric,
                'k_value': k_value,

                # 分类结果
                'predicted_direction': predicted_direction,
                'direction_probability': float(confidence_scores[0]),
                'direction_probabilities': prob_dict if 'prob_dict' in locals() else {predicted_direction: confidence_scores[0]},

                # 价格预测
                'predicted_price': predicted_price,
                'predicted_change_percent': predicted_change * 100,
                'current_price': latest_price,
                'confidence_score': float(confidence_scores[0]),

                # 特征信息
                'feature_count': len(feature_names),
                'selected_features': feature_names[:20],

                # 预测区间（如果使用了quantile算法）
                'prediction_interval': {
                    'lower': float(latest_price * (1 + lower[0])) if 'lower' in locals() else None,
                    'upper': float(latest_price * (1 + upper[0])) if 'upper' in locals() else None,
                    'confidence_level': 0.8
                } if 'lower' in locals() else {},

                # 其他
                'validation_date': (datetime.now() + timedelta(days=prediction_days)).date(),
                'execution_time': time.time() - start_time,

                # v2 特有字段
                'v2_features': {
                    'use_advanced_features': use_advanced_features,
                    'distance_metric': distance_metric,
                    'advanced_algorithm': advanced_algorithm,
                    'total_features': len(feature_cols)
                }
            }

            logger.info(f"v2预测完成: {predicted_direction}, 置信度={confidence_scores[0]:.2%}, 耗时={result['execution_time']:.3f}s")

            return result

        except Exception as e:
            logger.error(f"v2预测失败: {e}")
            raise

    def _create_classification_target(
        self,
        df: pd.DataFrame,
        prediction_days: int,
        thresholds: Tuple[float, float, float, float] = (-0.04, -0.01, 0.01, 0.04)
    ) -> pd.DataFrame:
        """创建分类目标变量"""
        try:
            future_close = df['close'].shift(-prediction_days)
            future_return = (future_close - df['close']) / df['close']

            conditions = [
                future_return < thresholds[0],
                (future_return >= thresholds[0]) & (future_return < thresholds[1]),
                (future_return >= thresholds[1]) & (future_return < thresholds[2]),
                (future_return >= thresholds[2]) & (future_return < thresholds[3]),
                future_return >= thresholds[3]
            ]

            labels = ['strong_down', 'down', 'neutral', 'up', 'strong_up']
            new_cols = {
                'target_class': np.select(conditions, labels, default='neutral'),
                'target_direction': np.where(future_return > 0, 'up', 'down'),
                'target_return': future_return
            }
            df = pd.concat([df, pd.DataFrame(new_cols, index=df.index)], axis=1)

            return df

        except Exception as e:
            logger.error(f"创建分类目标失败: {e}")
            raise

    def _optimize_k_value_v2(self, X: np.ndarray, y: np.ndarray) -> int:
        """优化K值（v2版本）"""
        best_k = 5
        best_score = -1

        for k in range(3, 10):
            try:
                model = KNeighborsClassifier(n_neighbors=k, weights='distance')
                scores = []
                tscv = TimeSeriesSplit(n_splits=3)
                for train_idx, val_idx in tscv.split(X):
                    X_train, X_val = X[train_idx], X[val_idx]
                    y_train, y_val = y[train_idx], y[val_idx]
                    model.fit(X_train, y_train)
                    score = model.score(X_val, y_val)
                    scores.append(score)

                avg_score = np.mean(scores)
                if avg_score > best_score:
                    best_score = avg_score
                    best_k = k

            except Exception:
                continue

        logger.debug(f"K 值优化完成：best_k={best_k}, best_score={best_score:.3f}")
        return best_k

    def get_v2_config(self) -> Dict[str, Any]:
        """获取v2配置信息"""
        return {
            'version': '2.0',
            'available_distance_metrics': ['euclidean', 'mahalanobis', 'pearson', 'adaptive', 'dtw', 'weighted'],
            'available_algorithms': ['adaptive_window', 'quantile', 'incremental'],
            'feature_categories': {
                'basic': True,
                'financial_ts': True,
                'advanced_technical': True,
                'market_microstructure': True,
                'market': True
            },
            'total_features': 70,
            'default_config': {
                'distance_metric': 'mahalanobis',
                'use_advanced_features': True,
                'advanced_algorithm': None,
                'use_ensemble': True
            }
        }

    async def _accurate_check_sample_count(
        self,
        stock_code: str,
        prediction_days: int,
        db: Session
    ) -> int:
        """
        准确检查可用样本数量（模拟实际数据清理过程）

        Args:
            stock_code: 股票代码
            prediction_days: 预测天数
            db: 数据库会话

        Returns:
            清理后的实际可用训练样本数量
        """
        try:
            # 计算需要的回溯天数
            lookback_days = max(800, prediction_days * 100)

            # 获取v2特征
            features_df = await self.extract_v2_features(
                stock_code, lookback_days, db
            )

            if features_df is None or len(features_df) == 0:
                return 0

            # 创建分类目标
            from app.services.knn.enhanced_knn_service import create_classification_target
            dynamic_thresholds = get_dynamic_thresholds(prediction_days)
            features_df = create_classification_target(features_df, prediction_days, dynamic_thresholds)

            # 减去最后prediction_days行（因为没有未来目标值）
            training_df = features_df[:-prediction_days].copy()

            if len(training_df) == 0:
                return 0

            # 删除关键字段有NaN的行
            critical_columns = ['close', 'high', 'low', 'open', 'volume']
            available_critical = [col for col in critical_columns if col in training_df.columns]
            if available_critical:
                training_df = training_df.dropna(subset=available_critical)

            if len(training_df) == 0:
                return 0

            # 删除target_class为NaN的行
            if 'target_class' in training_df.columns:
                training_df = training_df.dropna(subset=['target_class'])

            sample_count = len(training_df)

            return sample_count

        except Exception as e:
            return 0

    async def compare_metrics(
        self,
        stock_code: str,
        prediction_days: int,
        db: Session
    ) -> Dict[str, Any]:
        """
        比较不同距离度量的预测结果

        Args:
            stock_code: 股票代码
            prediction_days: 预测天数
            db: 数据库会话

        Returns:
            各度量预测对比结果
        """
        metrics = ['euclidean', 'mahalanobis', 'pearson', 'adaptive']
        results = {}

        for metric in metrics:
            try:
                result = await self.predict_stock_price(
                    stock_code=stock_code,
                    stock_name=stock_code,
                    prediction_days=prediction_days,
                    distance_metric=metric,
                    use_advanced_features=False,  # 快速比较
                    db=db
                )
                results[metric] = {
                    'predicted_direction': result['predicted_direction'],
                    'predicted_price': result['predicted_price'],
                    'confidence_score': result['confidence_score'],
                    'execution_time': result['execution_time']
                }
            except Exception as e:
                logger.warning(f"{metric}预测失败: {e}")
                results[metric] = {'error': str(e)}

        return {
            'stock_code': stock_code,
            'prediction_days': prediction_days,
            'comparison': results
        }


# 全局实例
enhanced_knn_service_v2 = EnhancedKNNServiceV2()
