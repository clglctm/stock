-- 添加数据源跟踪字段到stockdatadetail表
-- 创建时间: 2025-01-14
-- 版本: v2.2
-- 说明: 支持多数据源跟踪、融合和质量评估

-- 添加数据源跟踪字段
ALTER TABLE stockdatadetail 
ADD COLUMN IF NOT EXISTS primary_data_source VARCHAR(50) COMMENT '主要数据源',
ADD COLUMN IF NOT EXISTS backup_data_sources TEXT COMMENT '备用数据源列表(JSON格式)',
ADD COLUMN IF NOT EXISTS fusion_method VARCHAR(50) COMMENT '数据融合方法',
ADD COLUMN IF NOT EXISTS fusion_confidence DECIMAL(3,2) COMMENT '融合置信度评分 (0.00-1.00)',
ADD COLUMN IF NOT EXISTS contributing_sources TEXT COMMENT '贡献数据源列表(JSON格式)',
ADD COLUMN IF NOT EXISTS quality_assessment TEXT COMMENT '质量评估详情(JSON格式)',
ADD COLUMN IF NOT EXISTS fusion_statistics TEXT COMMENT '融合统计信息(JSON格式)',
ADD COLUMN IF NOT EXISTS last_fusion_time TIMESTAMP COMMENT '最后融合时间',
ADD COLUMN IF NOT EXISTS data_source_weights TEXT COMMENT '数据源权重配置(JSON格式)';

-- 创建索引以提高查询性能
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_primary_source ON stockdatadetail(primary_data_source);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_fusion_confidence ON stockdatadetail(fusion_confidence);
CREATE INDEX IF NOT EXISTS idx_stockdatadetail_last_fusion_time ON stockdatadetail(last_fusion_time);

-- 更新现有记录，设置默认值
UPDATE stockdatadetail 
SET 
    primary_data_source = COALESCE(data_source, 'unknown'),
    backup_data_sources = '[]',
    fusion_method = 'single_source',
    fusion_confidence = COALESCE(data_quality_score, 0.5),
    contributing_sources = CONCAT('["', COALESCE(data_source, 'unknown'), '"]'),
    quality_assessment = '{}',
    fusion_statistics = '{}',
    last_fusion_time = updated_at,
    data_source_weights = '{}'
WHERE primary_data_source IS NULL;

-- 添加注释
COMMENT ON COLUMN stockdatadetail.primary_data_source IS '主要数据源，如tushare_pro、eastmoney等';
COMMENT ON COLUMN stockdatadetail.backup_data_sources IS '备用数据源列表，JSON格式存储';
COMMENT ON COLUMN stockdatadetail.fusion_method IS '数据融合方法，如weighted_average、majority_vote等';
COMMENT ON COLUMN stockdatadetail.fusion_confidence IS '融合置信度评分，基于数据源质量和融合策略计算';
COMMENT ON COLUMN stockdatadetail.contributing_sources IS '贡献数据源列表，参与融合的数据源';
COMMENT ON COLUMN stockdatadetail.quality_assessment IS '质量评估详情，包含各维度评分和建议';
COMMENT ON COLUMN stockdatadetail.fusion_statistics IS '融合统计信息，包含融合方法和异常检测结果';
COMMENT ON COLUMN stockdatadetail.last_fusion_time IS '最后融合时间，用于判断数据新鲜度';
COMMENT ON COLUMN stockdatadetail.data_source_weights IS '数据源权重配置，用于智能选择';
