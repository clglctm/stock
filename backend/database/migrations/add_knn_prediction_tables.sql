-- KNN股票价格预测系统数据库迁移
-- 创建时间: 2025-01-14
-- 说明: 创建KNN预测相关的三个数据表

-- 1. 预测记录表
CREATE TABLE IF NOT EXISTS knn_predictions (
    id SERIAL PRIMARY KEY,
    prediction_id VARCHAR(50) UNIQUE NOT NULL,
    stock_code VARCHAR(10) NOT NULL,
    stock_name VARCHAR(100),
    
    -- 预测参数
    prediction_days INTEGER NOT NULL,
    k_value INTEGER NOT NULL,
    feature_config JSON NOT NULL,
    
    -- 预测结果
    predicted_price DECIMAL(10, 3),
    predicted_change_percent DECIMAL(10, 4),
    confidence_score DECIMAL(5, 4),
    price_range_low DECIMAL(10, 3),
    price_range_high DECIMAL(10, 3),
    
    -- 预测详情
    current_price DECIMAL(10, 3),
    similar_cases JSON,
    feature_importance JSON,
    
    -- 验证相关
    validation_date DATE,
    actual_price DECIMAL(10, 3),
    actual_change_percent DECIMAL(10, 4),
    prediction_error DECIMAL(10, 4),
    is_validated BOOLEAN DEFAULT FALSE,
    
    -- 时间戳
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_knn_predictions_stock_code ON knn_predictions(stock_code);
CREATE INDEX IF NOT EXISTS idx_knn_predictions_created_at ON knn_predictions(created_at);
CREATE INDEX IF NOT EXISTS idx_knn_predictions_validation_date ON knn_predictions(validation_date);

-- 2. 预测反馈表
CREATE TABLE IF NOT EXISTS knn_prediction_feedbacks (
    id SERIAL PRIMARY KEY,
    feedback_id VARCHAR(50) UNIQUE NOT NULL,
    prediction_id VARCHAR(50) NOT NULL,
    
    -- 用户反馈
    user_rating INTEGER,
    is_helpful BOOLEAN,
    feedback_text TEXT,
    
    -- 准确性评估
    price_accuracy_score DECIMAL(5, 4),
    trend_accuracy_score DECIMAL(5, 4),
    
    -- 反馈时间
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT fk_knn_prediction_feedback 
        FOREIGN KEY (prediction_id) 
        REFERENCES knn_predictions(prediction_id)
        ON DELETE CASCADE
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_knn_feedbacks_prediction_id ON knn_prediction_feedbacks(prediction_id);

-- 3. 预测验证任务表
CREATE TABLE IF NOT EXISTS prediction_validation_tasks (
    id SERIAL PRIMARY KEY,
    task_id VARCHAR(50) UNIQUE NOT NULL,
    prediction_id VARCHAR(50) NOT NULL,
    
    -- 任务信息
    validation_date DATE NOT NULL,
    status VARCHAR(20) DEFAULT 'pending',
    
    -- 执行信息
    executed_at TIMESTAMP,
    error_message TEXT,
    
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT fk_validation_task_prediction 
        FOREIGN KEY (prediction_id) 
        REFERENCES knn_predictions(prediction_id)
        ON DELETE CASCADE
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_validation_tasks_validation_date ON prediction_validation_tasks(validation_date);
CREATE INDEX IF NOT EXISTS idx_validation_tasks_status ON prediction_validation_tasks(status);

-- 添加注释说明
COMMENT ON TABLE knn_predictions IS 'KNN股票价格预测记录表';
COMMENT ON TABLE knn_prediction_feedbacks IS 'KNN预测用户反馈表';
COMMENT ON TABLE prediction_validation_tasks IS 'KNN预测验证任务表';

