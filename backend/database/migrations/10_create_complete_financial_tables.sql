-- 完整的财务数据表结构创建脚本
-- 创建时间: 2025-01-14
-- 版本: v2.0
-- 说明: 创建与SQLAlchemy模型完全匹配的数据库表结构

-- 股票财务数据详情表 - 存储19项核心财务指标
CREATE TABLE IF NOT EXISTS stockdatadetail (
    id SERIAL PRIMARY KEY,
    stock_code VARCHAR(10) UNIQUE NOT NULL,
    stock_name VARCHAR(100) NOT NULL,
    
    -- 基础财务数据
    market_cap DECIMAL(20,2),           -- 股票总市值
    net_profit DECIMAL(20,2),           -- 净利润
    net_assets DECIMAL(20,2),           -- 净资产
    revenue DECIMAL(20,2),              -- 营业收入
    operating_cost DECIMAL(20,2),       -- 营业成本
    operating_cash_flow DECIMAL(20,2),  -- 经营现金流
    goodwill DECIMAL(20,2),             -- 商誉
    eps DECIMAL(10,4),                  -- 每股收益
    bps DECIMAL(10,4),                  -- 每股净资产
    roe DECIMAL(8,4),                   -- 净资产收益率
    roa DECIMAL(8,4),                   -- 总资产报酬率
    gross_margin DECIMAL(8,4),          -- 毛利率
    net_margin DECIMAL(8,4),            -- 净利率
    debt_ratio DECIMAL(8,4),            -- 资产负债率
    fixed_assets DECIMAL(20,2),         -- 固定资产
    
    -- 流动资产
    accounts_receivable DECIMAL(20,2),  -- 应收账款
    other_receivables DECIMAL(20,2),    -- 其他应收款
    prepaid_expenses DECIMAL(20,2),     -- 预付账款
    inventory DECIMAL(20,2),            -- 存货
    
    -- 流动负债
    current_liabilities DECIMAL(20,2),  -- 流动负债
    short_term_debt DECIMAL(20,2),      -- 短期借债
    non_current_liabilities DECIMAL(20,2), -- 一年内到期的非流动负债
    
    -- 长期负债
    notes_payable DECIMAL(20,2),       -- 应付票据
    long_term_debt DECIMAL(20,2),      -- 长期借款
    bonds_payable DECIMAL(20,2),       -- 应付债券
    
    -- 现金资产
    cash_and_equivalents DECIMAL(20,2), -- 货币资金
    trading_securities DECIMAL(20,2),  -- 交易性金融资产
    
    -- 交易数据
    closing_price DECIMAL(10,3),       -- 当天收盘价
    highest_price DECIMAL(10,3),       -- 当天最高价
    lowest_price DECIMAL(10,3),        -- 当天最低价
    trading_volume BIGINT,             -- 当天成交量
    
    -- 数据质量信息
    data_source VARCHAR(50),           -- 数据源
    data_quality_score DECIMAL(3,2),   -- 数据质量评分 (0.00-1.00)
    data_freshness TIMESTAMP,          -- 数据新鲜度
    
    -- A股特定字段
    data_source_primary VARCHAR(50),   -- 主要数据源
    data_source_backup VARCHAR(50),    -- 备用数据源
    data_fusion_method VARCHAR(50),   -- 数据融合方法
    data_confidence_score DECIMAL(3,2), -- 数据置信度评分 (0.00-1.00)
    last_data_update TIMESTAMP,        -- 最后数据更新时间
    fusion_sources VARCHAR(500),       -- 融合数据源列表(JSON格式)
    
    -- 增强数据源跟踪字段
    primary_data_source VARCHAR(50),   -- 主要数据源
    backup_data_sources VARCHAR(1000), -- 备用数据源列表(JSON格式)
    fusion_method VARCHAR(50),         -- 数据融合方法
    fusion_confidence DECIMAL(3,2),   -- 融合置信度评分 (0.00-1.00)
    contributing_sources VARCHAR(1000), -- 贡献数据源列表(JSON格式)
    quality_assessment VARCHAR(2000),  -- 质量评估详情(JSON格式)
    fusion_statistics VARCHAR(2000),   -- 融合统计信息(JSON格式)
    last_fusion_time TIMESTAMP,        -- 最后融合时间
    data_source_weights VARCHAR(1000), -- 数据源权重配置(JSON格式)
    
    -- 时间戳字段
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 财务数据源状态监控表
CREATE TABLE IF NOT EXISTS financial_data_sources (
    id SERIAL PRIMARY KEY,
    source_name VARCHAR(50) UNIQUE NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    success_rate DECIMAL(5,2),         -- 成功率 (0.00-100.00)
    avg_response_time DECIMAL(10,3),   -- 平均响应时间 (毫秒)
    last_success_at TIMESTAMP,
    last_error_at TIMESTAMP,
    error_count INTEGER DEFAULT 0,
    success_count INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- ROC表（有形资本回报率排序）
CREATE TABLE IF NOT EXISTS ROC (
    id SERIAL PRIMARY KEY,
    sequence_number INTEGER NOT NULL,   -- 序号（动态排序）
    stock_code VARCHAR(10) NOT NULL,
    stock_name VARCHAR(100) NOT NULL,
    roc_value DECIMAL(10,2) NOT NULL, -- 有形资本回报率
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- ROE表（企业收益率排序）
CREATE TABLE IF NOT EXISTS ROE (
    id SERIAL PRIMARY KEY,
    sequence_number INTEGER NOT NULL,   -- 序号（动态排序）
    stock_code VARCHAR(10) NOT NULL,
    stock_name VARCHAR(100) NOT NULL,
    roe_value DECIMAL(10,2) NOT NULL,  -- 企业收益率
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- MagicSort表（神奇得分综合排序）
CREATE TABLE IF NOT EXISTS MagicSort (
    id SERIAL PRIMARY KEY,
    sequence_number INTEGER NOT NULL,   -- 序号（动态排序）
    stock_code VARCHAR(10) NOT NULL,
    stock_name VARCHAR(100) NOT NULL,
    magic_score INTEGER NOT NULL,      -- 神奇得分
    roc_rank INTEGER,                  -- ROC排名
    roe_rank INTEGER,                  -- ROE排名
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 创建索引以提升查询性能
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_stock_code ON stockdatadetail(stock_code);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_data_source ON stockdatadetail(data_source);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_data_quality ON stockdatadetail(data_quality_score);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_created_at ON stockdatadetail(created_at);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_net_assets ON stockdatadetail(net_assets);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_revenue ON stockdatadetail(revenue);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_roe ON stockdatadetail(roe);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_roa ON stockdatadetail(roa);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_data_source_primary ON stockdatadetail(data_source_primary);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_fusion_method ON stockdatadetail(fusion_method);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_last_data_update ON stockdatadetail(last_data_update);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_last_fusion_time ON stockdatadetail(last_fusion_time);

CREATE INDEX IF NOT EXISTS idx_financial_data_sources_name ON financial_data_sources(source_name);
CREATE INDEX IF NOT EXISTS idx_financial_data_sources_active ON financial_data_sources(is_active);
CREATE INDEX IF NOT EXISTS idx_financial_data_sources_success_rate ON financial_data_sources(success_rate);

CREATE INDEX IF NOT EXISTS idx_roc_sequence ON ROC(sequence_number);
CREATE INDEX IF NOT EXISTS idx_roc_stock_code ON ROC(stock_code);
CREATE INDEX IF NOT EXISTS idx_roc_value ON ROC(roc_value);

CREATE INDEX IF NOT EXISTS idx_roe_sequence ON ROE(sequence_number);
CREATE INDEX IF NOT EXISTS idx_roe_stock_code ON ROE(stock_code);
CREATE INDEX IF NOT EXISTS idx_roe_value ON ROE(roe_value);

CREATE INDEX IF NOT EXISTS idx_magicsort_sequence ON MagicSort(sequence_number);
CREATE INDEX IF NOT EXISTS idx_magicsort_stock_code ON MagicSort(stock_code);
CREATE INDEX IF NOT EXISTS idx_magicsort_score ON MagicSort(magic_score);

-- 创建更新时间触发器函数（如果不存在）
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- 为财务数据表添加更新时间触发器
CREATE TRIGGER update_stockdatadetail_updated_at 
    BEFORE UPDATE ON stockdatadetail 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_financial_data_sources_updated_at 
    BEFORE UPDATE ON financial_data_sources 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_roc_updated_at 
    BEFORE UPDATE ON ROC 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_roe_updated_at 
    BEFORE UPDATE ON ROE 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_magicsort_updated_at 
    BEFORE UPDATE ON MagicSort 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

-- 插入初始数据源配置
INSERT INTO financial_data_sources (source_name, is_active, success_rate, success_count) VALUES
('alpha_vantage', true, 0.00, 0),
('akshare', true, 0.00, 0),
('tushare_pro', true, 0.00, 0),
('eastmoney', true, 0.00, 0),
('sina', true, 0.00, 0),
('tencent', true, 0.00, 0)
ON CONFLICT (source_name) DO UPDATE SET
    is_active = EXCLUDED.is_active,
    updated_at = CURRENT_TIMESTAMP;

-- 创建视图：财务数据摘要
CREATE OR REPLACE VIEW financial_data_summary AS
SELECT 
    sdd.stock_code,
    sdd.stock_name,
    sdd.market_cap,
    sdd.net_profit,
    sdd.net_assets,
    sdd.revenue,
    sdd.data_source,
    sdd.data_quality_score,
    sdd.data_freshness,
    sdd.created_at,
    sdd.updated_at
FROM stockdatadetail sdd
ORDER BY sdd.data_quality_score DESC, sdd.updated_at DESC;

-- 创建视图：神奇排序摘要
CREATE OR REPLACE VIEW magic_sort_summary AS
SELECT 
    ms.sequence_number,
    ms.stock_code,
    ms.stock_name,
    ms.magic_score,
    ms.roc_rank,
    ms.roe_rank,
    r.roc_value,
    e.roe_value,
    ms.updated_at
FROM MagicSort ms
LEFT JOIN ROC r ON ms.stock_code = r.stock_code
LEFT JOIN ROE e ON ms.stock_code = e.stock_code
ORDER BY ms.sequence_number;

-- 添加表注释
COMMENT ON TABLE stockdatadetail IS '股票财务数据详情表 - 存储19项核心财务指标';
COMMENT ON TABLE financial_data_sources IS '财务数据源状态监控表';
COMMENT ON TABLE ROC IS '有形资本回报率排序表';
COMMENT ON TABLE ROE IS '企业收益率排序表';
COMMENT ON TABLE MagicSort IS '神奇得分综合排序表';

-- 添加字段注释
COMMENT ON COLUMN stockdatadetail.market_cap IS '股票总市值';
COMMENT ON COLUMN stockdatadetail.net_profit IS '净利润';
COMMENT ON COLUMN stockdatadetail.net_assets IS '净资产';
COMMENT ON COLUMN stockdatadetail.revenue IS '营业收入';
COMMENT ON COLUMN stockdatadetail.operating_cost IS '营业成本';
COMMENT ON COLUMN stockdatadetail.operating_cash_flow IS '经营现金流';
COMMENT ON COLUMN stockdatadetail.goodwill IS '商誉';
COMMENT ON COLUMN stockdatadetail.eps IS '每股收益';
COMMENT ON COLUMN stockdatadetail.bps IS '每股净资产';
COMMENT ON COLUMN stockdatadetail.roe IS '净资产收益率';
COMMENT ON COLUMN stockdatadetail.roa IS '总资产报酬率';
COMMENT ON COLUMN stockdatadetail.gross_margin IS '毛利率';
COMMENT ON COLUMN stockdatadetail.net_margin IS '净利率';
COMMENT ON COLUMN stockdatadetail.debt_ratio IS '资产负债率';
COMMENT ON COLUMN stockdatadetail.fixed_assets IS '固定资产';
COMMENT ON COLUMN stockdatadetail.accounts_receivable IS '应收账款';
COMMENT ON COLUMN stockdatadetail.other_receivables IS '其他应收款';
COMMENT ON COLUMN stockdatadetail.prepaid_expenses IS '预付账款';
COMMENT ON COLUMN stockdatadetail.inventory IS '存货';
COMMENT ON COLUMN stockdatadetail.current_liabilities IS '流动负债';
COMMENT ON COLUMN stockdatadetail.short_term_debt IS '短期借债';
COMMENT ON COLUMN stockdatadetail.non_current_liabilities IS '一年内到期的非流动负债';
COMMENT ON COLUMN stockdatadetail.notes_payable IS '应付票据';
COMMENT ON COLUMN stockdatadetail.long_term_debt IS '长期借款';
COMMENT ON COLUMN stockdatadetail.bonds_payable IS '应付债券';
COMMENT ON COLUMN stockdatadetail.cash_and_equivalents IS '货币资金';
COMMENT ON COLUMN stockdatadetail.trading_securities IS '交易性金融资产';
COMMENT ON COLUMN stockdatadetail.closing_price IS '当天收盘价';
COMMENT ON COLUMN stockdatadetail.highest_price IS '当天最高价';
COMMENT ON COLUMN stockdatadetail.lowest_price IS '当天最低价';
COMMENT ON COLUMN stockdatadetail.trading_volume IS '当天成交量';
COMMENT ON COLUMN stockdatadetail.data_source IS '数据源名称';
COMMENT ON COLUMN stockdatadetail.data_quality_score IS '数据质量评分 (0.00-1.00)';
COMMENT ON COLUMN stockdatadetail.data_freshness IS '数据新鲜度时间戳';
