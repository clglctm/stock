-- ============================================================================
-- 为knn_analysis表添加置信度字段
-- 版本: v1.1
-- 创建时间: 2025-01-14
-- 描述: 为KNN分析验证表添加置信度字段，用于记录某条记录的百分数
-- ============================================================================

-- 添加confidence字段到knn_analysis表
ALTER TABLE knn_analysis 
ADD COLUMN IF NOT EXISTS confidence DECIMAL(5, 2) DEFAULT 0.00 
CHECK (confidence >= 0.00 AND confidence <= 100.00);

-- 添加字段注释
COMMENT ON COLUMN knn_analysis.confidence IS '置信度百分比（0.00-100.00）';

-- 创建索引以优化按置信度查询性能（可选）
CREATE INDEX IF NOT EXISTS idx_knn_analysis_confidence ON knn_analysis(confidence DESC);

-- 完成
SELECT 'KNN Analysis Table - Confidence Field Added Successfully!' as status;
