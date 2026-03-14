-- 创建指数数据表
-- 创建时间: 2025-01-14
-- 版本: v1.0
-- 说明: 独立的指数数据表，用于存储上证指数、深证成指、沪深300、创业板指的K线数据

-- 创建market_data表
CREATE TABLE IF NOT EXISTS market_data (
    id BIGSERIAL PRIMARY KEY,
    index_code VARCHAR(10) NOT NULL,
    index_name VARCHAR(50) NOT NULL,
    trade_date DATE NOT NULL,
    open_price DECIMAL(10,3),
    close_price DECIMAL(10,3),
    high_price DECIMAL(10,3),
    low_price DECIMAL(10,3),
    volume BIGINT,
    turnover DECIMAL(15,2),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- 唯一约束，防止重复数据
    UNIQUE(index_code, trade_date)
);

-- 创建索引以提升查询性能
CREATE INDEX IF NOT EXISTS idx_market_data_index_code ON market_data(index_code);
CREATE INDEX IF NOT EXISTS idx_market_data_trade_date ON market_data(trade_date);
CREATE INDEX IF NOT EXISTS idx_market_data_index_date ON market_data(index_code, trade_date);

-- 添加表注释
COMMENT ON TABLE market_data IS '指数数据表，存储上证指数、深证成指、沪深300、创业板指的K线数据';
COMMENT ON COLUMN market_data.index_code IS '指数代码';
COMMENT ON COLUMN market_data.index_name IS '指数名称';
COMMENT ON COLUMN market_data.trade_date IS '交易日期';
COMMENT ON COLUMN market_data.open_price IS '开盘价';
COMMENT ON COLUMN market_data.close_price IS '收盘价';
COMMENT ON COLUMN market_data.high_price IS '最高价';
COMMENT ON COLUMN market_data.low_price IS '最低价';
COMMENT ON COLUMN market_data.volume IS '成交量';
COMMENT ON COLUMN market_data.turnover IS '成交额';

-- 插入迁移记录
INSERT INTO migration_log (version, description) 
VALUES ('20_create_market_data_table', '创建指数数据表')
ON CONFLICT (version) DO NOTHING;
