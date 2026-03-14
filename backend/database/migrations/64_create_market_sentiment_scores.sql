-- 市场情绪量化评分系统数据库表
-- 创建时间: 2025-01-14
-- 版本: v1.0
-- 说明: 存储市场情绪量化评分结果和历史数据

-- 创建市场情绪得分表
CREATE TABLE IF NOT EXISTS market_sentiment_scores (
    id BIGSERIAL PRIMARY KEY,
    trade_date DATE NOT NULL UNIQUE,
    
    -- 情绪得分（三种权重组合）
    sentiment_score_1 DECIMAL(5,2) NOT NULL,
    sentiment_score_2 DECIMAL(5,2) NOT NULL,
    sentiment_score_3 DECIMAL(5,2) NOT NULL,
    
    -- 基础指标
    limit_up_count INTEGER NOT NULL DEFAULT 0,
    limit_down_count INTEGER NOT NULL DEFAULT 0,
    limit_up_down_ratio DECIMAL(10,4),
    continuous_limit_up_avg_change DECIMAL(8,4),
    explode_rate DECIMAL(5,4),
    top_stocks_open_premium DECIMAL(8,4),
    yesterday_limit_up_open_premium DECIMAL(8,4),
    yesterday_limit_up_close_premium DECIMAL(8,4),
    
    -- 历史分位数
    sentiment_percentile_1 DECIMAL(5,2),
    sentiment_percentile_2 DECIMAL(5,2),
    sentiment_percentile_3 DECIMAL(5,2),
    
    -- 情绪周期
    sentiment_cycle_1 VARCHAR(10),
    sentiment_cycle_2 VARCHAR(10),
    sentiment_cycle_3 VARCHAR(10),
    
    -- 背离检测
    index_change_percent DECIMAL(8,4),
    divergence_warning BOOLEAN DEFAULT FALSE,
    
    -- 时间戳
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_market_sentiment_trade_date ON market_sentiment_scores(trade_date);

-- 添加注释
COMMENT ON TABLE market_sentiment_scores IS '市场情绪量化评分结果表';
COMMENT ON COLUMN market_sentiment_scores.trade_date IS '交易日期';
COMMENT ON COLUMN market_sentiment_scores.sentiment_score_1 IS '权重组合1的得分（均衡型）';
COMMENT ON COLUMN market_sentiment_scores.sentiment_score_2 IS '权重组合2的得分（涨停主导型）';
COMMENT ON COLUMN market_sentiment_scores.sentiment_score_3 IS '权重组合3的得分（持续性主导型）';
COMMENT ON COLUMN market_sentiment_scores.limit_up_count IS '涨停数';
COMMENT ON COLUMN market_sentiment_scores.limit_down_count IS '跌停数';
COMMENT ON COLUMN market_sentiment_scores.limit_up_down_ratio IS '涨停跌停比';
COMMENT ON COLUMN market_sentiment_scores.continuous_limit_up_avg_change IS '连板股平均涨幅';
COMMENT ON COLUMN market_sentiment_scores.explode_rate IS '炸板率';
COMMENT ON COLUMN market_sentiment_scores.top_stocks_open_premium IS '高标股开盘溢价率';
COMMENT ON COLUMN market_sentiment_scores.yesterday_limit_up_open_premium IS '昨日涨停今日开盘溢价';
COMMENT ON COLUMN market_sentiment_scores.yesterday_limit_up_close_premium IS '昨日涨停今日收盘溢价';
COMMENT ON COLUMN market_sentiment_scores.sentiment_percentile_1 IS '组合1历史分位数';
COMMENT ON COLUMN market_sentiment_scores.sentiment_percentile_2 IS '组合2历史分位数';
COMMENT ON COLUMN market_sentiment_scores.sentiment_percentile_3 IS '组合3历史分位数';
COMMENT ON COLUMN market_sentiment_scores.sentiment_cycle_1 IS '组合1情绪周期：冰点/复苏/高潮/退潮';
COMMENT ON COLUMN market_sentiment_scores.sentiment_cycle_2 IS '组合2情绪周期';
COMMENT ON COLUMN market_sentiment_scores.sentiment_cycle_3 IS '组合3情绪周期';
COMMENT ON COLUMN market_sentiment_scores.index_change_percent IS '指数涨跌幅';
COMMENT ON COLUMN market_sentiment_scores.divergence_warning IS '背离预警';

-- 创建更新时间触发器
CREATE TRIGGER update_market_sentiment_scores_updated_at 
    BEFORE UPDATE ON market_sentiment_scores 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

