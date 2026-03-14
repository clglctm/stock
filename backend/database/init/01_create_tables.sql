-- 股票智能分析系统数据库表结构
-- 创建时间: 2025-01-14
-- 版本: v1.0

-- 创建数据库扩展
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_stat_statements";

-- PostgreSQL 17 新特性：创建JSONB索引以提升查询性能
CREATE INDEX IF NOT EXISTS idx_technical_analysis_indicators_gin ON technical_analysis USING GIN (indicators);
CREATE INDEX IF NOT EXISTS idx_ai_analysis_request_data_gin ON ai_analysis USING GIN (request_data);
CREATE INDEX IF NOT EXISTS idx_ai_analysis_result_gin ON ai_analysis USING GIN (analysis_result);
CREATE INDEX IF NOT EXISTS idx_cache_data_value_gin ON cache_data USING GIN (cache_value);

-- 股票基础信息表
CREATE TABLE IF NOT EXISTS stocks (
    id SERIAL PRIMARY KEY,
    code VARCHAR(10) UNIQUE NOT NULL,
    name VARCHAR(100) NOT NULL,
    market VARCHAR(10) NOT NULL DEFAULT 'SH',
    industry VARCHAR(50),
    sector VARCHAR(50),
    listing_date DATE,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 股票历史数据表（分区表）
CREATE TABLE IF NOT EXISTS stock_data (
    id BIGSERIAL PRIMARY KEY,
    stock_id INTEGER REFERENCES stocks(id) ON DELETE CASCADE,
    trade_date DATE NOT NULL,
    open_price DECIMAL(10,3),
    close_price DECIMAL(10,3),
    high_price DECIMAL(10,3),
    low_price DECIMAL(10,3),
    volume BIGINT,
    turnover DECIMAL(15,2),
    change_amount DECIMAL(10,3),
    change_percent DECIMAL(8,4),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(stock_id, trade_date)
) PARTITION BY RANGE (trade_date);

-- 创建股票数据分区（按年分区）
CREATE TABLE IF NOT EXISTS stock_data_2023 PARTITION OF stock_data
    FOR VALUES FROM ('2023-01-01') TO ('2024-01-01');
CREATE TABLE IF NOT EXISTS stock_data_2024 PARTITION OF stock_data
    FOR VALUES FROM ('2024-01-01') TO ('2025-01-01');
CREATE TABLE IF NOT EXISTS stock_data_2025 PARTITION OF stock_data
    FOR VALUES FROM ('2025-01-01') TO ('2026-01-01');

-- 技术分析记录表
CREATE TABLE IF NOT EXISTS technical_analysis (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    stock_id INTEGER REFERENCES stocks(id) ON DELETE CASCADE,
    analysis_date DATE NOT NULL DEFAULT CURRENT_DATE,
    indicators JSONB NOT NULL,
    ma5 DECIMAL(10,3),
    ma10 DECIMAL(10,3),
    ma20 DECIMAL(10,3),
    rsi DECIMAL(8,4),
    macd DECIMAL(10,6),
    signal_line DECIMAL(10,6),
    histogram DECIMAL(10,6),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- AI分析记录表
CREATE TABLE IF NOT EXISTS ai_analysis (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    stock_id INTEGER REFERENCES stocks(id) ON DELETE CASCADE,
    analysis_type VARCHAR(50) NOT NULL,
    model_used VARCHAR(50) NOT NULL,
    request_data JSONB,
    analysis_result JSONB NOT NULL,
    confidence_score DECIMAL(5,4),
    recommendation VARCHAR(20),
    risk_level VARCHAR(20),
    sentiment_score DECIMAL(5,4),
    execution_time INTEGER, -- 毫秒
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 用户反馈表
CREATE TABLE IF NOT EXISTS user_feedback (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    analysis_id UUID REFERENCES ai_analysis(id) ON DELETE CASCADE,
    feedback_type VARCHAR(20) NOT NULL CHECK (feedback_type IN ('helpful', 'not_helpful', 'incorrect')),
    rating INTEGER CHECK (rating >= 1 AND rating <= 5),
    comment TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 系统缓存表
CREATE TABLE IF NOT EXISTS system_cache (
    cache_key VARCHAR(255) PRIMARY KEY,
    cache_value JSONB NOT NULL,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 简化的数据源配置表
CREATE TABLE IF NOT EXISTS data_source_configs (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL,
    enabled BOOLEAN DEFAULT TRUE,
    is_default BOOLEAN DEFAULT FALSE,
    config JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 简化的数据源状态表
CREATE TABLE IF NOT EXISTS data_source_status (
    id SERIAL PRIMARY KEY,
    source_name VARCHAR(100) NOT NULL,
    status VARCHAR(20) DEFAULT 'unknown',
    last_check TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    response_time DECIMAL(10, 3),
    error_count INTEGER DEFAULT 0,
    success_count INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 简化的数据源请求历史表
CREATE TABLE IF NOT EXISTS data_source_requests (
    id SERIAL PRIMARY KEY,
    source_name VARCHAR(100) NOT NULL,
    symbol VARCHAR(20),
    success BOOLEAN NOT NULL,
    response_time DECIMAL(10, 3),
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_stocks_code ON stocks(code);
CREATE INDEX IF NOT EXISTS idx_stocks_market ON stocks(market);
CREATE INDEX IF NOT EXISTS idx_stocks_industry ON stocks(industry);

CREATE INDEX IF NOT EXISTS idx_stock_data_stock_id ON stock_data(stock_id);
CREATE INDEX IF NOT EXISTS idx_stock_data_trade_date ON stock_data(trade_date);
CREATE INDEX IF NOT EXISTS idx_stock_data_stock_date ON stock_data(stock_id, trade_date);

CREATE INDEX IF NOT EXISTS idx_technical_analysis_stock_id ON technical_analysis(stock_id);
CREATE INDEX IF NOT EXISTS idx_technical_analysis_date ON technical_analysis(analysis_date);

CREATE INDEX IF NOT EXISTS idx_ai_analysis_stock_id ON ai_analysis(stock_id);
CREATE INDEX IF NOT EXISTS idx_ai_analysis_type ON ai_analysis(analysis_type);
CREATE INDEX IF NOT EXISTS idx_ai_analysis_created ON ai_analysis(created_at);
CREATE INDEX IF NOT EXISTS idx_ai_analysis_model ON ai_analysis(model_used);

CREATE INDEX IF NOT EXISTS idx_user_feedback_analysis ON user_feedback(analysis_id);
CREATE INDEX IF NOT EXISTS idx_user_feedback_type ON user_feedback(feedback_type);

CREATE INDEX IF NOT EXISTS idx_system_cache_expires ON system_cache(expires_at);

-- 数据源相关索引
CREATE INDEX IF NOT EXISTS idx_data_source_configs_name ON data_source_configs(name);
CREATE INDEX IF NOT EXISTS idx_data_source_configs_enabled ON data_source_configs(enabled);

CREATE INDEX IF NOT EXISTS idx_data_source_status_source_name ON data_source_status(source_name);
CREATE INDEX IF NOT EXISTS idx_data_source_status_status ON data_source_status(status);
CREATE INDEX IF NOT EXISTS idx_data_source_status_last_check ON data_source_status(last_check);

CREATE INDEX IF NOT EXISTS idx_data_source_requests_source_name ON data_source_requests(source_name);
CREATE INDEX IF NOT EXISTS idx_data_source_requests_symbol ON data_source_requests(symbol);
CREATE INDEX IF NOT EXISTS idx_data_source_requests_created_at ON data_source_requests(created_at);

-- 创建更新时间触发器函数
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- 为stocks表添加更新时间触发器
CREATE TRIGGER update_stocks_updated_at 
    BEFORE UPDATE ON stocks 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

-- 为数据源配置表添加更新时间触发器
CREATE TRIGGER update_data_source_configs_updated_at 
    BEFORE UPDATE ON data_source_configs 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

-- 为数据源状态表添加更新时间触发器
CREATE TRIGGER update_data_source_status_updated_at 
    BEFORE UPDATE ON data_source_status 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

-- 清理过期缓存的函数
CREATE OR REPLACE FUNCTION clean_expired_cache()
RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    DELETE FROM system_cache WHERE expires_at < CURRENT_TIMESTAMP;
    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

-- 插入一些初始股票数据
INSERT INTO stocks (code, name, market, industry) VALUES 
('600519', '贵州茅台', 'SH', '白酒'),
('000001', '平安银行', 'SZ', '银行'),
('600036', '招商银行', 'SH', '银行'),
('000002', '万科A', 'SZ', '房地产'),
('600000', '浦发银行', 'SH', '银行'),
('000858', '五粮液', 'SZ', '白酒'),
('002415', '海康威视', 'SZ', '电子设备'),
('600276', '恒瑞医药', 'SH', '医药生物'),
('300059', '东方财富', 'SZ', '金融服务'),
('002594', '比亚迪', 'SZ', '汽车')
ON CONFLICT (code) DO NOTHING;

-- 插入初始数据源配置
INSERT INTO data_source_configs (name, enabled, is_default, config) VALUES
('alpha_vantage', true, true, '{"api_key": "", "endpoint": "https://www.alphavantage.co/query", "timeout": 30, "rate_limit": 5, "retry_count": 3, "daily_limit": 500}'),
('akshare', true, false, '{"timeout": 30, "retry_count": 3, "daily_limit": 1000}')
ON CONFLICT (name) DO UPDATE SET
    enabled = EXCLUDED.enabled,
    is_default = EXCLUDED.is_default,
    config = EXCLUDED.config,
    updated_at = CURRENT_TIMESTAMP;

-- 插入初始数据源状态
INSERT INTO data_source_status (source_name, status, error_count, success_count) VALUES
('alpha_vantage', 'healthy', 0, 0),
('akshare', 'healthy', 0, 0)
ON CONFLICT (source_name) DO NOTHING;

-- 创建视图：最新股票数据
CREATE OR REPLACE VIEW latest_stock_data AS
SELECT DISTINCT ON (sd.stock_id) 
    s.code,
    s.name,
    s.market,
    s.industry,
    sd.trade_date,
    sd.close_price,
    sd.change_amount,
    sd.change_percent,
    sd.volume,
    sd.turnover
FROM stocks s
LEFT JOIN stock_data sd ON s.id = sd.stock_id
ORDER BY sd.stock_id, sd.trade_date DESC;

-- 创建视图：股票统计信息
CREATE OR REPLACE VIEW stock_statistics AS
SELECT 
    s.code,
    s.name,
    COUNT(sd.id) as data_points,
    MIN(sd.trade_date) as earliest_date,
    MAX(sd.trade_date) as latest_date,
    COUNT(ta.id) as technical_analysis_count,
    COUNT(ai.id) as ai_analysis_count
FROM stocks s
LEFT JOIN stock_data sd ON s.id = sd.stock_id
LEFT JOIN technical_analysis ta ON s.id = ta.stock_id
LEFT JOIN ai_analysis ai ON s.id = ai.stock_id
GROUP BY s.id, s.code, s.name;

COMMENT ON TABLE stocks IS '股票基础信息表';
COMMENT ON TABLE stock_data IS '股票历史交易数据表（按日期分区）';
COMMENT ON TABLE technical_analysis IS '技术分析结果表';
COMMENT ON TABLE ai_analysis IS 'AI分析结果表';
COMMENT ON TABLE user_feedback IS '用户反馈表';
COMMENT ON TABLE system_cache IS '系统缓存表';
COMMENT ON TABLE data_source_configs IS '简化的数据源配置表';
COMMENT ON TABLE data_source_status IS '简化的数据源状态表';
COMMENT ON TABLE data_source_requests IS '简化的数据源请求历史表';