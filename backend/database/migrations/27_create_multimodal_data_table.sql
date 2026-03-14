-- ============================================================================
-- 多模态数据表 - 数据库迁移
-- 版本: v1.0
-- 创建时间: 2025-01-14
-- 描述: 存储多模态融合数据，包括价格、情绪、宏观、行为数据
-- ============================================================================

-- 创建多模态数据表
CREATE TABLE IF NOT EXISTS multimodal_data (
    id SERIAL PRIMARY KEY,
    stock_code VARCHAR(10) NOT NULL,
    data_date DATE NOT NULL,
    price_features JSONB,
    sentiment_features JSONB,
    macro_features JSONB,
    behavioral_features JSONB,
    feature_weights JSONB,
    data_quality_score DECIMAL(5,4),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_multimodal_data_stock_code ON multimodal_data(stock_code);
CREATE INDEX IF NOT EXISTS idx_multimodal_data_data_date ON multimodal_data(data_date);
CREATE INDEX IF NOT EXISTS idx_multimodal_data_stock_date ON multimodal_data(stock_code, data_date);
CREATE INDEX IF NOT EXISTS idx_multimodal_data_price_features ON multimodal_data USING GIN(price_features);
CREATE INDEX IF NOT EXISTS idx_multimodal_data_sentiment_features ON multimodal_data USING GIN(sentiment_features);
CREATE INDEX IF NOT EXISTS idx_multimodal_data_macro_features ON multimodal_data USING GIN(macro_features);
CREATE INDEX IF NOT EXISTS idx_multimodal_data_behavioral_features ON multimodal_data USING GIN(behavioral_features);
CREATE INDEX IF NOT EXISTS idx_multimodal_data_feature_weights ON multimodal_data USING GIN(feature_weights);

-- 创建唯一约束
CREATE UNIQUE INDEX IF NOT EXISTS uq_multimodal_data_stock_date ON multimodal_data(stock_code, data_date);

-- 添加注释
COMMENT ON TABLE multimodal_data IS '多模态数据表';
COMMENT ON COLUMN multimodal_data.stock_code IS '股票代码';
COMMENT ON COLUMN multimodal_data.data_date IS '数据日期';
COMMENT ON COLUMN multimodal_data.price_features IS '价格特征数据';
COMMENT ON COLUMN multimodal_data.sentiment_features IS '情绪特征数据';
COMMENT ON COLUMN multimodal_data.macro_features IS '宏观特征数据';
COMMENT ON COLUMN multimodal_data.behavioral_features IS '行为特征数据';
COMMENT ON COLUMN multimodal_data.feature_weights IS '特征权重';
COMMENT ON COLUMN multimodal_data.data_quality_score IS '数据质量评分';
