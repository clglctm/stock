-- AI分析报告表
-- 创建时间: 2025-10-15
-- 版本: v1.0
-- 说明: 存储AI生成的股票技术分析报告

CREATE TABLE IF NOT EXISTS ai_report (
    stock_code VARCHAR(10) PRIMARY KEY,
    stock_name VARCHAR(100) NOT NULL,
    analysis_report TEXT,
    report_status VARCHAR(20) DEFAULT 'empty',
    generation_started_at TIMESTAMP,
    generation_completed_at TIMESTAMP,
    generation_error TEXT,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- 约束
    CONSTRAINT chk_status CHECK (report_status IN ('empty', 'generating', 'completed', 'failed'))
);

-- 创建索引
CREATE INDEX idx_ai_report_status ON ai_report(report_status);
CREATE INDEX idx_ai_report_updated ON ai_report(updated_at);

-- 添加表注释
COMMENT ON TABLE ai_report IS 'AI股票技术分析报告表，存储每支股票的最新AI分析报告';
COMMENT ON COLUMN ai_report.stock_code IS '股票代码，如000001，作为主键保证每支股票只有一条最新报告';
COMMENT ON COLUMN ai_report.analysis_report IS 'Markdown格式的AI分析报告全文';
COMMENT ON COLUMN ai_report.report_status IS '报告当前状态：empty-无报告, generating-生成中, completed-已完成, failed-生成失败';

-- 创建更新时间自动触发器
CREATE OR REPLACE FUNCTION update_ai_report_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_ai_report_updated_at
    BEFORE UPDATE ON ai_report
    FOR EACH ROW
    EXECUTE FUNCTION update_ai_report_updated_at();

