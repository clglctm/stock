-- 添加性能优化索引
-- 创建时间: 2025-01-14
-- 目的: 移除缓存机制后，通过数据库索引优化查询性能

-- 为神奇排序相关表添加索引
-- ROC表索引
CREATE INDEX IF NOT EXISTS idx_roc_stock_code ON roc(stock_code);
CREATE INDEX IF NOT EXISTS idx_roc_value ON roc(roc_value DESC);
CREATE INDEX IF NOT EXISTS idx_roc_sequence ON roc(sequence_number);

-- ROE表索引
CREATE INDEX IF NOT EXISTS idx_roe_stock_code ON roe(stock_code);
CREATE INDEX IF NOT EXISTS idx_roe_value ON roe(roe_value DESC);
CREATE INDEX IF NOT EXISTS idx_roe_sequence ON roe(sequence_number);

-- MagicSort表索引
CREATE INDEX IF NOT EXISTS idx_magic_sort_stock_code ON magic_sort(stock_code);
CREATE INDEX IF NOT EXISTS idx_magic_sort_score ON magic_sort(magic_score);
CREATE INDEX IF NOT EXISTS idx_magic_sort_sequence ON magic_sort(sequence_number);

-- 财务数据表索引
CREATE INDEX IF NOT EXISTS idx_stock_data_detail_stock_code ON stockdatadetail(stock_code);
CREATE INDEX IF NOT EXISTS idx_stock_data_detail_market_cap ON stockdatadetail(market_cap);
CREATE INDEX IF NOT EXISTS idx_stock_data_detail_net_profit ON stockdatadetail(net_profit);

-- 复合索引用于排序查询
CREATE INDEX IF NOT EXISTS idx_roc_sort_query ON roc(sequence_number, stock_code);
CREATE INDEX IF NOT EXISTS idx_roe_sort_query ON roe(sequence_number, stock_code);
CREATE INDEX IF NOT EXISTS idx_magic_sort_query ON magic_sort(sequence_number, stock_code);

-- 为搜索功能添加索引
CREATE INDEX IF NOT EXISTS idx_roc_stock_name ON roc(stock_name);
CREATE INDEX IF NOT EXISTS idx_roe_stock_name ON roe(stock_name);
CREATE INDEX IF NOT EXISTS idx_magic_sort_stock_name ON magic_sort(stock_name);

-- 添加注释
COMMENT ON INDEX idx_roc_stock_code IS 'ROC表股票代码索引，用于快速查找';
COMMENT ON INDEX idx_roc_value IS 'ROC表数值索引，用于排序查询';
COMMENT ON INDEX idx_roe_stock_code IS 'ROE表股票代码索引，用于快速查找';
COMMENT ON INDEX idx_roe_value IS 'ROE表数值索引，用于排序查询';
COMMENT ON INDEX idx_magic_sort_stock_code IS 'MagicSort表股票代码索引，用于快速查找';
COMMENT ON INDEX idx_magic_sort_score IS 'MagicSort表得分索引，用于排序查询';
COMMENT ON INDEX idx_stock_data_detail_stock_code IS '财务数据表股票代码索引，用于快速查找';
