-- 创建查询性能日志表
-- 用于记录API查询的性能指标

CREATE TABLE IF NOT EXISTS query_performance_log (
    id SERIAL PRIMARY KEY,
    endpoint VARCHAR(100) NOT NULL,
    query_type VARCHAR(50),
    execution_time_ms DECIMAL(10,3) NOT NULL,
    result_count INTEGER DEFAULT 0,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    user_id INTEGER,
    ip_address INET,
    user_agent TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 创建索引以提高查询性能
CREATE INDEX IF NOT EXISTS idx_query_performance_log_endpoint ON query_performance_log(endpoint);
CREATE INDEX IF NOT EXISTS idx_query_performance_log_timestamp ON query_performance_log(timestamp);
CREATE INDEX IF NOT EXISTS idx_query_performance_log_execution_time ON query_performance_log(execution_time_ms);

-- 添加表注释
COMMENT ON TABLE query_performance_log IS 'API查询性能日志表';
COMMENT ON COLUMN query_performance_log.endpoint IS 'API端点名称';
COMMENT ON COLUMN query_performance_log.query_type IS '查询类型';
COMMENT ON COLUMN query_performance_log.execution_time_ms IS '执行时间（毫秒）';
COMMENT ON COLUMN query_performance_log.result_count IS '返回结果数量';
COMMENT ON COLUMN query_performance_log.timestamp IS '查询时间戳';
COMMENT ON COLUMN query_performance_log.user_id IS '用户ID（可选）';
COMMENT ON COLUMN query_performance_log.ip_address IS '客户端IP地址（可选）';
COMMENT ON COLUMN query_performance_log.user_agent IS '用户代理字符串（可选）';
