"""
预测融合单元测试
"""

import pytest
from app.services.knn.fusion.prediction_fusion import PredictionFusion


class TestPredictionFusion:
    """测试预测融合器"""
    
    def setup_method(self):
        """设置测试"""
        self.fusion = PredictionFusion()
    
    def test_calculate_consistency_perfect(self):
        """测试完美一致"""
        score = self.fusion.calculate_consistency_score('neutral', 0.0)
        assert score == 1.0
        
        score = self.fusion.calculate_consistency_score('up', 0.03)
        assert score == 1.0
    
    def test_calculate_consistency_adjacent(self):
        """测试相邻类别"""
        score = self.fusion.calculate_consistency_score('up', 0.015)  # 接近neutral
        assert score == 0.7
    
    def test_calculate_consistency_distant(self):
        """测试远距离类别"""
        score = self.fusion.calculate_consistency_score('strong_up', -0.06)  # strong_down
        assert score == 0.1
    
    def test_generate_prediction_interval(self):
        """测试预测区间生成"""
        predictions = [0.02, 0.03, 0.025]  # 2%, 3%, 2.5%
        current_price = 100.0
        
        interval = self.fusion.generate_prediction_interval(predictions, current_price)
        
        assert isinstance(interval, tuple)
        assert len(interval) == 2
        assert interval[0] < interval[1]
        assert interval[0] > 0  # 价格不能为负
    
    def test_fuse_predictions(self):
        """测试完整融合"""
        classification_result = {
            'direction': 'up',
            'probability': 0.75,
            'probabilities': {'up': 0.75, 'neutral': 0.25}
        }
        
        regression_result = {
            'final_prediction': 0.028,
            'individual_predictions': {'knn': 0.03, 'rf': 0.025, 'xgb': 0.029},
            'model_contributions': {'knn': 0.0105, 'rf': 0.0075, 'xgb': 0.01015},
            'uncertainty': 0.002,
            'weights': {'knn': 0.35, 'rf': 0.30, 'xgb': 0.35}
        }
        
        result = self.fusion.fuse_predictions(
            classification_result,
            regression_result,
            100.0
        )
        
        # 验证所有必需字段
        assert 'predicted_direction' in result
        assert 'direction_probability' in result
        assert 'predicted_price' in result
        assert 'predicted_change_percent' in result
        assert 'consistency_score' in result
        assert 'uncertainty_score' in result
        assert 'confidence_score' in result
        assert 'prediction_interval' in result
        
        # 验证数值范围
        assert 0 <= result['consistency_score'] <= 1
        assert 0 <= result['confidence_score'] <= 1
        assert result['uncertainty_score'] >= 0
    
    def test_infer_direction_from_change_strong_up(self):
        """测试从涨跌幅反推方向 - 大涨"""
        direction = self.fusion._infer_direction_from_change(0.06)  # +6%
        assert direction == 'strong_up'
        
        direction = self.fusion._infer_direction_from_change(0.05)  # +5% (边界)
        assert direction == 'strong_up'
    
    def test_infer_direction_from_change_up(self):
        """测试从涨跌幅反推方向 - 上涨"""
        direction = self.fusion._infer_direction_from_change(0.03)  # +3%
        assert direction == 'up'
        
        direction = self.fusion._infer_direction_from_change(0.02)  # +2% (边界)
        assert direction == 'up'
        
        direction = self.fusion._infer_direction_from_change(0.049)  # +4.9% (接近边界)
        assert direction == 'up'
    
    def test_infer_direction_from_change_neutral(self):
        """测试从涨跌幅反推方向 - 中性"""
        direction = self.fusion._infer_direction_from_change(0.01)  # +1%
        assert direction == 'neutral'
        
        direction = self.fusion._infer_direction_from_change(0.0)  # 0%
        assert direction == 'neutral'
        
        direction = self.fusion._infer_direction_from_change(-0.01)  # -1%
        assert direction == 'neutral'
        
        direction = self.fusion._infer_direction_from_change(0.019)  # +1.9% (接近边界)
        assert direction == 'neutral'
        
        direction = self.fusion._infer_direction_from_change(-0.019)  # -1.9% (接近边界)
        assert direction == 'neutral'
    
    def test_infer_direction_from_change_down(self):
        """测试从涨跌幅反推方向 - 下跌"""
        direction = self.fusion._infer_direction_from_change(-0.03)  # -3%
        assert direction == 'down'
        
        direction = self.fusion._infer_direction_from_change(-0.021)  # -2.1% (边界，应该返回down)
        assert direction == 'down'
        
        direction = self.fusion._infer_direction_from_change(-0.049)  # -4.9% (接近边界)
        assert direction == 'down'
        
        # -0.02 应该返回 neutral（边界值属于neutral范围）
        direction = self.fusion._infer_direction_from_change(-0.02)  # -2% (边界，属于neutral)
        assert direction == 'neutral'
    
    def test_infer_direction_from_change_strong_down(self):
        """测试从涨跌幅反推方向 - 大跌"""
        direction = self.fusion._infer_direction_from_change(-0.06)  # -6%
        assert direction == 'strong_down'
        
        direction = self.fusion._infer_direction_from_change(-0.051)  # -5.1% (小于-5%)
        assert direction == 'strong_down'
        
        # -0.05 应该返回 down（边界值属于down范围，因为 >= -0.05）
        direction = self.fusion._infer_direction_from_change(-0.05)  # -5% (边界，属于down)
        assert direction == 'down'
    
    def test_fuse_predictions_direction_correction(self):
        """测试方向修正逻辑 - 分类器和回归器不一致"""
        # 分类器预测上涨，但回归器预测下跌
        classification_result = {
            'direction': 'up',
            'probability': 0.75,
            'probabilities': {'up': 0.75, 'neutral': 0.25}
        }
        
        regression_result = {
            'final_prediction': -0.03,  # 下跌3%
            'individual_predictions': {'knn': -0.02, 'rf': -0.03, 'xgb': -0.04},
            'model_contributions': {'knn': -0.007, 'rf': -0.009, 'xgb': -0.014},
            'uncertainty': 0.008,
            'weights': {'knn': 0.35, 'rf': 0.30, 'xgb': 0.35}
        }
        
        result = self.fusion.fuse_predictions(
            classification_result,
            regression_result,
            100.0
        )
        
        # 验证最终方向应该是回归器的方向（down）
        assert result['predicted_direction'] == 'down'
        
        # 验证方向修正信息
        assert 'original_classifier_direction' in result
        assert 'direction_corrected' in result
        assert 'regression_direction' in result
        
        assert result['original_classifier_direction'] == 'up'
        assert result['direction_corrected'] == True
        assert result['regression_direction'] == 'down'
        
        # 验证涨跌幅与方向一致
        assert result['predicted_change_percent'] < 0  # 下跌
        assert result['predicted_direction'] == 'down'  # 方向一致
    
    def test_fuse_predictions_no_correction(self):
        """测试无方向修正 - 分类器和回归器一致"""
        # 分类器和回归器都预测上涨
        classification_result = {
            'direction': 'up',
            'probability': 0.80,
            'probabilities': {'up': 0.80, 'neutral': 0.20}
        }
        
        regression_result = {
            'final_prediction': 0.03,  # 上涨3%
            'individual_predictions': {'knn': 0.025, 'rf': 0.03, 'xgb': 0.035},
            'model_contributions': {'knn': 0.00875, 'rf': 0.009, 'xgb': 0.01225},
            'uncertainty': 0.004,
            'weights': {'knn': 0.35, 'rf': 0.30, 'xgb': 0.35}
        }
        
        result = self.fusion.fuse_predictions(
            classification_result,
            regression_result,
            100.0
        )
        
        # 验证最终方向应该是回归器的方向（up）
        assert result['predicted_direction'] == 'up'
        
        # 验证方向修正信息
        assert result['original_classifier_direction'] == 'up'
        assert result['direction_corrected'] == False
        assert result['regression_direction'] == 'up'
        
        # 验证涨跌幅与方向一致
        assert result['predicted_change_percent'] > 0  # 上涨
        assert result['predicted_direction'] == 'up'  # 方向一致
    
    def test_fuse_predictions_edge_cases(self):
        """测试边界情况"""
        # 测试中性预测
        classification_result = {
            'direction': 'neutral',
            'probability': 0.60,
            'probabilities': {'neutral': 0.60, 'up': 0.20, 'down': 0.20}
        }
        
        regression_result = {
            'final_prediction': 0.001,  # 接近0%
            'individual_predictions': {'knn': 0.0, 'rf': 0.001, 'xgb': 0.002},
            'model_contributions': {'knn': 0.0, 'rf': 0.0003, 'xgb': 0.0007},
            'uncertainty': 0.001,
            'weights': {'knn': 0.35, 'rf': 0.30, 'xgb': 0.35}
        }
        
        result = self.fusion.fuse_predictions(
            classification_result,
            regression_result,
            100.0
        )
        
        assert result['predicted_direction'] == 'neutral'
        assert result['direction_corrected'] == False
        
        # 测试极端值
        regression_result_extreme = {
            'final_prediction': 0.10,  # +10% (极端上涨)
            'individual_predictions': {'knn': 0.08, 'rf': 0.10, 'xgb': 0.12},
            'model_contributions': {'knn': 0.028, 'rf': 0.03, 'xgb': 0.042},
            'uncertainty': 0.016,
            'weights': {'knn': 0.35, 'rf': 0.30, 'xgb': 0.35}
        }
        
        result_extreme = self.fusion.fuse_predictions(
            classification_result,
            regression_result_extreme,
            100.0
        )
        
        assert result_extreme['predicted_direction'] == 'strong_up'
        assert result_extreme['predicted_change_percent'] == 10.0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])

