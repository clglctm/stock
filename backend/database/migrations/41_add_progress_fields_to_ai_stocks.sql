-- 迁移: 为ai_stocks表添加进度追踪字段
-- 版本: 41
-- 日期: 2025-01-15
-- 描述: 添加progress_percentage, processed_stocks, total_stocks字段，用于跟踪AI智能选股的生成进度

-- 添加进度追踪字段
ALTER TABLE ai_stocks 
ADD COLUMN IF NOT EXISTS progress_percentage INTEGER DEFAULT 0 NOT NULL,
ADD COLUMN IF NOT EXISTS processed_stocks INTEGER DEFAULT 0 NOT NULL,
ADD COLUMN IF NOT EXISTS total_stocks INTEGER DEFAULT 0 NOT NULL;

-- 添加注释
COMMENT ON COLUMN ai_stocks.progress_percentage IS '进度百分比 0-100';
COMMENT ON COLUMN ai_stocks.processed_stocks IS '已处理的股票数量';
COMMENT ON COLUMN ai_stocks.total_stocks IS '总股票数量';

-- 添加检查约束，确保进度百分比在0-100之间
DO $$ 
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'ai_stocks_progress_percentage_check') THEN
        ALTER TABLE ai_stocks 
        ADD CONSTRAINT ai_stocks_progress_percentage_check 
        CHECK (progress_percentage >= 0 AND progress_percentage <= 100);
    END IF;
END $$;

-- 为字段添加索引以优化查询性能
CREATE INDEX IF NOT EXISTS idx_ai_stocks_status ON ai_stocks(status);
CREATE INDEX IF NOT EXISTS idx_ai_stocks_created_at ON ai_stocks(created_at DESC);

