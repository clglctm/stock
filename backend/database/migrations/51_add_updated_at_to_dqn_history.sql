-- 添加 updated_at 列到 dqn_training_history 表
-- 修复模型与数据库表结构不匹配的问题
-- 创建时间: 2025-11-04

-- 添加 updated_at 列
ALTER TABLE dqn_training_history 
ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP;

-- 更新现有记录的 updated_at 为 created_at 的值
UPDATE dqn_training_history 
SET updated_at = created_at 
WHERE updated_at IS NULL;

-- 添加注释
COMMENT ON COLUMN dqn_training_history.updated_at IS '更新时间';

















