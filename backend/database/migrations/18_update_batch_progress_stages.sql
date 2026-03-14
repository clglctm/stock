-- 更新批量更新进度表，支持四步骤进度跟踪
-- 创建时间: 2025-01-24
-- 版本: v3.3
-- 说明: 为仪表盘式进度显示功能添加四步骤进度跟踪支持

-- 添加阶段级进度跟踪字段
ALTER TABLE batch_update_progress 
ADD COLUMN IF NOT EXISTS stage_progress JSONB DEFAULT '{}',
ADD COLUMN IF NOT EXISTS stage_stats JSONB DEFAULT '{}',
ADD COLUMN IF NOT EXISTS active_stage VARCHAR(20);

-- 更新现有数据，将旧阶段名称映射到新阶段名称
UPDATE batch_update_progress 
SET current_stage = CASE 
    WHEN current_stage = 'fetching' THEN 'stock_data_update'
    WHEN current_stage = 'calculating' THEN 'roc_table_update'
    WHEN current_stage = 'updating' THEN 'magic_sort_update'
    ELSE current_stage
END,
active_stage = CASE 
    WHEN current_stage = 'fetching' THEN 'stock_data_update'
    WHEN current_stage = 'calculating' THEN 'roc_table_update'
    WHEN current_stage = 'updating' THEN 'magic_sort_update'
    ELSE current_stage
END
WHERE current_stage IN ('fetching', 'calculating', 'updating');

-- 更新进度表约束，支持新的阶段
ALTER TABLE batch_update_progress 
DROP CONSTRAINT IF EXISTS chk_batch_update_stage;

ALTER TABLE batch_update_progress 
ADD CONSTRAINT chk_batch_update_stage 
CHECK (current_stage IN (
    'pending', 
    'stock_data_update', 
    'roc_table_update', 
    'roe_table_update', 
    'magic_sort_update', 
    'completed', 
    'cancelled'
));

-- 添加active_stage字段约束
ALTER TABLE batch_update_progress 
ADD CONSTRAINT chk_batch_update_active_stage 
CHECK (active_stage IN (
    'pending', 
    'stock_data_update', 
    'roc_table_update', 
    'roe_table_update', 
    'magic_sort_update', 
    'completed', 
    'cancelled'
) OR active_stage IS NULL);

-- 添加注释
COMMENT ON COLUMN batch_update_progress.stage_progress IS '各阶段进度详情JSON，包含每个阶段的进度百分比、处理数量等';
COMMENT ON COLUMN batch_update_progress.stage_stats IS '各阶段统计信息JSON，包含每个阶段的成功/失败数量、平均耗时等';
COMMENT ON COLUMN batch_update_progress.active_stage IS '当前活跃阶段，用于仪表盘显示';

-- 创建索引优化查询性能
CREATE INDEX IF NOT EXISTS idx_batch_update_progress_active_stage 
ON batch_update_progress(active_stage);

CREATE INDEX IF NOT EXISTS idx_batch_update_progress_stage_progress 
ON batch_update_progress USING GIN(stage_progress);

CREATE INDEX IF NOT EXISTS idx_batch_update_progress_stage_stats 
ON batch_update_progress USING GIN(stage_stats);

-- 更新现有记录的默认值
UPDATE batch_update_progress 
SET stage_progress = '{}', 
    stage_stats = '{}',
    active_stage = current_stage
WHERE stage_progress IS NULL OR stage_stats IS NULL OR active_stage IS NULL;
