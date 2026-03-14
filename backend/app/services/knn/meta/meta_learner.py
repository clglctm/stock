"""
元学习器模块
==============

实现元学习器，自动选择最佳KNN模型

功能：
1. 模型选择（交叉验证）
2. 超参数优化
3. 自适应模型集成

作者: 股票分析大师团队
版本: v1.0
创建时间: 2026-02-18
"""

import numpy as np
import logging
from typing import List, Dict, Optional, Tuple, Any
from sklearn.model_selection import cross_val_score, KFold
from sklearn.metrics import mean_squared_error, mean_absolute_error

logger = logging.getLogger(__name__)


class MetaLearner:
    """元学习器 - 自动选择最佳KNN模型"""

    def __init__(self):
        """初始化元学习器"""
        self.models = {}
        self.model_performance = {}
        logger.info("元学习器初始化完成")

    def register_model(self, name: str, model_class: Any, hyperparams: Dict):
        """
        注册候选模型

        Args:
            name: 模型名称
            model_class: 模型类
            hyperparams: 超参数
        """
        self.models[name] = {
            'class': model_class,
            'hyperparams': hyperparams,
            'default_params': hyperparams
        }
        logger.info(f"注册模型: {name}")

    def evaluate_model(self, X: np.ndarray, y: np.ndarray, model_name: str, cv_folds: int = 5) -> Dict:
        """
        评估单个模型的性能

        Args:
            X: 特征数据
            y: 目标值
            model_name: 模型名称
            cv_folds: 交叉验证折数

        Returns:
            评估结果
        """
        model_info = self.models.get(model_name)
        if not model_info:
            raise ValueError(f"模型 {model_name} 未注册")

        model_class = model_info['class']
        params = model_info['default_params']

        try:
            # 创建模型实例
            model = model_class(**params)

            # 使用交叉验证评估
            cv = KFold(n_splits=cv_folds, shuffle=True, random_state=42)

            # 评估MSE和MAE
            mse_scores = -cross_val_score(model, X, y, cv=cv, scoring='neg_mean_squared_error')
            mae_scores = -cross_val_score(model, X, y, cv=cv, scoring='neg_mean_absolute_error')

            result = {
                'model_name': model_name,
                'mse_mean': -np.mean(mse_scores),
                'mse_std': np.std(mse_scores),
                'mae_mean': -np.mean(mae_scores),
                'mae_std': np.std(mae_scores),
                'params': params,
                'cv_folds': cv_folds
            }

            logger.info(f"模型 {model_name} 评估完成: MSE={result['mse_mean']:.4f}")
            return result

        except Exception as e:
            logger.error(f"模型 {model_name} 评估失败: {e}")
            return {
                'model_name': model_name,
                'mse_mean': float('inf'),
                'mae_mean': float('inf'),
                'params': params
            }

    def select_best_model(self, X: np.ndarray, y: np.ndarray, metric: str = 'mse') -> Tuple[str, Any, Dict]:
        """
        选择最佳模型

        Args:
            X: 特征数据
            y: 目标值
            metric: 评估指标 ('mse' 或 'mae')

        Returns:
            (模型名称, 最佳模型实例, 最佳参数)
        """
        results = []

        for model_name in self.models:
            result = self.evaluate_model(X, y, model_name)
            if metric == 'mse':
                results.append((result['mse_mean'], model_name, result['params'], result))
            else:
                results.append((result['mae_mean'], model_name, result['params'], result))

        if not results:
            raise ValueError("没有可用的模型")

        # 根据指标排序选择最佳模型
        results.sort(key=lambda x: x[0])

        best_score, best_model_name, best_params, best_result = results[0]

        logger.info(f"选择最佳模型: {best_model_name} ({metric}={best_score:.4f})")

        # 创建最佳模型实例
        best_model_class = self.models[best_model_name]['class']
        best_model = best_model_class(**best_params)

        return best_model_name, best_model, best_params

    def hyperparameter_optimization(self, X: np.ndarray, y: np.ndarray, model_name: str, param_grid: Dict) -> Dict:
        """
        超参数网格搜索

        Args:
            X: 特征数据
            y: 目标值
            model_name: 模型名称
            param_grid: 参数网格

        Returns:
            最佳参数
        """
        from itertools import product

        best_score = float('inf')
        best_params = None

        # 生成所有参数组合
        param_names = list(param_grid.keys())
        param_values = [param_grid[name] for name in param_names]
        param_combinations = product(*param_values)

        model_info = self.models.get(model_name)
        if not model_info:
            raise ValueError(f"模型 {model_name} 未注册")

        model_class = model_info['class']

        # 网格搜索
        total_combinations = len(list(param_combinations))
        evaluated = 0

        for params_tuple in param_combinations:
            params = dict(zip(param_names, params_tuple))

            try:
                model = model_class(**params)

                # 简单评估（使用前100个样本）
                n_samples = min(100, len(X))
                model.fit(X[:n_samples], y[:n_samples])
                y_pred = model.predict(X[:n_samples])
                score = mean_squared_error(y[:n_samples], y_pred)

                if score < best_score:
                    best_score = score
                    best_params = params

                evaluated += 1
                if evaluated % 10 == 0:
                    logger.info(f"网格搜索进度: {evaluated}/{total_combinations}")

            except Exception as e:
                logger.warning(f"参数组合 {params} 评估失败: {e}")
                continue

        logger.info(f"超参数优化完成: 最佳分数={best_score:.4f}")

        return best_params

    def adaptive_ensemble(self, X_train: np.ndarray, y_train: np.ndarray, X_test: np.ndarray) -> np.ndarray:
        """
        自适应集成预测

        Args:
            X_train: 训练数据
            y_train: 训练目标
            X_test: 测试数据

        Returns:
            集成预测结果
        """
        if not self.models:
            raise ValueError("没有可用的模型")

        predictions_list = []
        weights = []

        for model_name in self.models:
            model_info = self.models[model_name]
            model_class = model_info['class']
            params = model_info['default_params']

            try:
                model = model_class(**params)
                model.fit(X_train, y_train)
                y_pred = model.predict(X_test)

                # 使用交叉验证估计模型权重
                cv = KFold(n_splits=3, shuffle=True, random_state=42)
                mse_scores = -cross_val_score(model, X_train, y_train, cv=cv, scoring='neg_mean_squared_error')
                weight = 1.0 / (-np.mean(mse_scores) + 1e-10)  # 稳定化

                predictions_list.append(y_pred)
                weights.append(weight)

            except Exception as e:
                logger.error(f"模型 {model_name} 集成失败: {e}")
                predictions_list.append(np.full(X_test.shape[0], np.mean(y_train)))
                weights.append(1.0 / len(self.models))

        # 加权平均
        predictions = np.average(predictions_list, axis=0, weights=np.array(weights))

        logger.info("自适应集成预测完成")

        return predictions

    def get_model_ranking(self, X: np.ndarray, y: np.ndarray) -> List[Dict]:
        """
        获取模型排名

        Args:
            X: 特征数据
            y: 目标值

        Returns:
            模型排名列表
        """
        rankings = []

        for model_name in self.models:
            result = self.evaluate_model(X, y, model_name)
            rankings.append({
                'model_name': model_name,
                'mse': result['mse_mean'],
                'mae': result['mae_mean'],
                'params': result['params']
            })

        rankings.sort(key=lambda x: x['mse'])

        return rankings


# 全局实例
meta_learner = MetaLearner()
