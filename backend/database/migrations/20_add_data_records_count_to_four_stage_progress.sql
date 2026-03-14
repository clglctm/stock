-- 为四阶段进度跟踪表添加数据条数字段
-- 创建时间: 2025-01-25
-- 版本: v4.1
-- 说明: 添加data_records_count字段用于跟踪获取到的数据条数

-- 添加数据条数字段
ALTER TABLE four_stage_progress 
ADD COLUMN IF NOT EXISTS data_records_count INTEGER NOT NULL DEFAULT 0;

-- 添加约束
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.table_constraints 
        WHERE constraint_name = 'chk_data_records_count' 
        AND table_name = 'four_stage_progress'
    ) THEN
        ALTER TABLE four_stage_progress 
        ADD CONSTRAINT chk_data_records_count 
        CHECK (data_records_count >= 0);
    END IF;
END $$;

-- 添加注释
COMMENT ON COLUMN four_stage_progress.data_records_count IS '获取到的数据条数';

-- 更新现有数据，将data_records_count设置为success_count的值（作为初始值）
UPDATE four_stage_progress 
SET data_records_count = success_count 
WHERE data_records_count = 0 AND success_count > 0;
