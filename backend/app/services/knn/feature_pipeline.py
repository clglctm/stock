"""
特征管道服务
=============

流式特征处理管道，支持增量特征计算和中间结果缓存。

核心功能：
- 流式特征提取
- 增量特征更新
- 中间结果缓存
- 特征质量验证

作者：KNN 增强团队
版本：v1.0
创建时间：2026-04-02
"""

import logging
import time
import hashlib
import numpy as np
import pandas as pd
from datetime import datetime
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass, field
from sqlalchemy.orm import Session

# 特征工程服务
from app.services.feature_engineering_service import FeatureEngineeringService

# KNN 特征工程模块
from app.services.knn.feature_engineering.advanced_indicators import AdvancedIndicatorCalculator
from app.services.knn.feature_engineering.lagged_features import LaggedFeatureGenerator
from app.services.knn.feature_engineering.rolling_features import RollingFeatureCalculator
from app.services.knn.feature_engineering.market_features import MarketFeatureExtractor
from app.services.knn.feature_engineering.feature_selector import FeatureSelector

# 金融时序特征
from app.services.knn.features import (
    FinancialTSFeatures,
    AdvancedTechnicalFeatures,
    MarketMicrostructureFeatures
)

logger = logging.getLogger(__name__)


@dataclass
class FeatureCacheConfig:
    """特征缓存配置"""
    use_advanced_features: bool = True
    use_feature_selection: bool = True
    n_features: int = 30
    selection_method: str = "hybrid"
    ttl_seconds: int = 1800  # 30 分钟


@dataclass
class FeaturePipelineResult:
    """特征管道结果"""
    features_df: Any  # DataFrame
    feature_names: List[str]
    selected_features: List[str]
    feature_count: int
    sample_count: int
    nan_count: int
    extraction_time: float
    selection_time: float
    total_time: float
    cache_hit: bool = False


