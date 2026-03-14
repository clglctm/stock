-- 添加早期历史年份分区
-- 创建时间: 2025-01-27
-- 版本: v1.0
-- 说明: 为stock_kline_data表添加1998-1999年的历史分区，解决早期数据保存问题

-- 创建1998年分区
CREATE TABLE IF NOT EXISTS stock_kline_data_1998 PARTITION OF stock_kline_data
    FOR VALUES FROM ('1998-01-01') TO ('1999-01-01');

-- 创建1999年分区
CREATE TABLE IF NOT EXISTS stock_kline_data_1999 PARTITION OF stock_kline_data
    FOR VALUES FROM ('1999-01-01') TO ('2000-01-01');

-- 添加注释
COMMENT ON TABLE stock_kline_data_1998 IS '1998年K线数据分区';
COMMENT ON TABLE stock_kline_data_1999 IS '1999年K线数据分区';

-- 创建索引以提升查询性能
CREATE INDEX IF NOT EXISTS idx_stock_kline_data_1998_stock_date ON stock_kline_data_1998(stock_code, trade_date);
CREATE INDEX IF NOT EXISTS idx_stock_kline_data_1999_stock_date ON stock_kline_data_1999(stock_code, trade_date);
