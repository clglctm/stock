-- ============================================================================
-- KNN批量预测表结构变更 - 从1/3/5天改为1/2/3天
-- 版本: v1.0
-- 创建时间: 2025-01-27
-- 描述: 将预测天数从1/3/5天调整为1/2/3天，删除5天字段，添加2天字段
-- ============================================================================

-- 步骤1: 添加2天相关字段
ALTER TABLE knn_batch_predict 
ADD COLUMN IF NOT EXISTS prediction_2day DECIMAL(10, 3),
ADD COLUMN IF NOT EXISTS change_percent_2day DECIMAL(10, 4),
ADD COLUMN IF NOT EXISTS actual_price_2day DECIMAL(10, 3),
ADD COLUMN IF NOT EXISTS actual_change_percent_2day DECIMAL(10, 4);

-- 步骤2: 历史数据处理 - 将2天数据设置为0（因为历史没有2天预测）
UPDATE knn_batch_predict 
SET prediction_2day = 0,
    change_percent_2day = 0
WHERE prediction_2day IS NULL;

-- 步骤3: 删除5天相关字段
ALTER TABLE knn_batch_predict 
DROP COLUMN IF EXISTS prediction_5day,
DROP COLUMN IF EXISTS change_percent_5day,
DROP COLUMN IF EXISTS actual_price_5day,
DROP COLUMN IF EXISTS actual_change_percent_5day;

-- 步骤4: 更新字段注释
COMMENT ON COLUMN knn_batch_predict.prediction_2day IS '2天后预测价格';
COMMENT ON COLUMN knn_batch_predict.change_percent_2day IS '2天预测涨跌幅';
COMMENT ON COLUMN knn_batch_predict.actual_price_2day IS '实际2天后价格（用于验证）';
COMMENT ON COLUMN knn_batch_predict.actual_change_percent_2day IS '实际2天涨跌幅（用于验证）';

-- 删除旧的5天字段注释（如果存在）
-- PostgreSQL不支持直接删除注释，会覆盖为空或保留

-- 完成
SELECT 
    'KNN Batch Predict Table Updated Successfully!' as status,
    'Changed from 1/3/5 days to 1/2/3 days prediction' as description;

