-- 为 dqn_model_versions 增加回测评估指标列（含方向准确率等）
-- 创建时间: 2026-02-04
-- 说明: 训练结束后自动回测得到的完整指标，形成闭环

ALTER TABLE dqn_model_versions
ADD COLUMN IF NOT EXISTS evaluation_metrics JSONB;

COMMENT ON COLUMN dqn_model_versions.evaluation_metrics IS '回测评估指标（含 direction_accuracy_1day/3day/5day/overall 等）';
