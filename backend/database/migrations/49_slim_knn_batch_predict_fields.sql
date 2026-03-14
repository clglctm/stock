-- 49_slim_knn_batch_predict_fields.sql
-- 目的：精简 knn_batch_predict 表字段，仅保留 1/2/3 天预测与涨跌幅；
--       删除所有实际价格/实际涨跌幅、验证状态/时间，以及 5 天预测残留。

BEGIN;

-- 删除 5天 预测字段（若尚存在）
ALTER TABLE knn_batch_predict 
    DROP COLUMN IF EXISTS prediction_5day,
    DROP COLUMN IF EXISTS change_percent_5day;

-- 删除实际价格与实际涨跌幅字段
ALTER TABLE knn_batch_predict 
    DROP COLUMN IF EXISTS actual_price_1day,
    DROP COLUMN IF EXISTS actual_price_2day,
    DROP COLUMN IF EXISTS actual_price_3day,
    DROP COLUMN IF EXISTS actual_change_percent_1day,
    DROP COLUMN IF EXISTS actual_change_percent_2day,
    DROP COLUMN IF EXISTS actual_change_percent_3day;

-- 删除验证相关字段
ALTER TABLE knn_batch_predict 
    DROP COLUMN IF EXISTS validation_status,
    DROP COLUMN IF EXISTS validation_date;

-- 删除验证状态检查约束（如存在）
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM pg_constraint 
        WHERE conname = 'chk_validation_status'
    ) THEN
        ALTER TABLE knn_batch_predict DROP CONSTRAINT chk_validation_status;
    END IF;
END $$;

-- 可选：更新列注释，确保仅保留 1/2/3 天预测信息
COMMENT ON COLUMN knn_batch_predict.prediction_1day IS '1天后预测价格';
COMMENT ON COLUMN knn_batch_predict.prediction_2day IS '2天后预测价格';
COMMENT ON COLUMN knn_batch_predict.prediction_3day IS '3天后预测价格';
COMMENT ON COLUMN knn_batch_predict.change_percent_1day IS '1天预测涨跌幅';
COMMENT ON COLUMN knn_batch_predict.change_percent_2day IS '2天预测涨跌幅';
COMMENT ON COLUMN knn_batch_predict.change_percent_3day IS '3天预测涨跌幅';

COMMIT;


