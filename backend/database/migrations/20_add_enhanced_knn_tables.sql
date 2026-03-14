-- ============================================================================
-- KNN增强预测系统数据库迁移
-- 版本: v2.0 - 激进突破型
-- 创建时间: 2025-10-12
-- 描述: 支持分类/回归预测、模型集成、市场状态自适应、在线学习
-- ============================================================================

-- 1. 增强预测结果表
CREATE TABLE IF NOT EXISTS knn_enhanced_predictions (
    id SERIAL PRIMARY KEY,
    prediction_id VARCHAR(50) UNIQUE NOT NULL,
    stock_code VARCHAR(10) NOT NULL,
    stock_name VARCHAR(100),
    
    -- 预测参数
    prediction_days INTEGER NOT NULL CHECK (prediction_days BETWEEN 1 AND 10),
    prediction_type VARCHAR(20) NOT NULL CHECK (prediction_type IN ('classification', 'regression')),
    model_type VARCHAR(50) NOT NULL CHECK (model_type IN ('single_knn', 'bagging', 'stacking')),
    
    -- 分类预测结果
    predicted_direction VARCHAR(20) CHECK (predicted_direction IN ('strong_up', 'up', 'neutral', 'down', 'strong_down')),
    direction_probability DECIMAL(5, 4) CHECK (direction_probability BETWEEN 0 AND 1),
    direction_probabilities JSON, -- 所有类别的概率分布
    
    -- 回归预测结果
    predicted_price DECIMAL(10, 3),
    predicted_change_percent DECIMAL(10, 4),
    
    -- 置信度和区间
    confidence_score DECIMAL(5, 4) CHECK (confidence_score BETWEEN 0 AND 1),
    price_range_low DECIMAL(10, 3),
    price_range_high DECIMAL(10, 3),
    
    -- 当前价格
    current_price DECIMAL(10, 3) NOT NULL,
    
    -- 特征信息
    feature_count INTEGER,
    selected_features JSON, -- 选择的特征列表
    feature_importance JSON, -- 特征重要性字典
    
    -- 模型信息
    model_config JSON, -- 模型配置参数
    distance_metric VARCHAR(50), -- 'euclidean', 'manhattan', 'dtw', 'weighted'
    k_value INTEGER,
    ensemble_weights JSON, -- 集成模型的权重
    
    -- 市场状态
    market_state VARCHAR(20) CHECK (market_state IN ('bull', 'bear', 'sideways')),
    market_volatility DECIMAL(10, 4),
    vix_value DECIMAL(10, 4),
    
    -- 相似案例
    similar_cases JSON, -- K个相似历史案例
    
    -- 模型贡献（用于Stacking）
    model_contributions JSON, -- {'knn': 0.4, 'rf': 0.3, 'xgb': 0.3}
    
    -- 验证信息
    validation_date DATE NOT NULL,
    is_validated BOOLEAN DEFAULT FALSE,
    actual_direction VARCHAR(20),
    actual_price DECIMAL(10, 3),
    actual_change_percent DECIMAL(10, 4),
    direction_correct BOOLEAN,
    price_error DECIMAL(10, 4),
    
    -- 时间戳
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    
    -- 索引
    CONSTRAINT fk_stock_code FOREIGN KEY (stock_code) REFERENCES stocks(code) ON DELETE CASCADE
);

CREATE INDEX idx_enhanced_pred_stock ON knn_enhanced_predictions(stock_code);
CREATE INDEX idx_enhanced_pred_date ON knn_enhanced_predictions(validation_date);
CREATE INDEX idx_enhanced_pred_type ON knn_enhanced_predictions(prediction_type, model_type);
CREATE INDEX idx_enhanced_pred_validated ON knn_enhanced_predictions(is_validated, validation_date);

COMMENT ON TABLE knn_enhanced_predictions IS '增强KNN预测结果表 - 支持分类和回归、模型集成';
COMMENT ON COLUMN knn_enhanced_predictions.prediction_type IS '预测类型：classification(分类) 或 regression(回归)';
COMMENT ON COLUMN knn_enhanced_predictions.model_type IS '模型类型：single_knn(单一KNN)、bagging(Bagging集成)、stacking(Stacking集成)';
COMMENT ON COLUMN knn_enhanced_predictions.predicted_direction IS '预测方向：strong_up(大涨)、up(上涨)、neutral(中性)、down(下跌)、strong_down(大跌)';
COMMENT ON COLUMN knn_enhanced_predictions.distance_metric IS '距离度量：euclidean(欧氏)、manhattan(曼哈顿)、dtw(动态时间规整)、weighted(加权)';

