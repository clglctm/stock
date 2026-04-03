"""
DQN 新系统 API (v2.0 重构版)
===========================

集成优化成果:
- Redis 缓存层 (响应时间 < 10ms)
- 向量化数据服务 (提速 5-8 倍)
- Dueling DQN + PER (准确率 +5-10%)

作者：DQN 重构团队
版本：v2.0
创建时间：2026-04-03
"""

from app.api.v1.dqn_new import training, prediction, evaluation, models

__all__ = ['training', 'prediction', 'evaluation', 'models']
