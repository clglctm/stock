-- 重命名或创建 stock_date 表
-- 用于避免与 stockdatadetail 表（财务数据）混淆
-- 创建时间: 2025-01-21
-- 版本: v1.0

-- 如果 stock_data_detail 表存在，则重命名为 stock_date
-- 如果不存在，则创建新表 stock_date
DO $$
BEGIN
    -- 检查 stock_data_detail 表是否存在
    IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'stock_data_detail') THEN
        -- 表存在，执行重命名
        ALTER TABLE stock_data_detail RENAME TO stock_date;
        
        -- 重命名索引（如果存在）
        IF EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_stock_data_detail_lookup') THEN
            ALTER INDEX idx_stock_data_detail_lookup RENAME TO idx_stock_date_lookup;
        END IF;
        
        IF EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_stock_data_detail_code_period') THEN
            ALTER INDEX idx_stock_data_detail_code_period RENAME TO idx_stock_date_code_period;
        END IF;
        
        IF EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_stock_data_detail_status') THEN
            ALTER INDEX idx_stock_data_detail_status RENAME TO idx_stock_date_status;
        END IF;
        
        RAISE NOTICE '已重命名表 stock_data_detail 为 stock_date';
    ELSE
        -- 表不存在，检查 stock_date 是否已存在
        IF NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'stock_date') THEN
            -- 创建新表 stock_date
            CREATE TABLE stock_date (
                id BIGSERIAL PRIMARY KEY,
                stock_code VARCHAR(10) NOT NULL,
                period VARCHAR(10) NOT NULL DEFAULT 'daily',
                start_date DATE NOT NULL,
                end_date DATE NOT NULL,
                record_count INTEGER DEFAULT 0,
                status VARCHAR(20) DEFAULT 'active',
                created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                
                CONSTRAINT chk_date_range CHECK (end_date >= start_date),
                CONSTRAINT chk_status CHECK (status IN ('active', 'merged', 'verified'))
            );
            
            -- 创建索引
            CREATE INDEX idx_stock_date_lookup ON stock_date(stock_code, period, start_date, end_date);
            CREATE INDEX idx_stock_date_code_period ON stock_date(stock_code, period);
            CREATE INDEX idx_stock_date_status ON stock_date(status);
            
            RAISE NOTICE '已创建新表 stock_date';
        ELSE
            RAISE NOTICE '表 stock_date 已存在，跳过创建';
        END IF;
    END IF;
END $$;

-- 更新表注释
COMMENT ON TABLE stock_date IS '股票数据时间段明细表，记录每只股票的数据覆盖时间段，支持多个不连续时间段片段';
COMMENT ON COLUMN stock_date.stock_code IS '股票代码';
COMMENT ON COLUMN stock_date.period IS '数据周期：daily, weekly, monthly等';
COMMENT ON COLUMN stock_date.start_date IS '时间段起始日期（包含）';
COMMENT ON COLUMN stock_date.end_date IS '时间段结束日期（包含）';
COMMENT ON COLUMN stock_date.record_count IS '该时间段内的记录数';
COMMENT ON COLUMN stock_date.status IS '状态：active-活跃可合并, merged-已合并, verified-已验证完整';
COMMENT ON COLUMN stock_date.created_at IS '创建时间';
COMMENT ON COLUMN stock_date.updated_at IS '更新时间';

