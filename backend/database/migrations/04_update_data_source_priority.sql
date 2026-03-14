-- 数据源优先级切换迁移脚本
-- 将AkShare设为默认数据源，Alpha Vantage设为备用数据源
-- 创建时间: 2025-01-14
-- 版本: v1.0

-- 更新数据源默认配置
-- 将Alpha Vantage设为非默认
UPDATE data_source_configs 
SET is_default = false, 
    updated_at = CURRENT_TIMESTAMP 
WHERE name = 'alpha_vantage';

-- 将AkShare设为默认
UPDATE data_source_configs 
SET is_default = true, 
    updated_at = CURRENT_TIMESTAMP 
WHERE name = 'akshare';

-- 验证更新结果
SELECT name, enabled, is_default, updated_at 
FROM data_source_configs 
ORDER BY is_default DESC, name;

-- 添加注释说明
COMMENT ON TABLE data_source_configs IS '数据源配置表 - AkShare为默认数据源，Alpha Vantage为备用数据源';

-- 完成迁移
SELECT '数据源优先级切换完成: AkShare设为默认数据源' as migration_status;
