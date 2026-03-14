-- 数据库迁移脚本：简化数据源表结构
-- 移除智能选择相关的复杂字段，简化数据库结构

-- 1. 删除旧的复杂表
DROP TABLE IF EXISTS data_source_performance CASCADE;
DROP TABLE IF EXISTS data_source_fallbacks CASCADE;
DROP TABLE IF EXISTS user_data_source_preferences CASCADE;
DROP TABLE IF EXISTS data_source_circuit_breakers CASCADE;

-- 2. 简化 data_source_configs 表
ALTER TABLE data_source_configs 
DROP COLUMN IF EXISTS type,
DROP COLUMN IF EXISTS priority;

-- 添加新字段
ALTER TABLE data_source_configs 
ADD COLUMN IF NOT EXISTS is_default BOOLEAN DEFAULT FALSE;

-- 3. 重命名并简化 data_source_requests 表
-- 先备份现有数据
CREATE TABLE IF NOT EXISTS data_source_requests_backup AS 
SELECT * FROM data_source_requests;

-- 删除旧表
DROP TABLE IF EXISTS data_source_requests CASCADE;

-- 创建新的简化表
CREATE TABLE data_source_requests (
    id SERIAL PRIMARY KEY,
    source_name VARCHAR(100) NOT NULL,
    symbol VARCHAR(20),
    success BOOLEAN NOT NULL,
    response_time DECIMAL(10, 3),
    error_message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 创建索引
CREATE INDEX idx_data_source_requests_source_name ON data_source_requests(source_name);
CREATE INDEX idx_data_source_requests_symbol ON data_source_requests(symbol);
CREATE INDEX idx_data_source_requests_created_at ON data_source_requests(created_at);

-- 4. 创建新的简化状态表
CREATE TABLE IF NOT EXISTS data_source_status (
    id SERIAL PRIMARY KEY,
    source_name VARCHAR(100) NOT NULL,
    status VARCHAR(20) DEFAULT 'unknown',
    last_check TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    response_time DECIMAL(10, 3),
    error_count INTEGER DEFAULT 0,
    success_count INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 创建索引
CREATE INDEX idx_data_source_status_source_name ON data_source_status(source_name);
CREATE INDEX idx_data_source_status_status ON data_source_status(status);

-- 5. 插入默认数据源配置
INSERT INTO data_source_configs (name, enabled, is_default, config) VALUES
('alpha_vantage', true, true, '{"api_key": "", "endpoint": "https://www.alphavantage.co/query", "timeout": 30, "rate_limit": 5, "retry_count": 3, "daily_limit": 500}'),
('akshare', true, false, '{"timeout": 30, "retry_count": 3, "daily_limit": 1000}')
ON CONFLICT (name) DO UPDATE SET
    enabled = EXCLUDED.enabled,
    is_default = EXCLUDED.is_default,
    config = EXCLUDED.config,
    updated_at = CURRENT_TIMESTAMP;

-- 6. 插入初始状态数据
INSERT INTO data_source_status (source_name, status, error_count, success_count) VALUES
('alpha_vantage', 'healthy', 0, 0),
('akshare', 'healthy', 0, 0)
ON CONFLICT (source_name) DO NOTHING;

-- 7. 清理备份表（可选，建议保留一段时间）
-- DROP TABLE IF EXISTS data_source_requests_backup;

-- 完成迁移
COMMENT ON TABLE data_source_configs IS '简化的数据源配置表';
COMMENT ON TABLE data_source_status IS '简化的数据源状态表';
COMMENT ON TABLE data_source_requests IS '简化的数据源请求历史表';

