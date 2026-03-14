-- LSTM-KNN回测结果表
-- 创建时间: 2025-11-10
-- 说明: 存储LSTM-KNN混合模型的回测指标与元数据

CREATE TABLE IF NOT EXISTS lstm_knn_backtest_results (
    id BIGSERIAL PRIMARY KEY,
    stock_code VARCHAR(10) NOT NULL,
    period VARCHAR(16) NOT NULL,
    horizon INTEGER NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    sample_size INTEGER NOT NULL,
    rmse DECIMAL(12, 6),
    mae DECIMAL(12, 6),
    direction_accuracy DECIMAL(6, 4),
    metadata JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    UNIQUE(stock_code, period, horizon, start_date, end_date)
);

CREATE INDEX IF NOT EXISTS idx_lstm_knn_backtest_stock_period
    ON lstm_knn_backtest_results(stock_code, period);

CREATE INDEX IF NOT EXISTS idx_lstm_knn_backtest_created_at
    ON lstm_knn_backtest_results(created_at DESC);

COMMENT ON TABLE lstm_knn_backtest_results IS 'LSTM-KNN回测结果表';
COMMENT ON COLUMN lstm_knn_backtest_results.sample_size IS '回测样本数量';
COMMENT ON COLUMN lstm_knn_backtest_results.metadata IS '附加元数据（JSON）';

DROP TRIGGER IF EXISTS trg_lstm_knn_backtest_updated_at ON lstm_knn_backtest_results;
CREATE TRIGGER trg_lstm_knn_backtest_updated_at
    BEFORE UPDATE ON lstm_knn_backtest_results
    FOR EACH ROW
    EXECUTE FUNCTION update_lstm_knn_updated_at();


