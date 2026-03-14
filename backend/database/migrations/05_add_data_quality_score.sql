-- 添加数据质量分数字段到财务数据源表
-- 创建时间: 2025-01-14
-- 描述: 为性能监控和自动调整功能添加数据质量分数字段

-- 添加数据质量分数字段
ALTER TABLE financial_data_sources 
ADD COLUMN data_quality_score DECIMAL(5, 2) DEFAULT 0.8;

-- 更新现有记录的数据质量分数
UPDATE financial_data_sources 
SET data_quality_score = 0.8 
WHERE data_quality_score IS NULL;

-- 修改成功率字段的默认值
ALTER TABLE financial_data_sources 
ALTER COLUMN success_rate SET DEFAULT 1.0;

-- 修改平均响应时间字段的默认值
ALTER TABLE financial_data_sources 
ALTER COLUMN avg_response_time SET DEFAULT 0.0;

-- 添加表注释
COMMENT ON TABLE financial_data_sources IS '财务数据源状态监控表 - 支持性能监控和自动调整';

-- 验证修改结果
SELECT 
    source_name,
    success_rate,
    avg_response_time,
    data_quality_score,
    is_active,
    created_at
FROM financial_data_sources 
ORDER BY source_name;
