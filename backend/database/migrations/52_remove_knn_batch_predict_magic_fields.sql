-- ============================================================================
-- 删除 knn_batch_predict 表中的 sequence_number 和 magic_score 字段
-- 版本: v1.0
-- 创建时间: 2025-01-XX
-- 描述: 删除多余字段，简化表结构
-- ============================================================================

BEGIN;

-- 删除索引（如果存在）
DROP INDEX IF EXISTS idx_sequence_number;

-- 删除字段
ALTER TABLE knn_batch_predict 
    DROP COLUMN IF EXISTS sequence_number,
    DROP COLUMN IF EXISTS magic_score;

-- 更新表注释（移除已删除字段的注释）
COMMENT ON TABLE knn_batch_predict IS 'KNN批量预测结果缓存表 - 用于系统启动时的自动预测和前端快速加载';

COMMIT;

