-- LSTM-KNN交叉比对结果表
-- 创建时间: 2025-01-20
-- 说明: 存储LSTM-KNN和KNN批量预测的交叉比对结果

CREATE TABLE IF NOT EXISTS lstm_knn_all (
    id BIGSERIAL PRIMARY KEY,
    stock_code VARCHAR(10) NOT NULL,
    stock_name VARCHAR(100) NOT NULL,
    prediction_time TIMESTAMP WITH TIME ZONE NOT NULL,
    current_price DECIMAL(12, 4) NOT NULL,
    -- KNN预测数据（1天）
    knn_prediction_1d_price DECIMAL(12, 4),
    knn_change_percent_1d DECIMAL(8, 4),
    -- LSTM预测数据（1天）
    lstm_prediction_1d_price DECIMAL(12, 4),
    lstm_change_percent_1d DECIMAL(8, 4),
    -- KNN预测数据（2天）
    knn_prediction_2d_price DECIMAL(12, 4),
    knn_change_percent_2d DECIMAL(8, 4),
    -- LSTM预测数据（2天）
    lstm_prediction_2d_price DECIMAL(12, 4),
    lstm_change_percent_2d DECIMAL(8, 4),
    -- KNN预测数据（3天）
    knn_prediction_3d_price DECIMAL(12, 4),
    knn_change_percent_3d DECIMAL(8, 4),
    -- LSTM预测数据（3天）
    lstm_prediction_3d_price DECIMAL(12, 4),
    lstm_change_percent_3d DECIMAL(8, 4),
    -- 置信度（来自KNN）
    confidence_3day DECIMAL(5, 4),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_lstm_knn_all_stock_code
    ON lstm_knn_all(stock_code);

CREATE INDEX IF NOT EXISTS idx_lstm_knn_all_prediction_time
    ON lstm_knn_all(prediction_time DESC);

CREATE INDEX IF NOT EXISTS idx_lstm_knn_all_created_at
    ON lstm_knn_all(created_at DESC);

COMMENT ON TABLE lstm_knn_all IS 'LSTM-KNN交叉比对结果表';
COMMENT ON COLUMN lstm_knn_all.stock_code IS '股票代码';
COMMENT ON COLUMN lstm_knn_all.stock_name IS '股票名称';
COMMENT ON COLUMN lstm_knn_all.prediction_time IS '预测时间（取两个批次时间的较新值）';
COMMENT ON COLUMN lstm_knn_all.current_price IS '当前价格';
COMMENT ON COLUMN lstm_knn_all.knn_prediction_1d_price IS 'KNN一天价格';
COMMENT ON COLUMN lstm_knn_all.knn_change_percent_1d IS 'KNN一天涨幅';
COMMENT ON COLUMN lstm_knn_all.lstm_prediction_1d_price IS 'LSTM一天价格';
COMMENT ON COLUMN lstm_knn_all.lstm_change_percent_1d IS 'LSTM一天涨幅';
COMMENT ON COLUMN lstm_knn_all.knn_prediction_2d_price IS 'KNN二天价格';
COMMENT ON COLUMN lstm_knn_all.knn_change_percent_2d IS 'KNN二天涨幅';
COMMENT ON COLUMN lstm_knn_all.lstm_prediction_2d_price IS 'LSTM二天价格';
COMMENT ON COLUMN lstm_knn_all.lstm_change_percent_2d IS 'LSTM二天涨幅';
COMMENT ON COLUMN lstm_knn_all.knn_prediction_3d_price IS 'KNN三天价格';
COMMENT ON COLUMN lstm_knn_all.knn_change_percent_3d IS 'KNN三天涨幅';
COMMENT ON COLUMN lstm_knn_all.lstm_prediction_3d_price IS 'LSTM三天价格';
COMMENT ON COLUMN lstm_knn_all.lstm_change_percent_3d IS 'LSTM三天涨幅';
COMMENT ON COLUMN lstm_knn_all.confidence_3day IS '置信度（来自KNN）';

-- 插入迁移记录
INSERT INTO migration_log (version, description) 
VALUES ('59_create_lstm_knn_all_table', '创建LSTM-KNN交叉比对结果表')
ON CONFLICT (version) DO NOTHING;

