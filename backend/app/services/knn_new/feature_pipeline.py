"""
特征处理管道模块
================

提供流式特征处理管道：
- 特征计算流水线
- 增量特征更新
- 中间结果缓存
- 特征选择与降维

作者：KNN 重构团队
版本：v3.0.0
创建时间：2026-04-02
"""

import numpy as np
import pandas as pd
import logging
import time
import hashlib
from typing import Dict, Any, Optional, List, Tuple, Set
from dataclasses import dataclass, field
from datetime import datetime
import threading

from .features.core_features import CoreFeatureCalculator, FeatureSet
from .features.feature_cache import FeatureCache, FeatureKey
from .features.attention_features import (
    AttentionFeatureProcessor,
    AttentionConfig,
    apply_attention_weighting,
)
from .features.regime_features import (
    RegimeFeatureProcessor,
    RegimeFeatureCalculator,
    calculate_regime_features,
)
from .features.multi_period_features import (
    MultiPeriodFeatureProcessor,
    MultiPeriodFeatureCalculator,
    calculate_multi_period_features,
)
from .config.default_config import FeatureConfig as _FeatureConfig, DistanceMetric

logger = logging.getLogger(__name__)

# 重新导出 FeatureConfig，使 from feature_pipeline import FeatureConfig 可用
FeatureConfig = _FeatureConfig


@dataclass
class FeatureStats:
    """特征统计信息"""
    total_calculations: int = 0
    cache_hits: int = 0
    cache_misses: int = 0
    incremental_updates: int = 0
    last_calculation_time: float = 0.0
    avg_calculation_time: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        total = max(1, self.cache_hits + self.cache_misses)
        return {
            "total_calculations": self.total_calculations,
            "cache_hits": self.cache_hits,
            "cache_misses": self.cache_misses,
            "cache_hit_rate": self.cache_hits / total,
            "incremental_updates": self.incremental_updates,
            "last_calculation_time_ms": self.last_calculation_time * 1000,
            "avg_calculation_time_ms": self.avg_calculation_time * 1000,
        }


@dataclass
class PipelineStage:
    """管道阶段"""
    name: str
    func: callable
    enabled: bool = True
    execution_time: float = 0.0


@dataclass
class FeaturePipelineConfig:
    """特征管道配置（兼容旧版）"""
    use_cache: bool = True
    cache_ttl: int = 1800  # 30 分钟
    feature_selection_method: str = "variance_correlation"
    max_features: int = 40