-- 2. 市场状态表
CREATE TABLE IF NOT EXISTS market_states (
    id SERIAL PRIMARY KEY,
    trade_date DATE NOT NULL UNIQUE,
    state_type VARCHAR(20) NOT NULL CHECK (state_type IN ('bull', 'bear', 'sideways')),
    volatility_level VARCHAR(20) CHECK (volatility_level IN ('low', 'medium', 'high')),
    vix_value DECIMAL(10, 4),
    trend_strength DECIMAL(5, 4) CHECK (trend_strength BETWEEN -1 AND 1),
    confidence DECIMAL(5, 4) CHECK (confidence BETWEEN 0 AND 1),
    
    -- 市场指标
    index_sh000001_ma20_trend VARCHAR(10), -- 'up', 'down', 'flat'
    index_volatility DECIMAL(10, 4),
    advance_decline_ratio DECIMAL(5, 4), -- 上涨/下跌家数比
    
    -- 状态切换
    previous_state VARCHAR(20),
    state_duration_days INTEGER, -- 当前状态持续天数
    
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_market_state_date ON market_states(trade_date);
CREATE INDEX idx_market_state_type ON market_states(state_type, trade_date);

COMMENT ON TABLE market_states IS '市场状态表 - 记录每日市场状态分类';
COMMENT ON COLUMN market_states.state_type IS '市场状态：bull(牛市)、bear(熊市)、sideways(震荡市)';
COMMENT ON COLUMN market_states.volatility_level IS '波动水平：low(低)、medium(中)、high(高)';
COMMENT ON COLUMN market_states.trend_strength IS '趋势强度：-1(强下跌)到1(强上涨)';

-- 3. 模型性能追踪表
CREATE TABLE IF NOT EXISTS knn_model_performance (
    id SERIAL PRIMARY KEY,
    model_type VARCHAR(50) NOT NULL,
    evaluation_date DATE NOT NULL,
    stock_code VARCHAR(10),
    prediction_type VARCHAR(20) CHECK (prediction_type IN ('classification', 'regression')),
    
    -- 分类指标
    accuracy DECIMAL(5, 4),
    precision_score DECIMAL(5, 4),
    recall_score DECIMAL(5, 4),
    f1_score DECIMAL(5, 4),
    confusion_matrix JSON,
    
    -- 回归指标
    mae DECIMAL(10, 4), -- Mean Absolute Error
    rmse DECIMAL(10, 4), -- Root Mean Square Error
    mape DECIMAL(10, 4), -- Mean Absolute Percentage Error
    r2_score DECIMAL(10, 4), -- R² Score
    
    -- 方向准确率（即使是回归也评估方向）
    direction_accuracy DECIMAL(5, 4),
    
    -- 样本信息
    sample_count INTEGER,
    prediction_days INTEGER,
    
    -- 市场状态（评估时的市场状态）
    market_state VARCHAR(20),
    
    -- 模型配置快照
    model_config JSON,
    
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_model_perf_type_date ON knn_model_performance(model_type, evaluation_date);
CREATE INDEX idx_model_perf_stock ON knn_model_performance(stock_code, evaluation_date);
CREATE INDEX idx_model_perf_pred_type ON knn_model_performance(prediction_type);

COMMENT ON TABLE knn_model_performance IS '模型性能追踪表 - 记录模型评估指标';
COMMENT ON COLUMN knn_model_performance.accuracy IS '分类准确率';
COMMENT ON COLUMN knn_model_performance.mae IS '平均绝对误差';
COMMENT ON COLUMN knn_model_performance.direction_accuracy IS '方向预测准确率（涨跌判断正确率）';

-- 4. 特征重要性历史表
CREATE TABLE IF NOT EXISTS feature_importance_history (
    id SERIAL PRIMARY KEY,
    stock_code VARCHAR(10),
    calculation_date DATE NOT NULL,
    prediction_days INTEGER,
    feature_name VARCHAR(100) NOT NULL,
    importance_score DECIMAL(10, 6),
    rank_position INTEGER,
    feature_category VARCHAR(50), -- 'price', 'technical', 'volume', 'market', 'lagged', 'rolling'
    
    -- 统计信息
    feature_mean DECIMAL(15, 6),
    feature_std DECIMAL(15, 6),
    feature_min DECIMAL(15, 6),
    feature_max DECIMAL(15, 6),
    
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_feature_imp_stock_date ON feature_importance_history(stock_code, calculation_date);
CREATE INDEX idx_feature_imp_name ON feature_importance_history(feature_name);
CREATE INDEX idx_feature_imp_rank ON feature_importance_history(rank_position);

COMMENT ON TABLE feature_importance_history IS '特征重要性历史表 - 跟踪特征随时间的重要性变化';
COMMENT ON COLUMN feature_importance_history.feature_category IS '特征类别：价格特征、技术指标、成交量特征、市场特征、滞后特征、滚动特征';

-- 5. 模型训练历史表
CREATE TABLE IF NOT EXISTS knn_model_training_history (
    id SERIAL PRIMARY KEY,
    training_id VARCHAR(50) UNIQUE NOT NULL,
    stock_code VARCHAR(10),
    model_type VARCHAR(50) NOT NULL,
    
    -- 训练信息
    training_date TIMESTAMP NOT NULL,
    training_samples INTEGER,
    training_window_days INTEGER,
    feature_count INTEGER,
    
    -- 模型参数
    model_config JSON,
    k_value INTEGER,
    distance_metric VARCHAR(50),
    
    -- 训练性能
    train_score DECIMAL(10, 6),
    validation_score DECIMAL(10, 6),
    cross_validation_scores JSON, -- 交叉验证分数数组
    
    -- 训练时长
    training_duration_seconds DECIMAL(10, 3),
    
    -- 模型存储（可选，用于模型版本管理）
    model_path VARCHAR(255),
    model_hash VARCHAR(64),
    
    -- 是否当前使用
    is_active BOOLEAN DEFAULT TRUE,
    
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_model_train_stock ON knn_model_training_history(stock_code);
CREATE INDEX idx_model_train_date ON knn_model_training_history(training_date);
CREATE INDEX idx_model_train_active ON knn_model_training_history(is_active);

COMMENT ON TABLE knn_model_training_history IS '模型训练历史表 - 记录每次模型训练的详细信息';

-- 6. 创建视图：最近预测性能统计
CREATE OR REPLACE VIEW v_recent_prediction_performance AS
SELECT 
    stock_code,
    prediction_type,
    model_type,
    COUNT(*) as total_predictions,
    SUM(CASE WHEN is_validated THEN 1 ELSE 0 END) as validated_count,
    AVG(CASE WHEN is_validated THEN confidence_score END) as avg_confidence,
    AVG(CASE WHEN is_validated AND direction_correct THEN 1.0 ELSE 0.0 END) as direction_accuracy,
    AVG(CASE WHEN is_validated THEN price_error END) as avg_price_error,
    MIN(created_at) as first_prediction_date,
    MAX(created_at) as last_prediction_date
FROM knn_enhanced_predictions
WHERE created_at >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY stock_code, prediction_type, model_type;

COMMENT ON VIEW v_recent_prediction_performance IS '最近30天预测性能统计视图';

-- 7. 创建触发器：自动更新updated_at
CREATE OR REPLACE FUNCTION update_enhanced_prediction_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_update_enhanced_prediction_timestamp
BEFORE UPDATE ON knn_enhanced_predictions
FOR EACH ROW
EXECUTE FUNCTION update_enhanced_prediction_timestamp();

-- 8. 插入初始市场状态数据（最近30天，默认为sideways）
INSERT INTO market_states (trade_date, state_type, volatility_level, trend_strength, confidence)
SELECT 
    generate_series(
        CURRENT_DATE - INTERVAL '30 days',
        CURRENT_DATE,
        '1 day'::interval
    )::date,
    'sideways',
    'medium',
    0.0,
    0.5
ON CONFLICT (trade_date) DO NOTHING;

-- 完成
SELECT 
    'KNN Enhanced Prediction Tables Created Successfully!' as status,
    COUNT(*) as market_state_records
FROM market_states;

