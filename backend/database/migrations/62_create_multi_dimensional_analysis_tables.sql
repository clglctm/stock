-- ============================================================================
-- 多维价格分析结果存储表
-- 版本: v1.0
-- 创建时间: 2025-01-28
-- 描述: 存储多维价格分析的结果数据，包括支撑阻力位、周期检测、形态识别
-- ============================================================================

-- 创建多维价格分析结果主表
CREATE TABLE IF NOT EXISTS multi_dimensional_analysis_results (
    id BIGSERIAL PRIMARY KEY,
    
    -- 股票代码和周期
    stock_code VARCHAR(10) NOT NULL,
    period VARCHAR(10) NOT NULL DEFAULT 'daily',
    
    -- 分析时间范围
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    
    -- 分析结果（JSONB格式存储）
    analysis_result JSONB NOT NULL,
    
    -- 分析状态
    status VARCHAR(20) NOT NULL DEFAULT 'completed', -- completed, processing, failed
    error_message TEXT,
    
    -- 时间戳
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- 唯一约束：同一股票同一周期同一时间范围只能有一条记录
    UNIQUE(stock_code, period, start_date, end_date)
);

-- 创建支撑阻力位数据表
CREATE TABLE IF NOT EXISTS pivot_point_levels (
    id BIGSERIAL PRIMARY KEY,
    
    -- 关联到主表
    analysis_id BIGINT REFERENCES multi_dimensional_analysis_results(id) ON DELETE CASCADE,
    
    -- 股票代码和日期
    stock_code VARCHAR(10) NOT NULL,
    trade_date DATE NOT NULL,
    
    -- 支撑阻力位数据
    pivot_base DECIMAL(10, 3),
    resistance_1 DECIMAL(10, 3),
    resistance_2 DECIMAL(10, 3),
    support_1 DECIMAL(10, 3),
    support_2 DECIMAL(10, 3),
    
    -- 动态参数
    alpha_factor DECIMAL(10, 6), -- 成交量波动率因子
    market_regime VARCHAR(20), -- trending, ranging
    
    -- 时间戳
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 创建小波周期检测结果表
CREATE TABLE IF NOT EXISTS wavelet_cycle_detection (
    id BIGSERIAL PRIMARY KEY,
    
    -- 关联到主表
    analysis_id BIGINT REFERENCES multi_dimensional_analysis_results(id) ON DELETE CASCADE,
    
    -- 股票代码
    stock_code VARCHAR(10) NOT NULL,
    
    -- 周期信息
    cycle_period_days INTEGER NOT NULL, -- 周期天数
    cycle_scale DECIMAL(10, 3), -- 小波尺度
    cycle_power DECIMAL(15, 6), -- 周期功率
    cycle_significance DECIMAL(5, 3), -- 显著性（0-1）
    cycle_stability DECIMAL(5, 3), -- 稳定性（0-1）
    
    -- 周期时间范围
    cycle_start_date DATE,
    cycle_end_date DATE,
    
    -- 时间戳
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 创建价格形态识别结果表
CREATE TABLE IF NOT EXISTS price_pattern_recognition (
    id BIGSERIAL PRIMARY KEY,
    
    -- 关联到主表
    analysis_id BIGINT REFERENCES multi_dimensional_analysis_results(id) ON DELETE CASCADE,
    
    -- 股票代码
    stock_code VARCHAR(10) NOT NULL,
    
    -- 形态信息
    pattern_type VARCHAR(50) NOT NULL, -- cup_handle, head_shoulders, double_top, double_bottom等
    pattern_confidence DECIMAL(5, 3) NOT NULL, -- 置信度（0-1）
    
    -- 形态时间范围
    pattern_start_date DATE NOT NULL,
    pattern_end_date DATE NOT NULL,
    
    -- 形态特征（JSONB格式）
    pattern_features JSONB,
    
    -- 时间戳
    detected_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 创建索引以优化查询性能
CREATE INDEX IF NOT EXISTS idx_multi_dim_analysis_stock_code ON multi_dimensional_analysis_results(stock_code);
CREATE INDEX IF NOT EXISTS idx_multi_dim_analysis_period ON multi_dimensional_analysis_results(period);
CREATE INDEX IF NOT EXISTS idx_multi_dim_analysis_dates ON multi_dimensional_analysis_results(start_date, end_date);
CREATE INDEX IF NOT EXISTS idx_multi_dim_analysis_created ON multi_dimensional_analysis_results(created_at DESC);

CREATE INDEX IF NOT EXISTS idx_pivot_levels_stock_date ON pivot_point_levels(stock_code, trade_date);
CREATE INDEX IF NOT EXISTS idx_pivot_levels_analysis ON pivot_point_levels(analysis_id);

CREATE INDEX IF NOT EXISTS idx_wavelet_stock ON wavelet_cycle_detection(stock_code);
CREATE INDEX IF NOT EXISTS idx_wavelet_analysis ON wavelet_cycle_detection(analysis_id);
CREATE INDEX IF NOT EXISTS idx_wavelet_period ON wavelet_cycle_detection(cycle_period_days);

CREATE INDEX IF NOT EXISTS idx_pattern_stock ON price_pattern_recognition(stock_code);
CREATE INDEX IF NOT EXISTS idx_pattern_analysis ON price_pattern_recognition(analysis_id);
CREATE INDEX IF NOT EXISTS idx_pattern_type ON price_pattern_recognition(pattern_type);
CREATE INDEX IF NOT EXISTS idx_pattern_dates ON price_pattern_recognition(pattern_start_date, pattern_end_date);

-- 添加表注释
COMMENT ON TABLE multi_dimensional_analysis_results IS '多维价格分析结果主表 - 存储综合分析结果';
COMMENT ON TABLE pivot_point_levels IS '支撑阻力位数据表 - 存储动态支撑阻力位计算结果';
COMMENT ON TABLE wavelet_cycle_detection IS '小波周期检测结果表 - 存储市场周期检测结果';
COMMENT ON TABLE price_pattern_recognition IS '价格形态识别结果表 - 存储价格形态识别结果';

-- 记录迁移历史（如果 migration_history 表存在）
-- INSERT INTO migration_history (migration_name, description, executed_at)
-- VALUES ('62_create_multi_dimensional_analysis_tables', '创建多维价格分析结果存储表', CURRENT_TIMESTAMP)
-- ON CONFLICT (migration_name) DO NOTHING;

