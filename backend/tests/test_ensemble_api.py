"""
集成预测API集成测试
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


class TestEnsembleAPI:
    """测试集成预测API"""
    
    def test_health_check(self):
        """测试健康检查"""
        response = client.get("/api/v1/knn-enhanced/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data['status'] == 'healthy'
        assert data['version'] == '3.0'
    
    def test_ensemble_prediction_success(self):
        """测试集成预测成功"""
        request_data = {
            "stock_code": "600519",
            "stock_name": "贵州茅台",
            "prediction_days": 3,
            "use_feature_selection": True,
            "n_features": 40
        }
        
        response = client.post(
            "/api/v1/knn-enhanced/predict/ensemble",
            json=request_data
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # 验证基本字段
        assert data['stock_code'] == '600519'
        assert data['prediction_days'] == 3
        assert data['model_type'] == 'ensemble'
        
        # 验证方向预测
        assert 'predicted_direction' in data
        assert 'direction_probability' in data
        assert 0 <= data['direction_probability'] <= 1
        
        # 验证价格预测
        assert 'predicted_price' in data
        assert 'predicted_change_percent' in data
        assert data['predicted_price'] > 0
        
        # 验证集成信息
        assert 'individual_predictions' in data
        assert len(data['individual_predictions']) == 3
        assert 'model_contributions' in data
        assert 'ensemble_weights' in data
        
        # 验证质量评估
        assert 'consistency_score' in data
        assert 'uncertainty_score' in data
        assert 'confidence_score' in data
        assert 0 <= data['consistency_score'] <= 1
        assert 0 <= data['confidence_score'] <= 1
        
        # 验证预测区间
        assert 'prediction_interval' in data
        assert len(data['prediction_interval']) == 2
        assert data['prediction_interval'][0] < data['prediction_interval'][1]
    
    def test_ensemble_prediction_invalid_stock(self):
        """测试无效股票代码"""
        request_data = {
            "stock_code": "INVALID",
            "prediction_days": 3
        }
        
        response = client.post(
            "/api/v1/knn-enhanced/predict/ensemble",
            json=request_data
        )
        
        # 应该返回错误（400或500）
        assert response.status_code in [400, 500]
    
    def test_ensemble_prediction_invalid_days(self):
        """测试无效预测天数"""
        request_data = {
            "stock_code": "600519",
            "prediction_days": 100  # 超出范围
        }
        
        response = client.post(
            "/api/v1/knn-enhanced/predict/ensemble",
            json=request_data
        )
        
        # 应该返回参数错误
        assert response.status_code == 422  # Validation error


if __name__ == '__main__':
    pytest.main([__file__, '-v'])

