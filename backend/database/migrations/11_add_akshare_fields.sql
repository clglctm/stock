-- 添加AkShare数据源字段到stockdatadetail表
-- 创建时间: 2025-01-14
-- 版本: v2.1
-- 说明: 根据AkShare服务的数据映射，添加缺少的字段

-- 添加AkShare提供但数据库模型中缺少的字段
ALTER TABLE stockdatadetail 
ADD COLUMN IF NOT EXISTS industry VARCHAR(100),
ADD COLUMN IF NOT EXISTS pe_ratio DECIMAL(10,4),
ADD COLUMN IF NOT EXISTS pb_ratio DECIMAL(10,4),
ADD COLUMN IF NOT EXISTS turnover DECIMAL(20,2),
ADD COLUMN IF NOT EXISTS change_percent DECIMAL(8,4);

-- 添加字段注释
COMMENT ON COLUMN stockdatadetail.industry IS '行业';
COMMENT ON COLUMN stockdatadetail.pe_ratio IS '市盈率';
COMMENT ON COLUMN stockdatadetail.pb_ratio IS '市净率';
COMMENT ON COLUMN stockdatadetail.turnover IS '成交额';
COMMENT ON COLUMN stockdatadetail.change_percent IS '涨跌幅';

-- 添加索引以提高查询性能
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_industry ON stockdatadetail(industry);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_pe_ratio ON stockdatadetail(pe_ratio);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_pb_ratio ON stockdatadetail(pb_ratio);

-- 更新表注释
COMMENT ON TABLE stockdatadetail IS '股票财务数据详情表 - 存储AkShare提供的财务指标和实时行情数据';
