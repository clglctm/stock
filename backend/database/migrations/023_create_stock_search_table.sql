-- 创建stock_search表（股票查询模块数据表）
-- 版本：v1.0
-- 创建时间：2025-10-11
-- 说明：存储用户查询的股票19项核心数据

CREATE TABLE IF NOT EXISTS stock_search (
    id SERIAL PRIMARY KEY,
    stock_code VARCHAR(10) NOT NULL UNIQUE,
    stock_name VARCHAR(100) NOT NULL,
    
    -- 交易数据 (4项)
    closing_price DECIMAL(10, 3) DEFAULT 0,
    highest_price DECIMAL(10, 3) DEFAULT 0,
    lowest_price DECIMAL(10, 3) DEFAULT 0,
    trading_volume BIGINT DEFAULT 0,
    
    -- 基础财务数据 (3项)
    market_cap DECIMAL(20, 2) DEFAULT 0,
    net_profit DECIMAL(20, 2) DEFAULT 0,
    fixed_assets DECIMAL(20, 2) DEFAULT 0,
    
    -- 流动资产 (4项)
    accounts_receivable DECIMAL(20, 2) DEFAULT 0,
    other_receivables DECIMAL(20, 2) DEFAULT 0,
    prepaid_expenses DECIMAL(20, 2) DEFAULT 0,
    inventory DECIMAL(20, 2) DEFAULT 0,
    
    -- 流动负债 (3项)
    current_liabilities DECIMAL(20, 2) DEFAULT 0,
    short_term_debt DECIMAL(20, 2) DEFAULT 0,
    non_current_liabilities DECIMAL(20, 2) DEFAULT 0,
    
    -- 长期负债 (3项)
    notes_payable DECIMAL(20, 2) DEFAULT 0,
    long_term_debt DECIMAL(20, 2) DEFAULT 0,
    bonds_payable DECIMAL(20, 2) DEFAULT 0,
    
    -- 现金资产 (2项)
    cash_and_equivalents DECIMAL(20, 2) DEFAULT 0,
    trading_securities DECIMAL(20, 2) DEFAULT 0,
    
    -- 时间戳
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_stock_search_code ON stock_search(stock_code);
CREATE INDEX IF NOT EXISTS idx_stock_search_updated_at ON stock_search(updated_at);

-- 添加注释
COMMENT ON TABLE stock_search IS '股票查询模块数据表 - 存储19项核心财务数据';
COMMENT ON COLUMN stock_search.stock_code IS '股票代码（唯一）';
COMMENT ON COLUMN stock_search.stock_name IS '股票名称';
COMMENT ON COLUMN stock_search.closing_price IS '收盘价（元）';
COMMENT ON COLUMN stock_search.highest_price IS '最高价（元）';
COMMENT ON COLUMN stock_search.lowest_price IS '最低价（元）';
COMMENT ON COLUMN stock_search.trading_volume IS '成交量（手）';
COMMENT ON COLUMN stock_search.market_cap IS '股票总市值（元）';
COMMENT ON COLUMN stock_search.net_profit IS '净利润（元）';
COMMENT ON COLUMN stock_search.fixed_assets IS '固定资产（元）';
COMMENT ON COLUMN stock_search.accounts_receivable IS '应收账款（元）';
COMMENT ON COLUMN stock_search.other_receivables IS '其他应收款（元）';
COMMENT ON COLUMN stock_search.prepaid_expenses IS '预付账款（元）';
COMMENT ON COLUMN stock_search.inventory IS '存货（元）';
COMMENT ON COLUMN stock_search.current_liabilities IS '流动负债（元）';
COMMENT ON COLUMN stock_search.short_term_debt IS '短期借债（元）';
COMMENT ON COLUMN stock_search.non_current_liabilities IS '一年内到期非流动负债（元）';
COMMENT ON COLUMN stock_search.notes_payable IS '应付票据（元）';
COMMENT ON COLUMN stock_search.long_term_debt IS '长期借款（元）';
COMMENT ON COLUMN stock_search.bonds_payable IS '应付债券（元）';
COMMENT ON COLUMN stock_search.cash_and_equivalents IS '货币资金（元）';
COMMENT ON COLUMN stock_search.trading_securities IS '交易性金融资产（元）';

