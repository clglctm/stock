-- 新闻情感分析相关表
-- 创建时间: 2026-02-18
-- 说明: 为KNN预测系统添加新闻情感分析功能，提供舆情数据支持

-- 1. 创建新闻文章表
CREATE TABLE IF NOT EXISTS news_articles (
    id SERIAL PRIMARY KEY,
    stock_code VARCHAR(10) NOT NULL,
    stock_name VARCHAR(100),
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    url TEXT NOT NULL,
    source VARCHAR(50) NOT NULL,
    publish_time TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 为新闻文章创建索引，提高查询性能
CREATE INDEX IF NOT EXISTS idx_news_articles_stock_code ON news_articles(stock_code);
CREATE INDEX IF NOT EXISTS idx_news_articles_publish_time ON news_articles(publish_time);
CREATE INDEX IF NOT EXISTS idx_news_articles_source ON news_articles(source);

-- 2. 创建新闻情感分析表
CREATE TABLE IF NOT EXISTS news_sentiments (
    id SERIAL PRIMARY KEY,
    article_id INTEGER NOT NULL REFERENCES news_articles(id) ON DELETE CASCADE,
    sentiment_score FLOAT NOT NULL,
    sentiment_label VARCHAR(20) NOT NULL,
    sentiment_keywords TEXT,
    confidence FLOAT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 为情感分析创建索引
CREATE INDEX IF NOT EXISTS idx_news_sentiments_article_id ON news_sentiments(article_id);
CREATE INDEX IF NOT EXISTS idx_news_sentiments_sentiment_label ON news_sentiments(sentiment_label);
CREATE INDEX IF NOT EXISTS idx_news_sentiments_created_at ON news_sentiments(created_at);

-- 3. 为新闻文章添加情感分析汇总字段
ALTER TABLE news_articles ADD COLUMN IF NOT EXISTS sentiment_score_summary JSONB;
ALTER TABLE news_articles ADD COLUMN IF NOT EXISTS sentiment_count INT DEFAULT 0;
ALTER TABLE news_articles ADD COLUMN IF NOT EXISTS last_sentiment_at TIMESTAMP;
ALTER TABLE news_articles ADD COLUMN IF NOT EXISTS avg_sentiment_score FLOAT DEFAULT NULL;
ALTER TABLE news_articles ADD COLUMN IF NOT EXISTS sentiment_trend JSONB;

-- 4. 创建视图：按股票聚合最新情感
DROP VIEW IF EXISTS v_stock_sentiment_summary CASCADE;
CREATE VIEW v_stock_sentiment_summary AS
SELECT
    na.stock_code,
    na.stock_name,
    COUNT(*) as total_articles,
    COALESCE(SUM(na.sentiment_count), 0) as total_sentiments,
    COALESCE(AVG(na.avg_sentiment_score), 0) as avg_sentiment_score,
    COALESCE(MAX(na.avg_sentiment_score), 0) as max_sentiment_score,
    COALESCE(MIN(na.avg_sentiment_score), 0) as min_sentiment_score
FROM news_articles na
GROUP BY na.stock_code, na.stock_name;

-- 5. 添加表注释
COMMENT ON TABLE news_articles IS '新闻文章表 - 存储从各数据源获取的股票相关新闻';
COMMENT ON TABLE news_sentiments IS '新闻情感分析表 - 存储对新闻文章的情感分析结果';
