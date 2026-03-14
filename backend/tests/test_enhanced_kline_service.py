# 单支股票数据更新服务测试用例
# 功能：测试单支股票数据更新服务的各项功能
# 创建时间：2025-01-14

import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime, date, timedelta

from app.services.enhanced_kline_service import SingleStockUpdateService
from app.models.stock import StockKlineData


class TestSingleStockUpdateService:
    """单支股票数据更新服务测试类"""
    
    @pytest.fixture
    def service(self):
        """创建服务实例"""
        return SingleStockUpdateService()
    
    @pytest.fixture
    def mock_kline_data(self):
        """模拟K线数据"""
        return [
            {
                'trade_date': '2025-01-14',
                'open_price': 10.0,
                'close_price': 10.5,
                'high_price': 10.8,
                'low_price': 9.8,
                'volume': 1000000,
                'turnover': 10500000
            },
            {
                'trade_date': '2025-01-13',
                'open_price': 9.8,
                'close_price': 10.0,
                'high_price': 10.2,
                'low_price': 9.5,
                'volume': 950000,
                'turnover': 9500000
            }
        ]
    
    @pytest.fixture
    def mock_external_data(self, mock_kline_data):
        """模拟外部数据源响应"""
        return {
            'stock_code': '000001',
            'period': 'daily',
            'data': mock_kline_data,
            'data_source': 'akshare',
            'timestamp': datetime.now().isoformat(),
            'data_quality_score': 0.95,
            'data_freshness': '实时数据',
            'total_count': len(mock_kline_data)
        }
    
    @pytest.mark.asyncio
    async def test_get_incremental_data_success(self, service, mock_external_data):
        """测试成功获取增量数据"""
        with patch.object(service, '_get_latest_data', return_value=None), \
             patch.object(service, '_get_external_data_with_retry', return_value=mock_external_data), \
             patch.object(service, '_save_incremental_data', return_value={
                 'total_count': 2,
                 'new_count': 2,
                 'updated_count': 0
             }):
            
            result = await service.get_incremental_data(
                stock_code='000001',
                period='daily',
                start_date='2025-01-13',
                end_date='2025-01-14'
            )
            
            assert result['success'] is True
            assert result['data_count'] == 2
            assert result['incremental_count'] == 2
    
    @pytest.mark.asyncio
    async def test_get_incremental_data_no_update_needed(self, service):
        """测试数据已是最新，无需更新"""
        # 模拟最新数据是今天的
        latest_data = Mock()
        latest_data.updated_at = datetime.now()
        latest_data.trade_date = date.today()
        
        with patch.object(service, '_get_latest_data', return_value=latest_data):
            result = await service.get_incremental_data(
                stock_code='000001',
                period='daily'
            )
            
            assert result['success'] is True
            assert result['data_count'] == 0
            assert result['incremental_count'] == 0
            assert '数据已是最新' in result['message']
    
    @pytest.mark.asyncio
    async def test_get_incremental_data_external_failure(self, service):
        """测试外部数据源获取失败"""
        with patch.object(service, '_get_latest_data', return_value=None), \
             patch.object(service, '_get_external_data_with_retry', return_value={'data': None}):
            
            result = await service.get_incremental_data(
                stock_code='000001',
                period='daily'
            )
            
            assert result['success'] is False
            assert '未获取到外部数据' in result['message']
    
    @pytest.mark.asyncio
    async def test_get_incremental_data_quality_check_failure(self, service, mock_external_data):
        """测试数据质量检查失败"""
        # 修改数据质量分数
        mock_external_data['data_quality_score'] = 0.5
        
        with patch.object(service, '_get_latest_data', return_value=None), \
             patch.object(service, '_get_external_data_with_retry', return_value=mock_external_data):
            
            result = await service.get_incremental_data(
                stock_code='000001',
                period='daily'
            )
            
            assert result['success'] is False
            assert '数据质量不达标' in result['message']
    
    def test_validate_data_quality_success(self, service, mock_kline_data):
        """测试数据质量验证成功"""
        result = service._validate_data_quality(mock_kline_data)
        
        assert result['quality_score'] == 1.0
        assert result['valid_records'] == 2
        assert result['total_records'] == 2
        assert len(result['issues']) == 0
    
    def test_validate_data_quality_failure(self, service):
        """测试数据质量验证失败"""
        # 创建有问题的数据
        bad_data = [
            {
                'trade_date': '2025-01-14',
                'open_price': 10.0,
                'close_price': 10.5,
                'high_price': 9.0,  # 最高价小于收盘价
                'low_price': 9.8,
                'volume': 1000000,
                'turnover': 10500000
            }
        ]
        
        result = service._validate_data_quality(bad_data)
        
        assert result['quality_score'] < 1.0
        assert result['valid_records'] == 0
        assert result['total_records'] == 1
        assert len(result['issues']) > 0
    
    def test_determine_data_range_no_existing_data(self, service):
        """测试确定数据范围 - 无现有数据"""
        result = service._determine_data_range(
            latest_data=None,
            start_date='2025-01-13',
            end_date='2025-01-14'
        )
        
        assert result['needs_update'] is True
        assert result['start_date'] == '2025-01-13'
        assert result['end_date'] == '2025-01-14'
        assert result['reason'] == 'no_existing_data'
    
    def test_determine_data_range_fresh_data(self, service):
        """测试确定数据范围 - 数据新鲜"""
        # 模拟最新数据是1小时前更新的
        latest_data = Mock()
        latest_data.updated_at = datetime.now() - timedelta(hours=1)
        
        result = service._determine_data_range(
            latest_data=latest_data,
            start_date='2025-01-13',
            end_date='2025-01-14'
        )
        
        assert result['needs_update'] is False
        assert result['reason'] == 'data_fresh'
    
    def test_determine_data_range_incremental_update(self, service):
        """测试确定数据范围 - 增量更新"""
        # 模拟最新数据是2天前更新的
        latest_data = Mock()
        latest_data.updated_at = datetime.now() - timedelta(days=2)
        latest_data.trade_date = date.today() - timedelta(days=2)
        
        result = service._determine_data_range(
            latest_data=latest_data,
            start_date=None,
            end_date='2025-01-14'
        )
        
        assert result['needs_update'] is True
        assert result['reason'] == 'incremental_update'
        assert result['end_date'] == '2025-01-14'
    
    @pytest.mark.asyncio
    async def test_batch_update_stocks_success(self, service, mock_external_data):
        """测试批量更新股票成功"""
        stock_codes = ['000001', '000002']
        
        with patch.object(service, 'get_incremental_data', return_value={
            'success': True,
            'message': '更新成功',
            'data_count': 2,
            'incremental_count': 1
        }):
            result = await service.batch_update_stocks(
                stock_codes=stock_codes,
                period='daily'
            )
            
            assert result['success'] is True
            assert result['success_count'] == 2
            assert result['failed_count'] == 0
            assert result['total_count'] == 2
            assert len(result['results']) == 2
    
    @pytest.mark.asyncio
    async def test_batch_update_stocks_partial_failure(self, service):
        """测试批量更新股票部分失败"""
        stock_codes = ['000001', '000002']
        
        def mock_get_incremental_data(stock_code, **kwargs):
            if stock_code == '000001':
                return {
                    'success': True,
                    'message': '更新成功',
                    'data_count': 2,
                    'incremental_count': 1
                }
            else:
                return {
                    'success': False,
                    'message': '更新失败',
                    'data_count': 0,
                    'incremental_count': 0
                }
        
        with patch.object(service, 'get_incremental_data', side_effect=mock_get_incremental_data):
            result = await service.batch_update_stocks(
                stock_codes=stock_codes,
                period='daily'
            )
            
            assert result['success'] is True
            assert result['success_count'] == 1
            assert result['failed_count'] == 1
            assert result['total_count'] == 2
    
    @pytest.mark.asyncio
    async def test_batch_update_stocks_with_progress(self, service):
        """测试带进度反馈的批量更新"""
        stock_codes = ['000001', '000002']
        task_id = 'test_task'
        client_id = 'test_client'
        
        with patch.object(service, 'get_incremental_data', return_value={
            'success': True,
            'message': '更新成功',
            'data_count': 2,
            'incremental_count': 1
        }), \
        patch('app.core.websocket_manager.progress_tracker') as mock_progress:
            
            result = await service.batch_update_stocks(
                stock_codes=stock_codes,
                period='daily',
                task_id=task_id,
                client_id=client_id
            )
            
            assert result['success'] is True
            # 验证进度跟踪器被调用
            assert mock_progress.update_progress.called
            assert mock_progress.complete_task.called


if __name__ == '__main__':
    pytest.main([__file__])
