-- 创建AI智能选股推荐内容表
-- ================================
-- 用于存储AI智能选股分析结果和推荐内容
-- 作者: 股票分析大师团队
-- 版本: v1.0
-- 创建时间: 2025-01-15

CREATE TABLE IF NOT EXISTS ai_stocks (
    id SERIAL PRIMARY KEY,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- AI推荐内容相关字段
    ai_recommendation_content TEXT NOT NULL,  -- AI推荐内容（Markdown格式）
    analysis_type VARCHAR(50) DEFAULT 'comprehensive',  -- 分析类型
    model_used VARCHAR(50) DEFAULT 'deepseek',  -- 使用的AI模型
    
    -- 数据统计字段
    stocks_analyzed INTEGER DEFAULT 0,  -- 分析的股票数量
    data_source VARCHAR(50) DEFAULT 'stock_kline_data',  -- 数据来源
    
    -- 状态字段
    status VARCHAR(20) DEFAULT 'completed',  -- 状态：processing, completed, failed
    error_message TEXT,  -- 错误信息（如果有）
    
    -- 性能统计字段
    analysis_duration_ms INTEGER,  -- 分析耗时（毫秒）
    memory_usage_mb DECIMAL(10,2),  -- 内存使用量（MB）
    
    -- 索引
    CONSTRAINT ai_stocks_status_check CHECK (status IN ('processing', 'completed', 'failed'))
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_ai_stocks_created_at ON ai_stocks(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_ai_stocks_status ON ai_stocks(status);
CREATE INDEX IF NOT EXISTS idx_ai_stocks_analysis_type ON ai_stocks(analysis_type);

-- 添加注释
COMMENT ON TABLE ai_stocks IS 'AI智能选股推荐内容表';
COMMENT ON COLUMN ai_stocks.ai_recommendation_content IS 'AI推荐内容，Markdown格式';
COMMENT ON COLUMN ai_stocks.stocks_analyzed IS '本次分析涉及的股票数量';
COMMENT ON COLUMN ai_stocks.data_source IS '数据来源表名';
COMMENT ON COLUMN ai_stocks.analysis_duration_ms IS '分析耗时，单位毫秒';
COMMENT ON COLUMN ai_stocks.memory_usage_mb IS '分析过程中的内存使用量，单位MB';
