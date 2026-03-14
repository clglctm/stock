-- 创建 stock_data_detail 表
-- 用于记录每只股票的数据覆盖时间段，支持不连续时间段
-- 创建时间: 2025-01-21
-- 版本: v1.0

-- 股票数据时间段明细表
CREATE TABLE IF NOT EXISTS stock_data_detail (
    id BIGSERIAL PRIMARY KEY,
    stock_code VARCHAR(10) NOT NULL,
    period VARCHAR(10) NOT NULL DEFAULT 'daily',
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    record_count INTEGER DEFAULT 0,
    status VARCHAR(20) DEFAULT 'active',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT chk_date_range CHECK (end_date >= start_date),
    CONSTRAINT chk_status CHECK (status IN ('active', 'merged', 'verified'))
);

-- 复合索引：快速查询时间段
CREATE INDEX IF NOT EXISTS idx_stock_data_detail_lookup 
ON stock_data_detail(stock_code, period, start_date, end_date);

-- 单列索引：优化时间段查询
CREATE INDEX IF NOT EXISTS idx_stock_data_detail_code_period 
ON stock_data_detail(stock_code, period);

-- 状态索引：优化合并任务查询
CREATE INDEX IF NOT EXISTS idx_stock_data_detail_status 
ON stock_data_detail(status);

-- 表注释
COMMENT ON TABLE stock_data_detail IS '股票数据时间段明细表，记录每只股票的数据覆盖时间段，支持多个不连续时间段片段';
COMMENT ON COLUMN stock_data_detail.stock_code IS '股票代码';
COMMENT ON COLUMN stock_data_detail.period IS '数据周期：daily, weekly, monthly等';
COMMENT ON COLUMN stock_data_detail.start_date IS '时间段起始日期（包含）';
COMMENT ON COLUMN stock_data_detail.end_date IS '时间段结束日期（包含）';
COMMENT ON COLUMN stock_data_detail.record_count IS '该时间段内的记录数';
COMMENT ON COLUMN stock_data_detail.status IS '状态：active-活跃可合并, merged-已合并, verified-已验证完整';
COMMENT ON COLUMN stock_data_detail.created_at IS '创建时间';
COMMENT ON COLUMN stock_data_detail.updated_at IS '更新时间';

