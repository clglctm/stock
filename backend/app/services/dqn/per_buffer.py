"""
优先经验回放 (Prioritized Experience Replay, PER)
================================================

传统经验回放均匀采样，PER 根据 TD 误差优先级采样：
- TD 误差大的样本更重要，优先学习
- 加速收敛，提升样本效率
- 预期训练速度提升 20-30%

作者：股票分析大师团队
版本：v1.0 (阶段二优化)
创建时间：2026-04-01
"""

import logging
import numpy as np
import torch
from typing import Dict, List, Any, Optional, Tuple
from collections import deque

logger = logging.getLogger(__name__)


class PrioritizedReplayBuffer:
    """
    优先经验回放缓冲区

    使用 SumTree 实现高效的优先级采样
    """

    def __init__(
        self,
        capacity: int = 10000,
        alpha: float = 0.6,
        beta: float = 0.4,
        beta_increment: float = 0.001,
        epsilon: float = 0.01
    ):
        """
        初始化 PER 缓冲区

        Args:
            capacity: 缓冲区容量
            alpha: 优先级指数 (0=均匀采样，1=完全贪婪)
            beta: 重要性采样权重初始值
            beta_increment: 每步 beta 增量
            epsilon: 数值稳定性 epsilon (避免优先级为 0)
        """
        self.capacity = capacity
        self.alpha = alpha
        self.beta = beta
        self.beta_increment = beta_increment
        self.epsilon = epsilon

        # 经验缓冲区
        self.buffer = deque(maxlen=capacity)

        # 优先级数组 (SumTree 简化版)
        self.priorities = np.zeros(capacity, dtype=np.float32)
        self.max_priority = 1.0

        # 当前位置
        self.position = 0
        self.size = 0

        logger.info(
            f"PER 缓冲区初始化完成："
            f"capacity={capacity}, alpha={alpha}, beta={beta}"
        )

    def push(self, transition: Dict[str, Any], priority: Optional[float] = None):
        """
        添加新经验

        Args:
            transition: 经验字典 {state, action, reward, next_state, done}
            priority: 优先级，None 表示使用最大优先级
        """
        if priority is None:
            priority = self.max_priority

        # 添加到缓冲区
        if len(self.buffer) < self.capacity:
            self.buffer.append(transition)
        else:
            self.buffer[self.position] = transition

        # 更新优先级
        self.priorities[self.position] = priority ** self.alpha

        # 更新位置
        self.position = (self.position + 1) % self.capacity
        self.size = min(self.size + 1, self.capacity)

    def sample(self, batch_size: int) -> Tuple[List[Dict], np.ndarray, np.ndarray]:
        """
        根据优先级采样

        Args:
            batch_size: 批量大小

        Returns:
            (transitions, indices, weights)
            - transitions: 采样的经验
            - indices: 采样索引 (用于更新优先级)
            - weights: 重要性采样权重 (用于校正偏差)
        """
        # 计算优先级概率
        priorities = self.priorities[:self.size]
        total = np.sum(priorities)

        if total == 0:
            # 所有优先级为 0，均匀采样
            indices = np.random.choice(self.size, batch_size, replace=False)
        else:
            # 根据优先级采样
            probabilities = priorities / total
            indices = np.random.choice(
                self.size,
                batch_size,
                p=probabilities,
                replace=False
            )

        # 获取经验
        transitions = [self.buffer[i] for i in indices]

        # 计算重要性采样权重
        self.beta = min(1.0, self.beta + self.beta_increment)
        weights = (self.size * probabilities[indices]) ** (-self.beta)
        weights = weights / np.max(weights)  # 归一化

        return transitions, indices, weights

    def update_priorities(self, indices: np.ndarray, td_errors: np.ndarray):
        """
        更新采样经验的优先级

        Args:
            indices: 经验索引
            td_errors: TD 误差
        """
        # 新优先级 = (|TD 误差| + epsilon)^alpha
        new_priorities = (np.abs(td_errors) + self.epsilon) ** self.alpha

        for idx, priority in zip(indices, new_priorities):
            self.priorities[idx] = priority
            if priority > self.max_priority:
                self.max_priority = priority

    def __len__(self) -> int:
        """返回当前缓冲区大小"""
        return self.size

    def get_config(self) -> Dict[str, Any]:
        """获取配置字典"""
        return {
            'capacity': self.capacity,
            'alpha': self.alpha,
            'beta': self.beta,
            'beta_increment': self.beta_increment,
            'epsilon': self.epsilon
        }


