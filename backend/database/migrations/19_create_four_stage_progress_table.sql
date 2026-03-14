-- 创建四阶段进度跟踪表
-- 创建时间: 2025-01-25
-- 版本: v4.0
-- 说明: 支持四阶段批量更新的进度跟踪

CREATE TABLE IF NOT EXISTS four_stage_progress (
    id SERIAL PRIMARY KEY,
    task_id VARCHAR(255) NOT NULL,
    stage_key VARCHAR(50) NOT NULL,
    stage_name VARCHAR(100) NOT NULL,
    description TEXT,
    icon VARCHAR(10),
    stage_order INTEGER NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    progress_percentage DECIMAL(5,2) NOT NULL DEFAULT 0.00,
    processed_stocks INTEGER NOT NULL DEFAULT 0,
    total_stocks INTEGER NOT NULL DEFAULT 0,
    success_count INTEGER NOT NULL DEFAULT 0,
    error_count INTEGER NOT NULL DEFAULT 0,
    data_records_count INTEGER NOT NULL DEFAULT 0,
    start_time TIMESTAMP WITH TIME ZONE,
    end_time TIMESTAMP WITH TIME ZONE,
    current_stock VARCHAR(20),
    last_update_time TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- 添加约束
    CONSTRAINT chk_stage_key CHECK (stage_key IN ('stock_data_update', 'roc_table_update', 'roe_table_update', 'magic_sort_update')),
    CONSTRAINT chk_stage_status CHECK (status IN ('pending', 'active', 'completed', 'error')),
    CONSTRAINT chk_progress_percentage CHECK (progress_percentage >= 0 AND progress_percentage <= 100),
    CONSTRAINT chk_stage_order CHECK (stage_order >= 1 AND stage_order <= 4),
    CONSTRAINT chk_processed_stocks CHECK (processed_stocks >= 0),
    CONSTRAINT chk_total_stocks CHECK (total_stocks >= 0),
    CONSTRAINT chk_success_count CHECK (success_count >= 0),
    CONSTRAINT chk_error_count CHECK (error_count >= 0),
    CONSTRAINT chk_data_records_count CHECK (data_records_count >= 0),
    CONSTRAINT chk_processed_vs_total CHECK (processed_stocks <= total_stocks)
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_four_stage_progress_task_id ON four_stage_progress(task_id);
CREATE INDEX IF NOT EXISTS idx_four_stage_progress_stage_key ON four_stage_progress(stage_key);
CREATE INDEX IF NOT EXISTS idx_four_stage_progress_status ON four_stage_progress(status);
CREATE INDEX IF NOT EXISTS idx_four_stage_progress_task_stage ON four_stage_progress(task_id, stage_key);

-- 创建复合主键（防止重复记录）
-- ALTER TABLE four_stage_progress ADD CONSTRAINT pk_four_stage_progress_task_stage 
-- PRIMARY KEY (task_id, stage_key);

-- 添加注释
COMMENT ON TABLE four_stage_progress IS '四阶段批量更新进度跟踪表';
COMMENT ON COLUMN four_stage_progress.task_id IS '任务ID';
COMMENT ON COLUMN four_stage_progress.stage_key IS '阶段键值';
COMMENT ON COLUMN four_stage_progress.stage_name IS '阶段名称';
COMMENT ON COLUMN four_stage_progress.description IS '阶段描述';
COMMENT ON COLUMN four_stage_progress.icon IS '阶段图标';
COMMENT ON COLUMN four_stage_progress.stage_order IS '阶段顺序';
COMMENT ON COLUMN four_stage_progress.status IS '阶段状态';
COMMENT ON COLUMN four_stage_progress.progress_percentage IS '进度百分比';
COMMENT ON COLUMN four_stage_progress.processed_stocks IS '已处理股票数';
COMMENT ON COLUMN four_stage_progress.total_stocks IS '总股票数';
COMMENT ON COLUMN four_stage_progress.success_count IS '成功数量';
COMMENT ON COLUMN four_stage_progress.error_count IS '失败数量';
COMMENT ON COLUMN four_stage_progress.data_records_count IS '获取到的数据条数';
COMMENT ON COLUMN four_stage_progress.start_time IS '阶段开始时间';
COMMENT ON COLUMN four_stage_progress.end_time IS '阶段结束时间';
COMMENT ON COLUMN four_stage_progress.current_stock IS '当前处理的股票代码';
COMMENT ON COLUMN four_stage_progress.last_update_time IS '最后更新时间';
