"""
DQN配置模块
============
定义DQN训练的默认配置参数
"""

from typing import Dict, List, Any

# 默认超参数配置
DEFAULT_HYPERPARAMETERS = {
    "learning_rate": 0.0001,
    "batch_size": 32,
    "gamma": 0.95,  # 折扣因子
    "tau": 0.01,  # 软更新系数
    "target_update_interval": 1000,
    "buffer_size": 10000,
    "exploration_fraction": 0.1,
    "exploration_initial_eps": 1.0,
    "exploration_final_eps": 0.05,
    "train_freq": 4,
    "gradient_steps": 1,
    "learning_starts": 1000,
}

# 默认状态特征配置
DEFAULT_STATE_FEATURES = {
    "price_features": [
        "current_price",
        "relative_price_5",
        "relative_price_10",
        "relative_price_20",
        "price_change_1",
        "price_change_5",
        "price_change_10",
    ],
    "technical_indicators": [
        "rsi_6",
        "rsi_12",
        "macd",
        "macd_signal",
        "macd_hist",
        "kdj_k",
        "kdj_d",
        "kdj_j",
    ],
    "volume_features": [
        "volume_ratio_5",
        "volume_ratio_20",
        "volume_change",
    ],
    "portfolio_features": [
        "cash_ratio",
        "shares_ratio",
        "asset_ratio",
        "position_ratio",
    ],
    "market_features": [
        "market_trend_5",
        "market_trend_10",
        "volatility_5",
        "volatility_20",
        "volatility_clustering",  # 波动率聚集：20日收益率标准差的变化率
    ],
    "direction_features": [
        "direction_consistency_5",
        "direction_consistency_10",
        "trend_strength_5",
        "trend_strength_10",
        "momentum_score",
        "reversal_signal",
        "direction_confidence",
    ],
}

# 按 DEFAULT_STATE_FEATURES 各组顺序展平的特征名列表（用于特征筛选与统一顺序）
ALL_FEATURE_NAMES = [
    name for _group in DEFAULT_STATE_FEATURES.values() for name in _group
]

# 默认选中的特征名（None 表示使用全部特征）
DEFAULT_SELECTED_FEATURE_NAMES = None

# ============================================================================
# 阶段二：DQN 准确率优化配置（2026-04-01）
# ============================================================================

# 特征筛选配置（用于减少冗余特征，提升准确率 +5%）
FEATURE_SELECTION_CONFIG = {
    'enabled': True,  # ✅ 阶段二已启用
    'method': 'random_forest',  # 'random_forest' | 'mutual_info' | 'pca'
    'threshold': 0.01,  # 特征重要性阈值
    'max_features': 25,  # 最大特征数量
}

# Dueling DQN 配置（预期准确率提升 +5-10%）
DUETING_DQN_CONFIG = {
    'enabled': True,
    'dueling_hidden_dim': 128,
    'dueling_layers': 2,
    'activation': 'gelu',  # 'relu' | 'gelu'
    'dropout': 0.3,
    'layer_norm': True,
}

# 优先经验回放（PER）配置（预期更快收敛）
PER_CONFIG = {
    'enabled': True,
    'alpha': 0.6,  # 优先级指数
    'beta': 0.4,  # 重要性采样权重初始值
    'beta_increment': 0.001,  # 每步 beta 增量
    'per_epsilon': 0.01,  # 数值稳定性 epsilon
}

# 市场状态检测配置（预期策略适应性提升）
MARKET_REGIME_CONFIG = {
    'enabled': True,
    'volatility_threshold_high': 0.03,
    'volatility_threshold_low': 0.01,
    'trend_adf_threshold': 0.05,
    'regime_types': ['trending', 'mean_reverting', 'volatile'],
}

# 默认奖励函数配置
DEFAULT_REWARD_CONFIG = {
    "reward_type": "direction_accuracy_focused",  # asset_change, risk_adjusted, direction_accuracy_focused, multi_objective
    "direction_accuracy_weight": 0.75,  # 方向准确性奖励权重
    "asset_change_weight": 0.25,  # 资产变化奖励权重
    "direction_reward_scale": 10.0,  # 方向奖励缩放因子
    "multi_step_windows": [1, 3, 5],  # 多步评估窗口（天数）
    "multi_step_weights": [0.4, 0.35, 0.25],  # 对应窗口的权重
    "direction_threshold": 0.001,  # 方向判断阈值（价格变化超过此值才认为是方向变化）
    "trade_penalty": 0.001,  # 交易成本率
    "risk_free_rate": 0.03,  # 无风险利率（年化）
    "use_sharpe_ratio": False,
    "use_max_drawdown_penalty": False,
    # 多目标奖励（reward_type == "multi_objective" 时使用）
    "multi_objective_weights": {
        "return": 0.5,
        "sharpe": 0.2,
        "direction": 0.2,
        "drawdown_penalty": -0.05,
        "turnover_penalty": -0.05,
    },
    "drawdown_threshold": 0.05,  # 最大回撤超过此比例时施加惩罚
    "sharpe_window": 20,  # 计算近期波动率的窗口天数
}

# 默认环境配置
DEFAULT_ENV_CONFIG = {
    "initial_balance": 100000.0,  # 初始资金
    "lookback_days": 30,  # 状态回看天数
    "max_steps": 252,  # 最大步数（约一年交易日）
    "min_data_points": 60,  # 最少需要的数据点数
}

# 默认训练配置
DEFAULT_TRAINING_CONFIG = {
    "total_timesteps": 100000,
    "eval_freq": 5000,
    "eval_episodes": 10,
    "save_freq": 10000,
    "log_interval": 100,
    "verbose": 1,
}

# 状态特征总数（用于定义observation_space）
STATE_DIMENSION = sum(
    len(features) for features in DEFAULT_STATE_FEATURES.values()
)

# 动作空间大小
ACTION_SPACE_SIZE = 3  # 0: 卖出, 1: 持有, 2: 买入

def get_default_config() -> Dict[str, Any]:
    """获取默认完整配置"""
    return {
        "hyperparameters": DEFAULT_HYPERPARAMETERS,
        "state_features": DEFAULT_STATE_FEATURES,
        "reward_config": DEFAULT_REWARD_CONFIG,
        "env_config": DEFAULT_ENV_CONFIG,
        "training_config": DEFAULT_TRAINING_CONFIG,
    }

