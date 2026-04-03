-- ============================================================================
-- 清理废弃的KNN预测相关表
-- 版本: 80
-- 创建时间: 2026-03-29
-- 描述: 删除已废弃的 knn_predictions 及相关表
--       这些表与 knn_enhanced_predictions 功能重叠，已废弃5个月
-- ============================================================================

-- 1. 备份需要保留的验证数据（可选，取消注释以启用）
-- CREATE TABLE IF NOT EXISTS knn_predictions_backup AS SELECT * FROM knn_predictions;
-- CREATE TABLE IF NOT EXISTS prediction_validation_tasks_backup AS SELECT * FROM prediction_validation_tasks;

-- 2. 删除外键约束的表
DROP TABLE IF EXISTS knn_prediction_feedbacks CASCADE;

-- 3. 删除验证任务表
DROP TABLE IF EXISTS prediction_validation_tasks CASCADE;

-- 4. 删除主预测表
DROP TABLE IF EXISTS knn_predictions CASCADE;

-- 5. 删除相关的序列（如果存在）
DROP SEQUENCE IF EXISTS knn_predictions_id_seq CASCADE;
DROP SEQUENCE IF EXISTS knn_prediction_feedbacks_id_seq CASCADE;
DROP SEQUENCE IF EXISTS prediction_validation_tasks_id_seq CASCADE;

-- 6. 验证删除结果
SELECT
    'knn_predictions' as table_name,
    CASE WHEN EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'knn_predictions')
         THEN 'EXISTS' ELSE 'DROPPED' END as status
UNION ALL
SELECT
    'knn_prediction_feedbacks' as table_name,
    CASE WHEN EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'knn_prediction_feedbacks')
         THEN 'EXISTS' ELSE 'DROPPED' END as status
UNION ALL
SELECT
    'prediction_validation_tasks' as table_name,
    CASE WHEN EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'prediction_validation_tasks')
         THEN 'EXISTS' ELSE 'DROPPED' END as status;

-- 7. 显示剩余的KNN相关表
SELECT 'Remaining KNN tables:' as info;
SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'public'
AND table_name LIKE '%knn%'
ORDER BY table_name;

-- 完成
SELECT 'Migration 80: Cleaned up deprecated KNN tables' as status;
