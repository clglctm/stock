-- ============================================================================
-- 每月涨跌概率统计表 (MONTH_ZDTJ)
-- 版本: v1.0
-- 创建时间: 2025-01-29
-- 描述: 存储每月（1月到12月）的上涨概率和下跌概率统计
-- ============================================================================

-- 创建month_zdtj表
CREATE TABLE IF NOT EXISTS month_zdtj (
    id BIGSERIAL PRIMARY KEY,
    
    -- 月份：1=1月，2=2月，3=3月，4=4月，5=5月，6=6月，7=7月，8=8月，9=9月，10=10月，11=11月，12=12月
    month INTEGER NOT NULL UNIQUE,
    
    -- 概率字段（小数形式，如0.523表示52.3%）
    up_probability DECIMAL(5, 3) NOT NULL DEFAULT 0.000,
    down_probability DECIMAL(5, 3) NOT NULL DEFAULT 0.000,
    
    -- 统计信息字段
    total_trading_days INTEGER NOT NULL DEFAULT 0,
    up_days INTEGER NOT NULL DEFAULT 0,
    down_days INTEGER NOT NULL DEFAULT 0,
    total_stocks INTEGER NOT NULL DEFAULT 0,
    
    -- 时间戳
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- 约束：确保月份在1-12之间，概率在0-1之间
    CONSTRAINT chk_month_range CHECK (month >= 1 AND month <= 12),
    CONSTRAINT chk_up_probability_range CHECK (up_probability >= 0 AND up_probability <= 1),
    CONSTRAINT chk_down_probability_range CHECK (down_probability >= 0 AND down_probability <= 1),
    CONSTRAINT chk_total_trading_days CHECK (total_trading_days >= 0),
    CONSTRAINT chk_up_days CHECK (up_days >= 0),
    CONSTRAINT chk_down_days CHECK (down_days >= 0),
    CONSTRAINT chk_total_stocks CHECK (total_stocks >= 0)
);

-- 创建索引以优化查询性能
CREATE INDEX IF NOT EXISTS idx_month_zdtj_month ON month_zdtj(month);

-- 添加表注释
COMMENT ON TABLE month_zdtj IS '每月涨跌概率统计表 - 存储1月到12月的上涨概率和下跌概率';
COMMENT ON COLUMN month_zdtj.id IS '自动生成的唯一序号';
COMMENT ON COLUMN month_zdtj.month IS '月份：1=1月，2=2月，3=3月，4=4月，5=5月，6=6月，7=7月，8=8月，9=9月，10=10月，11=11月，12=12月';
COMMENT ON COLUMN month_zdtj.up_probability IS '上涨概率（存储为小数，如0.523表示52.3%）';
COMMENT ON COLUMN month_zdtj.down_probability IS '下跌概率（存储为小数，如0.523表示52.3%）';
COMMENT ON COLUMN month_zdtj.total_trading_days IS '总交易天数';
COMMENT ON COLUMN month_zdtj.up_days IS '上涨天数';
COMMENT ON COLUMN month_zdtj.down_days IS '下跌天数';
COMMENT ON COLUMN month_zdtj.total_stocks IS '参与统计的股票数量';
COMMENT ON COLUMN month_zdtj.created_at IS '创建时间';
COMMENT ON COLUMN month_zdtj.updated_at IS '更新时间';

-- 创建更新时间触发器函数（如果不存在）
CREATE OR REPLACE FUNCTION update_month_zdtj_timestamp()
RETURNS TRIGGER AS $body$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$body$ LANGUAGE plpgsql;

-- 为表添加更新时间触发器（如果不存在）
DROP TRIGGER IF EXISTS trigger_update_month_zdtj_timestamp ON month_zdtj;

CREATE TRIGGER trigger_update_month_zdtj_timestamp
BEFORE UPDATE ON month_zdtj
FOR EACH ROW
EXECUTE FUNCTION update_month_zdtj_timestamp();

-- 初始化12条记录（1月到12月，概率为0）
INSERT INTO month_zdtj (month, up_probability, down_probability, total_trading_days, up_days, down_days, total_stocks)
VALUES 
    (1, 0.000, 0.000, 0, 0, 0, 0),
    (2, 0.000, 0.000, 0, 0, 0, 0),
    (3, 0.000, 0.000, 0, 0, 0, 0),
    (4, 0.000, 0.000, 0, 0, 0, 0),
    (5, 0.000, 0.000, 0, 0, 0, 0),
    (6, 0.000, 0.000, 0, 0, 0, 0),
    (7, 0.000, 0.000, 0, 0, 0, 0),
    (8, 0.000, 0.000, 0, 0, 0, 0),
    (9, 0.000, 0.000, 0, 0, 0, 0),
    (10, 0.000, 0.000, 0, 0, 0, 0),
    (11, 0.000, 0.000, 0, 0, 0, 0),
    (12, 0.000, 0.000, 0, 0, 0, 0)
ON CONFLICT (month) DO NOTHING;

-- 插入迁移记录
INSERT INTO migration_log (version, description) 
VALUES ('63_create_month_zdtj_table', '创建每月涨跌概率统计表')
ON CONFLICT (version) DO NOTHING;

-- 完成
SELECT 
    'Month ZDTJ Table Created Successfully!' as status,
    COUNT(*) as initial_records
FROM month_zdtj;
