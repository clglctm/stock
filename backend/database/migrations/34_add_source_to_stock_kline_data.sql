-- 添加 stock_kline_data.source 字段（对分区父表执行，PostgreSQL 会自动向所有分区传播该列）
ALTER TABLE IF EXISTS stock_kline_data
    ADD COLUMN IF NOT EXISTS source VARCHAR(32);

COMMENT ON COLUMN stock_kline_data.source IS '数据来源，如 akshare、eastmoney、sina 等';

