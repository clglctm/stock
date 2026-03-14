-- 添加缺失的财务数据字段
-- 创建时间: 2025-01-14
-- 版本: v2.1
-- 说明: 为stockdatadetail表添加模型定义中缺失的字段

-- 添加A股特定字段
ALTER TABLE stockdatadetail 
ADD COLUMN IF NOT EXISTS data_source_primary VARCHAR(50),
ADD COLUMN IF NOT EXISTS data_source_backup VARCHAR(50),
ADD COLUMN IF NOT EXISTS data_fusion_method VARCHAR(50),
ADD COLUMN IF NOT EXISTS data_confidence_score DECIMAL(3,2),
ADD COLUMN IF NOT EXISTS last_data_update TIMESTAMP,
ADD COLUMN IF NOT EXISTS fusion_sources VARCHAR(500);

-- 为新增字段创建索引
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_data_source_primary ON stockdatadetail(data_source_primary);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_data_confidence_score ON stockdatadetail(data_confidence_score);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_last_data_update ON stockdatadetail(last_data_update);

-- 添加字段注释
COMMENT ON COLUMN stockdatadetail.data_source_primary IS '主要数据源';
COMMENT ON COLUMN stockdatadetail.data_source_backup IS '备用数据源';
COMMENT ON COLUMN stockdatadetail.data_fusion_method IS '数据融合方法';
COMMENT ON COLUMN stockdatadetail.data_confidence_score IS '数据置信度评分 (0.00-1.00)';
COMMENT ON COLUMN stockdatadetail.last_data_update IS '最后数据更新时间';
COMMENT ON COLUMN stockdatadetail.fusion_sources IS '融合数据源列表(JSON格式)';
