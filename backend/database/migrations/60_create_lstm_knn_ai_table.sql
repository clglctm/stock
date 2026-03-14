-- ============================================================================
-- LSTM-KNN AI分析报告表
-- 版本: v1.0
-- 创建时间: 2025-01-28
-- 描述: 存储LSTM-KNN交叉比对结果的AI分析报告
-- ============================================================================

-- 创建lstm_knn_ai表
CREATE TABLE IF NOT EXISTS lstm_knn_ai (
    id BIGSERIAL PRIMARY KEY,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    ai_report TEXT NOT NULL,
    
    -- 约束
    CONSTRAINT chk_ai_report_not_empty CHECK (LENGTH(TRIM(ai_report)) > 0)
);

-- 创建索引以优化查询性能
CREATE INDEX IF NOT EXISTS idx_lstm_knn_ai_created_at ON lstm_knn_ai(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_lstm_knn_ai_id ON lstm_knn_ai(id);

-- 添加表注释
COMMENT ON TABLE lstm_knn_ai IS 'LSTM-KNN AI分析报告表 - 存储基于交叉比对结果的AI分析报告';
COMMENT ON COLUMN lstm_knn_ai.id IS '自动生成的唯一序号';
COMMENT ON COLUMN lstm_knn_ai.created_at IS '报告创建时间';
COMMENT ON COLUMN lstm_knn_ai.ai_report IS 'AI生成的分析报告内容（长文本，可变长度）';

-- 插入迁移记录
INSERT INTO migration_log (version, description) 
VALUES ('60_create_lstm_knn_ai_table', '创建LSTM-KNN AI分析报告表')
ON CONFLICT (version) DO NOTHING;

-- 完成
SELECT 
    'LSTM-KNN AI Report Table Created Successfully!' as status,
    COUNT(*) as initial_records
FROM lstm_knn_ai;

