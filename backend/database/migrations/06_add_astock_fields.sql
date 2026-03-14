-- 添加A股特定字段到stockdatadetail表
-- 创建时间: 2025-01-14
-- 版本: v2.1
-- 说明: 支持A股数据融合和增强的数据源管理

-- 添加A股特定字段
ALTER TABLE stockdatadetail 
ADD COLUMN IF NOT EXISTS data_source_primary VARCHAR(50) COMMENT '主要数据源',
ADD COLUMN IF NOT EXISTS data_source_backup VARCHAR(50) COMMENT '备用数据源',
ADD COLUMN IF NOT EXISTS data_fusion_method VARCHAR(50) COMMENT '数据融合方法',
ADD COLUMN IF NOT EXISTS data_confidence_score DECIMAL(3,2) COMMENT '数据置信度评分 (0.00-1.00)',
ADD COLUMN IF NOT EXISTS last_data_update TIMESTAMP COMMENT '最后数据更新时间',
ADD COLUMN IF NOT EXISTS fusion_sources VARCHAR(500) COMMENT '融合数据源列表(JSON格式)';

-- 创建索引以提高查询性能
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_primary_source ON stockdatadetail(data_source_primary);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_confidence_score ON stockdatadetail(data_confidence_score);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_last_update ON stockdatadetail(last_data_update);

-- 更新现有记录，设置默认值
UPDATE stockdatadetail 
SET 
    data_source_primary = data_source,
    data_fusion_method = 'single_source',
    data_confidence_score = COALESCE(data_quality_score, 0.5),
    last_data_update = updated_at
WHERE data_source_primary IS NULL;

-- 添加注释
COMMENT ON COLUMN stockdatadetail.data_source_primary IS '主要数据源，如tushare、eastmoney等';
COMMENT ON COLUMN stockdatadetail.data_source_backup IS '备用数据源，用于数据验证和补充';
COMMENT ON COLUMN stockdatadetail.data_fusion_method IS '数据融合方法，如intelligent_selection、weighted_average等';
COMMENT ON COLUMN stockdatadetail.data_confidence_score IS '数据置信度评分，基于数据源质量和融合策略计算';
COMMENT ON COLUMN stockdatadetail.last_data_update IS '最后数据更新时间，用于判断数据新鲜度';
COMMENT ON COLUMN stockdatadetail.fusion_sources IS '融合数据源列表，JSON格式存储多个数据源信息';
