-- ============================================================================
-- KNN算法优化相关数据表
-- 版本: v1.0
-- 创建时间: 2025-10-13
-- 描述: 用于KNN算法配置管理、优化历史记录和性能追踪
-- ============================================================================

-- 1. KNN算法配置表
CREATE TABLE IF NOT EXISTS knn_algorithm_config (
    id SERIAL PRIMARY KEY,
    config_version INTEGER NOT NULL DEFAULT 1,
    
    -- 集成权重配置
    ensemble_weights JSONB NOT NULL DEFAULT '{
        "knn": 0.35,
        "random_forest": 0.30,
        "xgboost": 0.35
    }'::jsonb,
    
    -- K值范围配置
    k_value_range JSONB NOT NULL DEFAULT '{
        "min": 3,
        "max": 15,
        "default": 7
    }'::jsonb,
    
    -- 特征选择配置
    feature_config JSONB NOT NULL DEFAULT '{
        "use_feature_selection": true,
        "n_features": 40,
        "selection_method": "SelectKBest"
    }'::jsonb,
    
    -- 训练窗口配置
    training_config JSONB NOT NULL DEFAULT '{
        "window_size": 150,
        "min_samples": 100
    }'::jsonb,
    
    -- 是否为当前活动配置
    is_active BOOLEAN DEFAULT false,
    
    -- 关联的优化记录ID
    optimization_id INTEGER,
    
    -- 优化信息
    optimized_at TIMESTAMP,
    optimized_by VARCHAR(50),
    
    -- 预期和实际性能
    expected_accuracy DECIMAL(5, 4),
    actual_accuracy DECIMAL(5, 4),
    
    -- 时间戳
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    
    -- 约束：权重总和必须为1
    CONSTRAINT chk_weights_sum CHECK (
        ABS((ensemble_weights->>'knn')::decimal + 
            (ensemble_weights->>'random_forest')::decimal + 
            (ensemble_weights->>'xgboost')::decimal - 1.0) < 0.001
    )
);

-- 唯一索引：确保只有一个active配置
CREATE UNIQUE INDEX idx_knn_config_active ON knn_algorithm_config(is_active) 
WHERE is_active = true;

-- 其他索引
CREATE INDEX idx_knn_config_version ON knn_algorithm_config(config_version DESC);
CREATE INDEX idx_knn_config_created ON knn_algorithm_config(created_at DESC);

-- 表注释
COMMENT ON TABLE knn_algorithm_config IS 'KNN算法配置表 - 存储算法参数配置和版本历史';
COMMENT ON COLUMN knn_algorithm_config.config_version IS '配置版本号';
COMMENT ON COLUMN knn_algorithm_config.ensemble_weights IS '集成权重配置（KNN、RandomForest、XGBoost）';
COMMENT ON COLUMN knn_algorithm_config.k_value_range IS 'K值范围配置';
COMMENT ON COLUMN knn_algorithm_config.feature_config IS '特征选择配置';
COMMENT ON COLUMN knn_algorithm_config.training_config IS '训练窗口配置';
COMMENT ON COLUMN knn_algorithm_config.is_active IS '是否为当前活动配置';


