-- LSTM-KNN混合模型表结构
-- 创建时间: 2025-11-10
-- 说明: 支持LSTM-KNN混合模型的训练配置、模型版本与训练历史

CREATE TABLE IF NOT EXISTS lstm_knn_training_config (
    id SERIAL PRIMARY KEY,
    stock_code VARCHAR(10) NOT NULL,
    period VARCHAR(16) NOT NULL,
    config_name VARCHAR(100) NOT NULL,
    window_size INTEGER NOT NULL DEFAULT 100,
    lookahead_days INTEGER NOT NULL DEFAULT 3,
    lstm_params JSONB NOT NULL DEFAULT '{}'::jsonb,
    knn_params JSONB NOT NULL DEFAULT '{}'::jsonb,
    batch_threshold_seconds INTEGER NOT NULL DEFAULT 600,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(stock_code, period, config_name)
);

CREATE INDEX IF NOT EXISTS idx_lstm_knn_config_stock_period
    ON lstm_knn_training_config(stock_code, period);
CREATE INDEX IF NOT EXISTS idx_lstm_knn_config_is_active
    ON lstm_knn_training_config(is_active);

CREATE TABLE IF NOT EXISTS lstm_knn_model_versions (
    id SERIAL PRIMARY KEY,
    stock_code VARCHAR(10) NOT NULL,
    period VARCHAR(16) NOT NULL,
    version VARCHAR(30) NOT NULL,
    config_id INTEGER REFERENCES lstm_knn_training_config(id),
    model_path VARCHAR(500),
    training_duration INTEGER,
    status VARCHAR(20) DEFAULT 'training',
    rmse DECIMAL(12, 6),
    mae DECIMAL(12, 6),
    direction_accuracy DECIMAL(6, 4),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(stock_code, period, version)
);

CREATE INDEX IF NOT EXISTS idx_lstm_knn_model_stock_period
    ON lstm_knn_model_versions(stock_code, period);
CREATE INDEX IF NOT EXISTS idx_lstm_knn_model_status
    ON lstm_knn_model_versions(status);
CREATE INDEX IF NOT EXISTS idx_lstm_knn_model_created_at
    ON lstm_knn_model_versions(created_at DESC);

CREATE TABLE IF NOT EXISTS lstm_knn_training_history (
    id SERIAL PRIMARY KEY,
    model_version_id INTEGER NOT NULL REFERENCES lstm_knn_model_versions(id) ON DELETE CASCADE,
    epoch INTEGER NOT NULL,
    loss DECIMAL(18, 8),
    rmse DECIMAL(12, 6),
    mae DECIMAL(12, 6),
    duration_seconds INTEGER,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_lstm_knn_history_model_version
    ON lstm_knn_training_history(model_version_id);
CREATE INDEX IF NOT EXISTS idx_lstm_knn_history_epoch
    ON lstm_knn_training_history(model_version_id, epoch);

COMMENT ON TABLE lstm_knn_training_config IS 'LSTM-KNN训练配置表';
COMMENT ON COLUMN lstm_knn_training_config.window_size IS '滑窗长度（天数，可配置）';
COMMENT ON COLUMN lstm_knn_training_config.batch_threshold_seconds IS '判定批量训练的耗时阈值（秒）';

COMMENT ON TABLE lstm_knn_model_versions IS 'LSTM-KNN模型版本表';
COMMENT ON COLUMN lstm_knn_model_versions.training_duration IS '本次训练耗时（秒）';
COMMENT ON COLUMN lstm_knn_model_versions.direction_accuracy IS '方向预测准确率';

COMMENT ON TABLE lstm_knn_training_history IS 'LSTM-KNN训练历史记录表';
COMMENT ON COLUMN lstm_knn_training_history.rmse IS '当前epoch的RMSE指标';
COMMENT ON COLUMN lstm_knn_training_history.mae IS '当前epoch的MAE指标';
COMMENT ON COLUMN lstm_knn_training_history.duration_seconds IS '当前epoch耗时（秒）';

CREATE OR REPLACE FUNCTION update_lstm_knn_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_lstm_knn_config_updated_at ON lstm_knn_training_config;
CREATE TRIGGER trg_lstm_knn_config_updated_at
    BEFORE UPDATE ON lstm_knn_training_config
    FOR EACH ROW
    EXECUTE FUNCTION update_lstm_knn_updated_at();

DROP TRIGGER IF EXISTS trg_lstm_knn_model_updated_at ON lstm_knn_model_versions;
CREATE TRIGGER trg_lstm_knn_model_updated_at
    BEFORE UPDATE ON lstm_knn_model_versions
    FOR EACH ROW
    EXECUTE FUNCTION update_lstm_knn_updated_at();

