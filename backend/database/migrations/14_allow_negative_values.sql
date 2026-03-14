-- 允许ROC和ROE值为负数
-- 创建时间: 2025-09-14
-- 版本: v3.3
-- 说明: 根据用户要求，允许ROC和ROE计算结果为负数，如实记录结果

-- 移除ROC表的非负约束
ALTER TABLE roc DROP CONSTRAINT IF EXISTS chk_roc_value;

-- 移除ROE表的非负约束
ALTER TABLE roe DROP CONSTRAINT IF EXISTS chk_roe_value;

-- 添加注释说明允许负值
COMMENT ON COLUMN roc.roc_value IS '有形资本回报率 = 净利润/(固定资产+应收账款+其他应收款+预付账款+存货-流动负债)，允许负值';
COMMENT ON COLUMN roe.roe_value IS '企业收益率 = 净利润/(股票总市值+短期借款+一年内到期的非流动负债+应付票据+长期借款+应付债券-货币资金-交易性金融资产)，允许负值';

-- 记录迁移信息
INSERT INTO migration_log (version, description, applied_at) 
VALUES ('14_allow_negative_values', '允许ROC和ROE值为负数', CURRENT_TIMESTAMP)
ON CONFLICT (version) DO NOTHING;
