"""
KNN预测性能配置中心
====================

集中管理KNN预测系统所有性能优化开关和参数。
所有优化都支持配置开关，便于回退和调优。

作者: 股票分析大师团队
版本: v1.0
创建时间: 2026-03-13
"""

import os
import logging

logger = logging.getLogger(__name__)


class PerformanceConfig:
    """性能配置类（全局单例）"""

    _instance = None
    _lock = None

    def __new__(cls):
        """单例模式"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        """初始化配置（只执行一次）"""
        if not hasattr(self, '_initialized'):
            # 数据库优化配置
            self.enable_data_cache = True  # 是否启用数据缓存
            self.enable_batch_save = True  # 是否启用批量保存
            self.batch_save_size = 100  # 批量保存大小
            self.pool_size = 20  # 数据库连接池大小
            self.max_overflow = 10  # 最大溢出连接数

            # 特征优化配置
            self.enable_parallel_features = True  # 是否启用并行特征计算
            self.max_feature_workers = None  # 特征计算最大工作线程数，None=auto
            self.n_features = 30  # 特征数量（从60减少到30）
            self.feature_selection_method = 'variance_correlation'  # 特征选择方法
            self.use_pca = False  # 是否使用PCA（关闭以减少计算开销）
            self.use_feature_interaction = False  # 是否生成特征交互（关闭以减少特征）
            self.feature_cache_enabled = True  # 是否启用特征预计算缓存（阶段二启用）

            # 算法优化配置
            self.enable_dtw = False  # 是否启用DTW（关闭以大幅减少计算时间）
            self.dtw_weight = 0.1  # DTW权重（从0.4减少到0.1）
            self.euclidean_weight = 0.6  # 欧氏距离权重（从0.3提升到0.6）
            self.use_multi_distance = not self.enable_dtw  # 是否使用多距离集成
            self.dtw_window_ratio = 0.1  # DTW窗口约束比例（如果启用DTW）
            self.dtw_downsample = True  # 是否对DTW序列降采样

            # 并发优化配置
            self.max_concurrent = 10  # 最大并发数（降低到10以减少数据库连接压力）
            self.use_process_pool = False  # 是否使用进程池（长期启用，初期使用协程）
            self.process_pool_workers = None  # 进程池工作进程数，None=auto

            # 模型优化配置
            self.rf_n_estimators = 50  # RandomForest估计器数量（从100减少到50）
            self.rf_max_depth = 8  # RandomForest最大深度（从10减少到8）
            self.xgb_n_estimators = 50  # XGBoost估计器数量（从100减少到50）
            self.xgb_max_depth = 4  # XGBoost最大深度（从6减少到4）
            self.xgb_subsample = 0.8  # XGBoost子采样比例
            self.xgb_colsample_bytree = 0.8  # XGBoost列采样比例
            self.simplified_ensemble = False  # 是否使用简化集成模式（仅KNN + RandomForest，移除XGBoost）

            # Faiss加速配置
            self.use_faiss = True  # 是否使用Faiss加速KNN（阶段三启用）
            self.faiss_metric = 'l2'  # Faiss距离度量（l2/ip/cosine）
            self.faiss_use_gpu = False  # 是否使用GPU加速（需要faiss-gpu）

            # 股票筛选配置
            self.top_n_stocks = None  # 只预测前N只股票，None=全部

            # K线数据缓存配置
            self.kline_cache_days = 365  # K线数据缓存天数
            self.kline_batch_size = 500  # 批量查询K线数据的分批大小

            # 预测天数优化
            self.predict_days = [1, 2, 3]  # 预测天数列表

            # 从环境变量读取配置（可选）
            self._load_from_env()

            self._initialized = True
            logger.info(f"✅ 性能配置初始化完成")
            logger.info(f"   特征数量: {self.n_features}")
            logger.info(f"   并发数: {self.max_concurrent}")
            logger.info(f"   DTW启用: {self.enable_dtw}")
            logger.info(f"   数据缓存: {self.enable_data_cache}")

    def _load_from_env(self):
        """从环境变量加载配置"""
        try:
            # 并发数
            if 'KNN_MAX_CONCURRENT' in os.environ:
                self.max_concurrent = int(os.environ['KNN_MAX_CONCURRENT'])

            # 特征数量
            if 'KNN_N_FEATURES' in os.environ:
                self.n_features = int(os.environ['KNN_N_FEATURES'])

            # DTW启用
            if 'KNN_ENABLE_DTW' in os.environ:
                self.enable_dtw = os.environ['KNN_ENABLE_DTW'].lower() == 'true'

            # 进程池
            if 'KNN_USE_PROCESS_POOL' in os.environ:
                self.use_process_pool = os.environ['KNN_USE_PROCESS_POOL'].lower() == 'true'

            # Faiss
            if 'KNN_USE_FAISS' in os.environ:
                self.use_faiss = os.environ['KNN_USE_FAISS'].lower() == 'true'

            # 股票筛选
            if 'KNN_TOP_N_STOCKS' in os.environ:
                self.top_n_stocks = int(os.environ['KNN_TOP_N_STOCKS'])

        except Exception as e:
            logger.warning(f"从环境变量加载配置失败: {e}")

    def get_distance_weights(self) -> dict:
        """获取距离权重配置"""
        return {
            'euclidean': self.euclidean_weight,
            'dtw': self.dtw_weight if self.enable_dtw else 0.0,
            'cosine': 0.2 if not self.enable_dtw else 0.15,
            'mahalanobis': 0.1 if not self.enable_dtw else 0.05
        }

    def get_feature_config(self) -> dict:
        """获取特征配置"""
        return {
            'n_features': self.n_features,
            'use_feature_selection': True,
            'selection_method': self.feature_selection_method,
            'use_pca': self.use_pca,
            'use_feature_interaction': self.use_feature_interaction,
            'multi_step_selection': True
        }

    def get_model_params(self) -> dict:
        """获取模型参数"""
        return {
            'random_forest': {
                'n_estimators': self.rf_n_estimators,
                'max_depth': self.rf_max_depth,
                'n_jobs': -1
            },
            'xgboost': {
                'n_estimators': self.xgb_n_estimators,
                'max_depth': self.xgb_max_depth,
                'subsample': self.xgb_subsample,
                'colsample_bytree': self.xgb_colsample_bytree,
                'n_jobs': -1
            }
        }

    def summary(self) -> str:
        """获取配置摘要"""
        return f"""
性能配置摘要:
===================
数据库优化:
  - 数据缓存: {self.enable_data_cache}
  - 批量保存: {self.enable_data_cache}
  - 连接池大小: {self.pool_size} + {self.max_overflow}

特征优化:
  - 并行计算: {self.enable_parallel_features}
  - 特征数量: {self.n_features}
  - 特征缓存: {self.feature_cache_enabled}

算法优化:
  - DTW启用: {self.enable_dtw}
  - DTW权重: {self.dtw_weight}
  - 欧氏权重: {self.euclidean_weight}

并发优化:
  - 并发数: {self.max_concurrent}
  - 进程池: {self.use_process_pool}

模型优化:
  - RF估计器: {self.rf_n_estimators}
  - XGB估计器: {self.xgb_n_estimators}

高级优化:
  - Faiss加速: {self.use_faiss}
  - 股票筛选: {self.top_n_stocks or '全部'}
"""


# 全局单例实例
performance_config = PerformanceConfig()
