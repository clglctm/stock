-- 78_enhance_news_sentiment_fields.sql
-- 扩展新闻情感分析表，支持多维度分析结果
-- 创建时间: 2026-03-28

-- 添加新字段到 news_sentiments 表
ALTER TABLE news_sentiments ADD COLUMN IF NOT EXISTS impact_level VARCHAR(10) DEFAULT 'medium';
COMMENT ON COLUMN news_sentiments.impact_level IS '影响程度: high/medium/low';

ALTER TABLE news_sentiments ADD COLUMN IF NOT EXISTS impact_duration VARCHAR(10) DEFAULT 'short';
COMMENT ON COLUMN news_sentiments.impact_duration IS '影响时长: short/medium/long';

ALTER TABLE news_sentiments ADD COLUMN IF NOT EXISTS key_factors JSONB DEFAULT '[]'::jsonb;
COMMENT ON COLUMN news_sentiments.key_factors IS '关键因素列表';

ALTER TABLE news_sentiments ADD COLUMN IF NOT EXISTS reasoning TEXT;
COMMENT ON COLUMN news_sentiments.reasoning IS '情感判断理由';

ALTER TABLE news_sentiments ADD COLUMN IF NOT EXISTS analyzed_by VARCHAR(20) DEFAULT 'keyword';
COMMENT ON COLUMN news_sentiments.analyzed_by IS '分析方式: keyword/llm';

-- 添加情感分析统计表
CREATE TABLE IF NOT EXISTS sentiment_analysis_stats (
    id SERIAL PRIMARY KEY,
    stock_code VARCHAR(10) NOT NULL,
    analysis_date DATE NOT NULL,
    total_news INT DEFAULT 0,
    positive_count INT DEFAULT 0,
    negative_count INT DEFAULT 0,
    neutral_count INT DEFAULT 0,
    avg_sentiment_score FLOAT DEFAULT 0,
    high_impact_count INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(stock_code, analysis_date)
);

COMMENT ON TABLE sentiment_analysis_stats IS '情感分析统计表，按股票和日期汇总';

CREATE INDEX IF NOT EXISTS idx_sentiment_stats_stock_date ON sentiment_analysis_stats(stock_code, analysis_date);
CREATE INDEX IF NOT EXISTS idx_sentiment_stats_date ON sentiment_analysis_stats(analysis_date);

-- 更新索引
CREATE INDEX IF NOT EXISTS idx_news_sentiments_analyzed_by ON news_sentiments(analyzed_by);
CREATE INDEX IF NOT EXISTS idx_news_sentiments_impact_level ON news_sentiments(impact_level);
