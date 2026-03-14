-- ============================================================================
-- 指数与股票映射关系表 - 数据库迁移
-- 版本: v1.0
-- 创建时间: 2025-01-14
-- 描述: 用于建立指数与相关股票的映射关系，支持智能预测结果展示
-- ============================================================================

-- 创建指数与股票映射关系表
CREATE TABLE IF NOT EXISTS index_stock_mapping (
    id SERIAL PRIMARY KEY,
    index_code VARCHAR(20) NOT NULL,
    index_name VARCHAR(100) NOT NULL,
    stock_code VARCHAR(10) NOT NULL,
    stock_name VARCHAR(100) NOT NULL,
    weight DECIMAL(8, 4),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    
    -- 唯一约束
    CONSTRAINT uq_index_stock UNIQUE (index_code, stock_code)
);

-- 创建索引以提升查询性能
CREATE INDEX IF NOT EXISTS idx_index_stock_mapping_index_code ON index_stock_mapping(index_code);
CREATE INDEX IF NOT EXISTS idx_index_stock_mapping_stock_code ON index_stock_mapping(stock_code);
CREATE INDEX IF NOT EXISTS idx_index_stock_mapping_active ON index_stock_mapping(is_active);
CREATE INDEX IF NOT EXISTS idx_index_stock_mapping_weight ON index_stock_mapping(weight DESC);

-- 创建更新时间触发器函数（如果不存在）
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- 为映射表添加更新时间触发器
CREATE TRIGGER update_index_stock_mapping_updated_at 
    BEFORE UPDATE ON index_stock_mapping 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- 插入一些示例数据（主要指数的成分股）
INSERT INTO index_stock_mapping (index_code, index_name, stock_code, stock_name, weight, is_active) VALUES
-- 上证50指数成分股示例
('000016', '上证50', '600036', '招商银行', 8.50, true),
('000016', '上证50', '600519', '贵州茅台', 7.20, true),
('000016', '上证50', '600000', '浦发银行', 6.80, true),
('000016', '上证50', '600887', '伊利股份', 5.90, true),
('000016', '上证50', '600276', '恒瑞医药', 5.60, true),

-- 沪深300指数成分股示例
('000300', '沪深300', '000001', '平安银行', 2.10, true),
('000300', '沪深300', '000002', '万科A', 1.80, true),
('000300', '沪深300', '000858', '五粮液', 1.70, true),
('000300', '沪深300', '000876', '新希望', 1.50, true),
('000300', '沪深300', '002415', '海康威视', 1.40, true),

-- 中证500指数成分股示例
('000905', '中证500', '002594', '比亚迪', 0.80, true),
('000905', '中证500', '300059', '东方财富', 0.70, true),
('000905', '中证500', '300750', '宁德时代', 0.65, true),
('000905', '中证500', '688981', '中芯国际', 0.60, true),
('000905', '中证500', '300760', '迈瑞医疗', 0.55, true)

ON CONFLICT (index_code, stock_code) DO NOTHING;

-- 添加注释
COMMENT ON TABLE index_stock_mapping IS '指数与股票映射关系表';
COMMENT ON COLUMN index_stock_mapping.index_code IS '指数代码';
COMMENT ON COLUMN index_stock_mapping.index_name IS '指数名称';
COMMENT ON COLUMN index_stock_mapping.stock_code IS '股票代码';
COMMENT ON COLUMN index_stock_mapping.stock_name IS '股票名称';
COMMENT ON COLUMN index_stock_mapping.weight IS '权重';
COMMENT ON COLUMN index_stock_mapping.is_active IS '是否激活';
COMMENT ON COLUMN index_stock_mapping.created_at IS '创建时间';
COMMENT ON COLUMN index_stock_mapping.updated_at IS '更新时间';
