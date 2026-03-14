"""
方向修正集成测试
验证回归器优先策略在实际预测中的表现
"""

import pytest
import numpy as np
from app.services.knn.fusion.prediction_fusion import PredictionFusion


class TestDirectionCorrectionIntegration:
    """测试方向修正集成逻辑"""
    
    def setup_method(self):
        """设置测试"""
        self.fusion = PredictionFusion()
    
    def test_direction_matches_change_percent(self):
        """测试方向与涨跌幅一致"""
        test_cases = [
            {
                'classification': {'direction': 'up', 'probability': 0.8, 'probabilities': {'up': 0.8}},
                'regression': {'final_prediction': 0.03, 'individual_predictions': {'knn': 0.03}, 
                              'model_contributions': {}, 'uncertainty': 0.01, 'weights': {}},
                'expected_direction': 'up',
                'expected_corrected': False
            },
            {
                'classification': {'direction': 'up', 'probability': 0.7, 'probabilities': {'up': 0.7}},
                'regression': {'final_prediction': -0.03, 'individual_predictions': {'knn': -0.03}, 
                              'model_contributions': {}, 'uncertainty': 0.01, 'weights': {}},
                'expected_direction': 'down',  # 应该修正为down
                'expected_corrected': True
            },
            {
                'classification': {'direction': 'neutral', 'probability': 0.6, 'probabilities': {'neutral': 0.6}},
                'regression': {'final_prediction': 0.06, 'individual_predictions': {'knn': 0.06}, 
                              'model_contributions': {}, 'uncertainty': 0.01, 'weights': {}},
                'expected_direction': 'strong_up',  # 应该修正为strong_up
                'expected_corrected': True
            }
        ]
        
        for i, case in enumerate(test_cases):
            result = self.fusion.fuse_predictions(
                case['classification'],
                case['regression'],
                100.0
            )
            
            # 验证最终方向与预期一致
            assert result['predicted_direction'] == case['expected_direction'], \
                f"测试用例{i+1}失败: 期望方向={case['expected_direction']}, 实际方向={result['predicted_direction']}"
            
            # 验证方向修正标志
            assert result['direction_corrected'] == case['expected_corrected'], \
                f"测试用例{i+1}失败: 期望修正={case['expected_corrected']}, 实际修正={result['direction_corrected']}"
            
            # 验证方向与涨跌幅一致
            change_percent = result['predicted_change_percent']
            direction = result['predicted_direction']
            
            if change_percent >= 5:
                assert direction == 'strong_up', f"涨跌幅{change_percent}%应该对应strong_up"
            elif change_percent >= 2:
                assert direction == 'up', f"涨跌幅{change_percent}%应该对应up"
            elif change_percent >= -2:
                assert direction == 'neutral', f"涨跌幅{change_percent}%应该对应neutral"
            elif change_percent >= -5:
                assert direction == 'down', f"涨跌幅{change_percent}%应该对应down"
            else:
                assert direction == 'strong_down', f"涨跌幅{change_percent}%应该对应strong_down"
    
    def test_all_direction_categories(self):
        """测试所有方向类别"""
        directions = ['strong_down', 'down', 'neutral', 'up', 'strong_up']
        change_values = [-0.06, -0.03, 0.0, 0.03, 0.06]
        
        for direction, change in zip(directions, change_values):
            classification = {
                'direction': direction,
                'probability': 0.7,
                'probabilities': {direction: 0.7}
            }
            
            regression = {
                'final_prediction': change,
                'individual_predictions': {'knn': change},
                'model_contributions': {},
                'uncertainty': 0.01,
                'weights': {}
            }
            
            result = self.fusion.fuse_predictions(
                classification,
                regression,
                100.0
            )
            
            # 验证方向与涨跌幅一致
            inferred_direction = self.fusion._infer_direction_from_change(change)
            assert result['predicted_direction'] == inferred_direction, \
                f"涨跌幅{change}应该对应方向{inferred_direction}，但得到{result['predicted_direction']}"
            
            # 如果分类器和回归器一致，不应该修正
            if direction == inferred_direction:
                assert result['direction_corrected'] == False
            else:
                assert result['direction_corrected'] == True


if __name__ == '__main__':
    pytest.main([__file__, '-v'])

