-- 将 today_stock 表的 direction 字段改为可空
-- 移除 direction_check 约束

-- 步骤1：删除旧的约束
ALTER TABLE today_stocks DROP CONSTRAINT IF EXISTS direction_check;

-- 步骤2：修改字段为可空
ALTER TABLE today_stocks
ALTER COLUMN direction DROP NOT NULL;

-- 步骤3：更新字段注释
COMMENT ON COLUMN today_stocks.direction IS '操作建议：买入、持有、卖出（由DQN预测后填写）';
