-- 添加缺失的财务字段到stockdatadetail表
-- 创建时间: 2025-09-15
-- 版本: v3.3
-- 说明: 根据模型定义添加缺失的字段，解决"读取数据"按钮无反应问题

-- 添加缺失的基础财务字段
ALTER TABLE stockdatadetail 
ADD COLUMN IF NOT EXISTS net_assets DECIMAL(20,2),
ADD COLUMN IF NOT EXISTS revenue DECIMAL(20,2),
ADD COLUMN IF NOT EXISTS operating_cost DECIMAL(20,2),
ADD COLUMN IF NOT EXISTS operating_cash_flow DECIMAL(20,2),
ADD COLUMN IF NOT EXISTS goodwill DECIMAL(20,2),
ADD COLUMN IF NOT EXISTS eps DECIMAL(10,4),
ADD COLUMN IF NOT EXISTS bps DECIMAL(10,4),
ADD COLUMN IF NOT EXISTS roe DECIMAL(8,4),
ADD COLUMN IF NOT EXISTS roa DECIMAL(8,4),
ADD COLUMN IF NOT EXISTS gross_margin DECIMAL(8,4),
ADD COLUMN IF NOT EXISTS net_margin DECIMAL(8,4),
ADD COLUMN IF NOT EXISTS debt_ratio DECIMAL(8,4);

-- 添加缺失的交易数据字段
ALTER TABLE stockdatadetail 
ADD COLUMN IF NOT EXISTS turnover DECIMAL(20,2),
ADD COLUMN IF NOT EXISTS change_percent DECIMAL(8,4);

-- 添加缺失的AkShare特定字段
ALTER TABLE stockdatadetail 
ADD COLUMN IF NOT EXISTS industry VARCHAR(100),
ADD COLUMN IF NOT EXISTS pe_ratio DECIMAL(10,4),
ADD COLUMN IF NOT EXISTS pb_ratio DECIMAL(10,4);

-- 添加缺失的数据融合字段
ALTER TABLE stockdatadetail 
ADD COLUMN IF NOT EXISTS fusion_sources VARCHAR(500),
ADD COLUMN IF NOT EXISTS primary_data_source VARCHAR(50),
ADD COLUMN IF NOT EXISTS backup_data_sources VARCHAR(1000),
ADD COLUMN IF NOT EXISTS fusion_method VARCHAR(50),
ADD COLUMN IF NOT EXISTS fusion_confidence DECIMAL(3,2),
ADD COLUMN IF NOT EXISTS contributing_sources VARCHAR(1000),
ADD COLUMN IF NOT EXISTS quality_assessment VARCHAR(2000),
ADD COLUMN IF NOT EXISTS fusion_statistics VARCHAR(2000),
ADD COLUMN IF NOT EXISTS last_fusion_time TIMESTAMP,
ADD COLUMN IF NOT EXISTS data_source_weights VARCHAR(1000);

-- 创建缺失的索引
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_net_assets ON stockdatadetail(net_assets);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_revenue ON stockdatadetail(revenue);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_roe ON stockdatadetail(roe);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_roa ON stockdatadetail(roa);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_industry ON stockdatadetail(industry);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_pe_ratio ON stockdatadetail(pe_ratio);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_pb_ratio ON stockdatadetail(pb_ratio);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_data_source_primary ON stockdatadetail(data_source_primary);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_fusion_method ON stockdatadetail(fusion_method);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_last_fusion_time ON stockdatadetail(last_fusion_time);

-- 记录迁移信息
INSERT INTO migration_log (version, description, applied_at) 
VALUES ('15_add_missing_financial_fields', '添加缺失的财务字段到stockdatadetail表', CURRENT_TIMESTAMP)
ON CONFLICT (version) DO NOTHING;
