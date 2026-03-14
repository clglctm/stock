-- 添加缺失的财务字段到stockdatadetail表
-- 创建时间: 2025-01-14
-- 版本: v2.0
-- 说明: 添加SQLAlchemy模型中定义但数据库表中缺失的字段

-- 添加基础财务字段
ALTER TABLE stockdatadetail ADD COLUMN IF NOT EXISTS net_assets DECIMAL(20,2) COMMENT '净资产';
ALTER TABLE stockdatadetail ADD COLUMN IF NOT EXISTS revenue DECIMAL(20,2) COMMENT '营业收入';
ALTER TABLE stockdatadetail ADD COLUMN IF NOT EXISTS operating_cost DECIMAL(20,2) COMMENT '营业成本';
ALTER TABLE stockdatadetail ADD COLUMN IF NOT EXISTS operating_cash_flow DECIMAL(20,2) COMMENT '经营现金流';
ALTER TABLE stockdatadetail ADD COLUMN IF NOT EXISTS goodwill DECIMAL(20,2) COMMENT '商誉';
ALTER TABLE stockdatadetail ADD COLUMN IF NOT EXISTS eps DECIMAL(10,4) COMMENT '每股收益';
ALTER TABLE stockdatadetail ADD COLUMN IF NOT EXISTS bps DECIMAL(10,4) COMMENT '每股净资产';
ALTER TABLE stockdatadetail ADD COLUMN IF NOT EXISTS roe DECIMAL(8,4) COMMENT '净资产收益率';
ALTER TABLE stockdatadetail ADD COLUMN IF NOT EXISTS roa DECIMAL(8,4) COMMENT '总资产报酬率';
ALTER TABLE stockdatadetail ADD COLUMN IF NOT EXISTS gross_margin DECIMAL(8,4) COMMENT '毛利率';
ALTER TABLE stockdatadetail ADD COLUMN IF NOT EXISTS net_margin DECIMAL(8,4) COMMENT '净利率';
ALTER TABLE stockdatadetail ADD COLUMN IF NOT EXISTS debt_ratio DECIMAL(8,4) COMMENT '资产负债率';

-- 添加A股特定字段
ALTER TABLE stockdatadetail ADD COLUMN IF NOT EXISTS data_source_primary VARCHAR(50) COMMENT '主要数据源';
ALTER TABLE stockdatadetail ADD COLUMN IF NOT EXISTS data_source_backup VARCHAR(50) COMMENT '备用数据源';
ALTER TABLE stockdatadetail ADD COLUMN IF NOT EXISTS data_fusion_method VARCHAR(50) COMMENT '数据融合方法';
ALTER TABLE stockdatadetail ADD COLUMN IF NOT EXISTS data_confidence_score DECIMAL(3,2) COMMENT '数据置信度评分 (0.00-1.00)';
ALTER TABLE stockdatadetail ADD COLUMN IF NOT EXISTS last_data_update TIMESTAMP COMMENT '最后数据更新时间';
ALTER TABLE stockdatadetail ADD COLUMN IF NOT EXISTS fusion_sources VARCHAR(500) COMMENT '融合数据源列表(JSON格式)';

-- 添加增强数据源跟踪字段
ALTER TABLE stockdatadetail ADD COLUMN IF NOT EXISTS primary_data_source VARCHAR(50) COMMENT '主要数据源';
ALTER TABLE stockdatadetail ADD COLUMN IF NOT EXISTS backup_data_sources VARCHAR(1000) COMMENT '备用数据源列表(JSON格式)';
ALTER TABLE stockdatadetail ADD COLUMN IF NOT EXISTS fusion_method VARCHAR(50) COMMENT '数据融合方法';
ALTER TABLE stockdatadetail ADD COLUMN IF NOT EXISTS fusion_confidence DECIMAL(3,2) COMMENT '融合置信度评分 (0.00-1.00)';
ALTER TABLE stockdatadetail ADD COLUMN IF NOT EXISTS contributing_sources VARCHAR(1000) COMMENT '贡献数据源列表(JSON格式)';
ALTER TABLE stockdatadetail ADD COLUMN IF NOT EXISTS quality_assessment VARCHAR(2000) COMMENT '质量评估详情(JSON格式)';
ALTER TABLE stockdatadetail ADD COLUMN IF NOT EXISTS fusion_statistics VARCHAR(2000) COMMENT '融合统计信息(JSON格式)';
ALTER TABLE stockdatadetail ADD COLUMN IF NOT EXISTS last_fusion_time TIMESTAMP COMMENT '最后融合时间';
ALTER TABLE stockdatadetail ADD COLUMN IF NOT EXISTS data_source_weights VARCHAR(1000) COMMENT '数据源权重配置(JSON格式)';

-- 添加索引以提升查询性能
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_net_assets ON stockdatadetail(net_assets);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_revenue ON stockdatadetail(revenue);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_roe ON stockdatadetail(roe);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_roa ON stockdatadetail(roa);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_data_source_primary ON stockdatadetail(data_source_primary);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_fusion_method ON stockdatadetail(fusion_method);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_last_data_update ON stockdatadetail(last_data_update);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_last_fusion_time ON stockdatadetail(last_fusion_time);

-- 添加字段注释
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
COMMENT ON COLUMN stockdatadetail.data_source_primary IS '主要数据源';
COMMENT ON COLUMN stockdatadetail.data_source_backup IS '备用数据源';
COMMENT ON COLUMN stockdatadetail.data_fusion_method IS '数据融合方法';
COMMENT ON COLUMN stockdatadetail.data_confidence_score IS '数据置信度评分 (0.00-1.00)';
COMMENT ON COLUMN stockdatadetail.last_data_update IS '最后数据更新时间';
COMMENT ON COLUMN stockdatadetail.fusion_sources IS '融合数据源列表(JSON格式)';
COMMENT ON COLUMN stockdatadetail.primary_data_source IS '主要数据源';
COMMENT ON COLUMN stockdatadetail.backup_data_sources IS '备用数据源列表(JSON格式)';
COMMENT ON COLUMN stockdatadetail.fusion_method IS '数据融合方法';
COMMENT ON COLUMN stockdatadetail.fusion_confidence IS '融合置信度评分 (0.00-1.00)';
COMMENT ON COLUMN stockdatadetail.contributing_sources IS '贡献数据源列表(JSON格式)';
COMMENT ON COLUMN stockdatadetail.quality_assessment IS '质量评估详情(JSON格式)';
COMMENT ON COLUMN stockdatadetail.fusion_statistics IS '融合统计信息(JSON格式)';
COMMENT ON COLUMN stockdatadetail.last_fusion_time IS '最后融合时间';
COMMENT ON COLUMN stockdatadetail.data_source_weights IS '数据源权重配置(JSON格式)';
