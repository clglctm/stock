"""
KNN算法全局配置管理器
===================

采用单例模式，确保所有预测服务使用统一的最新配置。
支持内存缓存 + 数据库持久化 + 事件通知机制。

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-10-13
"""

import threading
import logging
from typing import Dict, Any, Optional
from datetime import datetime
from sqlalchemy.orm import Session

from app.models.knn_optimization import KNNAlgorithmConfig as KNNAlgorithmConfigModel
from app.core.event_bus import event_bus

logger = logging.getLogger(__name__)


class KNNAlgorithmConfig:
    """KNN算法配置（全局单例）"""
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        """单例模式：确保只有一个实例"""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        """初始化配置（只执行一次）"""
        if not hasattr(self, '_initialized'):
            # 默认配置（性能优化版本 v2.0）
            self.version = 2
            self.ensemble_weights = {
                'knn': 0.40,  # 提升KNN权重
                'random_forest': 0.30,
                'xgboost': 0.30
            }
            self.k_value_range = {'min': 5, 'max': 25, 'default': 15}  # 扩大K值范围

            # 性能优化：减少特征数量，关闭复杂特征
            self.feature_config = {
                'use_feature_selection': True,
                'n_features': 20,  # 阶段一优化：从 30 减少到 20（-33% 计算量）
                'selection_method': 'variance_correlation',  # 方差+相关性过滤
                'use_pca': True,   # 阶段二：启用 PCA（85% 方差）
                'pca_variance_threshold': 0.85,  # 保留 85% 方差
                'use_feature_interaction': True,   # 阶段二：启用交互特征（准确率 +2-3%）
                'interaction_max_features': 20,
                'multi_step_selection': True  # 保留多步筛选
            }

            # 性能优化：关闭DTW，大幅减少计算时间
            self.distance_config = {
                'primary_metric': 'euclidean',
                'use_dtw': False,  # 关闭DTW（减少70-80%计算时间）
                'use_multi_distance': False,  # 关闭多距离集成
                'distance_weights': {  # 优化权重
                    'euclidean': 0.6,  # 从0.3提升到0.6
                    'dtw': 0.1,  # 从0.4减少到0.1（如果启用）
                    'cosine': 0.2,
                    'mahalanobis': 0.1
                }
            }
            self.k_selection_config = {
                'method': 'dynamic',  # 新增：K值选择方法
                'market_state_aware': True,  # 新增：市场状态感知
                'min_k': 5,
                'max_k': 25,
                'default_k': 15,
                'hierarchical_k': False  # 新增：是否使用分层K值
            }
            self.training_config = {
                'window_size': 250,  # 固定训练样本数量为 250 天
                'min_samples': 200,  # 最低样本阈值：200 天（允许数据较新的股票通过）
                'standard_samples': 250,  # 标准训练样本数量为 250 天
                'minimum_samples': 200,  # 最低样本阈值：200 天（允许数据较新的股票通过）
                'warn_threshold': 250  # 警告阈值：250 天
            }
            self.last_updated = None
            self.optimized_by = None

            # 阶段一：性能优化配置（2026-04-01）
            self.performance_config = {
                'use_faiss': True,              # 启用 Faiss 加速（100-1000x KNN 查询）
                'simplified_ensemble': True,    # 简化集成：仅 KNN+RF（-40% 预测耗时）
                'cache_ttl': 1800,              # 特征缓存 TTL: 30 分钟（从 5 分钟延长）
                'max_concurrent': 20,           # 并发度：从 12 增至 20（+60% 吞吐）
                'use_mahalanobis': True,        # 阶段二：启用马氏距离（准确率 +5-8%）✅
                'use_pearson': True,            # 阶段二：启用 Pearson 距离（准确率 +2-3%）✅
                'adaptive_distance': True,       # 阶段二：启用自适应距离集成✅
            }

            
            # 全局K值：None表示自动优化，整数表示固定K值（供KNN预测模块使用）
            self._global_k_value: Optional[int] = None
            
            # 订阅配置更新事件
            event_bus.subscribe('knn_config_updated', self._on_config_updated)
            
            self._initialized = True
            logger.info("✅ KNN算法配置管理器初始化完成")
    
    async def load_from_db(self, db: Session) -> bool:
        """
        从数据库加载当前活动配置
        
        Args:
            db: 数据库会话
            
        Returns:
            是否成功加载
        """
        try:
            config_record = db.query(KNNAlgorithmConfigModel).filter(
                KNNAlgorithmConfigModel.is_active == True
            ).first()
            
            if not config_record:
                logger.warning("⚠️ 数据库中无活动配置，使用默认配置")
                return False
            
            # 更新内存配置
            self.version = config_record.config_version
            self.ensemble_weights = config_record.ensemble_weights
            self.k_value_range = config_record.k_value_range
            self.feature_config = config_record.feature_config
            self.training_config = config_record.training_config
            # 新增配置项（如果数据库中没有，使用默认值）
            self.distance_config = getattr(config_record, 'distance_config', {
                'primary_metric': 'euclidean',
                'use_dtw': True,
                'use_multi_distance': True,
                'distance_weights': {'euclidean': 0.3, 'dtw': 0.4, 'cosine': 0.2, 'mahalanobis': 0.1}
            })
            self.k_selection_config = getattr(config_record, 'k_selection_config', {
                'method': 'dynamic',
                'market_state_aware': True,
                'min_k': 5,
                'max_k': 25,
                'default_k': 15,
                'hierarchical_k': False
            })
            self.last_updated = config_record.updated_at
            self.optimized_by = config_record.optimized_by
            
            # 加载全局K值（fixed_global_k 存储在 k_value_range JSON 中）
            kvr = config_record.k_value_range or {}
            fixed_k = kvr.get('fixed_global_k')
            self._global_k_value = int(fixed_k) if fixed_k is not None else None
            
            logger.info(f"✅ 已加载KNN配置版本: v{self.version}")
            logger.info(f"   集成权重: KNN={self.ensemble_weights['knn']}, "
                       f"RF={self.ensemble_weights['random_forest']}, "
                       f"XGB={self.ensemble_weights['xgboost']}")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ 从数据库加载配置失败: {e}")
            return False
    
    async def update_weights(
        self,
        new_weights: Dict[str, float],
        db: Session,
        optimization_id: Optional[int] = None,
        optimized_by: str = 'manual'
    ) -> Dict[str, Any]:
        """
        更新集成权重
        
        Args:
            new_weights: 新的权重配置
            db: 数据库会话
            optimization_id: 关联的优化记录ID
            optimized_by: 优化触发者
            
        Returns:
            更新结果字典
        """
        try:
            # 验证权重总和为1
            total = sum(new_weights.values())
            if abs(total - 1.0) > 0.001:
                raise ValueError(f"权重总和必须为1.0，当前为{total:.4f}")
            
            # 保存旧配置
            old_weights = self.ensemble_weights.copy()
            old_version = self.version
            
            # 停用旧配置
            old_config = db.query(KNNAlgorithmConfigModel).filter(
                KNNAlgorithmConfigModel.is_active == True
            ).first()
            
            if old_config:
                old_config.is_active = False
            
            # 创建新配置
            new_config = KNNAlgorithmConfigModel(
                config_version=old_version + 1,
                ensemble_weights=new_weights,
                k_value_range=self.k_value_range,
                feature_config=self.feature_config,
                training_config=self.training_config,
                is_active=True,
                optimization_id=optimization_id,
                optimized_at=datetime.now(),
                optimized_by=optimized_by
            )
            
            db.add(new_config)
            db.commit()
            db.refresh(new_config)
            
            # 更新内存配置
            self.version = new_config.config_version
            self.ensemble_weights = new_weights
            self.last_updated = new_config.updated_at
            self.optimized_by = optimized_by
            
            # 发布更新事件
            await event_bus.publish('knn_config_updated', {
                'version': self.version,
                'old_weights': old_weights,
                'new_weights': new_weights,
                'timestamp': datetime.now().isoformat()
            })
            
            logger.info(f"✅ KNN配置已更新: v{old_version} → v{self.version}")
            logger.info(f"   权重变化:")
            logger.info(f"   KNN:        {old_weights['knn']:.4f} → {new_weights['knn']:.4f}")
            logger.info(f"   RF:         {old_weights['random_forest']:.4f} → {new_weights['random_forest']:.4f}")
            logger.info(f"   XGBoost:    {old_weights['xgboost']:.4f} → {new_weights['xgboost']:.4f}")
            
            return {
                'success': True,
                'old_version': old_version,
                'new_version': self.version,
                'old_weights': old_weights,
                'new_weights': new_weights,
                'config_id': new_config.id
            }
            
        except Exception as e:
            db.rollback()
            logger.error(f"❌ 更新配置失败: {e}")
            raise

    async def update_training_config(
        self,
        new_training_config: Dict[str, int],
        db: Session,
        optimization_id: Optional[int] = None,
        optimized_by: str = 'manual'
    ) -> Dict[str, Any]:
        """
        更新训练样本阈值相关配置（standard_samples / minimum_samples / warn_threshold）

        会停用旧的活动配置，创建并启用新版本配置。
        """
        try:
            # 保存旧配置
            old_version = self.version
            old_training = self.training_config.copy()

            # 停用旧配置
            old_config = db.query(KNNAlgorithmConfigModel).filter(
                KNNAlgorithmConfigModel.is_active == True
            ).first()
            if old_config:
                old_config.is_active = False

            # 合并新配置
            merged_training = old_training.copy()
            merged_training.update(new_training_config)

            # 创建新配置记录
            new_config = KNNAlgorithmConfigModel(
                config_version=old_version + 1,
                ensemble_weights=self.ensemble_weights,
                k_value_range=self.k_value_range,
                feature_config=self.feature_config,
                training_config=merged_training,
                is_active=True,
                optimization_id=optimization_id,
                optimized_at=datetime.now(),
                optimized_by=optimized_by
            )

            db.add(new_config)
            db.commit()
            db.refresh(new_config)

            # 更新内存状态
            self.version = new_config.config_version
            self.training_config = merged_training
            self.last_updated = new_config.updated_at
            self.optimized_by = optimized_by

            # 发布更新事件（兼容同步/异步发布器）
            event_payload = {
                'version': self.version,
                'old_training': old_training,
                'new_training': merged_training,
                'timestamp': datetime.now().isoformat()
            }
            try:
                publish_result = event_bus.publish('knn_config_updated', event_payload)
                # 如果返回可等待对象，则等待
                if hasattr(publish_result, '__await__'):
                    await publish_result
            except Exception as _e:
                logger.error(f"事件发布失败: {_e}")

            logger.info(
                f"✅ 训练配置已更新: v{old_version} → v{self.version}; "
                f"minimum={merged_training.get('minimum_samples')}, "
                f"standard={merged_training.get('standard_samples')}, "
                f"warn={merged_training.get('warn_threshold')}"
            )

            return {
                'success': True,
                'old_version': old_version,
                'new_version': self.version,
                'old_training': old_training,
                'new_training': merged_training,
                'config_id': new_config.id
            }

        except Exception as e:
            db.rollback()
            logger.error(f"❌ 更新训练配置失败: {e}")
            raise
    
    def get_ensemble_weights(self) -> Dict[str, float]:
        """
        获取当前集成权重（所有预测服务调用）
        
        Returns:
            权重字典的副本
        """
        return self.ensemble_weights.copy()
    
    def get_k_value_range(self) -> Dict[str, int]:
        """
        获取K值范围
        
        Returns:
            K值范围字典的副本
        """
        return self.k_value_range.copy()
    
    def get_global_k_value(self) -> Optional[int]:
        """
        获取全局K值（KNN预测模块使用）
        
        Returns:
            None 表示自动优化；整数表示固定K值
        """
        return getattr(self, '_global_k_value', None)
    
    def set_global_k_value(self, k: int, db: Session) -> None:
        """
        设置全局K值并持久化
        
        Args:
            k: 固定的K值
            db: 数据库会话
        """
        self._global_k_value = k
        
        # 尝试持久化到活动配置
        try:
            config_record = db.query(KNNAlgorithmConfigModel).filter(
                KNNAlgorithmConfigModel.is_active == True
            ).first()
            
            if config_record and config_record.k_value_range is not None:
                kvr = dict(config_record.k_value_range)
                kvr['fixed_global_k'] = k
                config_record.k_value_range = kvr
                config_record.updated_at = datetime.now()
                db.commit()
                logger.info(f"✅ 全局K值已持久化: k={k}")
            else:
                logger.info(f"✅ 全局K值已更新（内存）: k={k}，数据库中无活动配置")
        except Exception as e:
            logger.warning(f"⚠️ 全局K值持久化失败（已更新内存）: {e}")
            if db:
                db.rollback()
    
    def get_feature_config(self) -> Dict[str, Any]:
        """
        获取特征配置
        
        Returns:
            特征配置字典的副本
        """
        return self.feature_config.copy()
    
    def get_training_config(self) -> Dict[str, Any]:
        """
        获取训练配置
        
        Returns:
            训练配置字典的副本
        """
        return self.training_config.copy()
    
    def get_sample_thresholds(self) -> Dict[str, int]:
        """
        获取样本阈值配置
        
        Returns:
            Dict包含: standard_samples, minimum_samples, warn_threshold
        """
        thresholds = {
            'standard_samples': self.training_config.get('standard_samples', 350),
            'minimum_samples': self.training_config.get('minimum_samples', 130),
            'warn_threshold': self.training_config.get('warn_threshold', 250)
        }
        return thresholds
    
    def get_distance_config(self) -> Dict[str, Any]:
        """
        获取距离配置
        
        Returns:
            距离配置字典的副本
        """
        if not hasattr(self, 'distance_config'):
            # 如果不存在，返回默认配置
            self.distance_config = {
                'primary_metric': 'euclidean',
                'use_dtw': True,
                'use_multi_distance': True,
                'distance_weights': {'euclidean': 0.3, 'dtw': 0.4, 'cosine': 0.2, 'mahalanobis': 0.1}
            }
        return self.distance_config.copy()
    
    def get_k_selection_config(self) -> Dict[str, Any]:
        """
        获取K值选择配置
        
        Returns:
            K值选择配置字典的副本
        """
        if not hasattr(self, 'k_selection_config'):
            # 如果不存在，返回默认配置
            self.k_selection_config = {
                'method': 'dynamic',
                'market_state_aware': True,
                'min_k': 5,
                'max_k': 25,
                'default_k': 15,
                'hierarchical_k': False
            }
        return self.k_selection_config.copy()
    

    def get_performance_config(self) -> Dict[str, Any]:
        """
        获取性能优化配置
        
        Returns:
            性能配置字典的副本
        """
        if not hasattr(self, 'performance_config'):
            # 如果不存在，返回默认配置
            self.performance_config = {
                'use_faiss': False,
                'simplified_ensemble': False,
                'cache_ttl': 300,  # 5 分钟
                'max_concurrent': 12,
                'use_mahalanobis': True,  # 阶段二已启用✅
                'use_pearson': True,  # 阶段二已启用✅
                'adaptive_distance': True,  # 阶段二已启用✅
            }
        return self.performance_config.copy()
    
    def get_full_config(self) -> Dict[str, Any]:
        """
        获取完整配置
        
        Returns:
            完整配置字典
        """
        return {
            'version': self.version,
            'ensemble_weights': self.ensemble_weights,
            'k_value_range': self.k_value_range,
            'feature_config': self.feature_config,
            'training_config': self.training_config,
            'distance_config': self.get_distance_config(),
            'k_selection_config': self.get_k_selection_config(),
            'performance_config': self.get_performance_config(),  # 新增
            'last_updated': self.last_updated.isoformat() if self.last_updated else None,
            'optimized_by': self.optimized_by
        }

    
    def _on_config_updated(self, event_data: Dict[str, Any]):
        """
        配置更新事件处理
        
        Args:
            event_data: 事件数据
        """
        logger.info(f"📢 收到配置更新通知: v{event_data['version']}")
        # 这里可以做一些清理工作，比如清除模型缓存
        # 未来可以扩展更多响应逻辑
    
    def __repr__(self):
        return f"<KNNAlgorithmConfig(version={self.version}, weights={self.ensemble_weights})>"


# 全局单例实例
knn_algorithm_config = KNNAlgorithmConfig()

