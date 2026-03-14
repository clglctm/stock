-- DQN交易策略模块数据库表结构
-- 创建时间: 2025-01-14
-- 版本: v1.0
-- 说明: 支持深度Q网络（DQN）交易策略的训练、模型管理和信号记录

-- DQN训练配置表
CREATE TABLE IF NOT EXISTS dqn_training_config (
    id SERIAL PRIMARY KEY,
    stock_code VARCHAR(10) NOT NULL,
    config_name VARCHAR(100) NOT NULL,
    state_features JSONB,
    reward_config JSONB,
    hyperparameters JSONB,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_dqn_training_config_stock_code ON dqn_training_config(stock_code);
CREATE INDEX IF NOT EXISTS idx_dqn_training_config_is_active ON dqn_training_config(is_active);

-- DQN模型版本表
CREATE TABLE IF NOT EXISTS dqn_model_versions (
    id SERIAL PRIMARY KEY,
    stock_code VARCHAR(10) NOT NULL,
    version VARCHAR(20) NOT NULL,
    config_id INTEGER REFERENCES dqn_training_config(id),
    model_path VARCHAR(500),
    training_episodes INTEGER DEFAULT 0,
    training_time INTEGER,
    initial_balance DECIMAL(15, 2) DEFAULT 100000.0,
    final_balance DECIMAL(15, 2),
    total_return DECIMAL(10, 4),
    sharpe_ratio DECIMAL(10, 4),
    max_drawdown DECIMAL(10, 4),
    status VARCHAR(20) DEFAULT 'training',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(stock_code, version)
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_dqn_model_versions_stock_code ON dqn_model_versions(stock_code);
CREATE INDEX IF NOT EXISTS idx_dqn_model_versions_status ON dqn_model_versions(status);
CREATE INDEX IF NOT EXISTS idx_dqn_model_versions_created_at ON dqn_model_versions(created_at DESC);

-- DQN训练历史记录表
CREATE TABLE IF NOT EXISTS dqn_training_history (
    id SERIAL PRIMARY KEY,
    model_version_id INTEGER NOT NULL REFERENCES dqn_model_versions(id) ON DELETE CASCADE,
    episode INTEGER NOT NULL,
    total_reward DECIMAL(15, 2),
    final_balance DECIMAL(15, 2),
    total_return DECIMAL(10, 4),
    num_trades INTEGER DEFAULT 0,
    win_rate DECIMAL(5, 2),
    metrics JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_dqn_training_history_model_version_id ON dqn_training_history(model_version_id);
CREATE INDEX IF NOT EXISTS idx_dqn_training_history_episode ON dqn_training_history(episode);

-- DQN交易信号表
CREATE TABLE IF NOT EXISTS dqn_trading_signals (
    id SERIAL PRIMARY KEY,
    stock_code VARCHAR(10) NOT NULL,
    model_version_id INTEGER REFERENCES dqn_model_versions(id),
    trade_date DATE NOT NULL,
    action INTEGER NOT NULL,
    q_values JSONB,
    state_features JSONB,
    confidence DECIMAL(5, 4),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_dqn_trading_signals_stock_code ON dqn_trading_signals(stock_code);
CREATE INDEX IF NOT EXISTS idx_dqn_trading_signals_trade_date ON dqn_trading_signals(trade_date);
CREATE INDEX IF NOT EXISTS idx_dqn_trading_signals_stock_date ON dqn_trading_signals(stock_code, trade_date);

-- 添加表注释
COMMENT ON TABLE dqn_training_config IS 'DQN训练配置表';
COMMENT ON TABLE dqn_model_versions IS 'DQN模型版本表';
COMMENT ON TABLE dqn_training_history IS 'DQN训练历史记录表';
COMMENT ON TABLE dqn_trading_signals IS 'DQN交易信号表';

-- 添加列注释
COMMENT ON COLUMN dqn_training_config.state_features IS '状态特征配置';
COMMENT ON COLUMN dqn_training_config.reward_config IS '奖励函数配置';
COMMENT ON COLUMN dqn_training_config.hyperparameters IS '超参数配置';

COMMENT ON COLUMN dqn_model_versions.status IS '状态：training/completed/failed';

COMMENT ON COLUMN dqn_trading_signals.action IS '动作：0=卖出, 1=持有, 2=买入';

