-- 神奇九转筛选结果表
-- 创建时间: 2026-01-26
-- 说明: 存储基于交叉比对结果的神奇九转筛选结果

CREATE TABLE IF NOT EXISTS lstm_knn_all_9z (
    id BIGSERIAL PRIMARY KEY,
    stock_code VARCHAR(10) NOT NULL,
    stock_name VARCHAR(100) NOT NULL,
    nine_turn_signal INTEGER NOT NULL,
    confidence_3day DECIMAL(5, 4),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_lstm_knn_all_9z_stock_code
    ON lstm_knn_all_9z(stock_code);

CREATE INDEX IF NOT EXISTS idx_lstm_knn_all_9z_created_at
    ON lstm_knn_all_9z(created_at DESC);

COMMENT ON TABLE lstm_knn_all_9z IS '神奇九转筛选结果表';
COMMENT ON COLUMN lstm_knn_all_9z.stock_code IS '股票代码';
COMMENT ON COLUMN lstm_knn_all_9z.stock_name IS '股票名称';
COMMENT ON COLUMN lstm_knn_all_9z.nine_turn_signal IS '九转信号（1-9）';
COMMENT ON COLUMN lstm_knn_all_9z.confidence_3day IS '置信度（来自交叉比对结果）';
COMMENT ON COLUMN lstm_knn_all_9z.created_at IS '创建时间';

-- 插入迁移记录
INSERT INTO migration_log (version, description) 
VALUES ('69_create_lstm_knn_all_9z_table', '创建神奇九转筛选结果表')
ON CONFLICT (version) DO NOTHING;
