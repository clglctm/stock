-- ============================================================================
-- KNN 批量预测表删除 is_high_potential 字段
-- 版本：82
-- 创建时间：2026-03-31
-- 描述：删除 is_high_potential 字段和相关索引
--       原因：所有入库股票都已满足 3 天内涨幅超 5% 的条件，该字段冗余
-- ============================================================================

-- 1. 删除索引
DROP INDEX IF EXISTS idx_batch_high_potential;
DROP INDEX IF EXISTS idx_batch_date_potential;

-- 2. 删除 is_high_potential 字段
ALTER TABLE knn_batch_predict
DROP COLUMN IF EXISTS is_high_potential;

-- 3. 验证删除结果
SELECT column_name, data_type, is_nullable
FROM information_schema.columns
WHERE table_name = 'knn_batch_predict'
ORDER BY ordinal_position;

-- 完成
SELECT 'Migration 82: Removed is_high_potential field from knn_batch_predict table' as status;
