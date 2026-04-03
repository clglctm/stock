"""
LSTM超参数调优器
===================

使用Optuna进行贝叶斯优化，优化目标为验证集方向准确率
支持多种优化策略和早停机制
"""

from __future__ import annotations

import logging
from typing import Dict, Any, Optional, List
from dataclasses import dataclass

import numpy as np
import torch
from sqlalchemy.orm import Session

from app.services.lstm_knn.trainer import LstmKnnTrainer, TrainingResult
from app.services.lstm_knn.data_loader import LstmKnnDataLoader

logger = logging.getLogger(__name__)


@dataclass
class TuningResult:
    """调优结果"""
    best_params: Dict[str, Any]
    best_score: float
    n_trials: int
    duration_seconds: int
    all_trials: List[Dict[str, Any]]


class LSTMHyperparameterTuner:
    """
    LSTM超参数快速调优器

    使用贝叶斯优化（Optuna）自动搜索最优超参数组合
    优化目标：验证集方向准确率
    """

    def __init__(
        self,
        device: Optional[str] = None,
        n_trials: int = 20,
        timeout: Optional[int] = None,
    ):
        """
        初始化调优器

        Args:
            device: 设备类型（'cuda' 或 'cpu'）
            n_trials: 优化试验次数
            timeout: 超时时间（秒），None表示无限制
        """
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.n_trials = n_trials
        self.timeout = timeout
        self.trainer = LstmKnnTrainer(device=device)
        self.data_loader = LstmKnnDataLoader

        # 搜索空间定义
        self.search_space = {
            'hidden_size': [64, 96, 128, 192],
            'num_layers': [1, 2, 3],
            'dropout': (0.1, 0.3),  # 连续值
            'learning_rate': [1e-4, 3e-4, 5e-4, 1e-3],
            'batch_size': [32, 64, 128],
            'use_bidirectional': [False, True],
            'use_attention': [False, True],
            'loss_type': ['mse', 'hybrid', 'direction_only'],
        }

        logger.info(f"超参数调优器初始化完成，搜索空间: {len(self.search_space)}个参数")

    def suggest_params(self, trial) -> Dict[str, Any]:
        """
        建议一组超参数

        Args:
            trial: Optuna试验对象

        Returns:
            超参数字典
        """
        params = {
            'hidden_size': trial.suggest_categorical('hidden_size', self.search_space['hidden_size']),
            'num_layers': trial.suggest_categorical('num_layers', self.search_space['num_layers']),
            'dropout': trial.suggest_float('dropout', *self.search_space['dropout']),
            'learning_rate': trial.suggest_categorical('learning_rate', self.search_space['learning_rate']),
            'batch_size': trial.suggest_categorical('batch_size', self.search_space['batch_size']),
            'use_bidirectional': trial.suggest_categorical('use_bidirectional', self.search_space['use_bidirectional']),
            'use_attention': trial.suggest_categorical('use_attention', self.search_space['use_attention']),
            'loss_type': trial.suggest_categorical('loss_type', self.search_space['loss_type']),
        }

        # 固定参数（基于经验）
        params.update({
            'epochs': 25,  # 快速搜索使用较少epochs
            'early_stopping_patience': 5,
            'validation_ratio': 0.2,
            'stratified_validation': True,  # 使用分层验证
            'early_stopping_metric': 'direction_accuracy',  # 优化方向准确率
            'use_lr_scheduler': True,
            'scheduler_type': 'cosine',
        })

        return params

    async def optimize(
        self,
        stock_code: str,
        period: str = "daily",
        window_size: int = 10,
        lookahead_days: int = 3,
        db: Optional[Session] = None,
    ) -> TuningResult:
        """
        执行超参数优化

        Args:
            stock_code: 股票代码
            period: 数据周期
            window_size: 滑窗长度
            lookahead_days: 预测天数
            db: 数据库会话

        Returns:
            调优结果
        """
        import time
        start_time = time.time()

        try:
            import optuna
        except ImportError:
            logger.error("Optuna未安装，无法执行贝叶斯优化。请运行: pip install optuna")
            return TuningResult(
                best_params={},
                best_score=0.0,
                n_trials=0,
                duration_seconds=0,
                all_trials=[]
            )

        logger.info(f"开始超参数优化: stock={stock_code}, n_trials={self.n_trials}")

        # 定义优化目标函数
        def objective(trial):
            # 建议超参数
            params = self.suggest_params(trial)

            # 加载数据
            features_df, targets = await self.data_loader.build_lstm_windows(
                stock_code, period, window_size, lookahead_days
            )

            if features_df.empty or targets is None:
                # 数据不足，返回最差分数
                logger.warning(f"试验{trial.number}数据不足")
                return 0.0

            # 准备特征
            feature_names = [col for col in features_df.columns
                            if col not in ['trade_date', 'open', 'close', 'high', 'low', 'volume', 'turnover']]

            if len(feature_names) < 5:
                return 0.0

            # 构造特征张量
            features_data = features_df[feature_names].values
            targets_data = targets.values

            # 归一化
            from sklearn.preprocessing import RobustScaler
            scaler = RobustScaler()
            features_data = scaler.fit_transform(features_data)

            # 构造时间序列窗口
            sequence_length = window_size
            n_features = len(feature_names)
            n_samples = len(features_data) - sequence_length + 1

            if n_samples < 20:
                return 0.0

            feature_tensor = torch.zeros((n_samples, sequence_length, n_features), dtype=torch.float32)
            target_tensor = torch.zeros((n_samples, 1), dtype=torch.float32)

            for i in range(n_samples):
                feature_tensor[i] = torch.tensor(features_data[i:i+sequence_length], dtype=torch.float32)
                target_tensor[i] = torch.tensor([targets_data[i+sequence_length]], dtype=torch.float32)

            # 训练模型
            result: TrainingResult = self.trainer.train(feature_tensor, target_tensor, params)

            # 返回验证集方向准确率作为优化目标
            val_dir_acc = result.val_metrics.direction_accuracy or 0.0 if result.val_metrics else 0.0

            logger.debug(
                f"试验 {trial.number}: "
                f"hidden={params['hidden_size']}, layers={params['num_layers']}, "
                f"dropout={params['dropout']:.2f}, lr={params['learning_rate']:.1e}, "
                f"val_dir_acc={val_dir_acc:.4f}"
            )

            return val_dir_acc

        # 创建Optuna研究
        study = optuna.create_study(direction='maximize')

        # 添加试验完成回调以记录历史
        trial_history = []

        def trial_callback(study, trial):
            trial_history.append({
                'params': trial.params.copy(),
                'value': trial.value,
                'number': trial.number
            })

        # 执行优化
        study.optimize(
            objective,
            n_trials=self.n_trials,
            timeout=self.timeout,
            callbacks=[trial_callback],
            show_progress_bar=False,
        )

        duration = int(time.time() - start_time)

        # 获取最佳结果
        if len(study.trials) > 0:
            best_trial = study.best_trial
            result = TuningResult(
                best_params=best_trial.params,
                best_score=best_trial.value,
                n_trials=len(study.trials),
                duration_seconds=duration,
                all_trials=trial_history
            )

            logger.info(
                f"超参数优化完成: "
                f"best_score={result.best_score:.4f}, "
                f"n_trials={result.n_trials}, "
                f"duration={duration}s, "
                f"best_params={result.best_params}"
            )
        else:
            result = TuningResult(
                best_params={},
                best_score=0.0,
                n_trials=0,
                duration_seconds=duration,
                all_trials=[]
            )
            logger.warning("超参数优化失败：所有试验均未完成")

        return result

    def grid_search(
        self,
        stock_code: str,
        period: str = "daily",
        window_size: int = 10,
        lookahead_days: int = 3,
        db: Optional[Session] = None,
    ) -> TuningResult:
        """
        执行网格搜索（备选方案，无需Optuna）

        搜索空间缩小到最有希望的区域，适合快速测试
        """
        import time
        import itertools

        start_time = time.time()

        # 简化搜索空间
        search_grid = {
            'hidden_size': [64, 128],
            'num_layers': [1, 2],
            'dropout': [0.1, 0.2],
            'learning_rate': [3e-4, 5e-4],
            'batch_size': [64],
        }

        logger.info(f"开始网格搜索: stock={stock_code}, total_combinations={self._count_combinations(search_grid)}")

        best_score = 0.0
        best_params = {}
        all_results = []

        # 生成所有参数组合
        param_combinations = list(itertools.product(
            search_grid['hidden_size'],
            search_grid['num_layers'],
            search_grid['dropout'],
            search_grid['learning_rate'],
            search_grid['batch_size'],
        ))

        trial_num = 0
        for hidden_size, num_layers, dropout, learning_rate, batch_size in param_combinations:
            trial_num += 1

            params = {
                'hidden_size': hidden_size,
                'num_layers': num_layers,
                'dropout': dropout,
                'learning_rate': learning_rate,
                'batch_size': batch_size,
                'epochs': 25,
                'early_stopping_patience': 5,
                'validation_ratio': 0.2,
                'stratified_validation': True,
                'early_stopping_metric': 'direction_accuracy',
                'use_lr_scheduler': True,
                'scheduler_type': 'cosine',
            }

            # 加载数据并训练
            features_df, targets = await self.data_loader.build_lstm_windows(
                stock_code, period, window_size, lookahead_days
            )

            if features_df.empty or targets is None:
                continue

            feature_names = [col for col in features_df.columns
                            if col not in ['trade_date', 'open', 'close', 'high', 'low', 'volume', 'turnover']]

            if len(feature_names) < 5:
                continue

            features_data = features_df[feature_names].values
            targets_data = targets.values

            from sklearn.preprocessing import RobustScaler
            scaler = RobustScaler()
            features_data = scaler.fit_transform(features_data)

            sequence_length = window_size
            n_features = len(feature_names)
            n_samples = len(features_data) - sequence_length + 1

            if n_samples < 20:
                continue

            feature_tensor = torch.zeros((n_samples, sequence_length, n_features), dtype=torch.float32)
            target_tensor = torch.zeros((n_samples, 1), dtype=torch.float32)

            for i in range(n_samples):
                feature_tensor[i] = torch.tensor(features_data[i:i+sequence_length], dtype=torch.float32)
                target_tensor[i] = torch.tensor([targets_data[i+sequence_length]], dtype=torch.float32)

            result = self.trainer.train(feature_tensor, target_tensor, params)
            val_dir_acc = result.val_metrics.direction_accuracy or 0.0 if result.val_metrics else 0.0

            if val_dir_acc > best_score:
                best_score = val_dir_acc
                best_params = params.copy()

            all_results.append({
                'params': params.copy(),
                'value': val_dir_acc,
                'number': trial_num
            })

            logger.debug(f"网格搜索 {trial_num}/{len(param_combinations)}: val_dir_acc={val_dir_acc:.4f}")

        duration = int(time.time() - start_time)

        result = TuningResult(
            best_params=best_params,
            best_score=best_score,
            n_trials=len(all_results),
            duration_seconds=duration,
            all_trials=all_results
        )

        logger.info(
            f"网格搜索完成: "
            f"best_score={result.best_score:.4f}, "
            f"n_trials={result.n_trials}, "
            f"duration={duration}s"
        )

        return result

    @staticmethod
    def _count_combinations(search_grid: Dict[str, Any]) -> int:
        """计算搜索组合总数"""
        total = 1
        for values in search_grid.values():
            if isinstance(values, list):
                total *= len(values)
        return total
