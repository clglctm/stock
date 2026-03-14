-- 数据同步系统表结构
-- 创建时间: 2025-01-20
-- 功能: 支持本地数据仓库系统的数据跟踪和质量监控

-- 1. 数据同步历史表
CREATE TABLE IF NOT EXISTS data_sync_history (
    id BIGSERIAL PRIMARY KEY,
    stock_code VARCHAR(10) NOT NULL,
    sync_date DATE NOT NULL,
    sync_type VARCHAR(20) NOT NULL, -- 'manual_import', 'incremental_update', 'batch_update'
    data_source VARCHAR(32) NOT NULL, -- 'akshare', 'eastmoney', 'manual_csv', etc.
    record_count INTEGER DEFAULT 0,
    start_date DATE,
    end_date DATE,
    status VARCHAR(20) NOT NULL DEFAULT 'pending', -- 'pending', 'processing', 'completed', 'failed'
    error_message TEXT,
    execution_time_seconds DECIMAL(10, 3),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    created_by VARCHAR(50)
);

-- 索引
CREATE INDEX IF NOT EXISTS idx_data_sync_history_stock ON data_sync_history(stock_code);
CREATE INDEX IF NOT EXISTS idx_data_sync_history_date ON data_sync_history(sync_date);
CREATE INDEX IF NOT EXISTS idx_data_sync_history_status ON data_sync_history(status);

-- 2. 数据质量检查表
CREATE TABLE IF NOT EXISTS data_quality_check (
    id BIGSERIAL PRIMARY KEY,
    stock_code VARCHAR(10) NOT NULL,
    check_date DATE NOT NULL,
    data_period VARCHAR(20) NOT NULL, -- 'daily', 'weekly', 'monthly'
    coverage_rate DECIMAL(5, 2), -- 数据覆盖率 (0-100)
    completeness_score DECIMAL(5, 2), -- 数据完整度评分 (0-100)
    consistency_score DECIMAL(5, 2), -- 数据一致性评分 (0-100)
    accuracy_score DECIMAL(5, 2), -- 数据准确性评分 (0-100)
    overall_quality_score DECIMAL(5, 2), -- 综合质量评分 (0-100)
    missing_dates TEXT[], -- 缺失的交易日列表
    anomaly_records TEXT[], -- 异常数据记录
    check_result JSONB, -- 详细的检查结果
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 索引
CREATE INDEX IF NOT EXISTS idx_data_quality_check_stock ON data_quality_check(stock_code);
CREATE INDEX IF NOT EXISTS idx_data_quality_check_date ON data_quality_check(check_date);

-- 3. 数据源统计表
CREATE TABLE IF NOT EXISTS data_source_statistics (
    id BIGSERIAL PRIMARY KEY,
    data_source VARCHAR(32) NOT NULL,
    stat_date DATE NOT NULL,
    total_stocks INTEGER DEFAULT 0,
    updated_stocks INTEGER DEFAULT 0,
    successful_updates INTEGER DEFAULT 0,
    failed_updates INTEGER DEFAULT 0,
    total_records INTEGER DEFAULT 0,
    avg_update_time_seconds DECIMAL(10, 3),
    success_rate DECIMAL(5, 2),
    last_update_time TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 索引
CREATE INDEX IF NOT EXISTS idx_data_source_statistics_source ON data_source_statistics(data_source);
CREATE INDEX IF NOT EXISTS idx_data_source_statistics_date ON data_source_statistics(stat_date);

-- 4. 数据导入历史表
CREATE TABLE IF NOT EXISTS data_import_history (
    id BIGSERIAL PRIMARY KEY,
    import_batch_id VARCHAR(50) UNIQUE NOT NULL,
    import_type VARCHAR(20) NOT NULL, -- 'csv', 'excel', 'manual'
    file_name VARCHAR(255),
    file_size BIGINT,
    total_stocks INTEGER DEFAULT 0,
    processed_stocks INTEGER DEFAULT 0,
    successful_stocks INTEGER DEFAULT 0,
    failed_stocks INTEGER DEFAULT 0,
    total_records INTEGER DEFAULT 0,
    start_date DATE,
    end_date DATE,
    status VARCHAR(20) NOT NULL DEFAULT 'pending', -- 'pending', 'processing', 'completed', 'failed'
    error_message TEXT,
    import_config JSONB, -- 导入配置信息
    execution_time_seconds DECIMAL(10, 3),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 索引
CREATE INDEX IF NOT EXISTS idx_data_import_history_batch ON data_import_history(import_batch_id);
CREATE INDEX IF NOT EXISTS idx_data_import_history_status ON data_import_history(status);
CREATE INDEX IF NOT EXISTS idx_data_import_history_date ON data_import_history(created_at);

-- 5. 股票数据覆盖统计表（用于快速查询数据覆盖情况）
CREATE TABLE IF NOT EXISTS stock_data_coverage (
    stock_code VARCHAR(10) NOT NULL,
    period VARCHAR(20) NOT NULL,
    total_days INTEGER DEFAULT 0,
    covered_days INTEGER DEFAULT 0,
    coverage_rate DECIMAL(5, 2) DEFAULT 0,
    earliest_date DATE,
    latest_date DATE,
    last_update_date DATE,
    quality_score DECIMAL(5, 2) DEFAULT 0,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (stock_code, period)
);

-- 索引
CREATE INDEX IF NOT EXISTS idx_stock_data_coverage_stock ON stock_data_coverage(stock_code);
CREATE INDEX IF NOT EXISTS idx_stock_data_coverage_score ON stock_data_coverage(quality_score);

-- 添加注释
COMMENT ON TABLE data_sync_history IS '数据同步历史记录表';
COMMENT ON TABLE data_quality_check IS '数据质量检查记录表';
COMMENT ON TABLE data_source_statistics IS '数据源统计数据表';
COMMENT ON TABLE data_import_history IS '数据导入历史记录表';
COMMENT ON TABLE stock_data_coverage IS '股票数据覆盖统计表';