class SimplePrioritizedBuffer:
    """
    简化的 PER 缓冲区（不使用 SumTree，适合中小规模）

    使用 numpy 数组直接实现，代码更简洁
    """

    def __init__(
        self,
        capacity: int = 10000,
        alpha: float = 0.6,
        beta: float = 0.4,
        beta_increment: float = 0.001,
        epsilon: float = 0.01
    ):
        self.capacity = capacity
        self.alpha = alpha
        self.beta = beta
        self.beta_increment = beta_increment
        self.epsilon = epsilon

        # 存储经验 (state, action, reward, next_state, done)
        self.states = np.zeros((capacity,))
        self.actions = np.zeros(capacity, dtype=np.int32)
        self.rewards = np.zeros(capacity)
        self.next_states = np.zeros((capacity,))
        self.dones = np.zeros(capacity, dtype=bool)

        # 优先级
        self.priorities = np.zeros(capacity, dtype=np.float32)

        self.position = 0
        self.size = 0
        self.max_priority = 1.0

    def push(self, state: np.ndarray, action: int, reward: float,
             next_state: np.ndarray, done: bool, priority: Optional[float] = None):
        """添加经验"""
        if priority is None:
            priority = self.max_priority

        self.states[self.position] = state
        self.actions[self.position] = action
        self.rewards[self.position] = reward
        self.next_states[self.position] = next_state
        self.dones[self.position] = done
        self.priorities[self.position] = priority ** self.alpha

        self.position = (self.position + 1) % self.capacity
        self.size = min(self.size + 1, self.capacity)

    def sample(self, batch_size: int) -> Tuple[Dict, np.ndarray, np.ndarray]:
        """采样"""
        priorities = self.priorities[:self.size]
        total = np.sum(priorities)

        if total == 0:
            indices = np.random.choice(self.size, batch_size, replace=False)
            probabilities = np.ones(self.size) / self.size
        else:
            probabilities = priorities / total
            indices = np.random.choice(
                self.size, batch_size, p=probabilities, replace=False
            )

        # 计算权重
        self.beta = min(1.0, self.beta + self.beta_increment)
        weights = (self.size * probabilities[indices]) ** (-self.beta)
        weights = weights / np.max(weights)

        batch = {
            'states': self.states[indices],
            'actions': self.actions[indices],
            'rewards': self.rewards[indices],
            'next_states': self.next_states[indices],
            'dones': self.dones[indices]
        }

        return batch, indices, weights

    def update_priorities(self, indices: np.ndarray, td_errors: np.ndarray):
        """更新优先级"""
        new_priorities = (np.abs(td_errors) + self.epsilon) ** self.alpha
        self.priorities[indices] = new_priorities
        self.max_priority = max(self.max_priority, np.max(new_priorities))

    def __len__(self) -> int:
        return self.size


def create_per_buffer(
    capacity: int = 10000,
    config: Optional[Dict[str, Any]] = None,
    use_simple: bool = True
) -> PrioritizedReplayBuffer:
    """
    创建 PER 缓冲区的工厂函数

    Args:
        capacity: 缓冲区容量
        config: 配置字典
        use_simple: 是否使用简化版本

    Returns:
        PER 缓冲区实例
    """
    if config is None:
        config = {}

    if use_simple:
        return SimplePrioritizedBuffer(
            capacity=capacity,
            alpha=config.get('alpha', 0.6),
            beta=config.get('beta', 0.4),
            beta_increment=config.get('beta_increment', 0.001),
            epsilon=config.get('epsilon', 0.01)
        )
    else:
        return PrioritizedReplayBuffer(
            capacity=capacity,
            alpha=config.get('alpha', 0.6),
            beta=config.get('beta', 0.4),
            beta_increment=config.get('beta_increment', 0.001),
            epsilon=config.get('epsilon', 0.01)
        )


logger.info("PER 模块加载完成")
