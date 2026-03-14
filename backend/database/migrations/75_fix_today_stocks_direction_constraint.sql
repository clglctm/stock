-- 修复 today_stocks 表的 direction 字段约束
-- 将约束从 ('上涨', '下跌', '持有') 改为 ('买入', '持有', '卖出')

-- 步骤1：删除旧的约束
ALTER TABLE today_stocks DROP CONSTRAINT IF EXISTS direction_check;

-- 步骤2：添加新的约束
ALTER TABLE today_stocks
ADD CONSTRAINT direction_check
CHECK (direction IN ('买入', '持有', '卖出'));

-- 步骤3：更新字段注释
COMMENT ON COLUMN today_stocks.direction IS '操作建议：买入、持有、卖出';
