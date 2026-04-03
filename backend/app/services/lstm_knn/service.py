"""
LSTM-KNN混合模型服务
"""

from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import asdict
from datetime import date, datetime, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple
from collections import OrderedDict

import numpy as np
import pandas as pd
import torch
from sklearn.preprocessing import RobustScaler
from sklearn.ensemble import HistGradientBoostingRegressor
from sqlalchemy.orm import Session
from sqlalchemy import select, desc, text

from app.core.websocket_manager import progress_tracker
from app.utils.trading_calendar import get_latest_trading_day, get_previous_trading_day
from app.models.lstm_knn import (
    LstmKnnTrainingConfig,
    LstmKnnModelVersion,
    LstmKnnTrainingHistory,
)
from app.models.lstm_knn_signal import LstmKnnYc
from app.models.lstm_knn_backtest import LstmKnnBacktestResult
from app.models.lstm_knn_all import LstmKnnAll
from app.models.lstm_knn_all_9z import LstmKnnAll9z
from app.models.today_stock import TodayStock
from app.models.knn_batch_prediction import KNNBatchPrediction
from app.models.stock import Stock, StockKlineData
from app.schemas.lstm_knn_schema import (
    TrainingConfigRequest,
    TrainingConfigResponse,
    TrainingRequest,
    TrainingResponse,
    TrainingStatusResponse,
    PredictionRequest,
    PredictionResponse,
    ModelListResponse,
    ModelVersionItem,
    EvaluationRequest,
    EvaluationResponse,
    EvaluationMetrics,
    BatchRunResponse,
    StrongSignalItem,
    StrongSignalListResponse,
    CrossComparisonItem,
    CrossComparisonResponse,
    CrossComparisonStatsResponse,
)
from app.services.lstm_knn.data_loader import LstmKnnDataLoader
from app.services.lstm_knn.trainer import LstmKnnTrainer
from app.services.lstm_knn.knn_adapter import KNNAdapter
from app.services.lstm_knn.model_manager import LstmKnnModelManager
from app.services.lstm_knn.fusion_module import (
    compute_dynamic_weights,
    apply_residual_correction,
)

logger = logging.getLogger(__name__)

# 【E1 方案：磁盘级特征缓存】缓存目录配置
FEATURE_CACHE_DIR = Path("/tmp/lstm_knn_feature_cache")
FEATURE_CACHE_DIR.mkdir(parents=True, exist_ok=True)

FEATURE_COLUMNS = ["open", "high", "low", "close", "volume", "turnover"]

DEFAULT_LOOKBACK_MULTIPLIER = 8.0
DEFAULT_MIN_LOOKBACK_DAYS = 400
DEFAULT_MAX_LOOKBACK_DAYS = 1800
# 最大历史行数限制，提升到800以覆盖88.3%的股票（≥800个样本），训练样本约700个
# 统计依据：≥800样本的股票4686只，≥900样本的股票4529只
DEFAULT_MAX_HISTORY_ROWS = 800
# ============================================================================
# 阶段三-A：LSTM 架构轻量化（2026-04-02）
# 目标：提速 40-50%，适用于 1-3 天短期预测
# 修改内容：
#   - hidden_size: 128 → 64（参数量减少 75%）
#   - num_layers: 2 → 1（层数减半）
#   - use_bidirectional: True → False（股票数据是单向时序）
#   - use_attention: True → False（短期预测收益有限）
#   - use_residual: True → False（单层 LSTM 不需要残差）
#   - dropout: 0.2 → 0.1（小模型需要更少的 dropout）
# 预期影响：RMSE 增加 5-8%，方向准确率下降 3-5%
# ============================================================================
DEFAULT_LSTM_PARAMS = {
    "hidden_size": 64,         # 【阶段三-A】128 → 64（轻量化）
    "num_layers": 1,           # 【阶段三-A】2 → 1（轻量化）
    "dropout": 0.1,            # 【阶段三-A】0.2 → 0.1（小模型更少 dropout）
    "use_bidirectional": False,# 【阶段三-A】True → False（单向时序）
    "use_attention": False,    # 【阶段三-A】True → False（短期预测收益有限）
    "attention_dim": None,     # None 表示使用 hidden_size
    "use_layer_norm": True,    # 保留（加速收敛）
    "use_residual": False,     # 【阶段三-A】True → False（单层不需要）
    "loss_type": "hybrid",     # "mse" | "hybrid" | "direction_only"
    "mse_weight": 0.7,
    "direction_weight": 0.3,
    "direction_margin": 0.1,
    "warmup_epochs": 2,        # 【阶段三-A】3 → 2（小模型需要更短预热）
    "use_lr_scheduler": True,
    "scheduler_type": "cosine",
    "early_stopping_metric": "loss",
    # 效率优化参数
    "use_gpu": True,
    "use_mixed_precision": True,
    # 门控融合网络
    "use_gated_fusion": True,
    # Transformer 编码器（已关闭）
    "use_transformer": False,
    "transformer_layers": 2,
    "transformer_nhead": 8,
    "transformer_dim_feedforward": 512,
    # 梯度累积
    "use_gradient_accumulation": False,
    "accumulation_steps": 4,
    # DataLoader 并行化
    "num_workers": 0,
    "pin_memory": True,
}

# ============================================================================
# 方案 I: Ensemble 多模型投票配置
# 预期收益：方向准确率提升 5-10%, 降低过拟合风险
# ============================================================================
ENSEMBLE_MODEL_CONFIGS = [
    {
        "name": "base",
        "hidden_size": 128,
        "num_layers": 2,
        "use_bidirectional": True,
        "use_attention": True,
        "use_layer_norm": True,
        "use_residual": True,
    },
    {
        "name": "large",
        "hidden_size": 256,
        "num_layers": 3,
        "use_bidirectional": True,
        "use_attention": True,
        "use_layer_norm": True,
        "use_residual": True,
    },
    {
        "name": "bidirectional",
        "hidden_size": 128,
        "num_layers": 2,
        "use_bidirectional": True,
        "use_attention": False,
        "use_layer_norm": True,
        "use_residual": False,
    },
]

# 默认权重（根据验证集表现动态调整）
ENSEMBLE_DEFAULT_WEIGHTS = [0.4, 0.35, 0.25]

DEFAULT_KNN_PARAMS = {
    "n_neighbors": 7,
    "metric": "minkowski",
    "weights": "distance",
    # 方案 F: DTW 距离（关闭，计算成本过高，收益有限）
    "use_dtw": False,  # 关闭 DTW（O(n²) 复杂度，训练时间增加 3-4 倍）
    "dtw_window": 10,  # DTW 窗口大小（限制对齐范围，减少计算量）
    # 方案 G: 自适应 K 值优化
    "adaptive_k": True,  # 默认启用自适应 K 值（基于数据密度的快速策略）
    "use_cross_validation": False,  # 关闭交叉验证（时间增加 20-30%，收益有限）
    # 【性能优化】快速 K 值选择：跳过密度因子计算，提速 15-20%
    "fast_k_selection": True,  # 启用快速 K 值选择（经验法则，不影响准确率）
    # 时间衰减和置信度加权
    "time_decay": False,  # 禁用时间衰减（收益有限，增加计算开销）
    "use_confidence_weight": False,  # 禁用置信度加权（收益有限，增加计算开销）
    # 【性能优化】显式启用 Faiss KNN 加速（提速 100-1000 倍）
    "use_faiss": True,
}


class LstmStateMismatchError(RuntimeError):
    """LSTM state dict 与模型结构不兼容"""

    def __str__(self) -> str:
        """自定义错误消息格式化，避免log乱码"""
        return super().__str__()


