-- 迁移: 为ai_stocks表添加缓存字段
-- 版本: 42
-- 日期: 2025-01-15
-- 描述: 添加analysis_metadata和cached_stock_codes字段，用于支持增量更新和缓存机制

-- 添加缓存相关字段
ALTER TABLE ai_stocks 
ADD COLUMN IF NOT EXISTS analysis_metadata TEXT NULL,
ADD COLUMN IF NOT EXISTS cached_stock_codes TEXT NULL;

-- 添加注释
COMMENT ON COLUMN ai_stocks.analysis_metadata IS '分析元数据（JSON格式，存储股票列表等）';
COMMENT ON COLUMN ai_stocks.cached_stock_codes IS '缓存的股票代码列表（逗号分隔）';

