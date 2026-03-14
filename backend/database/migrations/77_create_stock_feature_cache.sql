-- 创建股票特征缓存表
-- 用于存储预计算的特征，避免每次预测都重新计算
-- 预期效果：首次预测后，后续预测时间减少80-90%
--
-- 作者: 股票分析大师团队
-- 版本: v1.0
-- 创建时间: 2026-03-13

-- 创建特征缓存表
CREATE TABLE IF NOT EXISTS stock_feature_cache (
    id SERIAL PRIMARY KEY,
    stock_code VARCHAR(20) NOT NULL,
    trade_date DATE NOT NULL,
    feature_version VARCHAR(10) DEFAULT 'v2.0',
    features JSONB NOT NULL,
    computed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(stock_code, trade_date, feature_version)
);

-- 创建索引以提高查询性能
CREATE INDEX IF NOT EXISTS idx_feature_cache_stock ON stock_feature_cache(stock_code, trade_date DESC);
CREATE INDEX IF NOT EXISTS idx_feature_cache_version ON stock_feature_cache(feature_version);
CREATE INDEX IF NOT EXISTS idx_feature_cache_computed_at ON stock_feature_cache(computed_at DESC);

-- 添加注释
COMMENT ON TABLE stock_feature_cache IS '股票特征缓存表，用于存储预计算的特征，避免每次预测都重新计算';
COMMENT ON COLUMN stock_feature_cache.feature_version IS '特征版本，用于兼容不同版本的特征结构';
COMMENT ON COLUMN stock_feature_cache.features IS '预计算的特征数据，JSONB格式存储';
COMMENT ON COLUMN stock_feature_cache.computed_at IS '特征计算时间';

-- 创建特征统计表（可选）
CREATE TABLE IF NOT EXISTS stock_feature_cache_stats (
    id SERIAL PRIMARY KEY,
    batch_date DATE NOT NULL,
    feature_version VARCHAR(10) DEFAULT 'v2.0',
    total_stocks INT NOT NULL,
    cached_stocks INT NOT NULL,
    compute_time_seconds FLOAT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE stock_feature_cache_stats IS '特征缓存统计表，用于跟踪缓存命中率';
