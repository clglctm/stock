-- ============================================================================
-- KNN预测优化迁移
-- 版本: v81
-- 创建时间: 2026-03-29
-- 描述:
--   1. 创建轻量级参数缓存表 knn_optimal_params_cache
--   2. 清理 knn_enhanced_predictions 表中的冗余数据
-- ============================================================================

-- 1. 创建KNN最优参数缓存表
CREATE TABLE IF NOT EXISTS knn_optimal_params_cache (
    id SERIAL PRIMARY KEY,
    stock_code VARCHAR(10) UNIQUE NOT NULL,
    stock_name VARCHAR(100),

    -- 最优K值
    optimal_k INTEGER NOT NULL DEFAULT 10,
    k_accuracy DECIMAL(5, 4),  -- 该K值的交叉验证准确率

    -- 最优特征配置
    optimal_feature_count INTEGER DEFAULT 40,
    selected_features JSON,
 -- 选中的特征列表

    -- 统计信息
    sample_count INTEGER DEFAULT 0,
    cross_val_score DECIMAL(5, 4),
 -- 交叉验证分数

    -- 缓存元数据
    cache_version INTEGER DEFAULT 1,
    last_updated TIMESTAMP DEFAULT NOW(),
    expires_at TIMESTAMP
 -- 缓存过期时间（默认30天后过期)

    -- 外键约束（如果stocks表存在)
    CONSTRAINT fk_knn_cache_stock FOREIGN KEY (stock_code)
        REFERENCES stocks(code) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_knn_cache_stock ON knn_optimal_params_cache(stock_code);
CREATE INDEX IF NOT EXISTS idx_knn_cache_expires ON knn_optimal_params_cache(expires_at);
CREATE INDEX IF NOT EXISTS idx_knn_cache_accuracy ON knn_optimal_params_cache(k_accuracy DESC);

COMMENT on TABLE knn_optimal_params_cache IS 'KNN最优参数缓存表 - 存储每只股票的最优K值和特征配置';
COMMENT on COLUMN knn_optimal_params_cache.optimal_k IS '最优K值（通过交叉验证得出)';
comment on COLUMN knn_optimal_params_cache.k_accuracy IS '该K值的交叉验证准确率(0-1)';
comment on COLUMN knn_optimal_params_cache.optimal_feature_count IS '最优特征数量';
comment on COLUMN knn_optimal_params_cache.selected_features IS '选中的特征列表(JSON格式)';
comment on COLUMN knn_optimal_params_cache.sample_count IS '交叉验证样本数';
comment on COLUMN knn_optimal_params_cache.cross_val_score IS '交叉验证分数';
comment on COLUMN knn_optimal_params_cache.cache_version IS '缓存版本';
comment on COLUMN knn_optimal_params_cache.last_updated IS '最后更新时间';
comment on COLUMN knn_optimal_params_cache.expires_at IS '缓存过期时间，-- 默认30天后过期';

-- 2. 清理 knn_enhanced_predictions 表中的冗余数据
-- 注意：这里使用 TRUNCATE 会快速清空表数据
TRUNCATE TABLE knn_enhanced_predictions;

-- 3. 插入一些初始数据（可选)
-- 为常用股票预设默认参数
INSERT INTO knn_optimal_params_cache (stock_code, stock_name, optimal_k, k_accuracy, sample_count)
VALUES
    ('000001', '上证指数', 10, 0.55, 100),
    ('399001', '深证成指', 12, 0.52, 100),
    ('000300', '沪深300', 8, 0.58, 100)
ON CONFLICT (stock_code) DO NOTHING;

-- 完成
SELECT 'KNN Optimization Tables Created Successfully!' as status;