-- 2. KNN优化历史记录表
CREATE TABLE IF NOT EXISTS knn_optimization_history (
    id SERIAL PRIMARY KEY,
    optimization_date TIMESTAMP NOT NULL DEFAULT NOW(),
    
    -- 触发信息
    trigger_type VARCHAR(20) NOT NULL DEFAULT 'manual',
    trigger_user VARCHAR(50),
    
    -- 优化前后的配置ID
    old_config_id INTEGER REFERENCES knn_algorithm_config(id),
    new_config_id INTEGER REFERENCES knn_algorithm_config(id),
    
    -- 优化前性能
    old_performance JSONB NOT NULL,
    
    -- 优化后预期性能
    expected_performance JSONB NOT NULL,
    
    -- 优化后实际性能（7天后验证填写）
    actual_performance JSONB,
    actual_performance_validated_at TIMESTAMP,
    
    -- 优化方法和原因
    optimization_method VARCHAR(50) NOT NULL,
    optimization_reason TEXT,
    
    -- 参数变化详情
    parameter_changes JSONB NOT NULL,
    
    -- 优化效果
    expected_improvement DECIMAL(5, 4),
    actual_improvement DECIMAL(5, 4),
    
    -- 状态
    is_applied BOOLEAN DEFAULT false,
    is_rolled_back BOOLEAN DEFAULT false,
    rollback_reason TEXT,
    rolled_back_at TIMESTAMP,
    
    -- 时间戳
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- 索引
CREATE INDEX idx_optimization_date ON knn_optimization_history(optimization_date DESC);
CREATE INDEX idx_optimization_applied ON knn_optimization_history(is_applied);
CREATE INDEX idx_optimization_config ON knn_optimization_history(new_config_id);

-- 表注释
COMMENT ON TABLE knn_optimization_history IS 'KNN优化历史记录表 - 记录每次优化的详细信息';
COMMENT ON COLUMN knn_optimization_history.trigger_type IS '触发类型（manual/auto）';
COMMENT ON COLUMN knn_optimization_history.optimization_method IS '优化方法';
COMMENT ON COLUMN knn_optimization_history.expected_improvement IS '预期提升幅度';
COMMENT ON COLUMN knn_optimization_history.is_applied IS '是否已应用';


-- 3. KNN模型性能追踪表
CREATE TABLE IF NOT EXISTS knn_model_performance_tracking (
    id SERIAL PRIMARY KEY,
    tracking_date DATE NOT NULL,
    
    -- 各模型独立准确率
    knn_accuracy DECIMAL(5, 4),
    rf_accuracy DECIMAL(5, 4),
    xgb_accuracy DECIMAL(5, 4),
    
    -- 集成准确率
    ensemble_accuracy DECIMAL(5, 4),
    
    -- 方向准确率
    direction_accuracy DECIMAL(5, 4),
    
    -- 误差指标
    mae DECIMAL(10, 6),
    rmse DECIMAL(10, 6),
    mape DECIMAL(10, 6),
    
    -- 使用的配置版本
    config_version INTEGER,
    
    -- 样本数
    total_predictions INTEGER,
    validated_predictions INTEGER,
    
    -- 时间戳
    created_at TIMESTAMP DEFAULT NOW(),
    
    -- 唯一约束
    CONSTRAINT uq_tracking_date UNIQUE (tracking_date)
);

-- 索引
CREATE INDEX idx_tracking_date ON knn_model_performance_tracking(tracking_date DESC);
CREATE INDEX idx_tracking_config ON knn_model_performance_tracking(config_version);

-- 表注释
COMMENT ON TABLE knn_model_performance_tracking IS 'KNN模型性能追踪表 - 按日追踪各模型性能指标';
COMMENT ON COLUMN knn_model_performance_tracking.knn_accuracy IS 'KNN模型准确率';
COMMENT ON COLUMN knn_model_performance_tracking.rf_accuracy IS 'RandomForest模型准确率';
COMMENT ON COLUMN knn_model_performance_tracking.xgb_accuracy IS 'XGBoost模型准确率';


-- 4. 插入默认配置数据
INSERT INTO knn_algorithm_config (
    config_version,
    ensemble_weights,
    k_value_range,
    feature_config,
    training_config,
    is_active,
    optimized_by,
    optimized_at
) VALUES (
    1,
    '{"knn": 0.35, "random_forest": 0.30, "xgboost": 0.35}'::jsonb,
    '{"min": 3, "max": 15, "default": 7}'::jsonb,
    '{"use_feature_selection": true, "n_features": 40, "selection_method": "SelectKBest"}'::jsonb,
    '{"window_size": 150, "min_samples": 100}'::jsonb,
    true,
    'system_init',
    NOW()
) ON CONFLICT DO NOTHING;

-- 完成消息
DO $$
BEGIN
    RAISE NOTICE '✅ KNN算法优化相关数据表创建完成';
    RAISE NOTICE '   - knn_algorithm_config';
    RAISE NOTICE '   - knn_optimization_history';
    RAISE NOTICE '   - knn_model_performance_tracking';
    RAISE NOTICE '   - 默认配置已插入';
END $$;

