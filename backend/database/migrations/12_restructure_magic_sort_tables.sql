-- 重构神奇排序相关表结构
-- 创建时间: 2025-01-14
-- 版本: v3.0
-- 说明: 将股票代码设为主键，优化表结构以支持新的计算逻辑

-- 备份现有数据（如果有的话）
CREATE TABLE IF NOT EXISTS roc_backup AS SELECT * FROM roc;
CREATE TABLE IF NOT EXISTS roe_backup AS SELECT * FROM roe;
CREATE TABLE IF NOT EXISTS magicsort_backup AS SELECT * FROM magicsort;

-- 删除现有表（如果存在）
DROP TABLE IF EXISTS magicsort CASCADE;
DROP TABLE IF EXISTS roe CASCADE;
DROP TABLE IF EXISTS roc CASCADE;

-- 重新创建ROC表（有形资本回报率排序表）
-- 股票代码作为主键，支持用户要求的计算逻辑
CREATE TABLE roc (
    stock_code VARCHAR(10) PRIMARY KEY,
    stock_name VARCHAR(100) NOT NULL,
    roc_value DECIMAL(15,6) NOT NULL DEFAULT 0.000000,
    sequence_number INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- 添加约束
    CONSTRAINT chk_roc_value CHECK (roc_value >= 0),
    CONSTRAINT chk_roc_sequence CHECK (sequence_number >= 0)
);

-- 重新创建ROE表（企业收益率排序表）
-- 股票代码作为主键，支持用户要求的计算逻辑
CREATE TABLE roe (
    stock_code VARCHAR(10) PRIMARY KEY,
    stock_name VARCHAR(100) NOT NULL,
    roe_value DECIMAL(15,6) NOT NULL DEFAULT 0.000000,
    sequence_number INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- 添加约束
    CONSTRAINT chk_roe_value CHECK (roe_value >= 0),
    CONSTRAINT chk_roe_sequence CHECK (sequence_number >= 0)
);

-- 重新创建MagicSort表（神奇得分综合排序表）
-- 股票代码作为主键，神奇得分 = ROC序号 + ROE序号
CREATE TABLE magic_sort (
    stock_code VARCHAR(10) PRIMARY KEY,
    stock_name VARCHAR(100) NOT NULL,
    magic_score INTEGER NOT NULL DEFAULT 0,
    roc_rank INTEGER NOT NULL DEFAULT 0,
    roe_rank INTEGER NOT NULL DEFAULT 0,
    sequence_number INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- 添加约束
    CONSTRAINT chk_magic_score CHECK (magic_score >= 0),
    CONSTRAINT chk_roc_rank CHECK (roc_rank >= 0),
    CONSTRAINT chk_roe_rank CHECK (roe_rank >= 0),
    CONSTRAINT chk_magic_sequence CHECK (sequence_number >= 0)
);

-- 创建性能优化索引
-- ROC表索引
CREATE INDEX idx_roc_value_desc ON roc(roc_value DESC);
CREATE INDEX idx_roc_sequence ON roc(sequence_number);
CREATE INDEX idx_roc_stock_name ON roe(stock_name);

-- ROE表索引
CREATE INDEX idx_roe_value_desc ON roe(roe_value DESC);
CREATE INDEX idx_roe_sequence ON roe(sequence_number);
CREATE INDEX idx_roe_stock_name ON roe(stock_name);

-- MagicSort表索引
CREATE INDEX idx_magic_score_asc ON magic_sort(magic_score ASC);
CREATE INDEX idx_magic_sequence ON magic_sort(sequence_number);
CREATE INDEX idx_magic_stock_name ON magic_sort(stock_name);
CREATE INDEX idx_magic_roc_rank ON magic_sort(roc_rank);
CREATE INDEX idx_magic_roe_rank ON magic_sort(roe_rank);

-- 创建更新时间触发器函数（如果不存在）
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- 为所有表添加更新时间触发器
CREATE TRIGGER update_roc_updated_at 
    BEFORE UPDATE ON roc 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_roe_updated_at 
    BEFORE UPDATE ON roe 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_magic_sort_updated_at 
    BEFORE UPDATE ON magic_sort 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- 创建视图：神奇排序摘要（优化版）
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
FROM magic_sort ms
LEFT JOIN roc r ON ms.stock_code = r.stock_code
LEFT JOIN roe e ON ms.stock_code = e.stock_code
ORDER BY ms.sequence_number;

-- 创建视图：ROC排序摘要
CREATE OR REPLACE VIEW roc_summary AS
SELECT 
    sequence_number,
    stock_code,
    stock_name,
    roc_value,
    updated_at
FROM roc
ORDER BY roc_value DESC, sequence_number;

