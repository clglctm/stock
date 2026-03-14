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

from .meta_learner import MetaLearner, meta_learner

__all__ = ['MetaLearner', 'meta_learner']
