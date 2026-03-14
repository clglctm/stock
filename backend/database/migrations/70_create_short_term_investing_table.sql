-- 短线技术选股结果表
-- 创建时间: 2026-01-26
-- 说明: 存储通过短线技术选出的股票，支持多种短线技术策略

CREATE TABLE IF NOT EXISTS short_term_investing (
    id BIGSERIAL PRIMARY KEY,
    stock_code VARCHAR(10) NOT NULL,
    stock_name VARCHAR(100) NOT NULL,
    current_price DECIMAL(12, 4) NOT NULL,
    short_term_technique VARCHAR(50) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL
);

-- 创建索引以优化查询性能
CREATE INDEX IF NOT EXISTS idx_short_term_investing_stock_code
    ON short_term_investing(stock_code);

CREATE INDEX IF NOT EXISTS idx_short_term_investing_technique
    ON short_term_investing(short_term_technique);

CREATE INDEX IF NOT EXISTS idx_short_term_investing_created_at
    ON short_term_investing(created_at DESC);

-- 创建复合索引用于快速查询特定技术策略在特定日期的选股结果
CREATE INDEX IF NOT EXISTS idx_short_term_investing_technique_created_at
    ON short_term_investing(short_term_technique, created_at DESC);

-- 表注释
COMMENT ON TABLE short_term_investing IS '短线技术选股结果表';
COMMENT ON COLUMN short_term_investing.stock_code IS '股票代码';
COMMENT ON COLUMN short_term_investing.stock_name IS '股票名称';
COMMENT ON COLUMN short_term_investing.current_price IS '当前价格';
COMMENT ON COLUMN short_term_investing.short_term_technique IS '短线技术名称（如：巨力飞天）';
COMMENT ON COLUMN short_term_investing.created_at IS '创建时间';

-- 插入迁移记录
INSERT INTO migration_log (version, description) 
VALUES ('70_create_short_term_investing_table', '创建短线技术选股结果表')
ON CONFLICT (version) DO NOTHING;