-- 创建视图：ROE排序摘要
CREATE OR REPLACE VIEW roe_summary AS
SELECT 
    sequence_number,
    stock_code,
    stock_name,
    roe_value,
    updated_at
FROM roe
ORDER BY roe_value DESC, sequence_number;

-- 添加表注释
COMMENT ON TABLE roc IS '有形资本回报率排序表 - 股票代码为主键，按ROC值降序排列';
COMMENT ON TABLE roe IS '企业收益率排序表 - 股票代码为主键，按ROE值降序排列';
COMMENT ON TABLE magic_sort IS '神奇得分综合排序表 - 股票代码为主键，按神奇得分升序排列';

-- 添加字段注释
COMMENT ON COLUMN roc.stock_code IS '股票代码（主键）';
COMMENT ON COLUMN roc.stock_name IS '股票名称';
COMMENT ON COLUMN roc.roc_value IS '有形资本回报率 = 净利润/(固定资产+应收账款+其他应收款+预付账款+存货-流动负债)';
COMMENT ON COLUMN roc.sequence_number IS '排序序号（按ROC值降序排列）';

COMMENT ON COLUMN roe.stock_code IS '股票代码（主键）';
COMMENT ON COLUMN roe.stock_name IS '股票名称';
COMMENT ON COLUMN roe.roe_value IS '企业收益率 = 净利润/(股票总市值+短期借款+一年内到期的非流动负债+应付票据+长期借款+应付债券-货币资金-交易性金融资产)';
COMMENT ON COLUMN roe.sequence_number IS '排序序号（按ROE值降序排列）';

COMMENT ON COLUMN magic_sort.stock_code IS '股票代码（主键）';
COMMENT ON COLUMN magic_sort.stock_name IS '股票名称';
COMMENT ON COLUMN magic_sort.magic_score IS '神奇得分 = ROC序号 + ROE序号';
COMMENT ON COLUMN magic_sort.roc_rank IS 'ROC排名';
COMMENT ON COLUMN magic_sort.roe_rank IS 'ROE排名';
COMMENT ON COLUMN magic_sort.sequence_number IS '排序序号（按神奇得分升序排列）';

-- 数据迁移：如果有备份数据，尝试恢复
-- 注意：由于主键变更，需要特殊处理
DO $$
DECLARE
    rec RECORD;
BEGIN
    -- 检查是否有备份数据
    IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'roc_backup') THEN
        -- 迁移ROC数据
        FOR rec IN SELECT DISTINCT stock_code, stock_name, roc_value FROM roc_backup LOOP
            INSERT INTO roc (stock_code, stock_name, roc_value, sequence_number)
            VALUES (rec.stock_code, rec.stock_name, rec.roc_value, 0)
            ON CONFLICT (stock_code) DO NOTHING;
        END LOOP;
        
        -- 迁移ROE数据
        FOR rec IN SELECT DISTINCT stock_code, stock_name, roe_value FROM roe_backup LOOP
            INSERT INTO roe (stock_code, stock_name, roe_value, sequence_number)
            VALUES (rec.stock_code, rec.stock_name, rec.roe_value, 0)
            ON CONFLICT (stock_code) DO NOTHING;
        END LOOP;
        
        -- 迁移MagicSort数据
        FOR rec IN SELECT DISTINCT stock_code, stock_name, magic_score, roc_rank, roe_rank FROM magicsort_backup LOOP
            INSERT INTO magic_sort (stock_code, stock_name, magic_score, roc_rank, roe_rank, sequence_number)
            VALUES (rec.stock_code, rec.stock_name, rec.magic_score, rec.roc_rank, rec.roe_rank, 0)
            ON CONFLICT (stock_code) DO NOTHING;
        END LOOP;
        
        RAISE NOTICE '数据迁移完成';
    ELSE
        RAISE NOTICE '没有找到备份数据，跳过数据迁移';
    END IF;
END $$;

-- 清理备份表（可选，建议保留一段时间）
-- DROP TABLE IF EXISTS roc_backup;
-- DROP TABLE IF EXISTS roe_backup;
-- DROP TABLE IF EXISTS magicsort_backup;

-- 验证表结构
DO $$
BEGIN
    -- 验证ROC表
    IF NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'roc') THEN
        RAISE EXCEPTION 'ROC表创建失败';
    END IF;
    
    -- 验证ROE表
    IF NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'roe') THEN
        RAISE EXCEPTION 'ROE表创建失败';
    END IF;
    
    -- 验证MagicSort表
    IF NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'magic_sort') THEN
        RAISE EXCEPTION 'MagicSort表创建失败';
    END IF;
    
    RAISE NOTICE '所有表创建成功';
END $$;
