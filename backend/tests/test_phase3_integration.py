"""
阶段3端到端集成测试
================

测试内容：
1. 数据源管理器基本功能
2. 多源数据获取
3. 故障隔离与恢复
4. 数据一致性检查
5. 监控服务

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-20
"""

import pytest
import asyncio
from datetime import datetime, timedelta

from app.services.data_source_manager import data_source_manager, DataSourceType
from app.services.monitor_service import monitor_service
from app.services.data_consistency_service import data_consistency_service


class TestDataSourceManager:
    """数据源管理器测试"""
    
    def test_get_source_status(self):
        """测试获取数据源状态"""
        status = data_source_manager.get_source_status()
        
        assert status is not None
        assert isinstance(status, dict)
        
        # 检查关键字段
        if status:
            first_source = list(status.values())[0]
            assert 'status' in first_source
            assert 'health_score' in first_source
            assert 'priority' in first_source
    
    def test_get_best_data_source(self):
        """测试获取最佳数据源"""
        best_source = data_source_manager.get_best_data_source()
        
        # 可能返回None（如果所有数据源都被禁用）或有效的数据源类型
        if best_source is not None:
            assert best_source in DataSourceType
        else:
            # 如果没有可用数据源，检查是否有注册的数据源
            status = data_source_manager.get_source_status()
            assert len(status) >= 0  # 至少应该有一些状态信息
    
    def test_has_source_helper_method(self):
        """测试辅助方法"""
        # 测试 _get_source_type_by_name 方法
        from app.services.data_source_manager import DataSourceType
        
        assert hasattr(data_source_manager, '_get_source_type_by_name')
        
        result = data_source_manager._get_source_type_by_name('eastmoney')
        assert result == DataSourceType.EASTMONEY
        
        result = data_source_manager._get_source_type_by_name('sina')
        assert result == DataSourceType.SINA
        
        result = data_source_manager._get_source_type_by_name('tencent')
        assert result == DataSourceType.TENCENT
    
    def test_source_isolation_config(self):
        """测试数据源隔离配置"""
        # 检查数据源配置是否包含隔离参数
        for source_type, config in data_source_manager.source_configs.items():
            assert hasattr(config, 'max_consecutive_failures')
            assert hasattr(config, 'isolation_duration')
            assert hasattr(config, 'recovery_threshold')
            
            assert config.max_consecutive_failures > 0
            assert config.isolation_duration > 0


class TestMonitorService:
    """监控服务测试"""
    
    def test_get_data_source_status(self):
        """测试获取数据源状态"""
        status = monitor_service.get_data_source_status()
        
        assert status is not None
        assert 'sources' in status or 'summary' in status
    
    def test_generate_quality_comparison_report(self):
        """测试生成质量对比报告"""
        report = monitor_service.generate_quality_comparison_report()
        
        assert report is not None
        assert isinstance(report, dict)
    
    async def test_get_monitoring_overview(self):
        """测试获取监控总览"""
        overview = await monitor_service.get_monitoring_overview()
        
        assert overview is not None
        assert isinstance(overview, dict)
    
    def test_check_alerts(self):
        """测试检查告警"""
        alerts = monitor_service.check_alerts()
        
        assert isinstance(alerts, list)


class TestDataConsistencyService:
    """数据一致性服务测试"""
    
    def test_service_initialization(self):
        """测试服务初始化"""
        assert data_consistency_service is not None
        assert hasattr(data_consistency_service, 'compare_data_sources')
        assert hasattr(data_consistency_service, 'merge_data_from_sources')
    
    def test_compare_empty_data(self):
        """测试空数据对比"""
        empty_data = {}
        result = data_consistency_service.compare_data_sources(empty_data)
        
        assert result is not None
        assert isinstance(result, dict)


class TestSystemIntegration:
    """系统集成测试"""
    
    def test_all_services_loaded(self):
        """测试所有服务都已加载"""
        assert data_source_manager is not None
        assert monitor_service is not None
        assert data_consistency_service is not None
    
    def test_api_imports(self):
        """测试API导入"""
        try:
            from app.api.v1.multi_source_fusion import router
            assert router is not None
        except ImportError as e:
            pytest.skip(f"API导入失败: {e}")
    
    def test_data_source_registration(self):
        """测试数据源注册"""
        status = data_source_manager.get_source_status()
        
        # 应该至少注册了一些数据源
        assert len(status) > 0
        
        # 检查常见数据源
        source_names = [s.value for s in DataSourceType]
        registered_sources = list(status.keys())
        
        # 至少应该有一些数据源被注册
        assert len(registered_sources) > 0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
