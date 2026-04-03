-- ============================================================================
-- KNN批量预测表添加高潜力标记字段
-- 版本: 79
-- 创建时间: 2026-03-28
-- 描述: 添加 is_high_potential 字段，用于标记任意一天涨幅>=5%的高潜力股票
--       同时修改涨幅筛选策略：保存所有预测，不再跳过低涨幅股票
-- ============================================================================

-- 1. 添加 is_high_potential 字段
ALTER TABLE knn_batch_predict
ADD COLUMN IF NOT EXISTS is_high_potential BOOLEAN DEFAULT FALSE;

-- 2. 创建索引以支持按高潜力筛选
CREATE INDEX IF NOT EXISTS idx_batch_high_potential
ON knn_batch_predict(is_high_potential, batch_date);

-- 3. 创建复合索引以支持高效查询
CREATE INDEX IF NOT EXISTS idx_batch_date_potential
ON knn_batch_predict(batch_date, is_high_potential);

-- 4. 添加字段注释
COMMENT ON COLUMN knn_batch_predict.is_high_potential IS '是否高潜力股票：任意一天预测涨幅>=5%为true';

-- 5. 更新现有数据（根据现有的涨跌幅数据计算is_high_potential）
-- 注意：数据库中存储的是小数（如0.05表示5%）
UPDATE knn_batch_predict
SET is_high_potential = TRUE
WHERE change_percent_1day >= 0.05
   OR change_percent_2day >= 0.05
   OR change_percent_3day >= 0.05;

-- 6. 验证更新结果
SELECT
    batch_date,
    COUNT(*) as total,
    SUM(CASE WHEN is_high_potential THEN 1 ELSE 0 END) as high_potential_count,
    SUM(CASE WHEN NOT is_high_potential THEN 1 ELSE 0 END) as low_potential_count
FROM knn_batch_predict
GROUP BY batch_date
ORDER BY batch_date DESC
LIMIT 5;

-- 完成
SELECT 'Migration 79: Added is_high_potential field to knn_batch_predict table' as status;
