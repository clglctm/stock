-- 扩展AI报告表stock_code字段长度
-- 创建时间: 2025-10-15
-- 版本: v1.0
-- 说明: 将stock_code字段从VARCHAR(10)扩展到VARCHAR(50)，以支持较长的行业ID（如consumer_electronics）

-- 扩展stock_code字段长度
ALTER TABLE ai_report ALTER COLUMN stock_code TYPE VARCHAR(50);

-- 添加注释说明
COMMENT ON COLUMN ai_report.stock_code IS '股票代码或行业ID，如000001或technology，最长50字符';

