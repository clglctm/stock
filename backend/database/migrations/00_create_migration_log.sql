-- 创建迁移日志表
-- 创建时间: 2025-01-14
-- 版本: v1.0
-- 说明: 用于跟踪数据库迁移的执行状态

-- 创建迁移日志表
CREATE TABLE IF NOT EXISTS migration_log (
    version VARCHAR(50) PRIMARY KEY,
    description TEXT,
    applied_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 添加索引以提升查询性能
CREATE INDEX IF NOT EXISTS idx_migration_log_applied_at ON migration_log(applied_at);
CREATE INDEX IF NOT EXISTS idx_migration_log_version ON migration_log(version);

-- 添加表注释
COMMENT ON TABLE migration_log IS '数据库迁移执行日志表';
COMMENT ON COLUMN migration_log.version IS '迁移版本号';
COMMENT ON COLUMN migration_log.description IS '迁移描述';
COMMENT ON COLUMN migration_log.applied_at IS '应用时间';
COMMENT ON COLUMN migration_log.created_at IS '创建时间';

-- 插入初始记录
INSERT INTO migration_log (version, description) 
VALUES ('00_create_migration_log', '创建迁移日志表')
ON CONFLICT (version) DO NOTHING;
