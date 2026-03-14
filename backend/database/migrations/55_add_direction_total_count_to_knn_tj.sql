-- ============================================================================
-- 添加方向总数字段到 KNN_TJ 表
-- 版本: v1.1
-- 创建时间: 2025-01-14
-- 描述: 在knn_tj表中添加direction_total_count字段，用于记录方向总数
-- ============================================================================

-- 添加方向总数字段
ALTER TABLE knn_tj 
ADD COLUMN IF NOT EXISTS direction_total_count INTEGER NOT NULL DEFAULT 0;

-- 添加字段注释
COMMENT ON COLUMN knn_tj.direction_total_count IS '方向总数（整数型）';

-- 添加约束：确保方向总数非负
ALTER TABLE knn_tj 
ADD CONSTRAINT chk_direction_total_count CHECK (direction_total_count >= 0);

-- 完成
SELECT 
    'Direction Total Count Field Added Successfully!' as status,
    column_name, 
    data_type, 
    column_default
FROM information_schema.columns 
WHERE table_name = 'knn_tj' AND column_name = 'direction_total_count';

