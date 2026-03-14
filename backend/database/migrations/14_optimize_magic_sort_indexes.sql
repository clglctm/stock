-- 优化Magic_sort表索引性能
-- 创建时间: 2025-01-14
-- 目的: 解决技术分析抽屉加载缓慢问题

-- 删除现有可能影响性能的索引
DROP INDEX IF EXISTS idx_magic_sort_sequence;
DROP INDEX IF EXISTS idx_magic_sort_query;

-- 创建优化的sequence_number索引（升序）
CREATE INDEX idx_magic_sort_sequence_optimized 
ON magic_sort(sequence_number ASC);

-- 创建覆盖索引，包含查询所需的所有字段，避免回表查询
CREATE INDEX idx_magic_sort_sequence_covering 
ON magic_sort(sequence_number ASC) 
INCLUDE (stock_code, stock_name, magic_score, roc_rank, roe_rank);

-- 创建复合索引支持排序和分页查询
CREATE INDEX idx_magic_sort_sorting_query 
ON magic_sort(sequence_number ASC, stock_code);

-- 为搜索功能优化股票名称索引
CREATE INDEX idx_magic_sort_stock_name_search 
ON magic_sort USING gin(to_tsvector('simple', stock_name));

-- 添加注释说明索引用途
COMMENT ON INDEX idx_magic_sort_sequence_optimized IS 'Magic_sort表序号索引，用于快速排序查询';
COMMENT ON INDEX idx_magic_sort_sequence_covering IS 'Magic_sort表覆盖索引，避免回表查询，提升分页性能';
COMMENT ON INDEX idx_magic_sort_sorting_query IS 'Magic_sort表复合索引，支持排序和分页查询';
COMMENT ON INDEX idx_magic_sort_stock_name_search IS 'Magic_sort表股票名称全文搜索索引';

-- 分析表统计信息，优化查询计划
ANALYZE magic_sort;
