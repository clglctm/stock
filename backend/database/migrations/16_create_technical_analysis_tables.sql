-- 技术指标分析模块数据库表结构
-- 创建时间: 2025-01-14
-- 版本: v3.0
-- 说明: 支持多周期K线数据和技术指标存储

-- 多周期K线数据表（分区表）
CREATE TABLE IF NOT EXISTS stock_kline_data (
    id BIGSERIAL,
    stock_code VARCHAR(10) NOT NULL,
    period VARCHAR(10) NOT NULL, -- daily, weekly, monthly, quarterly, yearly
    trade_date DATE NOT NULL,
    open_price DECIMAL(10,3),
    close_price DECIMAL(10,3),
    high_price DECIMAL(10,3),
    low_price DECIMAL(10,3),
    volume BIGINT,
    turnover DECIMAL(15,2),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id, trade_date),
    UNIQUE(stock_code, period, trade_date)
) PARTITION BY RANGE (trade_date);

-- 技术指标数据表
CREATE TABLE IF NOT EXISTS technical_indicators (
    id BIGSERIAL PRIMARY KEY,
    stock_code VARCHAR(10) NOT NULL,
    period VARCHAR(10) NOT NULL,
    indicator_name VARCHAR(50) NOT NULL,
    indicator_data JSONB NOT NULL,
    calculated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(stock_code, period, indicator_name, calculated_at)
);

