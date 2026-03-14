-- 批量更新功能数据库表
-- 创建时间: 2025-01-15
-- 版本: v3.3
-- 说明: 为神奇排序批量更新功能添加任务管理和进度跟踪表

-- 批量更新任务表
CREATE TABLE IF NOT EXISTS batch_update_tasks (
    task_id VARCHAR(36) PRIMARY KEY,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    total_stocks INTEGER NOT NULL,
    processed_stocks INTEGER DEFAULT 0,
    error_count INTEGER DEFAULT 0,
    success_count INTEGER DEFAULT 0,
    force_refresh BOOLEAN DEFAULT FALSE,
    batch_size INTEGER DEFAULT 10,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,
    error_message TEXT,
    
    -- 添加约束
    CONSTRAINT chk_batch_update_status CHECK (status IN ('pending', 'running', 'completed', 'failed', 'cancelled')),
    CONSTRAINT chk_batch_update_total_stocks CHECK (total_stocks > 0),
    CONSTRAINT chk_batch_update_processed_stocks CHECK (processed_stocks >= 0),
    CONSTRAINT chk_batch_update_error_count CHECK (error_count >= 0),
    CONSTRAINT chk_batch_update_success_count CHECK (success_count >= 0),
    CONSTRAINT chk_batch_update_batch_size CHECK (batch_size > 0 AND batch_size <= 100)
);

-- 批量更新进度表
CREATE TABLE IF NOT EXISTS batch_update_progress (
    task_id VARCHAR(36) PRIMARY KEY,
    current_stage VARCHAR(20) NOT NULL,
    current_stock VARCHAR(10),
    estimated_time_remaining INTEGER DEFAULT 0,
    last_update_time TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- 外键约束
    FOREIGN KEY (task_id) REFERENCES batch_update_tasks(task_id) ON DELETE CASCADE,
    
    -- 添加约束
    CONSTRAINT chk_batch_update_stage CHECK (current_stage IN ('fetching', 'calculating', 'updating', 'completed')),
    CONSTRAINT chk_batch_update_estimated_time CHECK (estimated_time_remaining >= 0)
);

-- 批量更新详细日志表（可选，用于调试和审计）
CREATE TABLE IF NOT EXISTS batch_update_logs (
    id SERIAL PRIMARY KEY,
    task_id VARCHAR(36) NOT NULL,
    stock_code VARCHAR(10) NOT NULL,
    stage VARCHAR(20) NOT NULL,
    status VARCHAR(20) NOT NULL,
    message TEXT,
    execution_time_ms INTEGER,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- 外键约束
    FOREIGN KEY (task_id) REFERENCES batch_update_tasks(task_id) ON DELETE CASCADE,
    
    -- 添加约束
    CONSTRAINT chk_batch_update_log_stage CHECK (stage IN ('fetching', 'calculating', 'updating')),
    CONSTRAINT chk_batch_update_log_status CHECK (status IN ('success', 'error', 'warning')),
    CONSTRAINT chk_batch_update_log_execution_time CHECK (execution_time_ms >= 0)
);

-- 创建性能优化索引
-- 任务表索引
CREATE INDEX IF NOT EXISTS idx_batch_update_tasks_status ON batch_update_tasks(status);
CREATE INDEX IF NOT EXISTS idx_batch_update_tasks_created_at ON batch_update_tasks(created_at);
CREATE INDEX IF NOT EXISTS idx_batch_update_tasks_completed_at ON batch_update_tasks(completed_at);

-- 进度表索引
CREATE INDEX IF NOT EXISTS idx_batch_update_progress_stage ON batch_update_progress(current_stage);
CREATE INDEX IF NOT EXISTS idx_batch_update_progress_last_update ON batch_update_progress(last_update_time);

-- 日志表索引
CREATE INDEX IF NOT EXISTS idx_batch_update_logs_task_id ON batch_update_logs(task_id);
CREATE INDEX IF NOT EXISTS idx_batch_update_logs_stock_code ON batch_update_logs(stock_code);
CREATE INDEX IF NOT EXISTS idx_batch_update_logs_stage ON batch_update_logs(stage);
CREATE INDEX IF NOT EXISTS idx_batch_update_logs_status ON batch_update_logs(status);
CREATE INDEX IF NOT EXISTS idx_batch_update_logs_created_at ON batch_update_logs(created_at);

-- 创建更新时间触发器函数（如果不存在）
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- 为进度表添加更新时间触发器
CREATE TRIGGER update_batch_update_progress_updated_at 
    BEFORE UPDATE ON batch_update_progress 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- 添加注释
COMMENT ON TABLE batch_update_tasks IS '批量更新任务表，用于管理神奇排序批量更新任务';
COMMENT ON TABLE batch_update_progress IS '批量更新进度表，用于跟踪任务执行进度';
COMMENT ON TABLE batch_update_logs IS '批量更新日志表，用于记录详细的执行日志';

COMMENT ON COLUMN batch_update_tasks.task_id IS '任务唯一标识符';
COMMENT ON COLUMN batch_update_tasks.status IS '任务状态：pending, running, completed, failed, cancelled';
COMMENT ON COLUMN batch_update_tasks.total_stocks IS '总股票数量';
COMMENT ON COLUMN batch_update_tasks.processed_stocks IS '已处理股票数量';
COMMENT ON COLUMN batch_update_tasks.error_count IS '错误数量';
COMMENT ON COLUMN batch_update_tasks.success_count IS '成功数量';
COMMENT ON COLUMN batch_update_tasks.force_refresh IS '是否强制刷新所有数据';
COMMENT ON COLUMN batch_update_tasks.batch_size IS '批处理大小';

COMMENT ON COLUMN batch_update_progress.current_stage IS '当前处理阶段：fetching, calculating, updating, completed';
COMMENT ON COLUMN batch_update_progress.current_stock IS '当前处理的股票代码';
COMMENT ON COLUMN batch_update_progress.estimated_time_remaining IS '预计剩余时间（秒）';

COMMENT ON COLUMN batch_update_logs.stage IS '处理阶段：fetching, calculating, updating';
COMMENT ON COLUMN batch_update_logs.status IS '处理状态：success, error, warning';
COMMENT ON COLUMN batch_update_logs.execution_time_ms IS '执行时间（毫秒）';