class FeaturePipeline:
    """特征处理管道

    流式处理特征提取和选择：
    1. 基础特征提取
    2. 高级特征增强
    3. 特征质量验证
    4. 特征选择（可选）
    5. 结果缓存
    """

    def __init__(self):
        """初始化特征管道"""
        # 基础服务
        self._base_service = FeatureEngineeringService()

        # 特征计算器
        self._advanced_calculator = AdvancedIndicatorCalculator()
        self._lagged_generator = LaggedFeatureGenerator()
        self._rolling_calculator = RollingFeatureCalculator()
        self._market_extractor = None  # 延迟初始化

        # 高级特征提取器
        self._financial_ts = FinancialTSFeatures()
        self._technical_features = AdvancedTechnicalFeatures()
        self._market_micro = MarketMicrostructureFeatures()

        # 特征选择器
        self._selector = FeatureSelector()

        # 缓存
        self._feature_cache: Dict[str, Tuple[Any, datetime]] = {}
        self._cache_ttl = 1800  # 30 分钟

        logger.info("✅ 特征管道初始化完成")

    def _make_cache_key(
        self,
        stock_code: str,
        lookback_days: int,
        config: FeatureCacheConfig
    ) -> str:
        """生成缓存键"""
        config_hash = hashlib.md5(
            f"{config.use_advanced_features}_{config.n_features}_{config.selection_method}".encode()
        ).hexdigest()[:8]
        return f"{stock_code}_{lookback_days}_{config_hash}"

    def _is_cache_valid(self, cached_time: datetime, ttl: int) -> bool:
        """检查缓存是否有效"""
        return (datetime.now() - cached_time).total_seconds() < ttl

    async def extract_features(
        self,
        stock_code: str,
        lookback_days: int,
        db: Session,
        config: Optional[FeatureCacheConfig] = None,
        use_cache: bool = True
    ) -> Any:
        """
        提取特征

        Args:
            stock_code: 股票代码
            lookback_days: 回溯天数
            db: 数据库会话
            config: 特征配置
            use_cache: 是否使用缓存

        Returns:
            包含特征的 DataFrame
        """
        start_time = time.time()
        config = config or FeatureCacheConfig()

        # 检查缓存
        cache_key = self._make_cache_key(stock_code, lookback_days, config)

        if use_cache and cache_key in self._feature_cache:
            cached_df, cached_time = self._feature_cache[cache_key]
            if self._is_cache_valid(cached_time, self._cache_ttl):
                logger.info(f"✅ 特征缓存命中：{stock_code}")
                return cached_df

        # ========== 阶段 1: 基础特征提取 ==========
        logger.debug(f"开始基础特征提取：{stock_code}")
        extract_start = time.time()

        try:
            df = await self._base_service.extract_features(stock_code, lookback_days, db=db)
        except Exception as e:
            logger.error(f"基础特征提取失败：{e}")
            raise

        if df is None or len(df) == 0:
            raise ValueError(f"无法获取股票数据：{stock_code}")

        logger.debug(f"基础特征提取完成：{len(df)} 样本，{len(df.columns)} 特征，耗时={time.time() - extract_start:.3f}s")

        # ========== 阶段 2: 高级特征增强 ==========
        enhance_start = time.time()

        # 2.1 添加基础高级技术指标
        df = self._advanced_calculator.calculate_all_advanced_indicators(df)
        logger.debug(f"基础高级指标添加完成：{len(df.columns)} 特征")

        # 2.2 添加滞后特征
        df = self._lagged_generator.create_all_lagged_features(df)
        logger.debug(f"滞后特征添加完成：{len(df.columns)} 特征")

        # 2.3 添加滚动特征
        df = self._rolling_calculator.calculate_all_rolling_features(df)
        logger.debug(f"滚动特征添加完成：{len(df.columns)} 特征")

        # 2.4 添加金融时序特征（如果启用）
        if config.use_advanced_features:
            df = self._financial_ts.extract_all(df)
            logger.debug("金融时序特征添加完成")

            # 2.5 添加高级技术指标
            df = self._technical_features.extract_all(df)
            logger.debug("高级技术指标添加完成")

            # 2.6 添加市场微观结构特征
            df = self._market_micro.extract_all(df)
            logger.debug("市场微观结构特征添加完成")

            # 2.7 添加市场特征
            try:
                if self._market_extractor is None:
                    self._market_extractor = MarketFeatureExtractor(db)
                df = await self._market_extractor.extract_all_market_features(stock_code, df)
                logger.debug("市场特征添加完成")
            except Exception as e:
                logger.warning(f"市场特征添加失败：{e}")

        logger.info(
            f"高级特征增强完成：{len(df.columns)} 特征，"
            f"耗时={time.time() - enhance_start:.3f}s"
        )

        # ========== 阶段 3: 特征质量验证 ==========
        nan_count = df.isna().sum().sum()
        if nan_count > 0:
            logger.debug(f"特征 NaN 统计：{nan_count}")

        # ========== 阶段 4: 特征选择（如果启用） ==========
        selection_time = 0.0
        if config.use_feature_selection:
            selection_start = time.time()

            try:
                # 获取特征列名
                feature_cols = [
                    col for col in df.columns
                    if col not in ['trade_date', 'open', 'close', 'high', 'low',
                                  'volume', 'turnover', 'target_class', 'target_direction',
                                  'target_return']
                ]

                # 准备训练数据
                training_df = df.dropna().copy()
                if len(training_df) < 100:
                    logger.warning(f"样本不足，跳过特征选择：{len(training_df)}")
                else:
                    X = training_df[feature_cols].values
                    y = training_df['target_class'].values if 'target_class' in training_df.columns else training_df['close'].values

                    # 执行特征选择
                    selector = FeatureSelector(
                        method=config.selection_method,
                        n_features=config.n_features,
                        task_type='classification' if 'target_class' in training_df.columns else 'regression'
                    )

                    X_selected, selected_features = selector.fit_transform(X, y, feature_cols)

                    # 保留选中的特征
                    df = df[selected_features + ['trade_date', 'close']].copy()
                    logger.info(f"特征选择完成：{len(feature_cols)} -> {len(selected_features)}")

            except Exception as e:
                logger.warning(f"特征选择失败：{e}")

            selection_time = time.time() - selection_start

        # ========== 阶段 5: 缓存结果 ==========
        self._feature_cache[cache_key] = (df.copy(), datetime.now())

        total_time = time.time() - start_time
        logger.info(
            f"特征提取完成：{stock_code}, "
            f"{len(df)} 样本，{len(df.columns)} 特征，"
            f"总耗时={total_time:.3f}s"
        )

        return df

    async def extract_features_incremental(
        self,
        stock_code: str,
        base_df: Any,
        new_data: Any,
        config: Optional[FeatureCacheConfig] = None
    ) -> Any:
        """
        增量特征提取（用于新数据到来时）

        Args:
            stock_code: 股票代码
            base_df: 基础数据 DataFrame
            new_data: 新数据 DataFrame
            config: 特征配置

        Returns:
            更新后的 DataFrame
        """
        logger.debug(f"开始增量特征提取：{stock_code}")

        # 合并数据
        combined_df = pd.concat([base_df, new_data], ignore_index=True).drop_duplicates()

        # 重新计算特征（简化版）
        combined_df = self._advanced_calculator.calculate_all_advanced_indicators(combined_df)
        combined_df = self._lagged_generator.create_all_lagged_features(combined_df)

        if config and config.use_advanced_features:
            combined_df = self._financial_ts.extract_all(combined_df)
            combined_df = self._technical_features.extract_all(combined_df)

        logger.info(f"增量特征提取完成：{stock_code}, {len(combined_df)} 样本")
        return combined_df

    def validate_features(
        self,
        df: Any,
        required_columns: Optional[List[str]] = None
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        验证特征质量

        Args:
            df: 特征 DataFrame
            required_columns: 必需的列名列表

        Returns:
            (是否有效，质量问题详情)
        """
        issues = {}

        # 检查必需列
        if required_columns:
            missing = [col for col in required_columns if col not in df.columns]
            if missing:
                issues['missing_columns'] = missing

        # 检查 NaN 比例
        nan_ratio = df.isna().sum().sum() / (len(df) * len(df.columns))
        if nan_ratio > 0.3:
            issues['high_nan_ratio'] = nan_ratio

        # 检查无穷大值
        numeric_cols = df.select_dtypes(include=['float64', 'int64']).columns
        inf_count = np.isinf(df[numeric_cols]).sum().sum()
        if inf_count > 0:
            issues['infinite_values'] = int(inf_count)

        # 检查方差
        low_var_cols = []
        for col in numeric_cols:
            if df[col].std() < 1e-6:
                low_var_cols.append(col)
        if low_var_cols:
            issues['low_variance_columns'] = low_var_cols

        is_valid = len(issues) == 0
        return is_valid, issues

    def get_feature_stats(self, df: Any) -> Dict[str, Any]:
        """
        获取特征统计信息

        Args:
            df: 特征 DataFrame

        Returns:
            统计信息字典
        """
        numeric_cols = df.select_dtypes(include=['float64', 'int64']).columns

        stats = {
            'sample_count': len(df),
            'feature_count': len(df.columns),
            'nan_count': int(df.isna().sum().sum()),
            'nan_ratio': float(df.isna().sum().sum() / (len(df) * len(df.columns))),
            'feature_stats': {}
        }

        for col in numeric_cols[:20]:  # 限制前 20 个特征
            stats['feature_stats'][col] = {
                'mean': float(df[col].mean()),
                'std': float(df[col].std()),
                'min': float(df[col].min()),
                'max': float(df[col].max())
            }

        return stats

    def clear_cache(self, stock_code: Optional[str] = None) -> int:
        """
        清除特征缓存

        Args:
            stock_code: 股票代码（可选，None 表示清除所有）

        Returns:
            清除的缓存条目数
        """
        if stock_code:
            keys_to_remove = [k for k in self._feature_cache.keys() if k.startswith(stock_code)]
            for key in keys_to_remove:
                del self._feature_cache[key]
            logger.info(f"清除特征缓存：{stock_code}, {len(keys_to_remove)} 条")
            return len(keys_to_remove)
        else:
            count = len(self._feature_cache)
            self._feature_cache.clear()
            logger.info(f"清除所有特征缓存：{count} 条")
            return count

    def get_info(self) -> Dict[str, Any]:
        """获取管道信息"""
        return {
            'version': '1.0',
            'cache_size': len(self._feature_cache),
            'cache_ttl': self._cache_ttl,
            'feature_categories': [
                '基础指标',
                '高级技术指标',
                '滞后特征',
                '滚动特征',
                '金融时序特征',
                '市场微观结构'
            ]
        }


# 全局单例实例
feature_pipeline = FeaturePipeline()
