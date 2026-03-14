-- ============================================================================
-- KNN集成学习数据库迁移
-- 版本: v3.0 - 集成学习
-- 创建时间: 2025-10-12
-- 描述: 为knn_enhanced_predictions表添加集成学习相关字段
-- ============================================================================

-- 1. 为knn_enhanced_predictions表添加集成学习字段
ALTER TABLE knn_enhanced_predictions
ADD COLUMN IF NOT EXISTS individual_predictions JSON,
ADD COLUMN IF NOT EXISTS consistency_score DECIMAL(5, 4),
ADD COLUMN IF NOT EXISTS uncertainty_score DECIMAL(5, 4),
ADD COLUMN IF NOT EXISTS prediction_interval_low DECIMAL(10, 4),
ADD COLUMN IF NOT EXISTS prediction_interval_high DECIMAL(10, 4),
ADD COLUMN IF NOT EXISTS ensemble_weights JSON;

-- 2. 添加约束
ALTER TABLE knn_enhanced_predictions
ADD CONSTRAINT IF NOT EXISTS chk_consistency_score 
CHECK (consistency_score IS NULL OR (consistency_score BETWEEN 0 AND 1));

ALTER TABLE knn_enhanced_predictions
ADD CONSTRAINT IF NOT EXISTS chk_uncertainty_score 
CHECK (uncertainty_score IS NULL OR uncertainty_score >= 0);

ALTER TABLE knn_enhanced_predictions
ADD CONSTRAINT IF NOT EXISTS chk_prediction_interval
CHECK (
    (prediction_interval_low IS NULL AND prediction_interval_high IS NULL) OR
    (prediction_interval_low IS NOT NULL AND prediction_interval_high IS NOT NULL AND prediction_interval_low < prediction_interval_high)
);

-- 3. 更新model_type约束，添加ensemble
ALTER TABLE knn_enhanced_predictions
DROP CONSTRAINT IF EXISTS knn_enhanced_predictions_model_type_check;

ALTER TABLE knn_enhanced_predictions
ADD CONSTRAINT knn_enhanced_predictions_model_type_check
CHECK (model_type IN ('single_knn', 'bagging', 'stacking', 'ensemble'));

-- 4. 创建索引以提高查询性能
CREATE INDEX IF NOT EXISTS idx_ensemble_consistency 
ON knn_enhanced_predictions(consistency_score DESC, created_at DESC)
WHERE model_type = 'ensemble';

CREATE INDEX IF NOT EXISTS idx_ensemble_uncertainty 
ON knn_enhanced_predictions(uncertainty_score ASC, created_at DESC)
WHERE model_type = 'ensemble';

CREATE INDEX IF NOT EXISTS idx_ensemble_confidence
ON knn_enhanced_predictions(confidence_score DESC, created_at DESC)
WHERE model_type = 'ensemble';

-- 5. 添加列注释
COMMENT ON COLUMN knn_enhanced_predictions.individual_predictions IS 
'各回归模型的独立预测结果，JSON格式: {"knn_regressor": 0.023, "random_forest": 0.021, "xgboost": 0.025}';

COMMENT ON COLUMN knn_enhanced_predictions.consistency_score IS 
'分类预测方向与回归预测涨跌幅的一致性评分，范围0-1，1表示完全一致';

COMMENT ON COLUMN knn_enhanced_predictions.uncertainty_score IS 
'预测不确定性，通过多个模型预测的标准差计算，值越小表示模型越一致';

COMMENT ON COLUMN knn_enhanced_predictions.prediction_interval_low IS 
'95%置信区间下限价格';

COMMENT ON COLUMN knn_enhanced_predictions.prediction_interval_high IS 
'95%置信区间上限价格';

COMMENT ON COLUMN knn_enhanced_predictions.ensemble_weights IS 
'集成权重，JSON格式: {"knn_regressor": 0.35, "random_forest": 0.30, "xgboost": 0.35}';

-- 6. 创建集成预测统计视图（扩展原有视图）
CREATE OR REPLACE VIEW v_ensemble_prediction_stats AS
SELECT 
    stock_code,
    COUNT(*) as total_predictions,
    AVG(consistency_score) as avg_consistency,
    AVG(uncertainty_score) as avg_uncertainty,
    AVG(confidence_score) as avg_confidence,
    AVG(ABS(predicted_change_percent)) as avg_abs_change,
    COUNT(CASE WHEN consistency_score >= 0.8 THEN 1 END) as high_consistency_count,
    COUNT(CASE WHEN uncertainty_score <= 0.01 THEN 1 END) as low_uncertainty_count
FROM knn_enhanced_predictions
WHERE model_type = 'ensemble'
GROUP BY stock_code;

COMMENT ON VIEW v_ensemble_prediction_stats IS 
'集成预测统计视图：按股票汇总一致性、不确定性等指标';

-- 7. 创建模型性能比较视图
CREATE OR REPLACE VIEW v_ensemble_model_performance AS
SELECT 
    prediction_id,
    stock_code,
    prediction_days,
    individual_predictions,
    ensemble_weights,
    consistency_score,
    uncertainty_score,
    predicted_change_percent,
    created_at
FROM knn_enhanced_predictions
WHERE model_type = 'ensemble'
ORDER BY created_at DESC;

COMMENT ON VIEW v_ensemble_model_performance IS 
'集成模型性能视图：展示各模型的独立预测和集成结果';

-- 8. 打印迁移完成信息
DO $$
BEGIN
    RAISE NOTICE '============================================';
    RAISE NOTICE 'KNN集成学习数据库迁移完成';
    RAISE NOTICE '新增字段: 6个';
    RAISE NOTICE '新增约束: 3个';
    RAISE NOTICE '新增索引: 3个';
    RAISE NOTICE '新增/更新视图: 2个';
    RAISE NOTICE '版本: v3.0';
    RAISE NOTICE '日期: 2025-10-12';
    RAISE NOTICE '============================================';
END $$;

