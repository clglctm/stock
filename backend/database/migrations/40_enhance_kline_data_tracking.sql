-- 增强stock_kline_data表的跟踪字段
-- 创建时间: 2025-01-20
-- 功能: 为K线数据添加数据来源追踪和质量评估

-- 检查并添加新字段（如果不存在）
DO $$
BEGIN
    -- 添加数据来源字段（如果不存在）
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns 
                   WHERE table_name='stock_kline_data' AND column_name='data_source') THEN
        ALTER TABLE stock_kline_data ADD COLUMN data_source VARCHAR(32);
        COMMENT ON COLUMN stock_kline_data.data_source IS '数据来源：akshare, eastmoney, manual_csv等';
    END IF;
    
    -- 添加导入时间字段（如果不存在）
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns 
                   WHERE table_name='stock_kline_data' AND column_name='import_time') THEN
        ALTER TABLE stock_kline_data ADD COLUMN import_time TIMESTAMP WITH TIME ZONE;
        COMMENT ON COLUMN stock_kline_data.import_time IS '数据导入时间';
    END IF;
    
    -- 添加导入批次ID字段（如果不存在）
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns 
                   WHERE table_name='stock_kline_data' AND column_name='import_batch_id') THEN
        ALTER TABLE stock_kline_data ADD COLUMN import_batch_id VARCHAR(50);
        COMMENT ON COLUMN stock_kline_data.import_batch_id IS '导入批次ID，用于追踪导入任务';
    END IF;
    
    -- 添加数据质量评分字段（如果不存在）
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns 
                   WHERE table_name='stock_kline_data' AND column_name='quality_score') THEN
        ALTER TABLE stock_kline_data ADD COLUMN quality_score DECIMAL(5, 2);
        COMMENT ON COLUMN stock_kline_data.quality_score IS '数据质量评分(0-100)';
    END IF;
    
    -- 添加数据校验标识字段（如果不存在）
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns 
                   WHERE table_name='stock_kline_data' AND column_name='is_validated') THEN
        ALTER TABLE stock_kline_data ADD COLUMN is_validated BOOLEAN DEFAULT false;
        COMMENT ON COLUMN stock_kline_data.is_validated IS '数据是否已通过验证';
    END IF;
    
    -- 添加数据完整性标识字段（如果不存在）
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns 
                   WHERE table_name='stock_kline_data' AND column_name='data_completeness') THEN
        ALTER TABLE stock_kline_data ADD COLUMN data_completeness DECIMAL(5, 2) DEFAULT 100;
        COMMENT ON COLUMN stock_kline_data.data_completeness IS '数据完整度(0-100)';
    END IF;
END $$;

-- 为新字段创建索引
CREATE INDEX IF NOT EXISTS idx_stock_kline_data_source ON stock_kline_data(data_source);
CREATE INDEX IF NOT EXISTS idx_stock_kline_data_import_batch ON stock_kline_data(import_batch_id);
CREATE INDEX IF NOT EXISTS idx_stock_kline_data_import_time ON stock_kline_data(import_time);
CREATE INDEX IF NOT EXISTS idx_stock_kline_data_quality ON stock_kline_data(quality_score);

-- 更新现有数据的默认值
UPDATE stock_kline_data 
SET 
    data_source = 'akshare',
    import_time = updated_at,
    is_validated = true,
    data_completeness = 100,
    quality_score = 90
WHERE data_source IS NULL AND import_time IS NULL;

-- 为这些字段添加注释
COMMENT ON COLUMN stock_kline_data.source IS '数据来源（保持向后兼容）';
COMMENT ON TABLE stock_kline_data IS '股票K线数据表（已增强数据追踪功能）';

-- 创建数据质量检查的物化视图（用于快速统计）
CREATE MATERIALIZED VIEW IF NOT EXISTS mv_stock_data_quality_summary AS
SELECT 
    stock_code,
    period,
    COUNT(*) as total_records,
    COUNT(DISTINCT trade_date) as unique_dates,
    MIN(trade_date) as earliest_date,
    MAX(trade_date) as latest_date,
    AVG(quality_score) as avg_quality_score,
    AVG(data_completeness) as avg_completeness,
    COUNT(DISTINCT data_source) as data_source_count,
    COUNT(CASE WHEN is_validated THEN 1 END) as validated_count,
    COUNT(CASE WHEN is_validated THEN 1 END)::DECIMAL / COUNT(*) * 100 as validation_rate
FROM stock_kline_data
GROUP BY stock_code, period;

-- 为物化视图创建索引
CREATE UNIQUE INDEX IF NOT EXISTS idx_mv_stock_data_quality_summary 
ON mv_stock_data_quality_summary(stock_code, period);

-- 添加注释
COMMENT ON MATERIALIZED VIEW mv_stock_data_quality_summary IS '股票数据质量汇总物化视图';
