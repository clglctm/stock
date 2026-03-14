-- 个股分析专家预测结果表
-- 创建时间: 2025-01-14
-- 说明: 存储个股分析专家页面的KNN和LSTM-KNN预测结果，按自然日缓存

CREATE TABLE IF NOT EXISTS stock_expert_analysis (
    id BIGSERIAL PRIMARY KEY,
    stock_code VARCHAR(10) NOT NULL,
    stock_name VARCHAR(100) NOT NULL,
    analysis_date DATE NOT NULL,
    
    -- 当前价格信息
    current_price DECIMAL(12, 4) NOT NULL,
    current_trade_date DATE,
    
    -- KNN预测数据（1天）
    knn_prediction_1d_price DECIMAL(12, 4),
    knn_change_percent_1d DECIMAL(8, 4),
    -- KNN预测数据（2天）
    knn_prediction_2d_price DECIMAL(12, 4),
    knn_change_percent_2d DECIMAL(8, 4),
    -- KNN预测数据（3天）
    knn_prediction_3d_price DECIMAL(12, 4),
    knn_change_percent_3d DECIMAL(8, 4),
    knn_confidence_3d DECIMAL(5, 4),
    
    -- LSTM-KNN预测数据（1天）
    lstm_prediction_1d_price DECIMAL(12, 4),
    lstm_change_percent_1d DECIMAL(8, 4),
    -- LSTM-KNN预测数据（2天）
    lstm_prediction_2d_price DECIMAL(12, 4),
    lstm_change_percent_2d DECIMAL(8, 4),
    -- LSTM-KNN预测数据（3天）
    lstm_prediction_3d_price DECIMAL(12, 4),
    lstm_change_percent_3d DECIMAL(8, 4),
    lstm_confidence_3d DECIMAL(5, 4),
    
    -- 时间戳
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    
    -- 唯一约束：同一天同一股票只有一条记录
    CONSTRAINT uq_stock_expert_analysis_date_code UNIQUE (analysis_date, stock_code)
);

-- 创建索引以优化查询性能
CREATE INDEX IF NOT EXISTS idx_stock_expert_analysis_stock_code
    ON stock_expert_analysis(stock_code);

CREATE INDEX IF NOT EXISTS idx_stock_expert_analysis_analysis_date
    ON stock_expert_analysis(analysis_date DESC);

CREATE INDEX IF NOT EXISTS idx_stock_expert_analysis_created_at
    ON stock_expert_analysis(created_at DESC);

-- 表注释
COMMENT ON TABLE stock_expert_analysis IS '个股分析专家预测结果表';
COMMENT ON COLUMN stock_expert_analysis.stock_code IS '股票代码';
COMMENT ON COLUMN stock_expert_analysis.stock_name IS '股票名称';
COMMENT ON COLUMN stock_expert_analysis.analysis_date IS '分析日期（自然日，用于判断同一天）';
COMMENT ON COLUMN stock_expert_analysis.current_price IS '当前价格';
COMMENT ON COLUMN stock_expert_analysis.current_trade_date IS '当前价格所在的交易日期';
COMMENT ON COLUMN stock_expert_analysis.knn_prediction_1d_price IS 'KNN 1天预测价格';
COMMENT ON COLUMN stock_expert_analysis.knn_change_percent_1d IS 'KNN 1天预测涨跌幅';
COMMENT ON COLUMN stock_expert_analysis.knn_prediction_2d_price IS 'KNN 2天预测价格';
COMMENT ON COLUMN stock_expert_analysis.knn_change_percent_2d IS 'KNN 2天预测涨跌幅';
COMMENT ON COLUMN stock_expert_analysis.knn_prediction_3d_price IS 'KNN 3天预测价格';
COMMENT ON COLUMN stock_expert_analysis.knn_change_percent_3d IS 'KNN 3天预测涨跌幅';
COMMENT ON COLUMN stock_expert_analysis.knn_confidence_3d IS 'KNN 3天预测置信度';
COMMENT ON COLUMN stock_expert_analysis.lstm_prediction_1d_price IS 'LSTM-KNN 1天预测价格';
COMMENT ON COLUMN stock_expert_analysis.lstm_change_percent_1d IS 'LSTM-KNN 1天预测涨跌幅';
COMMENT ON COLUMN stock_expert_analysis.lstm_prediction_2d_price IS 'LSTM-KNN 2天预测价格';
COMMENT ON COLUMN stock_expert_analysis.lstm_change_percent_2d IS 'LSTM-KNN 2天预测涨跌幅';
COMMENT ON COLUMN stock_expert_analysis.lstm_prediction_3d_price IS 'LSTM-KNN 3天预测价格';
COMMENT ON COLUMN stock_expert_analysis.lstm_change_percent_3d IS 'LSTM-KNN 3天预测涨跌幅';
COMMENT ON COLUMN stock_expert_analysis.lstm_confidence_3d IS 'LSTM-KNN 3天预测置信度';

-- 插入迁移记录
INSERT INTO migration_log (version, description) 
VALUES ('68_create_stock_expert_analysis_table', '创建个股分析专家预测结果表')
ON CONFLICT (version) DO NOTHING;
