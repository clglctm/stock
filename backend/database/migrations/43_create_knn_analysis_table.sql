-- ============================================================================
-- KNN分析验证表
-- 版本: v1.0
-- 创建时间: 2025-10-27
-- 描述: 存储KNN预测结果的验证数据，记录股票在各个价格点位的验证状态
-- ============================================================================

-- 创建knn_analysis表
CREATE TABLE IF NOT EXISTS knn_analysis (
    id BIGSERIAL PRIMARY KEY,
    stock_code VARCHAR(10) NOT NULL,
    stock_name VARCHAR(100) NOT NULL,
    
    -- 验证字段（0表示未达到，1表示已达到）
    direction SMALLINT NOT NULL DEFAULT 0,
    percent_20 SMALLINT NOT NULL DEFAULT 0,
    percent_40 SMALLINT NOT NULL DEFAULT 0,
    percent_60 SMALLINT NOT NULL DEFAULT 0,
    percent_80 SMALLINT NOT NULL DEFAULT 0,
    percent_100 SMALLINT NOT NULL DEFAULT 0,
    
    -- 时间戳
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- 约束：确保值只能是0或1
    CONSTRAINT chk_direction CHECK (direction IN (0, 1)),
    CONSTRAINT chk_percent_20 CHECK (percent_20 IN (0, 1)),
    CONSTRAINT chk_percent_40 CHECK (percent_40 IN (0, 1)),
    CONSTRAINT chk_percent_60 CHECK (percent_60 IN (0, 1)),
    CONSTRAINT chk_percent_80 CHECK (percent_80 IN (0, 1)),
    CONSTRAINT chk_percent_100 CHECK (percent_100 IN (0, 1))
);

-- 创建索引以优化查询性能
CREATE INDEX IF NOT EXISTS idx_knn_analysis_stock_code ON knn_analysis(stock_code);
CREATE INDEX IF NOT EXISTS idx_knn_analysis_created_at ON knn_analysis(created_at DESC);

-- 添加表注释
COMMENT ON TABLE knn_analysis IS 'KNN分析验证表 - 存储KNN预测结果的验证数据';
COMMENT ON COLUMN knn_analysis.id IS '自动生成的唯一序号';
COMMENT ON COLUMN knn_analysis.stock_code IS '股票代码';
COMMENT ON COLUMN knn_analysis.stock_name IS '股票名称';
COMMENT ON COLUMN knn_analysis.direction IS '方向验证（0=未达到，1=已达到）';
COMMENT ON COLUMN knn_analysis.percent_20 IS '20%价格点位验证（0=未达到，1=已达到）';
COMMENT ON COLUMN knn_analysis.percent_40 IS '40%价格点位验证（0=未达到，1=已达到）';
COMMENT ON COLUMN knn_analysis.percent_60 IS '60%价格点位验证（0=未达到，1=已达到）';
COMMENT ON COLUMN knn_analysis.percent_80 IS '80%价格点位验证（0=未达到，1=已达到）';
COMMENT ON COLUMN knn_analysis.percent_100 IS '100%价格点位验证（0=未达到，1=已达到）';
COMMENT ON COLUMN knn_analysis.created_at IS '创建时间';
COMMENT ON COLUMN knn_analysis.updated_at IS '更新时间';

-- 创建更新时间触发器函数（如果不存在）
CREATE OR REPLACE FUNCTION update_knn_analysis_timestamp()
RETURNS TRIGGER AS $body$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$body$ LANGUAGE plpgsql;

-- 为表添加更新时间触发器（如果不存在）
DROP TRIGGER IF EXISTS trigger_update_knn_analysis_timestamp ON knn_analysis;

CREATE TRIGGER trigger_update_knn_analysis_timestamp
BEFORE UPDATE ON knn_analysis
FOR EACH ROW
EXECUTE FUNCTION update_knn_analysis_timestamp();

-- 完成
SELECT 
    'KNN Analysis Table Created Successfully!' as status,
    COUNT(*) as initial_records
FROM knn_analysis;

