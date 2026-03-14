-- ============================================================================
-- AI KNN 报告表
-- 版本: v1.0
-- 创建时间: 2025-01-27
-- 描述: 存储AI生成的KNN分析报告
-- ============================================================================

-- 创建ai_knn_report表
CREATE TABLE IF NOT EXISTS ai_knn_report (
    id BIGSERIAL PRIMARY KEY,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    ai_report TEXT NOT NULL,
    
    -- 约束
    CONSTRAINT chk_ai_report_not_empty CHECK (LENGTH(TRIM(ai_report)) > 0)
);

-- 创建索引以优化查询性能
CREATE INDEX IF NOT EXISTS idx_ai_knn_report_created_at ON ai_knn_report(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_ai_knn_report_id ON ai_knn_report(id);

-- 添加表注释
COMMENT ON TABLE ai_knn_report IS 'AI KNN分析报告表 - 存储AI生成的KNN分析报告';
COMMENT ON COLUMN ai_knn_report.id IS '自动生成的唯一序号';
COMMENT ON COLUMN ai_knn_report.created_at IS '报告创建时间';
COMMENT ON COLUMN ai_knn_report.ai_report IS 'AI生成的KNN分析报告内容（长文本，可变长度）';

-- 完成
SELECT 
    'AI KNN Report Table Created Successfully!' as status,
    COUNT(*) as initial_records
FROM ai_knn_report;

