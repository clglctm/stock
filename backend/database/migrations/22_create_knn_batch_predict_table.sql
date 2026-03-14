-- ============================================================================
-- KNN批量预测结果缓存表 - 数据库迁移
-- 版本: v1.0
-- 创建时间: 2025-10-13
-- 描述: 用于系统启动时的自动预测和前端快速加载
-- ============================================================================

-- 创建knn_batch_predict表
CREATE TABLE IF NOT EXISTS knn_batch_predict (
    id SERIAL PRIMARY KEY,
    batch_date DATE NOT NULL,
    stock_code VARCHAR(10) NOT NULL,
    stock_name VARCHAR(100) NOT NULL,
    
    -- Magic Sort信息
    sequence_number INTEGER NOT NULL,
    magic_score INTEGER NOT NULL,
    
    -- 当前价格
    current_price DECIMAL(10, 3) NOT NULL,
    
    -- 预测价格（1天、3天、5天）
    prediction_1day DECIMAL(10, 3),
    prediction_3day DECIMAL(10, 3),
    prediction_5day DECIMAL(10, 3),
    
    -- 预测涨跌幅
    change_percent_1day DECIMAL(10, 4),
    change_percent_3day DECIMAL(10, 4),
    change_percent_5day DECIMAL(10, 4),
    
    -- 置信度和建议
    confidence_3day DECIMAL(5, 4),
    recommendation VARCHAR(50),
    recommendation_color VARCHAR(20),
    
    -- 状态信息
    status VARCHAR(20) NOT NULL DEFAULT 'success',
    error_message TEXT,
    
    -- 关联的详细预测记录
    prediction_ids JSON,
    
    -- 验证数据（用于与K线数据比对）
    actual_price_1day DECIMAL(10, 3),
    actual_price_3day DECIMAL(10, 3),
    actual_price_5day DECIMAL(10, 3),
    actual_change_percent_1day DECIMAL(10, 4),
    actual_change_percent_3day DECIMAL(10, 4),
    actual_change_percent_5day DECIMAL(10, 4),
    
    -- 验证状态
    validation_status VARCHAR(20) DEFAULT 'pending',
    validation_date TIMESTAMP,
    
    -- 时间戳
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    
    -- 约束
    CONSTRAINT uq_batch_date_stock UNIQUE (batch_date, stock_code),
    CONSTRAINT chk_status CHECK (status IN ('success', 'failed', 'pending')),
    CONSTRAINT chk_validation_status CHECK (validation_status IN ('pending', 'partial', 'completed'))
);

-- 创建索引以优化查询性能
CREATE INDEX idx_batch_date ON knn_batch_predict(batch_date DESC);
CREATE INDEX idx_batch_date_status ON knn_batch_predict(batch_date, status);
CREATE INDEX idx_stock_code_date ON knn_batch_predict(stock_code, batch_date);
CREATE INDEX idx_sequence_number ON knn_batch_predict(batch_date, sequence_number);

-- 添加表注释
COMMENT ON TABLE knn_batch_predict IS 'KNN批量预测结果缓存表 - 用于系统启动时的自动预测和前端快速加载';
COMMENT ON COLUMN knn_batch_predict.batch_date IS '批量预测日期，用于判断是否已完成当日预测';
COMMENT ON COLUMN knn_batch_predict.stock_code IS '股票代码';
COMMENT ON COLUMN knn_batch_predict.stock_name IS '股票名称';
COMMENT ON COLUMN knn_batch_predict.sequence_number IS 'Magic排序序号（越小越优）';
COMMENT ON COLUMN knn_batch_predict.magic_score IS 'Magic得分（越小越优）';
COMMENT ON COLUMN knn_batch_predict.current_price IS '预测时的当前价格';
COMMENT ON COLUMN knn_batch_predict.prediction_1day IS '1天后预测价格';
COMMENT ON COLUMN knn_batch_predict.prediction_3day IS '3天后预测价格';
COMMENT ON COLUMN knn_batch_predict.prediction_5day IS '5天后预测价格';
COMMENT ON COLUMN knn_batch_predict.change_percent_1day IS '1天预测涨跌幅';
COMMENT ON COLUMN knn_batch_predict.change_percent_3day IS '3天预测涨跌幅';
COMMENT ON COLUMN knn_batch_predict.change_percent_5day IS '5天预测涨跌幅';
COMMENT ON COLUMN knn_batch_predict.confidence_3day IS '3天预测的置信度（0-1）';
COMMENT ON COLUMN knn_batch_predict.recommendation IS '操作建议（强烈买入、买入、持有、卖出、强烈卖出）';
COMMENT ON COLUMN knn_batch_predict.recommendation_color IS '建议颜色标识';
COMMENT ON COLUMN knn_batch_predict.status IS '预测状态：success(成功)、failed(失败)、pending(待处理)';
COMMENT ON COLUMN knn_batch_predict.error_message IS '失败时的错误信息';
COMMENT ON COLUMN knn_batch_predict.prediction_ids IS '关联的knn_enhanced_predictions表记录ID（JSON格式）';
COMMENT ON COLUMN knn_batch_predict.actual_price_1day IS '实际1天后价格（用于验证）';
COMMENT ON COLUMN knn_batch_predict.actual_price_3day IS '实际3天后价格（用于验证）';
COMMENT ON COLUMN knn_batch_predict.actual_price_5day IS '实际5天后价格（用于验证）';
COMMENT ON COLUMN knn_batch_predict.actual_change_percent_1day IS '实际1天涨跌幅（用于验证）';
COMMENT ON COLUMN knn_batch_predict.actual_change_percent_3day IS '实际3天涨跌幅（用于验证）';
COMMENT ON COLUMN knn_batch_predict.actual_change_percent_5day IS '实际5天涨跌幅（用于验证）';
COMMENT ON COLUMN knn_batch_predict.validation_status IS '验证状态：pending(未验证)、partial(部分验证)、completed(完全验证)';
COMMENT ON COLUMN knn_batch_predict.validation_date IS '验证时间';

-- 创建更新时间触发器函数（如果不存在）
CREATE OR REPLACE FUNCTION update_knn_batch_predict_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- 为表添加更新时间触发器
CREATE TRIGGER trigger_update_knn_batch_predict_timestamp
BEFORE UPDATE ON knn_batch_predict
FOR EACH ROW
EXECUTE FUNCTION update_knn_batch_predict_timestamp();

-- 完成
SELECT 
    'KNN Batch Predict Table Created Successfully!' as status,
    COUNT(*) as initial_records
FROM knn_batch_predict;

