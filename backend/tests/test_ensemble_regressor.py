"""
集成回归器单元测试
"""

import pytest
import numpy as np
from sklearn.neighbors import KNeighborsRegressor
from sklearn.ensemble import RandomForestRegressor
from xgboost import XGBRegressor

from app.services.knn.ensemble.ensemble_regressor import EnsembleRegressor


class TestEnsembleRegressor:
    """测试集成回归器"""
    
    def setup_method(self):
        """设置测试数据"""
        np.random.seed(42)
        self.X_train = np.random.randn(100, 10)
        self.y_train = np.random.randn(100)
        self.X_test = np.random.randn(10, 10)
        
        self.models = {
            'knn': KNeighborsRegressor(n_neighbors=5),
            'rf': RandomForestRegressor(n_estimators=10, random_state=42),
            'xgb': XGBRegressor(n_estimators=10, random_state=42, verbosity=0)
        }
    
    def test_init_default_weights(self):
        """测试默认权重初始化"""
        ensemble = EnsembleRegressor(self.models)
        
        assert len(ensemble.weights) == 3
        assert sum(ensemble.weights.values()) == pytest.approx(1.0)
        assert all(0 <= w <= 1 for w in ensemble.weights.values())
    
    def test_init_custom_weights(self):
        """测试自定义权重"""
        weights = {'knn': 0.4, 'rf': 0.3, 'xgb': 0.3}
        ensemble = EnsembleRegressor(self.models, weights=weights)
        
        assert ensemble.weights == weights
    
    def test_fit_and_predict(self):
        """测试训练和预测"""
        ensemble = EnsembleRegressor(self.models)
        ensemble.fit(self.X_train, self.y_train)
        
        assert ensemble.is_fitted
        
        predictions = ensemble.predict(self.X_test)
        assert len(predictions) == 10
        assert all(isinstance(p, (float, np.floating)) for p in predictions)
    
    def test_predict_with_contributions(self):
        """测试带贡献度的预测"""
        ensemble = EnsembleRegressor(self.models)
        ensemble.fit(self.X_train, self.y_train)
        
        result = ensemble.predict_with_contributions(self.X_test[:1])
        
        assert 'final_prediction' in result
        assert 'individual_predictions' in result
        assert 'model_contributions' in result
        assert 'uncertainty' in result
        assert 'weights' in result
        
        assert len(result['individual_predictions']) == 3
        assert len(result['model_contributions']) == 3
    
    def test_cross_validate_weights(self):
        """测试权重优化"""
        ensemble = EnsembleRegressor(self.models, auto_optimize=True)
        ensemble.fit(self.X_train, self.y_train)
        
        # 权重应该被优化
        assert ensemble.weights is not None
        assert sum(ensemble.weights.values()) == pytest.approx(1.0)
    
    def test_predict_before_fit_raises_error(self):
        """测试未训练就预测应该报错"""
        ensemble = EnsembleRegressor(self.models)
        
        with pytest.raises(ValueError, match="模型未训练"):
            ensemble.predict(self.X_test)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])

