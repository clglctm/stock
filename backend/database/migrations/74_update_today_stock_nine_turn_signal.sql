-- 更新 today_stocks 表的 nine_turn_signal 约束
-- 移除 nine_turn_signal >= 1 AND nine_turn_signal <= 9 约束
-- 允许存储 0 和大于 9 的值

-- 删除旧的约束
ALTER TABLE today_stocks DROP CONSTRAINT IF EXISTS nine_turn_signal_check;

-- 重新添加约束，只检查值必须大于等于0
ALTER TABLE today_stocks ADD CONSTRAINT nine_turn_signal_check
    CHECK (nine_turn_signal IS NULL OR nine_turn_signal >= 0);

-- 更新注释
COMMENT ON COLUMN today_stocks.nine_turn_signal IS '九转信号（0或>=4的整数，可能超过9）';