-- 数据聚合日志表
CREATE TABLE IF NOT EXISTS data_aggregation_log (
    id BIGSERIAL PRIMARY KEY,
    stock_code VARCHAR(10) NOT NULL,
    source_period VARCHAR(10) NOT NULL,
    target_period VARCHAR(10) NOT NULL,
    source_data_count INTEGER NOT NULL,
    aggregated_data_count INTEGER NOT NULL,
    quality_score DECIMAL(3,2),
    aggregation_time TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(20) NOT NULL DEFAULT 'success', -- success, failed, partial
    issues TEXT[],
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 图表配置表
CREATE TABLE IF NOT EXISTS chart_configurations (
    id BIGSERIAL PRIMARY KEY,
    user_id VARCHAR(50), -- 可选：支持用户个性化配置
    chart_type VARCHAR(50) NOT NULL, -- kline, technical_analysis, etc.
    configuration JSONB NOT NULL,
    is_default BOOLEAN DEFAULT false,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 技术指标计算任务表
CREATE TABLE IF NOT EXISTS indicator_calculation_tasks (
    id BIGSERIAL PRIMARY KEY,
    stock_code VARCHAR(10) NOT NULL,
    period VARCHAR(10) NOT NULL,
    indicators TEXT[] NOT NULL, -- 要计算的指标列表
    status VARCHAR(20) NOT NULL DEFAULT 'pending', -- pending, processing, completed, failed
    progress INTEGER DEFAULT 0, -- 计算进度 0-100
    result_data JSONB,
    error_message TEXT,
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 创建索引以提高查询性能

-- K线数据表索引
CREATE INDEX IF NOT EXISTS idx_stock_kline_data_stock_period ON stock_kline_data(stock_code, period);
CREATE INDEX IF NOT EXISTS idx_stock_kline_data_trade_date ON stock_kline_data(trade_date);
CREATE INDEX IF NOT EXISTS idx_stock_kline_data_stock_date ON stock_kline_data(stock_code, trade_date);

-- 技术指标表索引
CREATE INDEX IF NOT EXISTS idx_technical_indicators_stock_period ON technical_indicators(stock_code, period);
CREATE INDEX IF NOT EXISTS idx_technical_indicators_indicator_name ON technical_indicators(indicator_name);
CREATE INDEX IF NOT EXISTS idx_technical_indicators_calculated_at ON technical_indicators(calculated_at);

-- 数据聚合日志表索引
CREATE INDEX IF NOT EXISTS idx_data_aggregation_log_stock ON data_aggregation_log(stock_code);
CREATE INDEX IF NOT EXISTS idx_data_aggregation_log_periods ON data_aggregation_log(source_period, target_period);
CREATE INDEX IF NOT EXISTS idx_data_aggregation_log_time ON data_aggregation_log(aggregation_time);

-- 图表配置表索引
CREATE INDEX IF NOT EXISTS idx_chart_configurations_user ON chart_configurations(user_id);
CREATE INDEX IF NOT EXISTS idx_chart_configurations_type ON chart_configurations(chart_type);
CREATE INDEX IF NOT EXISTS idx_chart_configurations_default ON chart_configurations(is_default);

-- 计算任务表索引
CREATE INDEX IF NOT EXISTS idx_indicator_tasks_stock ON indicator_calculation_tasks(stock_code);
CREATE INDEX IF NOT EXISTS idx_indicator_tasks_status ON indicator_calculation_tasks(status);
CREATE INDEX IF NOT EXISTS idx_indicator_tasks_created ON indicator_calculation_tasks(created_at);

-- 创建分区表（按年分区K线数据）
-- 注意：分区表需要在PostgreSQL 10+版本中创建

-- 创建2024年分区
CREATE TABLE IF NOT EXISTS stock_kline_data_2024 PARTITION OF stock_kline_data
    FOR VALUES FROM ('2024-01-01') TO ('2025-01-01');

-- 创建2025年分区
CREATE TABLE IF NOT EXISTS stock_kline_data_2025 PARTITION OF stock_kline_data
    FOR VALUES FROM ('2025-01-01') TO ('2026-01-01');

-- 创建2026年分区
CREATE TABLE IF NOT EXISTS stock_kline_data_2026 PARTITION OF stock_kline_data
    FOR VALUES FROM ('2026-01-01') TO ('2027-01-01');

-- 添加触发器自动更新时间戳
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- 为相关表添加更新时间触发器
CREATE TRIGGER update_stock_kline_data_updated_at 
    BEFORE UPDATE ON stock_kline_data 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_chart_configurations_updated_at 
    BEFORE UPDATE ON chart_configurations 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- 插入默认图表配置
INSERT INTO chart_configurations (chart_type, configuration, is_default) VALUES
('kline', '{
    "periods": ["daily", "weekly", "monthly", "quarterly", "yearly"],
    "indicators": ["MA5", "MA10", "MA20", "MA30", "MA60"],
    "volume": true,
    "crosshair": true,
    "zoom": true,
    "pan": true
}', true),
('technical_analysis', '{
    "main_chart": "kline",
    "sub_charts": ["volume", "macd", "rsi"],
    "indicators": ["MA", "MACD", "RSI", "KDJ", "BOLL"],
    "timeframe": "daily",
    "data_points": 100
}', true)
ON CONFLICT DO NOTHING;

-- 创建视图：股票K线数据汇总
CREATE OR REPLACE VIEW stock_kline_summary AS
SELECT 
    stock_code,
    period,
    COUNT(*) as data_count,
    MIN(trade_date) as earliest_date,
    MAX(trade_date) as latest_date,
    AVG(volume) as avg_volume,
    AVG(turnover) as avg_turnover,
    MAX(updated_at) as last_updated
FROM stock_kline_data
GROUP BY stock_code, period;

-- 创建视图：技术指标汇总
CREATE OR REPLACE VIEW technical_indicators_summary AS
SELECT 
    stock_code,
    period,
    indicator_name,
    COUNT(*) as calculation_count,
    MAX(calculated_at) as last_calculated,
    MIN(calculated_at) as first_calculated
FROM technical_indicators
GROUP BY stock_code, period, indicator_name;

-- 添加注释
COMMENT ON TABLE stock_kline_data IS '多周期K线数据表，存储日K、周K、月K、季K、年K数据';
COMMENT ON TABLE technical_indicators IS '技术指标数据表，存储各种技术指标计算结果';
COMMENT ON TABLE data_aggregation_log IS '数据聚合日志表，记录数据聚合过程和结果';
COMMENT ON TABLE chart_configurations IS '图表配置表，存储图表显示配置';
COMMENT ON TABLE indicator_calculation_tasks IS '技术指标计算任务表，管理指标计算任务';

COMMENT ON COLUMN stock_kline_data.period IS '数据周期：daily, weekly, monthly, quarterly, yearly';
COMMENT ON COLUMN technical_indicators.indicator_data IS '技术指标数据，JSON格式存储';
COMMENT ON COLUMN data_aggregation_log.quality_score IS '数据质量评分，0.00-1.00';
COMMENT ON COLUMN chart_configurations.configuration IS '图表配置，JSON格式存储';
COMMENT ON COLUMN indicator_calculation_tasks.progress IS '计算进度，0-100';

-- 创建数据清理函数
CREATE OR REPLACE FUNCTION cleanup_old_kline_data(days_to_keep INTEGER DEFAULT 365)
RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    DELETE FROM stock_kline_data 
    WHERE trade_date < CURRENT_DATE - INTERVAL '1 day' * days_to_keep;
    
    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

-- 创建数据清理函数（技术指标）
CREATE OR REPLACE FUNCTION cleanup_old_indicators(days_to_keep INTEGER DEFAULT 90)
RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    DELETE FROM technical_indicators 
    WHERE calculated_at < CURRENT_TIMESTAMP - INTERVAL '1 day' * days_to_keep;
    
    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

-- 创建数据统计函数
CREATE OR REPLACE FUNCTION get_kline_data_stats(stock_code_param VARCHAR(10))
RETURNS TABLE(
    period VARCHAR(10),
    data_count BIGINT,
    earliest_date DATE,
    latest_date DATE,
    avg_volume NUMERIC,
    avg_turnover NUMERIC
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        skd.period,
        COUNT(*) as data_count,
        MIN(skd.trade_date) as earliest_date,
        MAX(skd.trade_date) as latest_date,
        AVG(skd.volume) as avg_volume,
        AVG(skd.turnover) as avg_turnover
    FROM stock_kline_data skd
    WHERE skd.stock_code = stock_code_param
    GROUP BY skd.period
    ORDER BY skd.period;
END;
$$ LANGUAGE plpgsql;

-- 创建技术指标统计函数
CREATE OR REPLACE FUNCTION get_indicators_stats(stock_code_param VARCHAR(10))
RETURNS TABLE(
    period VARCHAR(10),
    indicator_name VARCHAR(50),
    calculation_count BIGINT,
    last_calculated TIMESTAMP WITH TIME ZONE
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        ti.period,
        ti.indicator_name,
        COUNT(*) as calculation_count,
        MAX(ti.calculated_at) as last_calculated
    FROM technical_indicators ti
    WHERE ti.stock_code = stock_code_param
    GROUP BY ti.period, ti.indicator_name
    ORDER BY ti.period, ti.indicator_name;
END;
$$ LANGUAGE plpgsql;
