-- 创建今日股票表
-- ================================
-- 用于存储今日股票分析结果，包含涨跌方向和九转信号
-- 作者: 股票分析大师团队
-- 版本: v1.0
-- 创建时间: 2026-03-03

CREATE TABLE IF NOT EXISTS today_stocks (
    id SERIAL PRIMARY KEY,
    stock_code VARCHAR(10) NOT NULL,
    stock_name VARCHAR(100) NOT NULL,
    direction VARCHAR(10) NOT NULL,
    nine_turn_signal INTEGER,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,

    -- 约束条件
    CONSTRAINT direction_check CHECK (direction IN ('上涨', '下跌', '持有')),
    CONSTRAINT nine_turn_signal_check CHECK (nine_turn_signal >= 1 AND nine_turn_signal <= 9)
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_today_stocks_stock_code ON today_stocks(stock_code);
CREATE INDEX IF NOT EXISTS idx_today_stocks_direction ON today_stocks(direction);
CREATE INDEX IF NOT EXISTS idx_today_stocks_created_at ON today_stocks(created_at DESC);

-- 添加注释
COMMENT ON TABLE today_stocks IS '今日股票表';
COMMENT ON COLUMN today_stocks.stock_code IS '股票代码';
COMMENT ON COLUMN today_stocks.stock_name IS '股票名称';
COMMENT ON COLUMN today_stocks.direction IS '涨跌方向：上涨、下跌、持有';
COMMENT ON COLUMN today_stocks.nine_turn_signal IS '九转信号（1-9）';
COMMENT ON COLUMN today_stocks.created_at IS '创建时间';
