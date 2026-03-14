-- 创建交易数据缓存表
-- 用于存储历史交易数据，作为AkShare API的备用数据源

CREATE TABLE trading_data_cache (
    id SERIAL PRIMARY KEY,
    stock_code VARCHAR(10) NOT NULL,
    date DATE NOT NULL,
    closing_price DECIMAL(10,3),
    highest_price DECIMAL(10,3),
    lowest_price DECIMAL(10,3),
    trading_volume BIGINT,
    opening_price DECIMAL(10,3),
    data_source VARCHAR(50) DEFAULT 'akshare',
    confidence_score DECIMAL(3,2) DEFAULT 1.0,
    is_valid VARCHAR(10) DEFAULT 'true',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 创建索引
CREATE INDEX idx_trading_cache_stock_code ON trading_data_cache(stock_code);
CREATE INDEX idx_trading_cache_date ON trading_data_cache(date);
CREATE INDEX idx_trading_cache_stock_date ON trading_data_cache(stock_code, date);
CREATE INDEX idx_trading_cache_date_source ON trading_data_cache(date, data_source);

-- 添加注释
COMMENT ON TABLE trading_data_cache IS '交易数据缓存表';
COMMENT ON COLUMN trading_data_cache.stock_code IS '股票代码';
COMMENT ON COLUMN trading_data_cache.date IS '交易日期';
COMMENT ON COLUMN trading_data_cache.closing_price IS '收盘价（元）';
COMMENT ON COLUMN trading_data_cache.highest_price IS '最高价（元）';
COMMENT ON COLUMN trading_data_cache.lowest_price IS '最低价（元）';
COMMENT ON COLUMN trading_data_cache.trading_volume IS '成交量（手）';
COMMENT ON COLUMN trading_data_cache.opening_price IS '开盘价（元）';
COMMENT ON COLUMN trading_data_cache.data_source IS '数据来源';
COMMENT ON COLUMN trading_data_cache.confidence_score IS '数据置信度 (0-1)';
COMMENT ON COLUMN trading_data_cache.is_valid IS '数据是否有效';
COMMENT ON COLUMN trading_data_cache.created_at IS '创建时间';
COMMENT ON COLUMN trading_data_cache.updated_at IS '更新时间';
