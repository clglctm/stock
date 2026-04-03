-- 迁移 #83: 更新 LSTM-KNN 训练配置的 window_size 从 100 改为 250
-- 创建时间：2026-03-31
-- 说明：将所有现有的 LSTM-KNN 训练配置的滑窗长度从 100 天更新为 250 天
--        这是为了确保训练样本的一致性，避免数据不足导致的预测失败

-- 更新所有现有配置的 window_size 为 250
UPDATE lstm_knn_training_config
SET window_size = 250,
    updated_at = CURRENT_TIMESTAMP
WHERE window_size = 100;

-- 验证更新结果
SELECT
    COUNT(*) as updated_count,
    window_size
FROM lstm_knn_training_config
GROUP BY window_size;
