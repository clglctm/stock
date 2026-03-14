-- 更新指数代码迁移脚本
-- 创建时间: 2025-01-19
-- 版本: v1.0
-- 说明: 将stock_kline_data表中的指数代码从错误格式更新为正确格式

-- 备份现有数据
CREATE TABLE IF NOT EXISTS stock_kline_data_backup_20250119 AS 
SELECT * FROM stock_kline_data WHERE stock_code IN ('sh000001', 'sz399001', 'sh000300', 'sz399006');

-- 显示备份数据统计
SELECT 
    stock_code,
    COUNT(*) as record_count,
    MIN(trade_date) as earliest_date,
    MAX(trade_date) as latest_date
FROM stock_kline_data_backup_20250119 
GROUP BY stock_code 
ORDER BY stock_code;

-- 更新指数代码
-- 上证指数: sh000001 -> 1A0001
UPDATE stock_kline_data 
SET stock_code = '1A0001' 
WHERE stock_code = 'sh000001';

-- 深证成指: sz399001 -> 399001  
UPDATE stock_kline_data 
SET stock_code = '399001' 
WHERE stock_code = 'sz399001';

-- 沪深300: sh000300 -> 1B0300
UPDATE stock_kline_data 
SET stock_code = '1B0300' 
WHERE stock_code = 'sh000300';

-- 创业板指: sz399006 -> 399006
UPDATE stock_kline_data 
SET stock_code = '399006' 
WHERE stock_code = 'sz399006';

-- 验证更新结果
SELECT 
    stock_code,
    COUNT(*) as record_count,
    MIN(trade_date) as earliest_date,
    MAX(trade_date) as latest_date
FROM stock_kline_data 
WHERE stock_code IN ('1A0001', '399001', '1B0300', '399006')
GROUP BY stock_code 
ORDER BY stock_code;

-- 检查是否还有旧格式的数据
SELECT COUNT(*) as old_format_count
FROM stock_kline_data 
WHERE stock_code IN ('sh000001', 'sz399001', 'sh000300', 'sz399006');

-- 插入迁移记录
INSERT INTO migration_log (version, description) 
VALUES ('30_update_index_codes', '更新指数代码格式：sh000001->1A0001, sz399001->399001, sh000300->1B0300, sz399006->399006')
ON CONFLICT (version) DO NOTHING;

-- 显示迁移完成信息
SELECT '指数代码迁移完成' as status,
       '备份表: stock_kline_data_backup_20250119' as backup_info,
       '新代码格式: 1A0001, 399001, 1B0300, 399006' as new_codes;
