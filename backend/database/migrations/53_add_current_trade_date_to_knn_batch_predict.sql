-- ============================================================================
-- 在 knn_batch_predict 表中添加 current_trade_date 字段
-- 版本: v1.0
-- 创建时间: 2025-01-XX
-- 描述: 添加当前价格所在的交易日期字段
-- ============================================================================

BEGIN;

-- 添加字段
ALTER TABLE knn_batch_predict 
    ADD COLUMN IF NOT EXISTS current_trade_date DATE;

-- 添加字段注释
COMMENT ON COLUMN knn_batch_predict.current_trade_date IS '当前价格所在的交易日期';

-- 可选：添加索引以优化查询性能
CREATE INDEX IF NOT EXISTS idx_current_trade_date ON knn_batch_predict(current_trade_date);

COMMIT;

