"""
KNN批量预测服务测试
==================

测试KNN批量预测服务的相关功能：
- 相关预测结果查询
- 数据类型检测
- 缓存机制

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-14
"""

import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
from datetime import date, datetime

from app.services.knn_batch_predict_service import KNNBatchPredictService
from app.models.knn_batch_prediction import KNNBatchPrediction
from app.models.index_stock_mapping import IndexStockMapping
from app.core.exceptions import DataSourceError


class TestKNNBatchPredictService:
    """KNN批量预测服务测试类"""
    
    def setup_method(self):
        """测试前准备"""
        self.service = KNNBatchPredictService()
        self.mock_db = Mock()
    
    @pytest.mark.asyncio
    async def test_get_relevant_predictions_index_type(self):
        """测试获取指数类型的相关预测结果"""
        # 准备测试数据
        mock_mappings = [
            Mock(stock_code='600036', stock_name='招商银行'),
            Mock(stock_code='600519', stock_name='贵州茅台'),
        ]
        
        mock_predictions = [
            Mock(
                stock_code='600036',
                stock_name='招商银行',
                sequence_number=1,
                magic_score=10,
                current_price=35.50,
                prediction_1day=36.20,
                prediction_3day=37.80,
                prediction_5day=39.50,
                change_percent_1day=1.97,
                change_percent_3day=6.48,
                change_percent_5day=11.27,
                confidence_3day=0.85,
                recommendation='买入',
                to_dict=Mock(return_value={
                    'stock_code': '600036',
                    'stock_name': '招商银行',
                    'sequence_number': 1,
                    'magic_score': 10,
                    'current_price': 35.50,
                    'prediction_1day': 36.20,
                    'prediction_3day': 37.80,
                    'prediction_5day': 39.50,
                    'change_percent_1day': 1.97,
                    'change_percent_3day': 6.48,
                    'change_percent_5day': 11.27,
                    'confidence_3day': 0.85,
                    'recommendation': '买入'
                })
            )
        ]
        
        # 模拟数据库查询
        with patch('app.models.index_stock_mapping.IndexStockMapping') as mock_mapping_model:
            mock_query = Mock()
            mock_query.filter.return_value.all.return_value = mock_mappings
            mock_mapping_model.query = mock_query
            
            with patch('app.models.knn_batch_prediction.KNNBatchPrediction') as mock_prediction_model:
                mock_pred_query = Mock()
                mock_pred_query.filter.return_value.order_by.return_value.all.return_value = mock_predictions
                mock_prediction_model.query = mock_pred_query
                
                # 执行测试
                result = await self.service.get_relevant_predictions(
                    self.mock_db, 'index', '000016'
                )
                
                # 验证结果
                assert len(result) == 1
                assert result[0]['stock_code'] == '600036'
                assert result[0]['stock_name'] == '招商银行'
                assert result[0]['prediction_1day'] == 36.20
    
    @pytest.mark.asyncio
    async def test_get_relevant_predictions_stock_type(self):
        """测试获取股票类型的相关预测结果"""
        # 准备测试数据
        mock_predictions = [
            Mock(
                stock_code='600036',
                stock_name='招商银行',
                sequence_number=1,
                magic_score=10,
                current_price=35.50,
                prediction_1day=36.20,
                prediction_3day=37.80,
                prediction_5day=39.50,
                change_percent_1day=1.97,
                change_percent_3day=6.48,
                change_percent_5day=11.27,
                confidence_3day=0.85,
                recommendation='买入',
                to_dict=Mock(return_value={
                    'stock_code': '600036',
                    'stock_name': '招商银行',
                    'sequence_number': 1,
                    'magic_score': 10,
                    'current_price': 35.50,
                    'prediction_1day': 36.20,
                    'prediction_3day': 37.80,
                    'prediction_5day': 39.50,
                    'change_percent_1day': 1.97,
                    'change_percent_3day': 6.48,
                    'change_percent_5day': 11.27,
                    'confidence_3day': 0.85,
                    'recommendation': '买入'
                })
            )
        ]
        
        # 模拟数据库查询
        with patch('app.models.knn_batch_prediction.KNNBatchPrediction') as mock_prediction_model:
            mock_query = Mock()
            mock_query.filter.return_value.order_by.return_value.all.return_value = mock_predictions
            mock_prediction_model.query = mock_query
            
            # 执行测试
            result = await self.service.get_relevant_predictions(
                self.mock_db, 'stock', '600036'
            )
            
            # 验证结果
            assert len(result) == 1
            assert result[0]['stock_code'] == '600036'
            assert result[0]['stock_name'] == '招商银行'
    
    @pytest.mark.asyncio
    async def test_get_relevant_predictions_invalid_type(self):
        """测试无效数据类型的处理"""
        # 执行测试
        result = await self.service.get_relevant_predictions(
            self.mock_db, 'invalid', 'test'
        )
        
        # 验证结果
        assert result == []
    
    @pytest.mark.asyncio
    async def test_get_relevant_predictions_no_mappings(self):
        """测试没有映射关系的情况"""
        # 模拟数据库查询返回空结果
        with patch('app.models.index_stock_mapping.IndexStockMapping') as mock_mapping_model:
            mock_query = Mock()
            mock_query.filter.return_value.all.return_value = []
            mock_mapping_model.query = mock_query
            
            # 执行测试
            result = await self.service.get_relevant_predictions(
                self.mock_db, 'index', '000016'
            )
            
            # 验证结果
            assert result == []
    
    @pytest.mark.asyncio
    async def test_get_relevant_predictions_database_error(self):
        """测试数据库错误处理"""
        # 模拟数据库异常
        with patch('app.models.index_stock_mapping.IndexStockMapping') as mock_mapping_model:
            mock_query = Mock()
            mock_query.filter.side_effect = Exception("Database error")
            mock_mapping_model.query = mock_query
            
            # 执行测试并验证异常
            with pytest.raises(DataSourceError) as exc_info:
                await self.service.get_relevant_predictions(
                    self.mock_db, 'index', '000016'
                )
            
            assert "获取相关预测结果失败" in str(exc_info.value)


class TestIndexStockMapping:
    """指数股票映射模型测试类"""
    
    def test_to_dict(self):
        """测试模型转换为字典"""
        mapping = IndexStockMapping(
            index_code='000016',
            index_name='上证50',
            stock_code='600036',
            stock_name='招商银行',
            weight=8.50,
            is_active=True
        )
        
        result = mapping.to_dict()
        
        assert result['index_code'] == '000016'
        assert result['index_name'] == '上证50'
        assert result['stock_code'] == '600036'
        assert result['stock_name'] == '招商银行'
        assert result['weight'] == 8.50
        assert result['is_active'] == True


if __name__ == '__main__':
    pytest.main([__file__])
