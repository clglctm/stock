-- ============================================================================
-- KNN批量统计表 (KNN_TJ)
-- 版本: v1.0
-- 创建时间: 2025-01-14
-- 描述: 存储批量统计结果，记录方向、1天、2天、3天的准确率统计
-- ============================================================================

-- 创建knn_tj表
CREATE TABLE IF NOT EXISTS knn_tj (
    id BIGSERIAL PRIMARY KEY,
    
    -- 统计字段
    total_count INTEGER NOT NULL DEFAULT 0,
    direction_correct_count INTEGER NOT NULL DEFAULT 0,
    direction_percent DECIMAL(5, 3) NOT NULL DEFAULT 0.000,
    day1_correct_count INTEGER NOT NULL DEFAULT 0,
    day1_percent DECIMAL(5, 3) NOT NULL DEFAULT 0.000,
    day2_correct_count INTEGER NOT NULL DEFAULT 0,
    day2_percent DECIMAL(5, 3) NOT NULL DEFAULT 0.000,
    day3_correct_count INTEGER NOT NULL DEFAULT 0,
    day3_percent DECIMAL(5, 3) NOT NULL DEFAULT 0.000,
    
    -- 时间戳
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- 约束：确保百分比在0-1之间，次数为非负整数
    CONSTRAINT chk_direction_percent CHECK (direction_percent >= 0 AND direction_percent <= 1),
    CONSTRAINT chk_day1_percent CHECK (day1_percent >= 0 AND day1_percent <= 1),
    CONSTRAINT chk_day2_percent CHECK (day2_percent >= 0 AND day2_percent <= 1),
    CONSTRAINT chk_day3_percent CHECK (day3_percent >= 0 AND day3_percent <= 1),
    CONSTRAINT chk_total_count CHECK (total_count >= 0),
    CONSTRAINT chk_direction_correct CHECK (direction_correct_count >= 0),
    CONSTRAINT chk_day1_correct CHECK (day1_correct_count >= 0),
    CONSTRAINT chk_day2_correct CHECK (day2_correct_count >= 0),
    CONSTRAINT chk_day3_correct CHECK (day3_correct_count >= 0)
);

-- 创建索引以优化查询性能
CREATE INDEX IF NOT EXISTS idx_knn_tj_created_at ON knn_tj(created_at DESC);

-- 添加表注释
COMMENT ON TABLE knn_tj IS 'KNN批量统计表 - 存储批量预测结果的统计信息';
COMMENT ON COLUMN knn_tj.id IS '自动生成的唯一序号';
COMMENT ON COLUMN knn_tj.total_count IS '总数';
COMMENT ON COLUMN knn_tj.direction_correct_count IS '正确方向次数';
COMMENT ON COLUMN knn_tj.direction_percent IS '正确方向百分比（存储为小数，如0.882表示88.2%）';
COMMENT ON COLUMN knn_tj.day1_correct_count IS '1天正确次数';
COMMENT ON COLUMN knn_tj.day1_percent IS '1天百分比（存储为小数，如0.882表示88.2%）';
COMMENT ON COLUMN knn_tj.day2_correct_count IS '2天正确次数';
COMMENT ON COLUMN knn_tj.day2_percent IS '2天百分比（存储为小数，如0.882表示88.2%）';
COMMENT ON COLUMN knn_tj.day3_correct_count IS '3天正确次数';
COMMENT ON COLUMN knn_tj.day3_percent IS '3天百分比（存储为小数，如0.882表示88.2%）';
COMMENT ON COLUMN knn_tj.created_at IS '创建时间';
COMMENT ON COLUMN knn_tj.updated_at IS '更新时间';

-- 创建更新时间触发器函数（如果不存在）
CREATE OR REPLACE FUNCTION update_knn_tj_timestamp()
RETURNS TRIGGER AS $body$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$body$ LANGUAGE plpgsql;

-- 为表添加更新时间触发器（如果不存在）
DROP TRIGGER IF EXISTS trigger_update_knn_tj_timestamp ON knn_tj;

CREATE TRIGGER trigger_update_knn_tj_timestamp
BEFORE UPDATE ON knn_tj
FOR EACH ROW
EXECUTE FUNCTION update_knn_tj_timestamp();

-- 完成
SELECT 
    'KNN TJ Table Created Successfully!' as status,
    COUNT(*) as initial_records
FROM knn_tj;