class LstmKnnService:
    """LSTM-KNN混合模型服务"""

    SKIP_INDEX_CODES = {"1A0001", "399001", "399006", "1B0300"}

    def __init__(self, db: Session):
        self.db = db
        self.data_loader = LstmKnnDataLoader(db)
        # 根据 DEFAULT_LSTM_PARAMS 中的 use_gpu 参数初始化 trainer
        use_gpu = DEFAULT_LSTM_PARAMS.get("use_gpu", True)
        if use_gpu and torch.cuda.is_available():
            device = "cuda"
        elif use_gpu and torch.backends.mps.is_available():
            device = "mps"
        else:
            device = "cpu"
        self.trainer = LstmKnnTrainer(device=device)
        self.model_manager = LstmKnnModelManager()
        # 优化配置
        self.use_residual = False
        self.use_layer_norm = False
        self.stratified_validation = False
        self.use_microstructure_features = False
        # 【优化方案 M】特征缓存 - 减少重复特征工程计算
        # 缓存键：(stock_code, period, window_size, lookback_days, feature_hash)
        # 缓存值：{feature_tensor, target_tensor, feature_bundle, timestamp}
        self.feature_cache: OrderedDict = OrderedDict()
        self.feature_cache_max_size = 200  # 最多缓存 200 只股票的特征
        self.feature_cache_ttl = timedelta(days=7)  # 缓存有效期 7 天（股票特征不会快速过期）

    # ----------------------------
    # 配置管理
    # ----------------------------
    async def create_training_config(
        self, request: TrainingConfigRequest
    ) -> TrainingConfigResponse:
        existing = (
            self.db.query(LstmKnnTrainingConfig)
            .filter(
                LstmKnnTrainingConfig.stock_code == request.stock_code,
                LstmKnnTrainingConfig.period == request.period,
                LstmKnnTrainingConfig.config_name == request.config_name,
            )
            .first()
        )
        now = datetime.utcnow()

        if existing:
            logger.info("更新现有配置 %s/%s", request.stock_code, request.period)
            config = existing
        else:
            config = LstmKnnTrainingConfig(
                stock_code=request.stock_code,
                period=request.period,
                config_name=request.config_name,
                created_at=now,
                updated_at=now,
            )
            self.db.add(config)

        config.window_size = request.window_size
        config.lookahead_days = request.lookahead_days
        config.lstm_params = request.lstm_params
        config.knn_params = request.knn_params
        config.batch_threshold_seconds = request.batch_threshold_seconds
        config.is_active = True
        if config.created_at is None:
            config.created_at = now
        config.updated_at = now

        self.db.commit()
        self.db.refresh(config)

        return TrainingConfigResponse(
            config_id=config.id,
            stock_code=config.stock_code,
            period=config.period,
            config_name=config.config_name,
            window_size=config.window_size,
            lookahead_days=config.lookahead_days,
            lstm_params=config.lstm_params or {},
            knn_params=config.knn_params or {},
            batch_threshold_seconds=config.batch_threshold_seconds,
            is_active=config.is_active,
            created_at=config.created_at or now,
            updated_at=config.updated_at or now,
        )

    # ----------------------------
    # 【优化方案 M】特征缓存管理
    # ----------------------------
    def _get_feature_cache_key(self, stock_code: str, period: str,
                                window_size: int, lookback_days: int,
                                feature_hash: str) -> str:
        """生成特征缓存键"""
        return f"{stock_code}:{period}:{window_size}:{lookback_days}:{feature_hash}"

    def _compute_feature_hash(self, kline_data: List[Dict]) -> str:
        """
        计算 K 线数据的哈希值，用于判断数据是否变化
        【性能优化】简化哈希计算：仅使用数据行数、首尾日期和最新收盘价
        避免遍历全部数据，从 O(n) 降至 O(1)
        """
        if not kline_data:
            return ""

        # 简化哈希：使用行数、首尾日期、最新收盘价
        row_count = len(kline_data)
        first_date = kline_data[0].get('trade_date', '') if kline_data else ''
        last_date = kline_data[-1].get('trade_date', '') if kline_data else ''
        last_close = kline_data[-1].get('close', 0) if kline_data else 0

        import hashlib
        data_str = f"{row_count}:{first_date}:{last_date}:{last_close}"
        return hashlib.md5(data_str.encode()).hexdigest()

    def _compute_feature_hash_from_df(self, df: pd.DataFrame) -> str:
        """
        【优化 1.2】直接从 DataFrame 计算哈希，避免 to_dict('records') 开销
        性能提升：从 10-30ms 降至 <1ms
        """
        if df.empty:
            return ""

        row_count = len(df)
        first_date = str(df['trade_date'].iloc[0]) if 'trade_date' in df.columns else ''
        last_date = str(df['trade_date'].iloc[-1]) if 'trade_date' in df.columns else ''
        last_close = float(df['close'].iloc[-1]) if 'close' in df.columns else 0

        import hashlib
        data_str = f"{row_count}:{first_date}:{last_date}:{last_close}"
        return hashlib.md5(data_str.encode()).hexdigest()

    def _get_cached_features(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """
        从缓存中获取特征（仅内存缓存）

        【优化 2.3】禁用磁盘缓存读取：
        - 原因：加载旧磁盘缓存耗时 6.5 秒
        - 内存缓存足够应对批量预测场景
        - 避免加载旧的、不兼容的缓存数据

        Returns:
            缓存的特征字典，如果缓存不存在或已过期则返回 None
        """
        # 只检查内存缓存
        if cache_key in self.feature_cache:
            cached = self.feature_cache[cache_key]
            # 检查内存缓存是否过期
            if datetime.now() - cached["timestamp"] > self.feature_cache_ttl:
                del self.feature_cache[cache_key]
            else:
                self.feature_cache.move_to_end(cache_key)
                logger.debug(f"内存缓存命中：{cache_key}")
                return cached

        # 【优化 2.3】跳过磁盘缓存读取
        # 如果需要恢复磁盘缓存，请取消注释以下代码块
        # safe_filename = cache_key.replace("/", "_").replace(":", "_")
        # cache_file = FEATURE_CACHE_DIR / f"{safe_filename}.json"
        # ...

        return None

    def _cache_features(self, cache_key: str, features: Dict[str, Any]):
        """
        缓存特征（只保存到内存，禁用磁盘缓存）

        【优化 2.2】禁用磁盘缓存：
        - 原因：JSON 序列化大型 numpy 数组耗时 75+ 秒
        - 内存缓存足够应对批量预测场景
        - 批量预测时，同一股票的特征在短时间内会被多次使用

        Args:
            cache_key: 缓存键
            features: 特征字典 {feature_tensor, target_tensor, feature_bundle, timestamp}
        """
        # 保存到内存缓存
        if len(self.feature_cache) >= self.feature_cache_max_size:
            oldest_key = next(iter(self.feature_cache))
            del self.feature_cache[oldest_key]
            logger.debug(f"内存缓存淘汰：{oldest_key}")

        self.feature_cache[cache_key] = {
            **features,
            "timestamp": datetime.now()
        }
        logger.debug(f"内存缓存写入：{cache_key}")

        # 【优化 2.2】禁用磁盘缓存，避免 JSON 序列化开销
        # 磁盘缓存代码已移除，如需恢复请查看 git 历史

    def clear_feature_cache(self, stock_code: Optional[str] = None):
        """
        清空特征缓存
        Args:
            stock_code: 如果指定，则只清空该股票的缓存
        """
        if stock_code:
            keys_to_delete = [k for k in self.feature_cache if k.startswith(stock_code)]
            for key in keys_to_delete:
                del self.feature_cache[key]
            logger.info(f"清空股票 {stock_code} 的特征缓存，共{len(keys_to_delete)}条")
        else:
            self.feature_cache.clear()
            logger.info("清空所有特征缓存")

    # ----------------------------
    # 【优化方案 N】批量数据预加载
    # ----------------------------
    async def _batch_load_kline_data(
        self,
        stock_codes: List[str],
        period: str,
    ) -> Dict[str, pd.DataFrame]:
        """
        批量加载所有股票的 K 线数据
        一次性查询数据库，减少查询次数从 N 次到 1 次

        【优化 1.1】使用 asyncio.to_thread 包装同步数据库查询，避免阻塞事件循环

        Args:
            stock_codes: 股票代码列表
            period: 周期 (daily/weekly/monthly)

        Returns:
            字典 {stock_code: DataFrame}
        """
        if not stock_codes:
            return {}

        # 【优化 1.1】将同步数据库操作放到线程池中执行
        return await asyncio.to_thread(
            self._sync_batch_load_kline_data,
            stock_codes,
            period,
        )

    def _sync_batch_load_kline_data(
        self,
        stock_codes: List[str],
        period: str,
    ) -> Dict[str, pd.DataFrame]:
        """
        同步批量加载 K 线数据（在线程池中执行）
        """
        # 获取最新交易日和上一个交易日
        latest_trading_day = get_latest_trading_day()
        previous_trading_day = get_previous_trading_day()

        if latest_trading_day is None:
            logger.warning("无法获取最新交易日，批量加载失败")
            return {}

        # 计算需要加载的数据范围（8 倍 window_size，最少 400 天，最多 1800 天）
        min_lookback_days = DEFAULT_MIN_LOOKBACK_DAYS
        max_lookback_days = DEFAULT_MAX_LOOKBACK_DAYS
        window_size = 250  # 默认 window_size
        lookback_days = min(
            max(window_size * DEFAULT_LOOKBACK_MULTIPLIER, min_lookback_days),
            max_lookback_days
        )

        # 使用 ANY 批量查询
        query = text("""
            SELECT stock_code, trade_date, open_price, high_price, low_price, close_price, volume, turnover
            FROM stock_kline_data
            WHERE stock_code = ANY(:stock_codes)
              AND period = :period
              AND trade_date >= :start_date
            ORDER BY stock_code, trade_date
        """)

        start_date = latest_trading_day - timedelta(days=int(lookback_days))

        try:
            result = self.db.execute(query, {
                "stock_codes": stock_codes,
                "period": period,
                "start_date": start_date,
            })

            rows = result.fetchall()
            logger.info(f"批量查询返回 {len(rows)} 条记录")

            # 按股票代码分组
            from collections import defaultdict
            stock_data = defaultdict(list)
            for row in rows:
                stock_data[row[0]].append({
                    "trade_date": row[1],
                    "open": row[2],
                    "high": row[3],
                    "low": row[4],
                    "close": row[5],
                    "volume": row[6],
                    "turnover": row[7],
                })

            # 转换为 DataFrame
            result_map = {}
            for code, data in stock_data.items():
                if data:
                    df = pd.DataFrame(data)
                    df['trade_date'] = pd.to_datetime(df['trade_date'])
                    df = df.sort_values('trade_date').reset_index(drop=True)
                    result_map[code] = df

            logger.info(f"成功加载 {len(result_map)} 只股票的 K 线数据")
            return result_map

        except Exception as e:
            logger.error(f"批量加载 K 线数据失败：{e}")
            return {}

    def _get_config(self, stock_code: str, period: str, config_id: Optional[int]) -> LstmKnnTrainingConfig:
        query = self.db.query(LstmKnnTrainingConfig).filter(
            LstmKnnTrainingConfig.stock_code == stock_code,
            LstmKnnTrainingConfig.period == period,
        )
        if config_id:
            config = query.filter(LstmKnnTrainingConfig.id == config_id).first()
        else:
            config = query.filter(LstmKnnTrainingConfig.is_active.is_(True)).order_by(
                desc(LstmKnnTrainingConfig.updated_at)
            ).first()
        if not config:
            raise ValueError(f"未找到训练配置: {stock_code}-{period}")
        return config

    # ----------------------------
    # 训练
    # ----------------------------
    async def train_model(self, request: TrainingRequest) -> TrainingResponse:
        config = self._get_config(request.stock_code, request.period, request.config_id)
        window_size = config.window_size
        lookahead = config.lookahead_days

        loader_opts = self._resolve_lookback_params(config)
        base_df = await self.data_loader.load_series(
            request.stock_code,
            request.period,
            window_size,
            **loader_opts,
        )
        if base_df.empty or len(base_df) <= window_size + lookahead:
            raise ValueError("历史数据不足，无法训练模型")

        base_df = base_df.ffill().dropna()

        feature_bundle = await self._prepare_feature_sequences(
            stock_code=request.stock_code,
            period=request.period,
            window_size=window_size,
            lookahead=lookahead,
            loader_opts=loader_opts,
            base_df=base_df,
        )

        feature_tensor: torch.Tensor = feature_bundle["feature_tensor"]
        target_tensor: torch.Tensor = feature_bundle["target_tensor"]
        targets_array: np.ndarray = feature_bundle["targets"]
        feature_columns: List[str] = feature_bundle["feature_columns"]
        scaler_state: Dict[str, Any] = feature_bundle["scaler_state"]
        feature_frame: pd.DataFrame = feature_bundle["feature_frame"]

        if request.client_id:
            await progress_tracker.update_progress(
                task_id=f"lstm_knn_{request.stock_code}",
                client_id=request.client_id,
                stage="training",
                progress=5,
                message="开始训练LSTM模型",
            )

        # 准备LSTM训练参数，包含优化配置
        lstm_params = config.lstm_params or {}
        lstm_params["use_residual"] = self.use_residual
        lstm_params["use_layer_norm"] = self.use_layer_norm
        lstm_params["stratified_validation"] = self.stratified_validation

        training_result = self.trainer.train(
            feature_tensor=feature_tensor,
            target_tensor=target_tensor,
            lstm_params=lstm_params,
        )

        train_size = training_result.train_size
        val_size = training_result.val_size
        encoded_features = training_result.encoded_features

        knn_train_params = self._adjust_knn_params(config.knn_params or {}, train_size)
        # 合并默认KNN参数
        final_knn_params = {**DEFAULT_KNN_PARAMS, **(config.knn_params or {}), **knn_train_params}
        knn_adapter_train = KNNAdapter(final_knn_params)
        # 传递样本索引用于时间衰减权重
        sample_indices = np.arange(len(encoded_features))
        knn_partial_model, knn_train_metrics = knn_adapter_train.train(
            encoded_features[:train_size],
            targets_array[:train_size],
            sample_indices=sample_indices[:train_size],
        )

        if val_size > 0:
            val_latent = encoded_features[train_size:]
            val_targets = targets_array[train_size:]
            val_predictions = knn_partial_model.predict(val_latent)
            knn_val_metrics = self._compute_regression_metrics(val_predictions, val_targets)
        else:
            knn_val_metrics = None

        knn_full_params = self._adjust_knn_params(config.knn_params or {}, len(targets_array))
        # 合并默认KNN参数
        final_knn_params = {**DEFAULT_KNN_PARAMS, **(config.knn_params or {}), **knn_full_params}
        knn_adapter_final = KNNAdapter(final_knn_params)
        # 传递样本索引用于时间衰减权重
        sample_indices = np.arange(len(encoded_features))
        knn_model, knn_full_metrics = knn_adapter_final.train(
            encoded_features,
            targets_array,
            sample_indices=sample_indices,
        )

        version = datetime.now().strftime("v%Y%m%d_%H%M%S")

        record_rmse = (
            (knn_val_metrics or {}).get("rmse") or knn_full_metrics.get("rmse")
        )
        record_mae = (
            (knn_val_metrics or {}).get("mae") or knn_full_metrics.get("mae")
        )
        record_direction = (
            (knn_val_metrics or {}).get("direction_accuracy")
            or knn_full_metrics.get("direction_accuracy")
        )

        metadata = {
            "stock_code": request.stock_code,
            "period": request.period,
            "window_size": window_size,
            "lookahead_days": lookahead,
            "lstm_params": training_result.resolved_lstm_params,
            "knn_params": config.knn_params,
            "feature_columns": feature_columns,
            "scaler": scaler_state,
            "train_samples": train_size,
            "val_samples": val_size,
            "lstm_train_metrics": asdict(training_result.train_metrics),
            "lstm_val_metrics": asdict(training_result.val_metrics)
            if training_result.val_metrics
            else None,
            "knn_train_metrics": knn_train_metrics,
            "knn_val_metrics": knn_val_metrics,
            "loss_history": training_result.loss_history,
            "val_loss_history": training_result.val_loss_history,
            "target_statistics": {
                "mean": float(np.mean(targets_array)),
                "std": float(np.std(targets_array)),
            },
            # 方案 H: 门控融合网络信息
            "gate_network_state_dict": training_result.gate_network_state_dict,
            "fusion_metrics": training_result.fusion_metrics,
        }

        metadata = {
            key: value
            for key, value in metadata.items()
            if value is not None
        }

        model_path = self.model_manager.save_model(
            request.stock_code,
            request.period,
            version,
            training_result.model_state_dict,
            knn_model,
            metadata,
        )

        now = datetime.utcnow()
        model_record = LstmKnnModelVersion(
            stock_code=request.stock_code,
            period=request.period,
            version=version,
            config_id=config.id,
            model_path=model_path,
            training_duration=training_result.duration_seconds,
            status="completed",
            rmse=record_rmse,
            mae=record_mae,
            direction_accuracy=record_direction,
            created_at=now,
            updated_at=now,
        )
        self.db.add(model_record)
        self.db.commit()
        self.db.refresh(model_record)

        backtest_metrics = knn_val_metrics or knn_full_metrics
        try:
            self._record_backtest_result(
                stock_code=request.stock_code,
                period=request.period,
                horizon=lookahead,
                feature_frame=feature_frame,
                sample_size=len(targets_array),
                metrics=backtest_metrics,
                metadata={
                    "train_metrics": metadata.get("lstm_train_metrics"),
                    "val_metrics": metadata.get("lstm_val_metrics"),
                    "knn_train_metrics": knn_train_metrics,
                    "knn_val_metrics": knn_val_metrics,
                    "loss_history": metadata.get("loss_history"),
                    "val_loss_history": metadata.get("val_loss_history"),
                    "target_statistics": metadata.get("target_statistics"),
                },
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("记录LSTM-KNN回测结果失败: %s", exc, exc_info=True)

        if request.client_id:
            await progress_tracker.update_progress(
                task_id=f"lstm_knn_{request.stock_code}",
                client_id=request.client_id,
                stage="completed",
                progress=100,
                message="训练完成",
                data={
                    "version": version,
                    "rmse": record_rmse,
                    "mae": record_mae,
                    "direction_accuracy": record_direction,
                },
            )

        return TrainingResponse(
            success=True,
            model_version_id=model_record.id,
            version=model_record.version,
            model_path=model_record.model_path,
            training_duration=training_result.duration_seconds,
            rmse=float(record_rmse) if record_rmse is not None else None,
            mae=float(record_mae) if record_mae is not None else None,
            direction_accuracy=float(record_direction) if record_direction is not None else None,
        )

    async def get_training_status(self, model_version_id: int) -> TrainingStatusResponse:
        record = self.db.query(LstmKnnModelVersion).filter(LstmKnnModelVersion.id == model_version_id).first()
        if not record:
            raise ValueError(f"未找到训练记录 {model_version_id}")

        return TrainingStatusResponse(
            id=record.id,
            stock_code=record.stock_code,
            period=record.period,
            version=record.version,
            status=record.status,
            training_duration=record.training_duration,
            rmse=float(record.rmse) if record.rmse is not None else None,
            mae=float(record.mae) if record.mae is not None else None,
            direction_accuracy=float(record.direction_accuracy) if record.direction_accuracy is not None else None,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )

    # ----------------------------
    # 预测
    # ----------------------------
    async def predict(self, request: PredictionRequest) -> PredictionResponse:
        model_record = self._resolve_model_version(
            request.stock_code, request.period, request.model_version, request.lookahead_days
        )
        config = self._get_config(request.stock_code, request.period, model_record.config_id)

        assets = self.model_manager.load_model(
            request.stock_code, request.period, model_record.version
        )
        lstm_state = assets["lstm_state"]
        knn_model = assets["knn_model"]
        metadata = assets.get("metadata", {}) or {}

        # 验证请求的 lookahead_days 是否与模型训练时的 lookahead_days 匹配
        model_lookahead_days = metadata.get("lookahead_days")
        if model_lookahead_days is not None and model_lookahead_days != request.lookahead_days:
            error_msg = (
                f"LSTM-KNN模型训练时的lookahead_days={model_lookahead_days} "
                f"与请求的lookahead_days={request.lookahead_days}不匹配。"
                f"请使用为lookahead_days={request.lookahead_days}训练的模型进行预测。"
                f"股票代码: {request.stock_code}, 模型版本: {model_record.version}"
            )
            logger.error(f"❌ {error_msg}")
            raise ValueError(error_msg)
        else:
            logger.info(
                f"✅ LSTM-KNN预测: lookahead_days匹配。"
                f"模型训练时={model_lookahead_days}, 请求={request.lookahead_days}, "
                f"股票代码: {request.stock_code}, 模型版本: {model_record.version}"
            )

        loader_opts = self._resolve_lookback_params(config)
        base_df = await self.data_loader.load_series(
            request.stock_code,
            request.period,
            config.window_size,
            **loader_opts,
        )
        if base_df.empty or len(base_df) < config.window_size:
            raise ValueError("历史数据不足，无法进行预测")

        base_df = base_df.ffill()

        feature_columns_meta: Optional[List[str]] = metadata.get("feature_columns")
        scaler_state: Optional[Dict[str, Any]] = metadata.get("scaler")

        if feature_columns_meta and scaler_state:
            latest_window, current_price = await self._prepare_prediction_window(
                stock_code=request.stock_code,
                period=request.period,
                window_size=config.window_size,
                loader_opts=loader_opts,
                feature_columns=feature_columns_meta,
                scaler_state=scaler_state,
                base_df=base_df,
                lookahead=request.lookahead_days,  # 使用请求的lookahead_days，而不是config中的
            )
        else:
            latest_window = base_df[FEATURE_COLUMNS].tail(config.window_size).values.astype("float32")
            current_price = float(base_df["close"].iloc[-1])

        tensor = torch.tensor(latest_window, dtype=torch.float32).unsqueeze(0)

        # 从metadata中提取LSTM架构参数
        metadata_lstm_params = metadata.get("lstm_params") if isinstance(metadata.get("lstm_params"), dict) else None

        try:
            lstm = self._build_lstm_model(
                lstm_state,
                tensor.shape[-1],
                config.lstm_params or {},
                metadata_lstm_params,
            )
        except LstmStateMismatchError as exc:
            # 提供更详细的错误信息，帮助调试
            logger.error(
                "LSTM模型加载失败: stock_code=%s, period=%s, metadata_keys=%s, "
                "lstm_params=%s, config.lstm_params=%s",
                request.stock_code,
                request.period,
                list(metadata.keys()) if metadata else [],
                metadata_lstm_params,
                config.lstm_params or {}
            )
            raise ValueError("LSTM模型结构不匹配，无法加载训练权重") from exc
        lstm.eval()
        with torch.no_grad():
            latent = lstm(tensor).cpu().numpy()

        # 方案 I: 多模型集成预测（可选，需配合多模型训练）
        # 当前实现为框架，支持未来扩展到多模型加权平均
        # 完整实现需要：1) 训练多个不同配置的模型 2) 根据验证集表现分配权重 3) 加权平均预测结果
        # KNN预测
        knn_prediction = float(knn_model.predict(latent)[0])

        # 计算市场波动率用于融合
        market_volatility = self._calculate_market_volatility(base_df)

        # 融合预测（如果配置了融合机制）
        use_fusion = (config.lstm_params or {}).get("use_fusion", True)
        if use_fusion:
            prediction = self._fuse_predictions(
                lstm_pred=knn_prediction,  # 注意：这里LSTM的输出已经通过KNN处理
                knn_pred=knn_prediction,
                volatility=market_volatility,
            )
        else:
            prediction = knn_prediction

        predicted_price = current_price * (1 + prediction)

        confidence = None
        knn_val = metadata.get("knn_val_metrics")
        if isinstance(knn_val, dict):
            confidence = knn_val.get("direction_accuracy")
        if confidence is None:
            lstm_val = metadata.get("lstm_val_metrics")
            if isinstance(lstm_val, dict):
                confidence = lstm_val.get("direction_accuracy")
        if confidence is None:
            knn_train = metadata.get("knn_train_metrics")
            if isinstance(knn_train, dict):
                confidence = knn_train.get("direction_accuracy")
        if confidence is None:
            confidence = 0.5
        else:
            confidence = float(max(0.0, min(1.0, float(confidence))))

        return PredictionResponse(
            stock_code=request.stock_code,
            period=request.period,
            version=model_record.version,
            predicted_price=predicted_price,
            predicted_change_percent=prediction * 100,
            confidence=confidence,
            current_price=current_price,
            prediction_time=datetime.utcnow(),
            extra_outputs={
                "raw_return": prediction,
                "knn_val_metrics": knn_val if isinstance(knn_val, dict) else None,
                "lstm_val_metrics": metadata.get("lstm_val_metrics")
                if isinstance(metadata.get("lstm_val_metrics"), dict)
                else None,
            },
        )

    def _build_lstm_model(
        self,
        state_dict: Dict[str, Any],
        input_size: int,
        lstm_params: Dict[str, Any],
        metadata_params: Optional[Dict[str, Any]] = None,
    ) -> torch.nn.Module:
        metadata_params = metadata_params or {}
        lstm_params = lstm_params or {}

        def _infer_params_from_state_dict(state: Dict[str, Any]) -> Dict[str, Any]:
            """从state dict推断LSTM架构参数"""
            inferred = {}
            try:
                # 从state dict keys推断参数
                # 例如: lstm.weight_ih_l0, lstm.weight_hh_l0, lstm.bias_ih_l0, lstm.bias_hh_l0
                state_keys = list(state.keys())

                # 推断num_layers: 查找lX (layer number)的最大值
                layer_nums = []
                for key in state_keys:
                    if "_l" in key:
                        try:
                            parts = key.split("_l")
                            if len(parts) > 1:
                                layer_num = int(parts[1].split("_")[0])
                                layer_nums.append(layer_num)
                        except (ValueError, IndexError):
                            pass
                if layer_nums:
                    inferred["num_layers"] = max(layer_nums) + 1

                # 推断hidden_size: 检查weight_ih_l0的shape
                for key in ["lstm.weight_ih_l0", "weight_ih_l0", "rnn.weight_ih_l0"]:
                    if key in state:
                        shape = state[key].shape
                        if len(shape) >= 1:
                            # weight_ih的shape是 (hidden_size * 4, input_size) 或类似
                            inferred["hidden_size"] = shape[0] // 4
                            break

                # 检查是否使用双向LSTM
                if "lstm.weight_ih_l0_reverse" in state or "weight_ih_l0_reverse" in state:
                    inferred["use_bidirectional"] = True

                # 检查是否使用attention (如果存在attention相关的weight)
                if any("attention" in key for key in state_keys):
                    inferred["use_attention"] = True

                # 检查是否使用layer_norm (如果存在layer_norm.weight或layer_norm.bias)
                if any("layer_norm" in key for key in state_keys):
                    inferred["use_layer_norm"] = True

            except Exception as e:
                logger.warning("从state dict推断参数失败: %s", e)

            return inferred

        def _resolve_param(
            key: str,
            cast_fn,
            default_value: Any,
        ) -> Any:
            for source in (metadata_params, lstm_params):
                if not isinstance(source, dict):
                    continue
                if key in source and source[key] is not None:
                    try:
                        return cast_fn(source[key])
                    except (TypeError, ValueError):
                        logger.warning(
                            "LSTM参数 %s=%s 无法转换，使用默认值 %s",
                            key,
                            source[key],
                            default_value,
                        )
                        break
            return default_value

        hidden_size = max(
            1,
            int(
                _resolve_param(
                    "hidden_size",
                    int,
                    DEFAULT_LSTM_PARAMS["hidden_size"],
                )
            ),
        )
        num_layers = max(
            1,
            int(
                _resolve_param(
                    "num_layers",
                    int,
                    DEFAULT_LSTM_PARAMS["num_layers"],
                )
            ),
        )
        dropout = float(
            _resolve_param(
                "dropout",
                float,
                DEFAULT_LSTM_PARAMS["dropout"],
            )
        )
        dropout = max(0.0, min(1.0, dropout))

        # 新增参数：双向LSTM和Attention
        use_bidirectional = _resolve_param(
            "use_bidirectional",
            bool,
            DEFAULT_LSTM_PARAMS.get("use_bidirectional", False),
        )
        use_attention = _resolve_param(
            "use_attention",
            bool,
            DEFAULT_LSTM_PARAMS.get("use_attention", False),
        )
        attention_dim = _resolve_param(
            "attention_dim",
            lambda x: int(x) if x is not None else None,
            DEFAULT_LSTM_PARAMS.get("attention_dim"),
        )
        use_layer_norm = _resolve_param(
            "use_layer_norm",
            bool,
            DEFAULT_LSTM_PARAMS.get("use_layer_norm", False),
        )

        from app.services.lstm_knn.model import StockLSTM

        lstm = StockLSTM(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            dropout=dropout,
            use_bidirectional=use_bidirectional,
            use_attention=use_attention,
            attention_dim=attention_dim,
            use_layer_norm=use_layer_norm,
        )
        try:
            lstm.load_state_dict(state_dict)
        except RuntimeError as exc:
            # 第一次加载失败，尝试从state dict推断参数并重试
            logger.info("LSTM模型加载失败，尝试从state dict推断参数: %s", exc)
            inferred_params = _infer_params_from_state_dict(state_dict)

            # 检查是否有 layer_norm 键
            has_layer_norm_keys = any("layer_norm" in key for key in state_dict.keys())

            # 用推断的参数覆盖现有参数
            if "hidden_size" in inferred_params:
                hidden_size = max(1, int(inferred_params["hidden_size"]))
            if "num_layers" in inferred_params:
                num_layers = max(1, int(inferred_params["num_layers"]))
            if "use_bidirectional" in inferred_params:
                use_bidirectional = bool(inferred_params["use_bidirectional"])
            if "use_attention" in inferred_params:
                use_attention = bool(inferred_params["use_attention"])
            if "use_layer_norm" in inferred_params:
                use_layer_norm = bool(inferred_params["use_layer_norm"])
            elif not has_layer_norm_keys:
                # 如果推断参数中没有 use_layer_norm 且 state_dict 中没有 layer_norm 键，明确禁用
                use_layer_norm = False

            # 使用推断的参数重新创建模型
            lstm = StockLSTM(
                input_size=input_size,
                hidden_size=hidden_size,
                num_layers=num_layers,
                dropout=dropout,
                use_bidirectional=use_bidirectional,
                use_attention=use_attention,
                attention_dim=attention_dim,
                use_layer_norm=use_layer_norm,
            )

            try:
                lstm.load_state_dict(state_dict)
                logger.info(
                    "成功使用推断参数加载模型: hidden_size=%d, num_layers=%d, bidirectional=%s",
                    hidden_size,
                    num_layers,
                    use_bidirectional,
                )
            except RuntimeError as exc2:
                logger.error("使用推断参数加载仍然失败: %s", exc2)
                raise LstmStateMismatchError(str(exc2)) from exc2
        lstm.eval()
        return lstm

    def _resolve_model_version(
        self, stock_code: str, period: str, version: Optional[str], lookahead_days: Optional[int] = None
    ) -> LstmKnnModelVersion:
        query = self.db.query(LstmKnnModelVersion).filter(
            LstmKnnModelVersion.stock_code == stock_code,
            LstmKnnModelVersion.period == period,
            LstmKnnModelVersion.status == "completed",
        )
        if version:
            record = query.filter(LstmKnnModelVersion.version == version).first()
        elif lookahead_days:
            # 根据lookahead_days查找对应的模型
            records = query.order_by(desc(LstmKnnModelVersion.created_at)).all()
            # 首先尝试从metadata中查找lookahead_days匹配的模型
            for rec in records:
                try:
                    assets = self.model_manager.load_model(stock_code, period, rec.version)
                    metadata = assets.get("metadata", {}) or {}
                    if metadata.get("lookahead_days") == lookahead_days:
                        record = rec
                        logger.info(
                            f"找到匹配lookahead_days={lookahead_days}的模型: {rec.version}"
                        )
                        break
                except Exception as e:
                    logger.warning(f"加载模型{rec.version}失败，继续尝试下一个: {e}")
                    continue
            else:
                # 如果没有找到完全匹配的，使用最新的模型
                record = records[0] if records else None
                logger.warning(
                    f"未找到lookahead_days={lookahead_days}的模型，使用最新模型: {record.version if record else '无'}"
                )
        else:
            record = query.order_by(desc(LstmKnnModelVersion.created_at)).first()
        if not record:
            raise ValueError("找不到已完成的模型版本")
        return record

    # ----------------------------
    # 模型列表
    # ----------------------------
    async def list_models(self, stock_code: str, period: str) -> ModelListResponse:
        records: List[LstmKnnModelVersion] = (
            self.db.query(LstmKnnModelVersion)
            .filter(
                LstmKnnModelVersion.stock_code == stock_code,
                LstmKnnModelVersion.period == period,
            )
            .order_by(desc(LstmKnnModelVersion.created_at))
            .all()
        )
        items = [
            ModelVersionItem(
                id=rec.id,
                version=rec.version,
                status=rec.status,
                training_duration=rec.training_duration,
                rmse=float(rec.rmse) if rec.rmse is not None else None,
                mae=float(rec.mae) if rec.mae is not None else None,
                direction_accuracy=float(rec.direction_accuracy) if rec.direction_accuracy is not None else None,
                created_at=rec.created_at,
            )
            for rec in records
        ]
        return ModelListResponse(stock_code=stock_code, period=period, models=items)

    # ----------------------------
    # 评估（占位实现）
    # ----------------------------
    async def evaluate(self, request: EvaluationRequest) -> EvaluationResponse:
        model_record = self._resolve_model_version(
            request.stock_code, request.period, request.model_version
        )
        metrics = EvaluationMetrics(
            rmse=float(model_record.rmse) if model_record.rmse is not None else 0.0,
            mae=float(model_record.mae) if model_record.mae is not None else 0.0,
            direction_accuracy=float(model_record.direction_accuracy) if model_record.direction_accuracy is not None else 0.0,
            sample_size=0,
        )
        return EvaluationResponse(
            stock_code=request.stock_code,
            period=request.period,
            model_version=model_record.version,
            metrics=metrics,
            evaluation_time=datetime.utcnow(),
        )

    # ----------------------------
    # 批量训练与信号
    # ----------------------------
    async def run_batch_prediction(
        self,
        period: str = "daily",
        horizons: Optional[List[int]] = None,
        *,
        progress_callback: Optional[
            Callable[[str, int, int, str, str, Optional[int]], None]
        ] = None,
        max_workers: int = 4,
    ) -> BatchRunResponse:
        horizons = horizons or [1, 2, 3]
        horizons = sorted({int(h) for h in horizons if isinstance(h, (int, float)) and int(h) > 0})
        if not horizons:
            raise ValueError("预测周期配置无效")
        start_time = datetime.utcnow()
        batch_time = start_time

        # 清空历史预测结果（内部会输出日志）
        cleared = self._clear_previous_predictions()

        stock_list = self._fetch_stock_list(period)
        total = len(stock_list)
        completed = 0
        failures = 0
        strong_signals = 0
        signal_records: List[LstmKnnYc] = []
        sequence_cache: Dict[Tuple[str, str, int, Tuple[int, ...]], Dict[str, Any]] = {}
        
        # 【优化方案 N】批量预加载 K 线数据
        # 一次性加载所有股票的 K 线数据，减少数据库查询次数
        logger.info(f"开始批量预加载 {total} 只股票的 K 线数据...")
        all_stock_codes = [code for code, _ in stock_list]
        kline_data_map = await self._batch_load_kline_data(all_stock_codes, period)
        logger.info(f"批量预加载完成，成功加载 {len(kline_data_map)}/{total} 只股票的数据")

        # 【优化方案 N+1】批量获取配置，消除 N+1 查询问题
        # 一次性获取所有股票的配置，避免每支股票单独查询数据库
        logger.info(f"开始批量获取 {total} 只股票的 LSTM-KNN 配置...")
        config_map = self._batch_fetch_configs(all_stock_codes, period)
        logger.info(f"批量配置获取完成，成功获取 {len(config_map)}/{total} 只股票的配置")

        semaphore = asyncio.Semaphore(max(1, max_workers))
        counter_lock = asyncio.Lock()
        saved_count = 0  # 已保存的信号数量
        BATCH_SAVE_SIZE = 10  # 每10个信号保存一次

        async def _save_signals_batch(records_to_save: List[LstmKnnYc], batch_number: int) -> int:
            """保存一批强烈买入信号到数据库"""
            if not records_to_save:
                return 0
            
            try:
                logger.info("开始保存第 %s 批强烈买入信号（%s 条）到数据库...", batch_number, len(records_to_save))
                
                for record in records_to_save:
                    self.db.add(record)
                
                self.db.flush()
                self.db.commit()
                
                logger.info("✅ 成功保存第 %s 批 %s 条强烈买入信号到 lstm_knn_yc 表", batch_number, len(records_to_save))
                
                # 验证数据是否真的写入数据库
                verify_count = self.db.query(LstmKnnYc).filter(
                    LstmKnnYc.batch_time == batch_time
                ).count()
                logger.debug("验证: 数据库中 batch_time=%s 的记录数: %s", batch_time, verify_count)
                
                return len(records_to_save)
            except Exception as commit_error:
                logger.error("❌ 保存第 %s 批强烈买入信号到数据库失败: %s", batch_number, commit_error, exc_info=True)
                self.db.rollback()
                raise

        async def process_stock(index: int, stock_code: str, stock_name: str, kline_data_map: Dict[str, pd.DataFrame]) -> None:
            nonlocal completed, failures, strong_signals, saved_count
            config = None  # 确保 finally 块能访问
            async with semaphore:
                if progress_callback:
                    progress_callback(
                        "start",
                        index,
                        total,
                        stock_code,
                        stock_name,
                        None,
                    )
                try:
                    # 获取最新交易日和上一个交易日
                    latest_trading_day = get_latest_trading_day()
                    previous_trading_day = get_previous_trading_day()
                    
                    if latest_trading_day is None:
                        logger.warning("股票%s: 无法获取最新交易日，跳过", stock_code)
                        async with counter_lock:
                            failures += 1
                        return
                    
                    # 【优化方案 N】使用预加载的 K 线数据，避免单独查询数据库
                    stock_kline_df = kline_data_map.get(stock_code)
                    
                    if stock_kline_df is None or stock_kline_df.empty:
                        logger.info(
                            "股票%s(%s): 预加载数据中未找到 K 线数据，跳过预测",
                            stock_code, stock_name
                        )
                        async with counter_lock:
                            completed += 1
                        return
                    
                    # 验证数据是否包含最新交易日或上一个交易日
                    latest_date_in_df = stock_kline_df['trade_date'].max()
                    if isinstance(latest_date_in_df, pd.Timestamp):
                        latest_date_in_df = latest_date_in_df.date()
                    elif not isinstance(latest_date_in_df, date):
                        latest_date_in_df = pd.to_datetime(latest_date_in_df).date()
                    
                    if latest_date_in_df != latest_trading_day and (previous_trading_day is None or latest_date_in_df != previous_trading_day):
                        logger.info(
                            "股票%s(%s): 数据最后日期%s不是最新交易日%s或上一个交易日%s，跳过预测",
                            stock_code, stock_name, latest_date_in_df, latest_trading_day,
                            previous_trading_day if previous_trading_day else 'N/A'
                        )
                        async with counter_lock:
                            completed += 1
                        return
                    
                    # 验证数据量是否足够
                    if len(stock_kline_df) < 200:
                        logger.info(
                            "股票%s(%s): 数据不足 200 天（实际%d天），跳过 LSTM-KNN 预测",
                            stock_code, stock_name, len(stock_kline_df)
                        )
                        async with counter_lock:
                            completed += 1
                        return
                    
                    # 【优化方案 N+1】使用批量获取的配置，避免 N+1 查询
                    config = config_map.get(stock_code)
                    if config is None:
                        logger.warning("股票%s 未找到配置，跳过预测", stock_code)
                        async with counter_lock:
                            completed += 1
                        return

                    # 【阶段三-A：LSTM 轻量化】合并默认配置，确保使用最新的轻量化参数
                    # 当数据库配置为空或缺失时，使用 DEFAULT_LSTM_PARAMS
                    lstm_params = dict(DEFAULT_LSTM_PARAMS)  # 复制默认配置
                    if config.lstm_params:
                        # 数据库有配置时，覆盖默认值
                        lstm_params.update(config.lstm_params)

                    knn_params = dict(DEFAULT_KNN_PARAMS)  # 复制默认配置
                    if config.knn_params:
                        knn_params.update(config.knn_params)

                    # 【优化 1.4】传递预加载的 K 线数据，避免重复查询数据库
                    horizon_results = await self._train_and_predict_multi_horizon(
                        stock_code=stock_code,
                        period=period,
                        window_size=config.window_size,
                        lookaheads=horizons,
                        lstm_params=lstm_params,
                        knn_params=knn_params,
                        cache=sequence_cache,
                        preloaded_kline_df=stock_kline_df,  # 【新增】传递预加载的数据
                    )

                    primary_horizon = horizons[0]
                    primary_result = horizon_results.get(primary_horizon)
                    if not primary_result and horizon_results:
                        primary_horizon = sorted(horizon_results.keys())[0]
                        primary_result = horizon_results[primary_horizon]
                    if not primary_result:
                        logger.warning("股票%s 未生成有效预测结果，跳过信号记录", stock_code)
                        async with counter_lock:
                            completed += 1
                        return
                    default_result = primary_result

                    strong_record = None
                    # 检查是否有任何预测周期的涨幅超过5%
                    max_change_percent = max(
                        (horizon_results[h]["change_percent"] for h in horizons if h in horizon_results),
                        default=0.0
                    )
                    
                    if max_change_percent > 0.05:
                        strong_record = LstmKnnYc(
                            batch_time=batch_time,
                            stock_code=stock_code,
                            stock_name=stock_name,
                            current_price=primary_result["current_price"],
                            prediction_1d_price=horizon_results.get(
                                1, default_result
                            )["predicted_price"],
                            prediction_2d_price=horizon_results.get(
                                2, default_result
                            )["predicted_price"],
                            prediction_3d_price=horizon_results.get(
                                3, default_result
                            )["predicted_price"],
                            change_percent_1d=horizon_results.get(
                                1, default_result
                            )["change_percent"],
                            change_percent_2d=horizon_results.get(
                                2, default_result
                            )["change_percent"],
                            change_percent_3d=horizon_results.get(
                                3, default_result
                            )["change_percent"],
                        )
                        logger.info(
                            "股票 %s(%s) 满足强烈买入信号条件: 最大涨幅=%.2f%%, 当前价格=%.2f",
                            stock_code, stock_name, max_change_percent * 100, primary_result["current_price"]
                        )

                    async with counter_lock:
                        completed += 1
                        if strong_record:
                            strong_signals += 1
                            signal_records.append(strong_record)
                            current_total = len(signal_records)
                            logger.debug(
                                "已添加强烈买入信号: %s, 当前信号总数: %s",
                                stock_code, current_total
                            )
                            
                            # 每识别到10个强烈信号就保存一次
                            if current_total - saved_count >= BATCH_SAVE_SIZE:
                                records_to_save = signal_records[saved_count:current_total]
                                batch_number = (current_total // BATCH_SAVE_SIZE) + 1
                                try:
                                    saved_in_batch = await _save_signals_batch(records_to_save, batch_number)
                                    saved_count += saved_in_batch
                                    logger.info(
                                        "已累计保存 %s 条强烈买入信号到数据库（当前批次: %s 条）",
                                        saved_count, saved_in_batch
                                    )
                                except Exception as save_error:
                                    logger.error(
                                        "保存批次失败，但继续处理: %s",
                                        save_error,
                                        exc_info=True
                                    )
                except Exception as exc:
                    async with counter_lock:
                        failures += 1
                    logger.error("批量预测股票%s失败: %s", stock_code, exc, exc_info=True)
                finally:
                    # 清理当前股票的缓存条目，释放内存
                    if config is not None:
                        cache_key = (stock_code, period, config.window_size, tuple(horizons))
                        sequence_cache.pop(cache_key, None)

                    # 清理PyTorch GPU/CPU缓存
                    import gc
                    import torch
                    gc.collect()
                    if torch.cuda.is_available():
                        torch.cuda.empty_cache()

                    if progress_callback:
                        progress_callback(
                            "done",
                            index,
                            total,
                            stock_code,
                            stock_name,
                            None,
                        )

        try:
            await asyncio.gather(
                *(process_stock(index, stock_code, stock_name, kline_data_map) for index, (stock_code, stock_name) in enumerate(stock_list, start=1))
            )
        except (asyncio.CancelledError, KeyboardInterrupt) as e:
            logger.warning("批量预测任务被中断: %s", type(e).__name__)
            logger.info("已识别的强烈买入信号已通过分批保存机制保存到数据库（每10个保存一次）")
            logger.info("正在保存剩余的强烈买入信号（不足10个的）...")
            # 继续执行保存剩余信号的逻辑，不重新抛出异常

        # 保存剩余的强烈买入信号到数据库（不足10个的）
        logger.info("股票处理完成（正常完成或被中断），准备保存剩余的强烈买入信号。当前信号记录数: %s, 已保存: %s", len(signal_records), saved_count)
        
        if signal_records and saved_count < len(signal_records):
            remaining_records = signal_records[saved_count:]
            logger.info("准备保存剩余的 %s 条强烈买入信号到数据库", len(remaining_records))
            
            # 打印前10条信号信息用于调试（仅显示剩余未保存的）
            for i, record in enumerate(remaining_records[:10]):
                logger.info(
                    "剩余信号 %s: %s(%s) - 1日:%.2f%% 2日:%.2f%% 3日:%.2f%%",
                    i + 1,
                    record.stock_code,
                    record.stock_name,
                    float(record.change_percent_1d) * 100,
                    float(record.change_percent_2d) * 100,
                    float(record.change_percent_3d) * 100,
                )
            
            try:
                final_batch_number = (saved_count // BATCH_SAVE_SIZE) + 1
                saved_in_final = await _save_signals_batch(remaining_records, final_batch_number)
                saved_count += saved_in_final
                logger.info("✅ 最终保存了剩余的 %s 条强烈买入信号，累计保存总数: %s", saved_in_final, saved_count)
            except Exception as commit_error:
                logger.error("❌ 保存剩余强烈买入信号到数据库失败: %s", commit_error, exc_info=True)
                self.db.rollback()
                raise
        
        # 最终验证所有数据是否都写入数据库
        if signal_records:
            try:
                verify_count = self.db.query(LstmKnnYc).filter(
                    LstmKnnYc.batch_time == batch_time
                ).count()
                logger.info("最终验证: 数据库中 batch_time=%s 的记录数: %s, 期望: %s", batch_time, verify_count, len(signal_records))
                
                if verify_count != len(signal_records):
                    logger.error(
                        "⚠️ 数据验证失败: 期望 %s 条记录，实际只有 %s 条",
                        len(signal_records), verify_count
                    )
                else:
                    logger.info("✅ 数据验证成功: 所有 %s 条强烈买入信号已正确保存到数据库", verify_count)
            except Exception as verify_error:
                logger.warning("验证数据时出错: %s", verify_error)
        else:
            logger.warning("⚠️ 本次批量预测未发现强烈买入信号（涨幅超过5%）")

        duration_seconds = int((datetime.utcnow() - start_time).total_seconds())

        # 检查是否被中断（通过检查完成数量是否小于总数）
        was_interrupted = completed < total
        
        if was_interrupted:
            logger.warning(
                "批量预测被中断: 总数=%s 已完成=%s 失败=%s 强烈信号=%s 耗时=%ss",
                total,
                completed,
                failures,
                strong_signals,
                duration_seconds,
            )
            logger.info("提示: 已识别的强烈买入信号已分批保存到数据库，不会丢失")
        else:
            logger.info(
                "批量预测完成: 总数=%s 成功=%s 失败=%s 强烈信号=%s 耗时=%ss",
                total,
                completed,
                failures,
                strong_signals,
                duration_seconds,
            )

        return BatchRunResponse(
            success=True,
            batch_time=batch_time,
            total_stocks=total,
            completed=completed,
            failures=failures,
            strong_signals=strong_signals,
            duration_seconds=duration_seconds,
        )

    async def get_latest_signals(self) -> StrongSignalListResponse:
        latest_batch = (
            self.db.query(LstmKnnYc.batch_time)
            .order_by(LstmKnnYc.batch_time.desc())
            .limit(1)
            .scalar()
        )
        if not latest_batch:
            return StrongSignalListResponse(batch_time=datetime.utcnow(), total=0, signals=[])

        records = (
            self.db.query(LstmKnnYc)
            .filter(LstmKnnYc.batch_time == latest_batch)
            .order_by(LstmKnnYc.change_percent_3d.desc())
            .all()
        )

        signals = [
            StrongSignalItem(
                batch_time=record.batch_time,
                stock_code=record.stock_code,
                stock_name=record.stock_name,
                current_price=float(record.current_price),
                prediction_1d_price=float(record.prediction_1d_price),
                prediction_2d_price=float(record.prediction_2d_price),
                prediction_3d_price=float(record.prediction_3d_price),
                change_percent_1d=float(record.change_percent_1d),
                change_percent_2d=float(record.change_percent_2d),
                change_percent_3d=float(record.change_percent_3d),
                created_at=record.created_at,
            )
            for record in records
        ]

        return StrongSignalListResponse(
            batch_time=latest_batch,
            total=len(signals),
            signals=signals,
        )

    async def cross_compare_signals(self) -> CrossComparisonStatsResponse:
        """
        执行交叉比对，将LSTM-KNN和KNN批量预测的结果进行比对并存入数据库
        """
        try:
            # 0. 首先清空现有数据（无论后续操作是否成功）
            logger.info("清空lstm_knn_all表中的现有数据")
            deleted_count = self.db.query(LstmKnnAll).delete()
            self.db.commit()
            logger.info(f"已清空{deleted_count}条历史数据")

            # 1. 获取LSTM-KNN最新批次的数据
            latest_lstm_batch = (
                self.db.query(LstmKnnYc.batch_time)
                .order_by(LstmKnnYc.batch_time.desc())
                .limit(1)
                .scalar()
            )

            # 2. 获取KNN批量预测最新批次的数据
            latest_knn_batch = (
                self.db.query(KNNBatchPrediction.batch_date)
                .order_by(KNNBatchPrediction.batch_date.desc())
                .limit(1)
                .scalar()
            )

            if not latest_lstm_batch or not latest_knn_batch:
                logger.warning("LSTM或KNN数据不存在，无法执行交叉比对")
                return CrossComparisonStatsResponse(
                    success=False,
                    total=0,
                    comparison_time=None,
                    lstm_batch_time=latest_lstm_batch,
                    knn_batch_date=latest_knn_batch,
                )

            # 3. 获取两个表的数据
            lstm_records = (
                self.db.query(LstmKnnYc)
                .filter(LstmKnnYc.batch_time == latest_lstm_batch)
                .all()
            )

            knn_records = (
                self.db.query(KNNBatchPrediction)
                .filter(KNNBatchPrediction.batch_date == latest_knn_batch)
                .all()
            )

            # 4. 按stock_code建立映射
            lstm_dict = {record.stock_code: record for record in lstm_records}
            knn_dict = {record.stock_code: record for record in knn_records}

            # 5. 找出共同股票
            common_stocks = set(lstm_dict.keys()) & set(knn_dict.keys())
            
            logger.info(
                f"数据统计：LSTM记录数={len(lstm_records)}, "
                f"KNN记录数={len(knn_records)}, "
                f"共同股票数={len(common_stocks)}"
            )

            if not common_stocks:
                logger.warning("没有找到共同股票，无法执行交叉比对（数据已清空）")
                return CrossComparisonStatsResponse(
                    success=False,
                    total=0,
                    comparison_time=datetime.utcnow(),
                    lstm_batch_time=latest_lstm_batch,
                    knn_batch_date=latest_knn_batch,
                )

            # 6. 准备批量插入数据
            # 将date转换为datetime进行比较，需要处理时区问题
            from datetime import time
            # 将date转换为datetime（不带时区）
            knn_batch_datetime_naive = datetime.combine(latest_knn_batch, time.min)
            # 如果latest_lstm_batch有时区信息，给knn_batch_datetime也加上相同时区
            if latest_lstm_batch.tzinfo is not None:
                # 使用UTC时区（因为数据库存储的是UTC）
                from datetime import timezone
                knn_batch_datetime = knn_batch_datetime_naive.replace(tzinfo=timezone.utc)
            else:
                knn_batch_datetime = knn_batch_datetime_naive
            comparison_time = max(latest_lstm_batch, knn_batch_datetime)
            insert_data = []

            for stock_code in common_stocks:
                lstm_record = lstm_dict[stock_code]
                knn_record = knn_dict[stock_code]

                # 确定当前价格（优先使用LSTM的）
                current_price = float(lstm_record.current_price)

                insert_data.append(
                    {
                        "stock_code": stock_code,
                        "stock_name": lstm_record.stock_name,
                        "prediction_time": comparison_time,
                        "current_price": current_price,
                        # KNN数据
                        "knn_prediction_1d_price": (
                            float(knn_record.prediction_1day)
                            if knn_record.prediction_1day is not None
                            else None
                        ),
                        "knn_change_percent_1d": (
                            float(knn_record.change_percent_1day)
                            if knn_record.change_percent_1day is not None
                            else None
                        ),
                        "knn_prediction_2d_price": (
                            float(knn_record.prediction_2day)
                            if knn_record.prediction_2day is not None
                            else None
                        ),
                        "knn_change_percent_2d": (
                            float(knn_record.change_percent_2day)
                            if knn_record.change_percent_2day is not None
                            else None
                        ),
                        "knn_prediction_3d_price": (
                            float(knn_record.prediction_3day)
                            if knn_record.prediction_3day is not None
                            else None
                        ),
                        "knn_change_percent_3d": (
                            float(knn_record.change_percent_3day)
                            if knn_record.change_percent_3day is not None
                            else None
                        ),
                        # LSTM数据
                        "lstm_prediction_1d_price": float(lstm_record.prediction_1d_price),
                        "lstm_change_percent_1d": float(lstm_record.change_percent_1d),
                        "lstm_prediction_2d_price": float(lstm_record.prediction_2d_price),
                        "lstm_change_percent_2d": float(lstm_record.change_percent_2d),
                        "lstm_prediction_3d_price": float(lstm_record.prediction_3d_price),
                        "lstm_change_percent_3d": float(lstm_record.change_percent_3d),
                        # 置信度（来自KNN）
                        "confidence_3day": (
                            float(knn_record.confidence_3day)
                            if knn_record.confidence_3day is not None
                            else None
                        ),
                    }
                )

            # 8. 批量插入
            if insert_data:
                logger.info(f"准备插入{len(insert_data)}条交叉比对数据")
                try:
                    self.db.bulk_insert_mappings(LstmKnnAll, insert_data)
                    self.db.commit()
                    logger.info(f"成功插入{len(insert_data)}条数据到lstm_knn_all表")
                except Exception as insert_error:
                    logger.error(f"批量插入数据失败: {insert_error}", exc_info=True)
                    self.db.rollback()
                    raise
            else:
                logger.warning("没有数据需要插入")

            logger.info(
                f"交叉比对完成：共比对{len(insert_data)}只股票，"
                f"LSTM批次时间：{latest_lstm_batch}，KNN批次日期：{latest_knn_batch}"
            )

            return CrossComparisonStatsResponse(
                success=True,
                total=len(insert_data),
                comparison_time=comparison_time,
                lstm_batch_time=latest_lstm_batch,
                knn_batch_date=latest_knn_batch,
            )

        except Exception as e:
            logger.error(f"交叉比对失败: {e}", exc_info=True)
            self.db.rollback()
            return CrossComparisonStatsResponse(
                success=False,
                total=0,
                comparison_time=None,
                lstm_batch_time=None,
                knn_batch_date=None,
            )

    async def get_cross_comparison_results(self) -> CrossComparisonResponse:
        """
        获取交叉比对结果
        """
        try:
            # 查询所有比对结果，按置信度降序排列（NULL值排在最后）
            records = (
                self.db.query(LstmKnnAll)
                .order_by(
                    LstmKnnAll.confidence_3day.desc().nullslast(),
                    LstmKnnAll.created_at.desc()
                )
                .all()
            )

            if not records:
                return CrossComparisonResponse(
                    success=True,
                    total=0,
                    comparison_time=None,
                    lstm_batch_time=None,
                    knn_batch_date=None,
                    results=[],
                )

            # 获取最新的比对时间
            latest_comparison_time = records[0].created_at

            # 尝试获取批次时间信息（从原始表查询最新批次）
            latest_lstm_batch = (
                self.db.query(LstmKnnYc.batch_time)
                .order_by(LstmKnnYc.batch_time.desc())
                .limit(1)
                .scalar()
            )

            latest_knn_batch = (
                self.db.query(KNNBatchPrediction.batch_date)
                .order_by(KNNBatchPrediction.batch_date.desc())
                .limit(1)
                .scalar()
            )

            # 转换为响应格式
            results = [
                CrossComparisonItem(
                    stock_code=record.stock_code,
                    stock_name=record.stock_name,
                    prediction_time=record.prediction_time,
                    current_price=float(record.current_price),
                    knn_prediction_1d_price=(
                        float(record.knn_prediction_1d_price)
                        if record.knn_prediction_1d_price is not None
                        else None
                    ),
                    knn_change_percent_1d=(
                        float(record.knn_change_percent_1d)
                        if record.knn_change_percent_1d is not None
                        else None
                    ),
                    lstm_prediction_1d_price=(
                        float(record.lstm_prediction_1d_price)
                        if record.lstm_prediction_1d_price is not None
                        else None
                    ),
                    lstm_change_percent_1d=(
                        float(record.lstm_change_percent_1d)
                        if record.lstm_change_percent_1d is not None
                        else None
                    ),
                    knn_prediction_2d_price=(
                        float(record.knn_prediction_2d_price)
                        if record.knn_prediction_2d_price is not None
                        else None
                    ),
                    knn_change_percent_2d=(
                        float(record.knn_change_percent_2d)
                        if record.knn_change_percent_2d is not None
                        else None
                    ),
                    lstm_prediction_2d_price=(
                        float(record.lstm_prediction_2d_price)
                        if record.lstm_prediction_2d_price is not None
                        else None
                    ),
                    lstm_change_percent_2d=(
                        float(record.lstm_change_percent_2d)
                        if record.lstm_change_percent_2d is not None
                        else None
                    ),
                    knn_prediction_3d_price=(
                        float(record.knn_prediction_3d_price)
                        if record.knn_prediction_3d_price is not None
                        else None
                    ),
                    knn_change_percent_3d=(
                        float(record.knn_change_percent_3d)
                        if record.knn_change_percent_3d is not None
                        else None
                    ),
                    lstm_prediction_3d_price=(
                        float(record.lstm_prediction_3d_price)
                        if record.lstm_prediction_3d_price is not None
                        else None
                    ),
                    lstm_change_percent_3d=(
                        float(record.lstm_change_percent_3d)
                        if record.lstm_change_percent_3d is not None
                        else None
                    ),
                    confidence_3day=(
                        float(record.confidence_3day)
                        if record.confidence_3day is not None
                        else None
                    ),
                    created_at=record.created_at,
                )
                for record in records
            ]

            return CrossComparisonResponse(
                success=True,
                total=len(results),
                comparison_time=latest_comparison_time,
                lstm_batch_time=latest_lstm_batch,
                knn_batch_date=latest_knn_batch,
                results=results,
            )

        except Exception as e:
            logger.error(f"获取交叉比对结果失败: {e}", exc_info=True)
            return CrossComparisonResponse(
                success=False,
                total=0,
                comparison_time=None,
                lstm_batch_time=None,
                knn_batch_date=None,
                results=[],
            )

    async def filter_magic_nine_turn(self) -> Dict[str, Any]:
        """
        执行神奇九转筛选

        1. 从Today_stock表获取最新日期的10支股票
        2. 对每只股票计算神奇九转信号
        3. 更新Today_stock表的nine_turn_signal字段
        4. 返回计算结果
        """
        try:
            from app.services.magic_nine_turn_calculator import calculate_magic_nine_turn_signal

            # 1. 从Today_stock表获取最新日期的10支股票
            latest_date = (
                self.db.query(TodayStock.created_at)
                .order_by(TodayStock.created_at.desc())
                .first()
            )

            if not latest_date:
                return {
                    "success": False,
                    "message": "没有找到今日股票数据",
                    "total": 0,
                    "results": [],
                    "filter_time": None,
                }

            # 获取最新日期的10支股票
            today_stocks = (
                self.db.query(TodayStock)
                .order_by(TodayStock.created_at.desc())
                .limit(10)
                .all()
            )

            if not today_stocks:
                return {
                    "success": False,
                    "message": "没有找到今日股票数据",
                    "total": 0,
                    "results": [],
                    "filter_time": None,
                }

            filter_time = datetime.utcnow()
            results = []

            # 2. 对每只股票计算神奇九转信号
            for stock in today_stocks:
                stock_code = stock.stock_code
                stock_name = stock.stock_name

                try:
                    # 获取K线数据（从2025年1月1日开始，至少13天）
                    start_date = date(2025, 1, 1)

                    kline_records = (
                        self.db.query(StockKlineData)
                        .filter(
                            StockKlineData.stock_code == stock_code,
                            StockKlineData.period == 'daily',
                            StockKlineData.trade_date >= start_date
                        )
                        .order_by(StockKlineData.trade_date.desc())
                        .limit(100)  # 获取更多数据，确保有足够的数据进行计算
                        .all()
                    )

                    if len(kline_records) < 13:
                        logger.warning(f"股票{stock_code}的K线数据不足，只有{len(kline_records)}天")
                        # 数据不足时，设置为0
                        nine_turn_signal = 0
                    else:
                        # 转换为列表（按日期升序）
                        kline_data = []
                        for record in reversed(kline_records):  # 反转，从旧到新
                            if record.close_price and record.close_price > 0:
                                kline_data.append({
                                    'close_price': float(record.close_price),
                                    'close': float(record.close_price),
                                })

                        if len(kline_data) < 13:
                            nine_turn_signal = 0
                        else:
                            # 计算神奇九转信号
                            nine_turn_signal = calculate_magic_nine_turn_signal(kline_data)

                    # 3. 更新Today_stock表的nine_turn_signal字段
                    stock.nine_turn_signal = nine_turn_signal
                    self.db.commit()

                    # 添加到结果列表
                    results.append({
                        "stock_code": stock_code,
                        "stock_name": stock_name,
                        "nine_turn_signal": nine_turn_signal,
                    })

                except Exception as e:
                    logger.error(f"计算股票{stock_code}的神奇九转信号失败: {e}", exc_info=True)
                    continue

            return {
                "success": True,
                "message": f"计算完成，共{len(results)}只股票",
                "total": len(results),
                "results": results,
                "filter_time": filter_time,
            }

        except Exception as e:
            logger.error(f"神奇九转筛选失败: {e}", exc_info=True)
            self.db.rollback()
            return {
                "success": False,
                "message": f"筛选失败: {str(e)}",
                "total": 0,
                "results": [],
                "filter_time": None,
            }

    async def get_magic_nine_turn_results(self) -> Dict[str, Any]:
        """
        获取最新的神奇九转筛选结果（从Today_stock表查询最新10支股票）
        """
        try:
            # 从Today_stock表查询最新日期的10支股票
            today_stocks = (
                self.db.query(TodayStock)
                .order_by(TodayStock.created_at.desc())
                .limit(10)
                .all()
            )

            if not today_stocks:
                return {
                    "success": True,
                    "total": 0,
                    "results": [],
                    "filter_time": None,
                }

            # 获取最新的筛选时间
            latest_filter_time = today_stocks[0].created_at

            # 转换为响应格式（移除confidence_3day）
            results = [
                {
                    "stock_code": stock.stock_code,
                    "stock_name": stock.stock_name,
                    "nine_turn_signal": stock.nine_turn_signal if stock.nine_turn_signal is not None else 0,
                }
                for stock in today_stocks
            ]

            return {
                "success": True,
                "total": len(results),
                "results": results,
                "filter_time": latest_filter_time,
            }

        except Exception as e:
            logger.error(f"获取神奇九转筛选结果失败: {e}", exc_info=True)
            return {
                "success": False,
                "total": 0,
                "results": [],
                "filter_time": None,
            }

    # ----------------------------
    # 内部辅助方法
    # ----------------------------
    def _fetch_stock_list(self, period: str) -> List[Tuple[str, str]]:
        # 从Stock表获取所有股票代码（与数据下载保持一致）
        stock_list = self.db.query(Stock).order_by(Stock.code.asc()).all()

        codes = [stock.code for stock in stock_list]
        if not codes:
            return []

        # 跳过指数代码
        filtered_codes = []
        for code in codes:
            normalized = code.upper()
            if normalized.lower().startswith("sh") or normalized.lower().startswith("sz"):
                normalized = normalized[2:]
            if normalized in self.SKIP_INDEX_CODES:
                continue
            filtered_codes.append(code)

        if not filtered_codes:
            return []

        name_map = {
            stock.code: stock.name
            for stock in self.db.query(Stock).filter(Stock.code.in_(filtered_codes)).all()
        }

        return [(code, name_map.get(code, f"股票{code}")) for code in filtered_codes]

    def _batch_fetch_configs(self, stock_codes: List[str], period: str) -> Dict[str, LstmKnnTrainingConfig]:
        """批量获取所有股票的配置，消除 N+1 查询问题"""
        if not stock_codes:
            return {}

        configs = (
            self.db.query(LstmKnnTrainingConfig)
            .filter(
                LstmKnnTrainingConfig.stock_code.in_(stock_codes),
                LstmKnnTrainingConfig.period == period,
            )
            .all()
        )

        config_map = {config.stock_code: config for config in configs}

        # 为没有配置的股票创建默认配置（批量）
        missing_codes = set(stock_codes) - set(config_map.keys())
        if missing_codes:
            logger.info(f"为 {len(missing_codes)} 只股票创建默认配置...")
            now = datetime.utcnow()
            default_configs = []
            for code in missing_codes:
                config = LstmKnnTrainingConfig(
                    stock_code=code,
                    period=period,
                    config_name="default",
                    window_size=100,
                    lookahead_days=3,
                    lstm_params={},
                    knn_params={},
                    batch_threshold_seconds=600,
                    is_active=True,
                    created_at=now,
                    updated_at=now,
                )
                default_configs.append(config)
                config_map[code] = config

            self.db.add_all(default_configs)
            self.db.commit()

        return config_map

    def _ensure_default_config(self, stock_code: str, period: str) -> LstmKnnTrainingConfig:
        config = (
            self.db.query(LstmKnnTrainingConfig)
            .filter(
                LstmKnnTrainingConfig.stock_code == stock_code,
                LstmKnnTrainingConfig.period == period,
            )
            .order_by(LstmKnnTrainingConfig.updated_at.desc())
            .first()
        )
        if config:
            return config

        now = datetime.utcnow()
        config = LstmKnnTrainingConfig(
            stock_code=stock_code,
            period=period,
            config_name="default",
            window_size=100,
            lookahead_days=3,
            lstm_params={},
            knn_params={},
            batch_threshold_seconds=600,
            is_active=True,
            created_at=now,
            updated_at=now,
        )
        self.db.add(config)
        self.db.commit()
        self.db.refresh(config)
        return config

    def _clear_previous_predictions(self) -> int:
        """清空历史预测结果，返回删除记录数"""
        try:
            logger.info("开始清空 lstm_knn_yc 表中的历史数据")
            deleted = self.db.query(LstmKnnYc).delete()
            self.db.commit()
            deleted_count = deleted or 0
            logger.info("已清空历史LSTM-KNN预测结果，共删除 %s 条记录", deleted_count)
            return deleted_count
        except Exception:
            self.db.rollback()
            logger.exception("清空历史预测结果失败")
            raise

    def _record_backtest_result(
        self,
        stock_code: str,
        period: str,
        horizon: int,
        feature_frame: pd.DataFrame,
        sample_size: int,
        metrics: Optional[Dict[str, Any]],
        metadata: Optional[Dict[str, Any]],
    ) -> None:
        if feature_frame is None or feature_frame.empty:
            raise ValueError("回测记录缺少特征数据")

        trade_dates = feature_frame["trade_date"]
        if trade_dates.empty:
            raise ValueError("回测记录缺少交易日期")

        start_date = pd.to_datetime(trade_dates.iloc[0]).date()
        end_date = pd.to_datetime(trade_dates.iloc[-1]).date()

        # 检查是否已存在相同(stock_code, period, horizon, start_date, end_date)的记录
        existing_record = self.db.query(LstmKnnBacktestResult).filter(
            LstmKnnBacktestResult.stock_code == stock_code,
            LstmKnnBacktestResult.period == period,
            LstmKnnBacktestResult.horizon == horizon,
            LstmKnnBacktestResult.start_date == start_date,
            LstmKnnBacktestResult.end_date == end_date
        ).first()

        if existing_record:
            # 如果记录已存在，更新指标
            logger.info(f"更新现有backtest记录: {stock_code}, horizon={horizon}, id={existing_record.id}")
            metrics = metrics or {}
            existing_record.sample_size = sample_size
            existing_record.rmse = metrics.get("rmse")
            existing_record.mae = metrics.get("mae")
            existing_record.direction_accuracy = metrics.get("direction_accuracy")
            existing_record.metadata_json = self._sanitize_metadata(metadata or {})
            self.db.commit()
        else:
            # 插入新记录
            metrics = metrics or {}
            record = LstmKnnBacktestResult(
                stock_code=stock_code,
                period=period,
                horizon=horizon,
                start_date=start_date,
                end_date=end_date,
                sample_size=sample_size,
                rmse=metrics.get("rmse"),
                mae=metrics.get("mae"),
                direction_accuracy=metrics.get("direction_accuracy"),
                metadata_json=self._sanitize_metadata(metadata or {}),
            )

            self.db.add(record)
            self.db.commit()

    @staticmethod
    def _sanitize_metadata(metadata: Dict[str, Any]) -> Dict[str, Any]:
        def _convert(value: Any) -> Any:
            if isinstance(value, np.generic):
                return value.item()
            if isinstance(value, (np.ndarray, list, tuple)):
                return [_convert(v) for v in list(value)]
            if isinstance(value, dict):
                return {k: _convert(v) for k, v in value.items()}
            if isinstance(value, (pd.Timestamp, datetime)):
                return value.isoformat()
            return value

        return {key: _convert(val) for key, val in metadata.items()}

    async def _train_and_predict_horizon(
        self,
        stock_code: str,
        period: str,
        window_size: int,
        lookahead: Any,
        lstm_params: Dict[str, Any],
        knn_params: Dict[str, Any],
    ) -> Dict[str, float]:
        results = await self._train_and_predict_multi_horizon(
            stock_code=stock_code,
            period=period,
            window_size=window_size,
            lookaheads=[lookahead],
            lstm_params=lstm_params,
            knn_params=knn_params,
        )
        return results.get(int(lookahead), {})

    async def _train_and_predict_multi_horizon(
        self,
        stock_code: str,
        period: str,
        window_size: int,
        lookaheads: List[int],
        lstm_params: Dict[str, Any],
        knn_params: Dict[str, Any],
        cache: Optional[Dict[Tuple[str, str, int, Tuple[int, ...]], Dict[str, Any]]] = None,
        preloaded_kline_df: Optional[pd.DataFrame] = None,  # 【优化 1.4】新增预加载数据参数
    ) -> Dict[int, Dict[str, float]]:
        if not lookaheads:
            raise ValueError("缺少预测周期配置")
        normalized_lookaheads = sorted({int(h) for h in lookaheads if isinstance(h, (int, float)) and int(h) > 0})
        if not normalized_lookaheads:
            raise ValueError("预测周期配置无效")

        loader_opts = self._resolve_lookback_params_for_params(
            lstm_params=lstm_params,
            default_multiplier=DEFAULT_LOOKBACK_MULTIPLIER,
        )

        # 【优化 1.4】优先使用预加载的 K 线数据，避免重复查询数据库
        if preloaded_kline_df is not None and not preloaded_kline_df.empty:
            base_df = preloaded_kline_df.copy()
            logger.debug(f"{stock_code}: 使用预加载的 K 线数据（{len(base_df)} 行）")
        else:
            # 如果没有预加载数据，则从数据库加载
            base_df = await self.data_loader.load_series(
                stock_code,
                period,
                window_size,
                **loader_opts,
            )
            logger.debug(f"{stock_code}: 从数据库加载 K 线数据（{len(base_df)} 行）")

        if base_df.empty:
            raise ValueError(f"{stock_code}: 无法获取K线数据")

        base_df = base_df.ffill().dropna()

        cache_key = (stock_code, period, window_size, tuple(normalized_lookaheads))
        if cache is not None and cache_key in cache:
            feature_bundle = cache[cache_key]
        else:
            feature_bundle = await self._prepare_feature_sequences(
                stock_code=stock_code,
                period=period,
                window_size=window_size,
                lookahead=normalized_lookaheads,
                loader_opts=loader_opts,
                base_df=base_df,
            )
            if cache is not None:
                cache[cache_key] = feature_bundle

        resolved_lookaheads: List[int] = feature_bundle.get("lookaheads", normalized_lookaheads)

        # ========== 优化方案 2: 共享 LSTM 编码器 ==========
        # 多个 horizon 共享同一个 LSTM 编码器，仅对每个 horizon 训练独立的 KNN 适配器
        # 这样可以大幅减少训练时间（从 N 次 LSTM 训练减少到 1 次）
        horizon_results = await asyncio.to_thread(
            self._train_and_predict_from_bundle_shared,
            feature_bundle,
            window_size,
            lstm_params or {},
            knn_params or {},
            resolved_lookaheads,
        )
        return horizon_results

    def _train_and_predict_from_bundle(
        self,
        feature_bundle: Dict[str, Any],
        window_size: int,
        lstm_params: Dict[str, Any],
        knn_params: Dict[str, Any],
        lookaheads: List[int],
    ) -> Dict[int, Dict[str, float]]:
        feature_tensor: torch.Tensor = feature_bundle["feature_tensor"]
        target_tensor: torch.Tensor = feature_bundle["target_tensor"]
        targets_array: np.ndarray = feature_bundle["targets"]
        
        # 提取完整数据用于预测（向后兼容）
        full_scaled_matrix = feature_bundle.get("full_scaled_matrix")
        if full_scaled_matrix is None:
            # 向后兼容：如果没有full_scaled_matrix，使用scaled_matrix
            full_scaled_matrix = feature_bundle.get("scaled_matrix")
            if full_scaled_matrix is None:
                raise ValueError("feature_bundle中缺少scaled_matrix或full_scaled_matrix")
        
        full_features_df = feature_bundle.get("full_features_df")
        if full_features_df is None:
            # 向后兼容：如果没有full_features_df，使用feature_frame
            full_features_df = feature_bundle.get("feature_frame")
            if full_features_df is None:
                raise ValueError("feature_bundle中缺少feature_frame或full_features_df")
        
        # 向后兼容：保留旧变量名
        scaled_matrix = feature_bundle.get("scaled_matrix")
        feature_frame = full_features_df

        # 根据 lstm_params 中的 use_gpu 参数控制设备选择
        use_gpu = lstm_params.get("use_gpu", DEFAULT_LSTM_PARAMS.get("use_gpu", True))
        if use_gpu and torch.cuda.is_available():
            device = "cuda"
        elif use_gpu and torch.backends.mps.is_available():
            device = "mps"
        else:
            device = "cpu"
        trainer = LstmKnnTrainer(device=device)
        training_result = trainer.train(
            feature_tensor=feature_tensor,
            target_tensor=target_tensor,
            lstm_params=lstm_params,
        )

        sample_size = targets_array.shape[0] if isinstance(targets_array, np.ndarray) else len(targets_array)
        knn_final_params = self._adjust_knn_params(knn_params or {}, sample_size)
        # 合并默认KNN参数
        final_knn_params = {**DEFAULT_KNN_PARAMS, **(knn_params or {}), **knn_final_params}
        knn_adapter = KNNAdapter(final_knn_params)
        # 传递样本索引用于时间衰减权重
        sample_indices = np.arange(len(training_result.encoded_features))
        knn_model, _ = knn_adapter.train(
            training_result.encoded_features,
            targets_array,
            sample_indices=sample_indices,
        )

        # 使用完整数据构建预测窗口（包含最新交易日数据）
        latest_window = full_scaled_matrix[-window_size:]
        latest_tensor = torch.tensor(latest_window, dtype=torch.float32).unsqueeze(0)
        try:
            lstm_model = self._build_lstm_model(
                training_result.model_state_dict,
                latest_tensor.shape[-1],
                lstm_params,
                training_result.resolved_lstm_params,
            )
        except LstmStateMismatchError as exc:
            raise ValueError("LSTM模型结构与权重不匹配，无法完成预测") from exc
        lstm_model.eval()
        with torch.no_grad():
            latest_latent = lstm_model(latest_tensor).cpu().numpy()

        # KNN预测
        knn_raw_predictions = knn_model.predict(latest_latent)
        if isinstance(knn_raw_predictions, np.ndarray):
            knn_predicted_vector = knn_raw_predictions.reshape(-1)
        else:
            knn_predicted_vector = np.array(knn_raw_predictions).reshape(-1)

        # 计算市场波动率用于融合
        market_volatility = self._calculate_market_volatility(full_features_df)

        # 融合预测（如果配置了融合机制）
        use_fusion = lstm_params.get("use_fusion", True)
        if use_fusion and len(knn_predicted_vector) > 0:
            # 对于多horizon预测，分别融合每个horizon
            predicted_vector = np.zeros_like(knn_predicted_vector)
            for idx in range(len(knn_predicted_vector)):
                lstm_pred = knn_predicted_vector[idx]  # 注意：这里LSTM的输出已经通过KNN处理
                knn_pred = knn_predicted_vector[idx]
                predicted_vector[idx] = self._fuse_predictions(
                    lstm_pred, knn_pred, market_volatility
                )
        else:
            predicted_vector = knn_predicted_vector

        # 验证最后一行数据是否为最新交易日或上一个交易日（严格验证）
        latest_trading_day = get_latest_trading_day()
        previous_trading_day = get_previous_trading_day()
        
        if latest_trading_day is None:
            raise ValueError("无法获取最新交易日，无法验证当前价格")
        
        # 获取最后一行数据的日期（使用完整数据）
        if "trade_date" not in full_features_df.columns:
            raise ValueError("特征数据缺少trade_date列，无法验证当前价格日期")
        
        last_row_date = full_features_df["trade_date"].iloc[-1]
        if isinstance(last_row_date, pd.Timestamp):
            last_row_date = last_row_date.date()
        elif not isinstance(last_row_date, date):
            last_row_date = pd.to_datetime(last_row_date).date()
        
        # 严格验证：只允许最新交易日或上一个交易日的数据
        if last_row_date == latest_trading_day:
            logger.debug(f"使用最新交易日{latest_trading_day}的数据")
        elif previous_trading_day and last_row_date == previous_trading_day:
            logger.info(f"使用上一个交易日{previous_trading_day}的数据（最新交易日{latest_trading_day}无数据）")
        else:
            # 数据日期不是最新交易日或上一个交易日，严格拒绝
            raise ValueError(
                f"股票数据最新日期{last_row_date}不是最新交易日{latest_trading_day} "
                f"或上一个交易日{previous_trading_day if previous_trading_day else 'N/A'}，"
                f"无法进行有效预测，跳过该股票"
            )
        
        # 获取当前价格（已验证为最新交易日或上一个交易日）
        current_price = float(full_features_df["close"].iloc[-1])
        
        # 计算置信度（使用KNN验证准确率）
        # 从训练结果获取KNN验证指标
        confidence = 0.5  # 默认置信度
        if isinstance(training_result, dict):
            # 尝试从训练结果中获取KNN验证准确率
            knn_val_metrics = training_result.get("knn_val_metrics", {})
            if isinstance(knn_val_metrics, dict):
                direction_acc = knn_val_metrics.get("direction_accuracy")
                if direction_acc is not None:
                    confidence = float(max(0.0, min(1.0, float(direction_acc))))
                    logger.debug(f"使用KNN方向准确率作为置信度: {confidence}")

        horizon_results: Dict[int, Dict[str, float]] = {}
        for idx, horizon in enumerate(lookaheads):
            value_index = idx if idx < predicted_vector.size else -1
            predicted_change = float(predicted_vector[value_index])
            predicted_price = current_price * (1 + predicted_change)
            horizon_results[horizon] = {
                "current_price": current_price,
                "predicted_price": predicted_price,
                "change_percent": predicted_change,
                "confidence": confidence,
            }

        return horizon_results

    def _train_and_predict_from_bundle_shared(
        self,
        feature_bundle: Dict[str, Any],
        window_size: int,
        lstm_params: Dict[str, Any],
        knn_params: Dict[str, Any],
        lookaheads: List[int],
    ) -> Dict[int, Dict[str, float]]:
        """
        【E4 方案 v2】HistGradientBoostingRegressor 替代 LSTM 编码器

        【优化 2.0】解决特征维度爆炸问题：
        - 原方案：展平整个窗口 (batch_size, seq_len, num_features) -> (batch_size, seq_len * num_features)
        - 问题：seq_len=250, num_features=103 -> 25750 个特征，训练耗时 19 秒
        - 新方案：使用最新时间步特征 + 窗口统计特征 -> 约 400-500 个特征，训练耗时 <0.5 秒

        特征构建：
        1. 最新时间步特征 (num_features)：窗口最后一个时间步的所有特征
        2. 窗口统计特征 (num_features * 4)：mean, std, min, max
        3. 趋势特征 (num_features)：最新值 vs 窗口均值的变化

        预期收益：
        - 特征数量：25750 -> ~500（减少 98%）
        - 训练时间：19 秒 -> 0.2-0.5 秒（提速 40-95 倍）
        - 总时间（5191 支）：预计 20-40 分钟
        """
        feature_tensor: torch.Tensor = feature_bundle["feature_tensor"]
        target_tensor: torch.Tensor = feature_bundle["target_tensor"]
        targets_array: np.ndarray = feature_bundle["targets"]

        # 提取完整数据用于预测
        full_scaled_matrix = feature_bundle.get("full_scaled_matrix")
        if full_scaled_matrix is None:
            full_scaled_matrix = feature_bundle.get("scaled_matrix")
        if full_scaled_matrix is None:
            raise ValueError("feature_bundle 中缺少 scaled_matrix 或 full_scaled_matrix")

        full_features_df = feature_bundle.get("full_features_df")
        if full_features_df is None:
            full_features_df = feature_bundle.get("feature_frame")
        if full_features_df is None:
            raise ValueError("feature_bundle 中缺少 feature_frame 或 full_features_df")

        # 将 torch.Tensor 转换为 numpy 数组
        feature_tensor_np = feature_tensor.cpu().numpy() if isinstance(feature_tensor, torch.Tensor) else feature_tensor
        target_tensor_np = target_tensor.cpu().numpy() if isinstance(target_tensor, torch.Tensor) else target_tensor

        # 获取当前价格
        latest_trading_day = get_latest_trading_day()
        previous_trading_day = get_previous_trading_day()

        if latest_trading_day is None:
            raise ValueError("无法获取最新交易日，无法验证当前价格")

        if "trade_date" not in full_features_df.columns:
            raise ValueError("特征数据缺少 trade_date 列，无法验证当前价格日期")

        last_row_date = full_features_df["trade_date"].iloc[-1]
        if isinstance(last_row_date, pd.Timestamp):
            last_row_date = last_row_date.date()
        elif not isinstance(last_row_date, date):
            last_row_date = pd.to_datetime(last_row_date).date()

        if last_row_date == latest_trading_day:
            logger.debug(f"使用最新交易日{latest_trading_day}的数据")
        elif previous_trading_day and last_row_date == previous_trading_day:
            logger.info(f"使用上一个交易日{previous_trading_day}的数据（最新交易日{latest_trading_day}无数据）")
        else:
            raise ValueError(
                f"股票数据最新日期{last_row_date}不是最新交易日{latest_trading_day} "
                f"或上一个交易日{previous_trading_day if previous_trading_day else 'N/A'}，"
                f"无法进行有效预测，跳过该股票"
            )

        current_price = float(full_features_df["close"].iloc[-1])

        # 使用完整数据构建预测窗口（包含最新交易日数据）
        latest_window = full_scaled_matrix[-window_size:]

        # 【优化 2.0】构建紧凑特征，避免维度爆炸
        # 将 3D 张量 (batch_size, seq_len, num_features) 转换为紧凑 2D 特征
        if feature_tensor_np.ndim == 3:
            batch_size, seq_len, num_features = feature_tensor_np.shape

            # 1. 最新时间步特征 (num_features)
            latest_features = feature_tensor_np[:, -1, :]  # (batch_size, num_features)

            # 2. 窗口统计特征 (num_features * 4)
            window_mean = np.mean(feature_tensor_np, axis=1)  # (batch_size, num_features)
            window_std = np.std(feature_tensor_np, axis=1)    # (batch_size, num_features)
            window_min = np.min(feature_tensor_np, axis=1)    # (batch_size, num_features)
            window_max = np.max(feature_tensor_np, axis=1)    # (batch_size, num_features)

            # 3. 趋势特征 (num_features)：最新值 vs 均值的变化
            trend = latest_features - window_mean  # (batch_size, num_features)

            # 4. 动量特征 (num_features)：后半窗口均值 vs 前半窗口均值
            half_len = seq_len // 2
            first_half_mean = np.mean(feature_tensor_np[:, :half_len, :], axis=1)
            second_half_mean = np.mean(feature_tensor_np[:, half_len:, :], axis=1)
            momentum = second_half_mean - first_half_mean  # (batch_size, num_features)

            # 拼接所有特征：latest + mean + std + min + max + trend + momentum
            feature_tensor_2d = np.concatenate([
                latest_features,   # 最新值
                window_mean,       # 窗口均值
                window_std,        # 窗口标准差
                window_min,        # 窗口最小值
                window_max,        # 窗口最大值
                trend,             # 趋势
                momentum,          # 动量
            ], axis=1).astype(np.float32)  # (batch_size, num_features * 7)

            logger.debug(f"紧凑特征构建: 3D {feature_tensor_np.shape} -> 2D {feature_tensor_2d.shape}")
        else:
            feature_tensor_2d = feature_tensor_np

        # 构建预测特征
        if latest_window.ndim == 2:
            latest_feat = latest_window[-1, :]
            win_mean = np.mean(latest_window, axis=0)
            win_std = np.std(latest_window, axis=0)
            win_min = np.min(latest_window, axis=0)
            win_max = np.max(latest_window, axis=0)
            win_trend = latest_feat - win_mean

            half_len = len(latest_window) // 2
            first_half_mean = np.mean(latest_window[:half_len], axis=0)
            second_half_mean = np.mean(latest_window[half_len:], axis=0)
            win_momentum = second_half_mean - first_half_mean

            latest_features_pred = np.concatenate([
                latest_feat, win_mean, win_std, win_min, win_max, win_trend, win_momentum
            ]).reshape(1, -1).astype(np.float32)
        else:
            latest_features_pred = latest_window.reshape(1, -1)

        horizon_results: Dict[int, Dict[str, float]] = {}

        # 对每个 horizon 训练独立的模型
        for horizon_idx, horizon in enumerate(lookaheads):
            logger.debug(f"训练 horizon={horizon} 的模型...")

            # 获取当前 horizon 的 targets
            if target_tensor_np.ndim == 2 and target_tensor_np.shape[1] > 1:
                horizon_targets = target_tensor_np[:, horizon_idx]
                horizon_targets_array = targets_array[:, horizon_idx] if targets_array.ndim == 2 else targets_array
            else:
                horizon_targets = target_tensor_np
                horizon_targets_array = targets_array

            # 【E4 方案 v3】使用 Ridge 回归替代 HistGradientBoosting
            # 原因：HistGradientBoosting 对 700 特征 + 938 样本训练需要 2 秒
            # Ridge 回归训练只需毫秒级，适合批量预测场景
            from sklearn.linear_model import Ridge
            from sklearn.preprocessing import StandardScaler

            # 标准化特征（Ridge 对特征缩放敏感）
            scaler = StandardScaler()
            feature_scaled = scaler.fit_transform(feature_tensor_2d)
            latest_scaled = scaler.transform(latest_features_pred)

            # 使用 Ridge 回归（带 L2 正则化的线性回归）
            ridge_model = Ridge(alpha=1.0, random_state=42)
            ridge_model.fit(feature_scaled, horizon_targets_array)

            # 预测
            predicted_change = float(ridge_model.predict(latest_scaled)[0])

            # 计算置信度（基于 R² 分数）
            confidence = 0.5
            try:
                r2_score = ridge_model.score(feature_scaled, horizon_targets_array)
                confidence = float(max(0.5, min(1.0, 0.5 + abs(r2_score) / 2)))
            except Exception:
                pass

            predicted_price = current_price * (1 + predicted_change)

            horizon_results[horizon] = {
                "current_price": current_price,
                "predicted_price": predicted_price,
                "change_percent": predicted_change,
                "confidence": confidence,
            }

            logger.debug(f"horizon={horizon}预测完成：change={predicted_change:.4f}, confidence={confidence:.4f}")

        logger.info(f"所有 horizon 预测完成（Ridge 回归方案）")
        return horizon_results

    async def _prepare_feature_sequences(
        self,
        stock_code: str,
        period: str,
        window_size: int,
        lookahead: int,
        loader_opts: Dict[str, Any],
        base_df: pd.DataFrame,
    ) -> Dict[str, Any]:
        # 【E4 方案修复】特征缓存检查
        # 【优化 1.2】直接从 DataFrame 计算哈希，避免 to_dict('records') 开销
        feature_hash = self._compute_feature_hash_from_df(base_df)
        cache_key = self._get_feature_cache_key(stock_code, period, window_size, loader_opts.get('lookback_days', 400), feature_hash)

        # 尝试从缓存获取特征（仅内存缓存，磁盘缓存已禁用因为不保存 DataFrame）
        cached = self._get_cached_features(cache_key)
        if cached is not None and "feature_frame" in cached:
            logger.info(f"内存缓存命中：{cache_key}")
            return {
                "feature_tensor": cached["feature_tensor"],
                "target_tensor": cached["target_tensor"],
                "targets": cached["targets"],
                "feature_columns": cached["feature_columns"],
                "scaler_state": cached["scaler_state"],
                "feature_frame": cached["feature_frame"],
                "full_features_df": cached.get("full_features_df"),
                "full_scaled_matrix": cached.get("full_scaled_matrix"),
                "from_cache": True
            }

        logger.info(f"缓存未命中，开始提取特征：{cache_key}")
        
        if isinstance(lookahead, (list, tuple, set)):
            lookahead_list = sorted({int(h) for h in lookahead})
        else:
            lookahead_list = [int(lookahead)]

        feature_lookback = self._resolve_feature_lookback(
            window_size=window_size,
            lookahead=max(lookahead_list),
            loader_opts=loader_opts,
            base_length=len(base_df),
        )

        # 准备特征配置，包含优化参数
        # 【性能优化】禁用微观结构特征、多尺度特征和外部特征，对 1-3 天短期预测收益有限但计算开销大
        feature_config = {
            'microstructure_features': False,  # 【性能优化】禁用微观结构特征（提速 10-15%）
            'multi_scale_features': False,  # 【性能优化】禁用周线/月线特征（提速 15-20%）
            'external_features': False,     # 【性能优化】禁用外部特征（提速 5-10%）
        }

        features_df = await self.data_loader.feature_service.extract_features(
            stock_code,
            feature_lookback,
            feature_config=feature_config,
            db=self.db,
        )
        if features_df is None or features_df.empty:
            raise ValueError(f"{stock_code}: 特征提取失败或数据不足（需要至少 200 天数据）")

        # 确保features_df包含trade_date列
        if "trade_date" not in features_df.columns:
            # 如果features_df没有trade_date，尝试从base_df合并
            if "trade_date" in base_df.columns:
                # 通过索引对齐合并trade_date
                # 假设features_df和base_df的行顺序对应（都是按日期排序）
                if len(features_df) <= len(base_df):
                    # 取base_df的最后len(features_df)行来对齐
                    base_df_aligned = base_df.tail(len(features_df)).reset_index(drop=True)
                    features_df = features_df.reset_index(drop=True)
                    features_df["trade_date"] = base_df_aligned["trade_date"].values
                else:
                    logger.warning(f"{stock_code}: features_df行数({len(features_df)})大于base_df行数({len(base_df)})，无法对齐trade_date")
            else:
                logger.warning(f"{stock_code}: base_df也缺少trade_date列，无法合并")
        
        features_df = features_df.sort_values("trade_date").reset_index(drop=True)
        if "trade_date" in features_df.columns and "trade_date" in base_df.columns:
            latest_trade_date = base_df["trade_date"].max()
            features_df = features_df[features_df["trade_date"] <= latest_trade_date]

        max_rows = loader_opts.get("max_rows")
        if max_rows and len(features_df) > max_rows + max(lookahead_list):
            features_df = features_df.tail(max_rows + max(lookahead_list)).reset_index(drop=True)

        # 在dropna之前保存完整数据（包含最新交易日）
        # 获取最新交易日和上一个交易日，用于识别需要保留的数据
        latest_trading_day = get_latest_trading_day()
        previous_trading_day = get_previous_trading_day()
        
        # 保存完整features_df的副本（在dropna之前，确保包含最新交易日数据）
        full_features_df_before_dropna = features_df.copy()
        
        features_df = features_df.replace([np.inf, -np.inf], np.nan)
        features_df = features_df.ffill().dropna()
        
        # 验证dropna后的数据最后一行是否为最新交易日或上一个交易日
        if "trade_date" in features_df.columns and not features_df.empty:
            if latest_trading_day is not None:
                last_row_date = features_df["trade_date"].iloc[-1]
                if isinstance(last_row_date, pd.Timestamp):
                    last_row_date = last_row_date.date()
                elif not isinstance(last_row_date, date):
                    last_row_date = pd.to_datetime(last_row_date).date()
                
                # 如果dropna后丢失了最新交易日数据，记录警告但继续处理
                if last_row_date != latest_trading_day and (previous_trading_day is None or last_row_date != previous_trading_day):
                    logger.warning(
                        f"{stock_code}: dropna后特征数据最后一行日期{last_row_date}不是最新交易日{latest_trading_day} "
                        f"或上一个交易日{previous_trading_day if previous_trading_day else 'N/A'}，"
                        f"将在后续步骤中从完整数据中恢复"
                    )

        if len(features_df) <= window_size + max(lookahead_list):
            raise ValueError(f"{stock_code}: 特征数据不足，当前{len(features_df)}行")

        # 使用dropna之前保存的完整数据
        full_features_df = full_features_df_before_dropna.copy()
        
        # 对完整数据也进行fillna处理（但不dropna，保留最新交易日数据）
        full_features_df = full_features_df.replace([np.inf, -np.inf], np.nan)
        full_features_df = full_features_df.ffill()
        
        # 计算target（在full_features_df上计算）
        target_columns: List[str] = []
        for horizon in lookahead_list:
            if len(lookahead_list) == 1:
                future_col = "future_close"
                target_col = "target_pct"
            else:
                future_col = f"future_close_{horizon}"
                target_col = f"target_pct_{horizon}"
            full_features_df[future_col] = full_features_df["close"].shift(-horizon)
            full_features_df[target_col] = (
                full_features_df[future_col] - full_features_df["close"]
            ) / full_features_df["close"]
            target_columns.append(target_col)

        # 分离训练数据和完整数据
        # 训练数据：删除没有target的行（用于训练模型）
        training_features_df = full_features_df.copy()
        training_features_df = training_features_df.dropna(subset=target_columns).reset_index(drop=True)
        
        # 完整数据：保留所有数据（包括最新交易日，用于预测）
        # 移除target列，因为预测时不需要
        full_features_df_for_prediction = full_features_df.drop(columns=target_columns + [col for col in full_features_df.columns if col.startswith("future_close")]).copy()

        # 使用训练数据确定特征列（确保特征列一致）
        feature_columns = self._select_feature_columns(training_features_df)
        if not feature_columns:
            raise ValueError(f"{stock_code}: 未找到有效特征列")
        
        # 确保完整数据也包含相同的特征列
        missing_cols = [col for col in feature_columns if col not in full_features_df_for_prediction.columns]
        if missing_cols:
            raise ValueError(f"{stock_code}: 完整数据缺少特征列: {missing_cols}")

        # 使用训练数据构建scaler
        scaler = RobustScaler()
        training_scaled_matrix = scaler.fit_transform(
            training_features_df[feature_columns].astype("float32")
        )
        training_scaled_matrix = np.nan_to_num(training_scaled_matrix, nan=0.0, posinf=0.0, neginf=0.0)
        
        # 使用训练数据的scaler对完整数据进行缩放
        full_scaled_matrix = scaler.transform(
            full_features_df_for_prediction[feature_columns].astype("float32")
        )
        full_scaled_matrix = np.nan_to_num(full_scaled_matrix, nan=0.0, posinf=0.0, neginf=0.0)
        
        # 向后兼容：保留旧的变量名
        feature_matrix = training_scaled_matrix

        # 使用训练数据构建targets_matrix
        targets_matrix = training_features_df[target_columns].astype("float32").values
        if targets_matrix.ndim == 1:
            targets_matrix = targets_matrix.reshape(-1, 1)

        series_len = feature_matrix.shape[0]
        if series_len <= window_size:
            raise ValueError(f"{stock_code}: 可用序列不足，当前{series_len}行")

        windows: List[np.ndarray] = []
        target_list: List[np.ndarray] = []
        for idx in range(window_size, series_len):
            windows.append(feature_matrix[idx - window_size : idx])
            target_list.append(targets_matrix[idx])

        if not windows:
            raise ValueError(f"{stock_code}: 缺少训练窗口")

        windows_array = np.stack(windows).astype("float32")
        feature_tensor = torch.from_numpy(windows_array)

        target_array = np.stack(target_list).astype("float32")
        if target_array.ndim == 2 and target_array.shape[1] == 1:
            target_array = target_array[:, 0]
            target_tensor = torch.from_numpy(target_array).unsqueeze(-1)
        else:
            target_tensor = torch.from_numpy(target_array)

        scaler_state = {
            "method": "robust",
            "center": scaler.center_.astype("float64").tolist()
            if hasattr(scaler, "center_")
            else [],
            "scale": scaler.scale_.astype("float64").tolist()
            if hasattr(scaler, "scale_")
            else [],
        }
        
        # 验证完整数据的最后一行是否为最新交易日或上一个交易日
        if "trade_date" in full_features_df_for_prediction.columns and not full_features_df_for_prediction.empty:
            last_row_date = full_features_df_for_prediction["trade_date"].iloc[-1]
            if isinstance(last_row_date, pd.Timestamp):
                last_row_date = last_row_date.date()
            elif not isinstance(last_row_date, date):
                last_row_date = pd.to_datetime(last_row_date).date()
            
            # 严格验证：完整数据的最后一行必须是最新交易日或上一个交易日
            if latest_trading_day is not None:
                if last_row_date != latest_trading_day and (previous_trading_day is None or last_row_date != previous_trading_day):
                    raise ValueError(
                        f"{stock_code}: 完整特征数据最后一行日期{last_row_date}不是最新交易日{latest_trading_day} "
                        f"或上一个交易日{previous_trading_day if previous_trading_day else 'N/A'}，"
                        f"无法进行有效预测"
                    )
                elif last_row_date == latest_trading_day:
                    logger.debug(f"{stock_code}: 完整数据使用最新交易日{latest_trading_day}的数据")
                elif previous_trading_day and last_row_date == previous_trading_day:
                    logger.info(f"{stock_code}: 完整数据使用上一个交易日{previous_trading_day}的数据（最新交易日{latest_trading_day}无数据）")
        
        # 验证完整数据的行数是否足够用于预测
        if full_scaled_matrix.shape[0] < window_size:
            raise ValueError(
                f"{stock_code}: 完整数据不足，当前{full_scaled_matrix.shape[0]}行，需要至少{window_size}行用于预测"
            )

        # 【优化方案 M】缓存特征
        self._cache_features(cache_key, {
            "feature_tensor": feature_tensor,
            "target_tensor": target_tensor,
            "targets": target_array,
            "feature_columns": feature_columns,
            "scaler_state": scaler_state,
            "feature_frame": full_features_df_for_prediction,
            "full_features_df": full_features_df_for_prediction,
            "full_scaled_matrix": full_scaled_matrix,
        })
        
        return {
            "feature_tensor": feature_tensor,
            "target_tensor": target_tensor,
            "targets": target_array,
            "feature_columns": feature_columns,
            "scaler_state": scaler_state,
            # 向后兼容：feature_frame和scaled_matrix指向完整数据
            "feature_frame": full_features_df_for_prediction,
            "scaled_matrix": training_scaled_matrix,  # 向后兼容，但实际预测时使用full_scaled_matrix
            "target_columns": target_columns,
            "lookaheads": lookahead_list,
            # 新增字段：双重数据流
            "training_features_df": training_features_df,
            "full_features_df": full_features_df_for_prediction,
            "training_scaled_matrix": training_scaled_matrix,
            "full_scaled_matrix": full_scaled_matrix,
        }

    async def _prepare_prediction_window(
        self,
        stock_code: str,
        period: str,
        window_size: int,
        loader_opts: Dict[str, Any],
        feature_columns: List[str],
        scaler_state: Dict[str, Any],
        base_df: pd.DataFrame,
        lookahead: int,
    ) -> Tuple[np.ndarray, float]:
        feature_lookback = self._resolve_feature_lookback(
            window_size=window_size,
            lookahead=lookahead,
            loader_opts=loader_opts,
            base_length=len(base_df),
        )

        # 准备特征配置，包含优化参数
        # 【性能优化】禁用微观结构特征、多尺度特征和外部特征，对 1-3 天短期预测收益有限但计算开销大
        feature_config = {
            'microstructure_features': False,  # 【性能优化】禁用微观结构特征（提速 10-15%）
            'multi_scale_features': False,  # 【性能优化】禁用周线/月线特征（提速 15-20%）
            'external_features': False,     # 【性能优化】禁用外部特征（提速 5-10%）
        }

        features_df = await self.data_loader.feature_service.extract_features(
            stock_code,
            feature_lookback,
            feature_config=feature_config,
            db=self.db,
        )
        if features_df is None or features_df.empty:
            raise ValueError(f"{stock_code}: 无法提取预测特征")

        features_df = features_df.sort_values("trade_date").reset_index(drop=True)
        if "trade_date" in features_df.columns and "trade_date" in base_df.columns:
            latest_trade_date = base_df["trade_date"].max()
            features_df = features_df[features_df["trade_date"] <= latest_trade_date]

        max_rows = loader_opts.get("max_rows")
        if max_rows and len(features_df) > max_rows + lookahead:
            features_df = features_df.tail(max_rows + lookahead).reset_index(drop=True)

        features_df = features_df.replace([np.inf, -np.inf], np.nan)
        features_df = features_df.ffill().dropna()

        missing_columns = [col for col in feature_columns if col not in features_df.columns]
        if missing_columns:
            raise ValueError(f"{stock_code}: 预测所需特征缺失 {missing_columns}")

        feature_values = features_df[feature_columns].astype("float32").values
        scaled_values = self._apply_scaler(feature_values, scaler_state)

        if scaled_values.shape[0] < window_size:
            raise ValueError(f"{stock_code}: 预测窗口不足，当前{scaled_values.shape[0]}行")

        latest_window = scaled_values[-window_size:].astype("float32")
        current_price = float(features_df["close"].iloc[-1])
        return latest_window, current_price

    def _apply_scaler(self, values: np.ndarray, scaler_state: Dict[str, Any]) -> np.ndarray:
        if not scaler_state:
            return np.nan_to_num(values, nan=0.0, posinf=0.0, neginf=0.0)

        transformed = values.astype("float32")
        center = np.array(scaler_state.get("center", []), dtype=np.float32)
        scale = np.array(scaler_state.get("scale", []), dtype=np.float32)

        if center.size == transformed.shape[1]:
            transformed = transformed - center
        elif center.size:
            logger.warning("Scaler 中心长度与特征维度不一致，忽略中心化")

        if scale.size == transformed.shape[1]:
            safe_scale = np.where(scale == 0, 1.0, scale)
            transformed = transformed / safe_scale
        elif scale.size:
            logger.warning("Scaler 缩放长度与特征维度不一致，忽略缩放")

        return np.nan_to_num(transformed, nan=0.0, posinf=0.0, neginf=0.0)

    @staticmethod
    def _select_feature_columns(df: pd.DataFrame) -> List[str]:
        exclude_columns = {"trade_date"}
        return [
            col
            for col in df.columns
            if col not in exclude_columns
            and not col.startswith("future_close")
            and not col.startswith("target_pct")
            and pd.api.types.is_numeric_dtype(df[col])
        ]

    def _resolve_feature_lookback(
        self,
        window_size: int,
        lookahead: int,
        loader_opts: Dict[str, Any],
        base_length: int,
    ) -> int:
        min_days = loader_opts.get("min_lookback_days", DEFAULT_MIN_LOOKBACK_DAYS)
        configured_days = loader_opts.get("lookback_days") or 0
        base_requirement = max(
            min_days,
            window_size * 5 + lookahead * 2,
            base_length + lookahead * 2,
        )
        lookback_days = max(base_requirement, configured_days)

        max_days = loader_opts.get("max_lookback_days")
        if max_days:
            lookback_days = min(lookback_days, max_days)

        return int(lookback_days)

    @staticmethod
    def _compute_regression_metrics(
        predictions: np.ndarray,
        targets: np.ndarray,
    ) -> Dict[str, float]:
        if predictions.size == 0 or targets.size == 0:
            return {"rmse": None, "mae": None, "direction_accuracy": None}

        errors = predictions - targets
        rmse = float(np.sqrt(np.mean(errors**2)))
        mae = float(np.mean(np.abs(errors)))

        if np.allclose(targets, 0):
            direction_accuracy = None
        else:
            direction_accuracy = float(
                np.mean(np.sign(predictions) == np.sign(targets))
            )

        return {"rmse": rmse, "mae": mae, "direction_accuracy": direction_accuracy}

    def _calculate_market_volatility(self, df: pd.DataFrame, window: int = 20) -> float:
        """
        计算市场波动率（收益率的标准差）

        Args:
            df: 包含价格数据的DataFrame
            window: 计算窗口大小

        Returns:
            波动率值
        """
        if len(df) < window:
            return 0.02  # 默认中等波动率

        try:
            returns = df["close"].pct_change().dropna()
            if len(returns) < window:
                volatility = returns.std()
            else:
                volatility = returns.tail(window).std()

            # 归一化到合理范围
            volatility = float(volatility) if not np.isnan(volatility) else 0.02
            return max(0.0, min(0.1, volatility))  # 限制在0-10%之间
        except Exception as e:
            logger.warning(f"计算市场波动率失败: {e}，使用默认值")
            return 0.02

    def _fuse_predictions(
        self,
        lstm_pred: float,
        knn_pred: float,
        volatility: float,
        use_gated: bool = False,
    ) -> float:
        """
        融合LSTM和KNN的预测结果

        Args:
            lstm_pred: LSTM预测值
            knn_pred: KNN预测值
            volatility: 市场波动率
            use_gated: 是否使用门控融合（需要训练，当前简化实现）

        Returns:
            融合后的预测值
        """
        if use_gated:
            # 门控融合需要训练好的模型，这里简化实现
            # 实际应用中可以在训练时训练一个融合模型
            logger.debug("门控融合暂未实现，使用动态权重融合")
            use_gated = False

        if not use_gated:
            # 使用动态权重融合
            lstm_weight, knn_weight = compute_dynamic_weights(
                lstm_pred, knn_pred, volatility
            )
            fused_pred = lstm_weight * lstm_pred + knn_weight * knn_pred
            logger.debug(
                f"融合预测: LSTM权重={lstm_weight:.3f}, KNN权重={knn_weight:.3f}, "
                f"波动率={volatility:.4f}"
            )
            return float(fused_pred)

        return float(knn_pred)  # 默认使用KNN预测

    def _adjust_knn_params(self, params: Dict[str, Any], sample_size: int) -> Dict[str, Any]:
        if sample_size <= 0:
            raise ValueError("KNN训练样本数量不足")

        adjusted = dict(params or {})
        n_neighbors = int(adjusted.get("n_neighbors", 7))
        adjusted["n_neighbors"] = int(max(1, min(n_neighbors, sample_size)))
        return adjusted

    def _resolve_lookback_params(self, config: LstmKnnTrainingConfig) -> Dict[str, Any]:
        return self._resolve_lookback_params_for_params(config.lstm_params or {})

    def _resolve_lookback_params_for_params(
        self,
        lstm_params: Dict[str, Any],
        default_multiplier: float = DEFAULT_LOOKBACK_MULTIPLIER,
    ) -> Dict[str, Any]:
        params = lstm_params or {}
        lookback_opts: Dict[str, Any] = {
            "lookback_multiplier": float(
                params.get("lookback_multiplier", default_multiplier)
            ),
            "min_lookback_days": int(
                params.get("min_lookback_days", DEFAULT_MIN_LOOKBACK_DAYS)
            ),
            "adaptive": bool(params.get("adaptive_lookback", True)),
        }

        max_days = params.get("max_lookback_days", DEFAULT_MAX_LOOKBACK_DAYS)
        lookback_opts["max_lookback_days"] = (
            int(max_days) if max_days is not None else None
        )

        if "lookback_days" in params and params["lookback_days"]:
            lookback_opts["lookback_days"] = int(params["lookback_days"])
        else:
            lookback_opts["lookback_days"] = None

        max_history_rows = params.get("max_history_rows", DEFAULT_MAX_HISTORY_ROWS)
        try:
            if max_history_rows:
                lookback_opts["max_rows"] = max(0, int(max_history_rows))
        except (TypeError, ValueError):
            logger.warning("max_history_rows 参数无效: %s", max_history_rows)
        return lookback_opts


    # ----------------------------
    # 优化配置管理
    # ----------------------------
    def set_optimization_config(
        self,
        use_residual: bool = True,
        use_layer_norm: bool = True,
        stratified_validation: bool = True,
        use_microstructure_features: bool = True,
        fast_k_selection: bool = True,
    ) -> None:
        """设置 LSTM-KNN 优化配置"""
        self.use_residual = use_residual
        self.use_layer_norm = use_layer_norm
        self.stratified_validation = stratified_validation
        self.use_microstructure_features = use_microstructure_features
        self.fast_k_selection = fast_k_selection
        logger.info(
            f"优化配置已更新："
            f"use_residual={self.use_residual}, "
            f"use_layer_norm={self.use_layer_norm}, "
            f"stratified_validation={self.stratified_validation}, "
            f"use_microstructure_features={self.use_microstructure_features}, "
            f"fast_k_selection={self.fast_k_selection}"
        )

        # 动态修改 DEFAULT_KNN_PARAMS 中的 fast_k_selection 参数
        DEFAULT_KNN_PARAMS["fast_k_selection"] = fast_k_selection
        logger.info(f"KNN 快速 K 值选择已{'启用' if fast_k_selection else '禁用'}")


