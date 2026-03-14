-- LSTM-KNN强烈买入信号表
-- 创建时间: 2025-11-10

CREATE TABLE IF NOT EXISTS lstm_knn_yc (
    id BIGSERIAL PRIMARY KEY,
    batch_time TIMESTAMP WITH TIME ZONE NOT NULL,
    stock_code VARCHAR(10) NOT NULL,
    stock_name VARCHAR(100) NOT NULL,
    current_price DECIMAL(12, 4) NOT NULL,
    prediction_1d_price DECIMAL(12, 4) NOT NULL,
    prediction_2d_price DECIMAL(12, 4) NOT NULL,
    prediction_3d_price DECIMAL(12, 4) NOT NULL,
    change_percent_1d DECIMAL(8, 4) NOT NULL,
    change_percent_2d DECIMAL(8, 4) NOT NULL,
    change_percent_3d DECIMAL(8, 4) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_lstm_knn_yc_batch_time
    ON lstm_knn_yc(batch_time DESC);

CREATE INDEX IF NOT EXISTS idx_lstm_knn_yc_stock_code
    ON lstm_knn_yc(stock_code);

COMMENT ON TABLE lstm_knn_yc IS 'LSTM-KNN强烈买入信号表';
COMMENT ON COLUMN lstm_knn_yc.batch_time IS '批次时间';
COMMENT ON COLUMN lstm_knn_yc.change_percent_1d IS '1日预测涨跌幅';
COMMENT ON COLUMN lstm_knn_yc.change_percent_2d IS '2日预测涨跌幅';
COMMENT ON COLUMN lstm_knn_yc.change_percent_3d IS '3日预测涨跌幅';