class FeaturePipeline:
    """特征处理管道 - 流式处理

    设计目标:
    - 流式处理：支持逐行增量计算
    - 缓存优化：中间结果缓存，避免重复计算
    - 可配置：灵活的配置选项
    - 可观测：详细的统计信息
    """

    def __init__(
        self,
        config: Optional[FeatureConfig] = None,
        pipeline_config: Optional[FeaturePipelineConfig] = None
    ):
        """
        初始化特征管道

        Args:
            config: 特征配置
            pipeline_config: 管道配置
        """
        self.config = config or FeatureConfig()
        self.pipeline_config = pipeline_config or FeaturePipelineConfig()
        self._calculator = CoreFeatureCalculator()
        self._cache = FeatureCache(
            max_size=1000,
            default_ttl=self.config.cache_ttl_seconds if self.config.cache_enabled else 1800
        )
        self._lock = threading.RLock()

        # 统计信息
        self._stats = FeatureStats()
        self._calculation_times: List[float] = []

        # PCA 模型（如启用）
        self._pca_model = None
        self._pca_fitted = False

        # 特征选择索引
        self._selected_feature_indices: Optional[np.ndarray] = None

        # 管道阶段
        self._stages: List[PipelineStage] = []
        self._setup_pipeline()

        # 新增特征模块处理器
        self._attention_processor: Optional[AttentionFeatureProcessor] = None
        self._regime_processor: Optional[RegimeFeatureProcessor] = None
        self._multi_period_processor: Optional[MultiPeriodFeatureProcessor] = None
        self._init_feature_modules()

        logger.debug("FeaturePipeline 初始化完成")

    def _setup_pipeline(self):
        """设置管道阶段"""
        # 核心特征计算通过 _calculator.calculate_all 实现
        # 不在_stages 中单独注册
        if self.config.use_feature_selection:
            self._stages.append(PipelineStage(
                name="feature_selection",
                func=self._select_features,
                enabled=True,
            ))

        if self.config.use_pca:
            self._stages.append(PipelineStage(
                name="pca_reduction",
                func=self._apply_pca,
                enabled=True,
            ))

    def _init_feature_modules(self):
        """初始化新增特征模块"""
        # 注意力特征处理器
        if self.config.use_attention:
            attention_config = AttentionConfig(
                input_dim=self.config.n_features,
                hidden_dim=self.config.attention_hidden_dim,
                dropout=self.config.attention_dropout,
                use_batch_norm=self.config.attention_use_batch_norm,
            )
            self._attention_processor = AttentionFeatureProcessor(attention_config)
            logger.debug("注意力特征处理器已初始化")

        # 市场状态特征处理器
        if self.config.use_regime:
            self._regime_processor = RegimeFeatureProcessor()
            logger.debug("市场状态特征处理器已初始化")

        # 多周期特征处理器
        if self.config.use_multi_period:
            self._multi_period_processor = MultiPeriodFeatureProcessor(
                cache_ttl=self.config.multi_period_cache_ttl
            )
            logger.debug("多周期特征处理器已初始化")

    def transform(
        self,
        df: pd.DataFrame,
        stock_code: str = "",
        skip_cache: bool = False
    ) -> Tuple[np.ndarray, List[str]]:
        """
        转换数据为特征矩阵

        Args:
            df: 原始交易数据 DataFrame
            stock_code: 股票代码（用于缓存）
            skip_cache: 是否跳过缓存

        Returns:
            (features, feature_names) 元组
            - features: (n_samples, n_features) 数组
            - feature_names: 特征名称列表
        """
        start_time = time.time()

        try:
            # 检查缓存
            cache_key = self._build_cache_key(stock_code, df)

            if not skip_cache and self.config.cache_enabled:
                cached = self._cache.get(cache_key)
                if cached is not None:
                    self._stats.cache_hits += 1
                    logger.debug(f"特征缓存命中：{stock_code}")
                    return cached["features"], cached["names"]

            self._stats.cache_misses += 1

            # 验证输入
            if not self._calculator.validate_input(df):
                raise ValueError("输入数据验证失败")

            # 计算核心特征
            feature_set = self._calculator.calculate_all(
                df,
                include_all=self.config.use_feature_interaction,
                fill_nan=True,
                fill_method=self.config.feature_fill_method
            )

            # 转换为 DataFrame
            feature_df = feature_set.to_dataframe()

            # 1. 市场状态特征（Regime Features）
            if self.config.use_regime and self._regime_processor:
                regime_array, regime_names = self._regime_processor.transform(df, stock_code, skip_cache)
                # 对齐行数
                min_rows = min(len(feature_df), len(regime_array))
                if min_rows > 0:
                    feature_df = feature_df.iloc[-min_rows:].reset_index(drop=True)
                    regime_df = pd.DataFrame(
                        regime_array[-min_rows:],
                        columns=regime_names
                    )
                    feature_df = pd.concat([feature_df, regime_df], axis=1)
                    logger.debug(f"市场状态特征合并完成：{feature_df.shape}")

            # 2. 多周期特征（Multi-Period Features）
            if self.config.use_multi_period and self._multi_period_processor:
                multi_period_array, multi_period_names = self._multi_period_processor.transform(
                    df, stock_code, skip_cache
                )
                # 对齐行数
                if len(feature_df) > 0 and len(multi_period_array) > 0:
                    min_rows = min(len(feature_df), len(multi_period_array))
                    feature_df = feature_df.iloc[-min_rows:].reset_index(drop=True)
                    multi_period_df = pd.DataFrame(
                        multi_period_array[-min_rows:],
                        columns=multi_period_names
                    )
                    feature_df = pd.concat([feature_df, multi_period_df], axis=1)
                    logger.debug(f"多周期特征合并完成：{feature_df.shape}")

            # 3. 特征选择
            if self.config.use_feature_selection:
                feature_df = self._select_features(feature_df)

            # 4. 特征交互（可选）
            if self.config.use_feature_interaction:
                feature_df = self._add_feature_interactions(feature_df)

            # 5. PCA 降维（可选）
            if self.config.use_pca:
                feature_df = self._apply_pca(feature_df)

            # 6. 注意力特征加权（如启用）
            if self.config.use_attention and self._attention_processor:
                feature_df = self._apply_attention_weighting(feature_df)

            # 移除 NaN
            feature_df = feature_df.dropna()

            # 转换为数组
            features = feature_df.values.astype(np.float32)
            feature_names = feature_df.columns.tolist()

            # 更新统计
            execution_time = time.time() - start_time
            self._stats.total_calculations += 1
            self._stats.last_calculation_time = execution_time
            self._calculation_times.append(execution_time)
            self._stats.avg_calculation_time = np.mean(self._calculation_times[-100:])

            # 缓存
            if self.config.cache_enabled:
                self._cache.set(
                    cache_key,
                    {"features": features, "names": feature_names},
                )

            logger.debug(f"特征转换完成：{features.shape}, 股票={stock_code}, 耗时={execution_time*1000:.2f}ms")
            return features, feature_names

        except Exception as e:
            logger.error(f"特征管道转换失败：{e}")
            raise

    def _select_features(self, df: pd.DataFrame, fit: bool = False) -> pd.DataFrame:
        """特征选择"""
        try:
            # 基于方差的选择
            if self.config.selection_method == "variance":
                variances = df.var()
                threshold = variances.quantile(0.3)  # 保留方差前 70%
                selected = variances[variances > threshold].index
                return df[selected]

            # 基于方差和相关性的混合选择
            elif self.config.selection_method == "variance_correlation":
                # 计算相关系数矩阵
                corr_matrix = df.corr().abs()

                # 找出高度相关的特征对
                upper = corr_matrix.where(
                    np.triu(np.ones(corr_matrix.shape), k=1).astype(bool)
                )

                # 标记需要删除的高度相关特征
                to_drop = [
                    column for column in upper.columns
                    if any(upper[column] > 0.9)
                ]

                if to_drop:
                    df = df.drop(columns=to_drop)

                # 按方差排序选择 Top N
                if len(df.columns) > self.config.n_features:
                    variances = df.var()
                    top_features = variances.nlargest(self.config.n_features).index
                    df = df[top_features]

                return df

            # 混合方法
            elif self.config.selection_method == "hybrid":
                # 先去除低方差特征
                variances = df.var()
                low_var_threshold = variances.quantile(0.1)
                high_var_features = variances[variances > low_var_threshold].index
                df = df[high_var_features]

                # 再去除高度相关特征
                if len(df.columns) > 1:
                    corr_matrix = df.corr().abs()
                    upper = corr_matrix.where(
                        np.triu(np.ones(corr_matrix.shape), k=1).astype(bool)
                    )
                    to_drop = [
                        column for column in upper.columns
                        if any(upper[column] > 0.85)
                    ]
                    if to_drop:
                        df = df.drop(columns=to_drop)

                return df

            return df

        except Exception as e:
            logger.error(f"特征选择失败：{e}")
            return df

    def _add_feature_interactions(self, df: pd.DataFrame, fit: bool = False) -> pd.DataFrame:
        """添加特征交互"""
        try:
            if not self.config.use_feature_interaction:
                return df

            max_features = min(
                self.config.interaction_max_features,
                len(df.columns)
            )

            # 选择方差最大的特征进行交互
            variances = df.var().nlargest(max_features)
            selected_cols = variances.index.tolist()

            interactions = []
            for i in range(len(selected_cols)):
                for j in range(i + 1, len(selected_cols)):
                    col1, col2 = selected_cols[i], selected_cols[j]
                    interaction_name = f"{col1}_x_{col2}"
                    df[interaction_name] = df[col1] * df[col2]
                    interactions.append(interaction_name)

                    # 限制交互特征数量
                    if len(interactions) >= 10:
                        return df

            return df

        except Exception as e:
            logger.error(f"特征交互失败：{e}")
            return df

    def _apply_attention_weighting(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        应用注意力特征加权

        Args:
            df: 特征 DataFrame

        Returns:
            加权后的特征 DataFrame
        """
        try:
            if not self.config.use_attention or not self._attention_processor:
                return df

            # 检查维度是否匹配
            n_features = len(df.columns)
            expected_dim = self._attention_processor.config.input_dim

            if n_features != expected_dim:
                logger.warning(
                    f"特征维度不匹配：{n_features} != {expected_dim}，跳过注意力加权"
                )
                return df

            # 使用注意力权重对特征进行加权
            weighted_df, _ = self._attention_processor.weighting.apply_attention_df(
                df, return_weights=True
            )
            return weighted_df

        except Exception as e:
            logger.warning(f"注意力加权失败，返回原始特征：{e}")
            return df

    def _apply_pca(self, df: pd.DataFrame, fit: bool = False) -> pd.DataFrame:
        """应用 PCA 降维"""
        try:
            if not self.config.use_pca:
                return df

            from sklearn.decomposition import PCA
            from sklearn.preprocessing import StandardScaler

            # 标准化
            scaler = StandardScaler()
            scaled = scaler.fit_transform(df)

            # PCA
            n_components = min(
                self.config.n_features,
                len(df.columns),
                len(df) - 1
            )

            pca = PCA(
                n_components=n_components,
                svd_solver="full"
            )
            principal = pca.fit_transform(scaled)

            # 检查解释方差
            explained_var = sum(pca.explained_variance_ratio_)
            if explained_var < self.config.pca_variance_threshold:
                logger.warning(
                    f"PCA 解释方差较低：{explained_var:.3f} < {self.config.pca_variance_threshold}"
                )

            # 创建 DataFrame
            columns = [f"PC{i+1}" for i in range(n_components)]
            return pd.DataFrame(principal, columns=columns)

        except Exception as e:
            logger.error(f"PCA 失败：{e}")
            return df

    def get_feature_stats(self, df: pd.DataFrame) -> Dict[str, Any]:
        """获取特征统计信息"""
        try:
            stats = {
                "n_samples": len(df),
                "n_features": len(df.columns),
                "variances": df.var().to_dict(),
                "means": df.mean().to_dict(),
                "nan_counts": df.isna().sum().to_dict(),
            }
            return stats
        except Exception as e:
            logger.error(f"获取特征统计失败：{e}")
            return {}

    def clear_cache(self):
        """清空特征缓存"""
        self._cache.clear()
        logger.info("特征缓存已清空")

    def get_cache_stats(self) -> Dict[str, Any]:
        """获取缓存统计"""
        return self._cache.get_stats()

    def transform_incremental(
        self,
        df: pd.DataFrame,
        new_row: pd.Series,
        stock_code: str = ""
    ) -> Tuple[np.ndarray, List[str]]:
        """
        增量特征计算

        Args:
            df: 历史数据 DataFrame
            new_row: 新增的单行数据
            stock_code: 股票代码

        Returns:
            (new_features, feature_names): 新特征向量和特征名称列表
        """
        start_time = time.time()

        # 检查是否需要全量重算
        should_recompute = self._should_recompute_full(df, new_row)

        if should_recompute:
            logger.debug("增量更新：触发全量重算")
            appended_df = pd.concat([df, new_row.to_frame().T], ignore_index=True)
            return self.transform(appended_df, stock_code, skip_cache=False)

        self._stats.incremental_updates += 1

        # 获取最后已计算的特征
        last_features = self._get_cached_features(stock_code, df)

        if last_features is None:
            return self.transform(df, stock_code, skip_cache=False)

        # 增量计算新特征
        appended_df = pd.concat([df, new_row.to_frame().T], ignore_index=True)
        X, feature_names = self._execute_pipeline(appended_df)

        # 只返回最后一行
        new_features = X[-1:]

        execution_time = time.time() - start_time
        logger.debug(f"增量特征计算完成：shape={new_features.shape}, 耗时={execution_time*1000:.2f}ms")

        return new_features, feature_names

    def _should_recompute_full(
        self,
        df: pd.DataFrame,
        new_row: pd.Series
    ) -> bool:
        """判断是否需要全量重算"""
        if len(df) == 0:
            return True

        # 检查价格变化是否超过阈值
        last_close = df['close'].iloc[-1]
        new_close = new_row.get('close', last_close)

        price_change = abs(new_close - last_close) / (last_close + 1e-10)

        if price_change > 0.01:  # 1% 阈值
            return True

        # 检查成交量变化
        last_volume = df['volume'].iloc[-1]
        new_volume = new_row.get('volume', last_volume)

        volume_change = abs(new_volume - last_volume) / (last_volume + 1e-10)

        if volume_change > 0.02:  # 2% 阈值
            return True

        return False

    def _get_cached_features(
        self,
        stock_code: str,
        df: pd.DataFrame
    ) -> Optional[np.ndarray]:
        """获取缓存的特征"""
        cache_key = self._build_cache_key(stock_code, df)
        cached = self._cache.get(cache_key)
        if cached:
            return cached.get("features")
        return None

    def _build_cache_key(
        self,
        stock_code: str,
        df: pd.DataFrame
    ) -> FeatureKey:
        """构建缓存键"""
        # 使用 lookback_days=30 作为默认值，feature_version 使用配置的哈希
        lookback_days = min(len(df), 30)
        return FeatureKey(
            stock_code=stock_code,
            lookback_days=lookback_days,
            feature_version=f"v{self.config.n_features}",
        )

    def fit_transform(
        self,
        df: pd.DataFrame,
        stock_code: Optional[str] = None
    ) -> Tuple[np.ndarray, List[str]]:
        """
        拟合并转换（用于训练数据）

        Args:
            df: 训练数据 DataFrame
            stock_code: 股票代码

        Returns:
            (X, feature_names): 特征矩阵和特征名称列表
        """
        # 执行管道（会拟合 PCA 和特征选择器）
        X, feature_names = self._execute_pipeline(df, fit=True)

        logger.info(f"特征管道拟合完成：shape={X.shape}, n_features={len(feature_names)}")

        return X, feature_names

    def _execute_pipeline(
        self,
        df: pd.DataFrame,
        fit: bool = False
    ) -> Tuple[np.ndarray, List[str]]:
        """执行管道"""
        # 1. 计算核心特征
        feature_set = self._calculator.calculate_all(
            df,
            include_all=self.config.use_feature_interaction,
            fill_nan=True,
            fill_method=self.config.feature_fill_method
        )
        feature_df = feature_set.to_dataframe()
        feature_names = feature_set.get_feature_names()

        # 如果 fill_method='dropna'，则不需要额外处理 NaN
        # 否则保留原有的 ffill 处理
        if self.config.feature_fill_method != 'dropna':
            feature_df = feature_df.ffill().fillna(0)

        # 2. 执行后续阶段
        result = feature_df
        for stage in self._stages:
            if not stage.enabled:
                continue

            stage_start = time.time()
            result = stage.func(result, fit)
            stage.execution_time = time.time() - stage_start
            logger.debug(f"管道阶段 [{stage.name}] 耗时：{stage.execution_time*1000:.2f}ms")

        # 移除 NaN
        result = result.dropna()

        # 转换为 numpy
        if isinstance(result, pd.DataFrame):
            X = result.values
        else:
            X = result

        return X, feature_names

    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        return {
            "feature_stats": self._stats.to_dict(),
            "cache_stats": self._cache.get_stats() if self._cache else {"enabled": False},
            "pca_fitted": self._pca_fitted,
            "n_selected_features": len(self._selected_feature_indices) if self._selected_feature_indices is not None else self.config.n_features,
        }

    def get_config(self) -> FeatureConfig:
        """获取配置"""
        return self.config

    def reset(self):
        """重置管道状态"""
        self._pca_model = None
        self._pca_fitted = False
        self._selected_feature_indices = None
        if self._cache:
            self._cache.clear()
        self._stats = FeatureStats()
        self._calculation_times = []
        logger.info("特征管道已重置")

    def get_feature_importance(self) -> Optional[np.ndarray]:
        """获取特征重要性"""
        if self._pca_fitted and self._pca_model is not None:
            return np.abs(self._pca_model.components_).mean(axis=0)
        return None

    @property
    def n_features(self) -> int:
        """获取特征数量"""
        if self._selected_feature_indices is not None:
            return len(self._selected_feature_indices)
        return self.config.n_features


# 全局单例
_feature_pipeline: Optional[FeaturePipeline] = None


def get_feature_pipeline(
    config: Optional[FeatureConfig] = None,
    cache_enabled: bool = True
) -> FeaturePipeline:
    """获取全局特征管道实例"""
    global _feature_pipeline
    if _feature_pipeline is None:
        _feature_pipeline = FeaturePipeline(
            config=config,
        )
        if not cache_enabled:
            _feature_pipeline._cache = None
    return _feature_pipeline


def reset_feature_pipeline():
    """重置全局管道（用于测试）"""
    global _feature_pipeline
    _feature_pipeline = None
