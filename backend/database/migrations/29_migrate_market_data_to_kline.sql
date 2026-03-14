-- 数据迁移脚本：将market_data表中的指数数据迁移到stock_kline_data表
-- 创建时间: 2025-01-15
-- 版本: v1.0
-- 说明: 将上证指数、深证成指、沪深300、创业板指的数据从market_data表迁移到stock_kline_data表

-- 开始事务
BEGIN;

-- 记录迁移开始
INSERT INTO migration_log (version, description) 
VALUES ('29_migrate_market_data_to_kline', '将market_data表中的指数数据迁移到stock_kline_data表')
ON CONFLICT (version) DO NOTHING;

-- 创建临时表用于记录迁移统计
CREATE TEMP TABLE IF NOT EXISTS migration_stats (
    index_code VARCHAR(10),
    index_name VARCHAR(50),
    source_count INTEGER,
    migrated_count INTEGER,
    skipped_count INTEGER
);

-- 迁移数据的主要逻辑
DO $$
DECLARE
    rec RECORD;
    total_migrated INTEGER := 0;
    total_skipped INTEGER := 0;
    index_stats RECORD;
BEGIN
    RAISE NOTICE '开始迁移market_data表数据到stock_kline_data表...';
    
    -- 遍历每个指数进行迁移
    FOR index_stats IN 
        SELECT DISTINCT index_code, index_name 
        FROM market_data 
        ORDER BY index_code
    LOOP
        RAISE NOTICE '正在迁移指数: % (%)', index_stats.index_name, index_stats.index_code;
        
        -- 迁移当前指数的数据
        WITH migration_data AS (
            INSERT INTO stock_kline_data (
                stock_code,
                period,
                trade_date,
                open_price,
                close_price,
                high_price,
                low_price,
                volume,
                turnover,
                created_at,
                updated_at
            )
            SELECT 
                md.index_code as stock_code,
                'daily' as period,
                md.trade_date,
                md.open_price,
                md.close_price,
                md.high_price,
                md.low_price,
                md.volume,
                md.turnover,
                md.created_at,
                md.updated_at
            FROM market_data md
            WHERE md.index_code = index_stats.index_code
            ON CONFLICT (stock_code, period, trade_date) DO NOTHING
            RETURNING 1
        )
        SELECT COUNT(*) INTO total_migrated
        FROM migration_data;
        
        -- 统计跳过的记录（已存在的记录）
        SELECT COUNT(*) INTO total_skipped
        FROM market_data md
        WHERE md.index_code = index_stats.index_code
        AND EXISTS (
            SELECT 1 FROM stock_kline_data skd 
            WHERE skd.stock_code = md.index_code 
            AND skd.period = 'daily' 
            AND skd.trade_date = md.trade_date
        );
        
        -- 记录统计信息
        INSERT INTO migration_stats (index_code, index_name, source_count, migrated_count, skipped_count)
        VALUES (
            index_stats.index_code,
            index_stats.index_name,
            (SELECT COUNT(*) FROM market_data WHERE index_code = index_stats.index_code),
            total_migrated,
            total_skipped
        );
        
        RAISE NOTICE '指数 % 迁移完成: 源数据 %, 迁移 %, 跳过 %', 
            index_stats.index_name, 
            (SELECT COUNT(*) FROM market_data WHERE index_code = index_stats.index_code),
            total_migrated, 
            total_skipped;
    END LOOP;
    
    -- 显示总体迁移统计
    RAISE NOTICE '=== 迁移完成统计 ===';
    FOR rec IN SELECT * FROM migration_stats ORDER BY index_code LOOP
        RAISE NOTICE '指数: % (%) - 源数据: %, 迁移: %, 跳过: %', 
            rec.index_name, rec.index_code, rec.source_count, rec.migrated_count, rec.skipped_count;
    END LOOP;
    
    -- 验证迁移结果
    RAISE NOTICE '=== 迁移验证 ===';
    RAISE NOTICE 'market_data表总记录数: %', (SELECT COUNT(*) FROM market_data);
    RAISE NOTICE 'stock_kline_data表中指数记录数: %', (
        SELECT COUNT(*) FROM stock_kline_data 
        WHERE stock_code IN ('sh000001', 'sz399001', 'sh000300', 'sz399006') 
        AND period = 'daily'
    );
    
END $$;

-- 创建索引以提升查询性能（如果不存在）
CREATE INDEX IF NOT EXISTS idx_stock_kline_data_stock_code_period 
ON stock_kline_data(stock_code, period);

CREATE INDEX IF NOT EXISTS idx_stock_kline_data_trade_date_period 
ON stock_kline_data(trade_date, period);

-- 添加表注释
COMMENT ON COLUMN stock_kline_data.stock_code IS '股票代码（指数数据迁移后，指数代码作为股票代码存储）';

-- 验证迁移结果
DO $$
DECLARE
    market_data_count INTEGER;
    kline_data_count INTEGER;
    expected_count INTEGER;
BEGIN
    -- 获取源数据总数
    SELECT COUNT(*) INTO market_data_count FROM market_data;
    
    -- 获取目标表中指数数据总数
    SELECT COUNT(*) INTO kline_data_count 
    FROM stock_kline_data 
    WHERE stock_code IN ('sh000001', 'sz399001', 'sh000300', 'sz399006') 
    AND period = 'daily';
    
    -- 计算期望的迁移数量（考虑可能的重复数据）
    expected_count := market_data_count;
    
    RAISE NOTICE '=== 最终验证结果 ===';
    RAISE NOTICE 'market_data表记录数: %', market_data_count;
    RAISE NOTICE 'stock_kline_data表指数记录数: %', kline_data_count;
    RAISE NOTICE '期望迁移数量: %', expected_count;
    
    IF kline_data_count >= expected_count THEN
        RAISE NOTICE '✓ 迁移成功！目标表记录数符合预期';
    ELSE
        RAISE NOTICE '⚠ 迁移可能不完整，请检查数据';
    END IF;
END $$;

-- 提交事务
COMMIT;

-- 显示迁移完成信息
SELECT 
    '数据迁移完成' as status,
    'market_data -> stock_kline_data' as migration_path,
    NOW() as completed_at;
