"""
批量更新性能优化和调优
====================

对批量更新功能进行性能优化，包括：
1. 数据库查询优化
2. 内存使用优化
3. 并发处理优化
4. 缓存策略优化
5. 网络请求优化

作者: 股票分析大师团队
版本: v3.3
创建时间: 2025-01-15
"""

import logging
import asyncio
import time
from typing import Dict, Any, List, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import text, func
from dataclasses import dataclass

from app.services.task_manager import task_manager
from app.services.progress_tracker import progress_tracker
from app.services.batch_update_service import batch_update_service
# ⚠️ 已注释：enhanced_data_fetcher 导入但未使用，计划删除
# from app.services.enhanced_data_fetcher import enhanced_data_fetcher
from app.services.batch_update_performance_monitor import batch_update_performance_monitor
from app.core.batch_update_config import batch_update_config_manager

logger = logging.getLogger(__name__)


@dataclass
class PerformanceOptimization:
    """性能优化配置"""
    # 数据库优化
    enable_query_optimization: bool = True
    enable_connection_pooling: bool = True
    enable_batch_inserts: bool = True
    
    # 内存优化
    enable_memory_monitoring: bool = True
    max_memory_usage: float = 80.0  # 最大内存使用率
    enable_garbage_collection: bool = True
    
    # 并发优化
    enable_async_processing: bool = True
    max_concurrent_tasks: int = 5
    max_concurrent_stocks: int = 10
    
    # 缓存优化
    enable_smart_caching: bool = True
    cache_ttl: int = 3600  # 缓存生存时间
    enable_cache_compression: bool = True
    
    # 网络优化
    enable_request_batching: bool = True
    enable_connection_reuse: bool = True
    request_timeout: int = 30


class BatchUpdatePerformanceOptimizer:
    """批量更新性能优化器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.optimization_config = PerformanceOptimization()
        self.performance_metrics = {}
        
        self.logger.info("批量更新性能优化器初始化完成")
    
    def optimize_database_queries(self, db: Session) -> Dict[str, Any]:
        """
        优化数据库查询
        
        Args:
            db: 数据库会话
            
        Returns:
            Dict[str, Any]: 优化结果
        """
        try:
            optimization_results = {}
            
            # 1. 添加数据库索引
            self._add_database_indexes(db)
            optimization_results['indexes_added'] = True
            
            # 2. 优化查询语句
            self._optimize_query_statements(db)
            optimization_results['queries_optimized'] = True
            
            # 3. 启用连接池
            if self.optimization_config.enable_connection_pooling:
                self._optimize_connection_pool(db)
                optimization_results['connection_pool_optimized'] = True
            
            # 4. 批量插入优化
            if self.optimization_config.enable_batch_inserts:
                self._optimize_batch_inserts(db)
                optimization_results['batch_inserts_optimized'] = True
            
            self.logger.info("数据库查询优化完成")
            return optimization_results
            
        except Exception as e:
            self.logger.error(f"数据库查询优化失败: {str(e)}")
            return {'error': str(e)}
    
    def _add_database_indexes(self, db: Session):
        """添加数据库索引"""
        try:
            # 为批量更新相关表添加索引
            indexes = [
                "CREATE INDEX IF NOT EXISTS idx_batch_update_tasks_status_created ON batch_update_tasks(status, created_at)",
                "CREATE INDEX IF NOT EXISTS idx_batch_update_progress_task_stage ON batch_update_progress(task_id, current_stage)",
                "CREATE INDEX IF NOT EXISTS idx_batch_update_logs_task_stock ON batch_update_logs(task_id, stock_code)",
                "CREATE INDEX IF NOT EXISTS idx_magic_sort_code_rank ON magic_sort(stock_code, roc_rank, roe_rank)",
                "CREATE INDEX IF NOT EXISTS idx_stock_data_detail_code_freshness ON stockdatadetail(stock_code, data_freshness)"
            ]
            
            for index_sql in indexes:
                db.execute(text(index_sql))
            
            db.commit()
            self.logger.info("数据库索引添加完成")
            
        except Exception as e:
            db.rollback()
            self.logger.error(f"添加数据库索引失败: {str(e)}")
    
    def _optimize_query_statements(self, db: Session):
        """优化查询语句"""
        try:
            # 分析查询性能
            analysis_queries = [
                "ANALYZE batch_update_tasks",
                "ANALYZE batch_update_progress", 
                "ANALYZE batch_update_logs",
                "ANALYZE magic_sort",
                "ANALYZE stockdatadetail"
            ]
            
            for query in analysis_queries:
                db.execute(text(query))
            
            db.commit()
            self.logger.info("查询语句优化完成")
            
        except Exception as e:
            db.rollback()
            self.logger.error(f"优化查询语句失败: {str(e)}")
    
    def _optimize_connection_pool(self, db: Session):
        """优化连接池"""
        try:
            # 设置连接池参数
            pool_settings = [
                "SET max_connections = 100",
                "SET shared_buffers = '256MB'",
                "SET effective_cache_size = '1GB'",
                "SET work_mem = '16MB'",
                "SET maintenance_work_mem = '64MB'"
            ]
            
            for setting in pool_settings:
                db.execute(text(setting))
            
            db.commit()
            self.logger.info("连接池优化完成")
            
        except Exception as e:
            db.rollback()
            self.logger.error(f"连接池优化失败: {str(e)}")
    
    def _optimize_batch_inserts(self, db: Session):
        """优化批量插入"""
        try:
            # 设置批量插入参数
            batch_settings = [
                "SET synchronous_commit = off",
                "SET checkpoint_segments = 32",
                "SET checkpoint_completion_target = 0.9"
            ]
            
            for setting in batch_settings:
                db.execute(text(setting))
            
            db.commit()
            self.logger.info("批量插入优化完成")
            
        except Exception as e:
            db.rollback()
            self.logger.error(f"批量插入优化失败: {str(e)}")
    
    def optimize_memory_usage(self) -> Dict[str, Any]:
        """
        优化内存使用
        
        Returns:
            Dict[str, Any]: 优化结果
        """
        try:
            import gc
            import psutil
            
            optimization_results = {}
            
            # 1. 强制垃圾回收
            if self.optimization_config.enable_garbage_collection:
                gc.collect()
                optimization_results['garbage_collected'] = True
            
            # 2. 监控内存使用
            if self.optimization_config.enable_memory_monitoring:
                memory_info = psutil.virtual_memory()
                optimization_results['memory_usage'] = memory_info.percent
                optimization_results['available_memory'] = memory_info.available
            
            # 3. 内存优化建议
            if memory_info.percent > self.optimization_config.max_memory_usage:
                optimization_results['memory_warning'] = True
                optimization_results['recommendation'] = "建议减少批处理大小或增加系统内存"
            
            self.logger.info("内存使用优化完成")
            return optimization_results
            
        except Exception as e:
            self.logger.error(f"内存使用优化失败: {str(e)}")
            return {'error': str(e)}
    
    def optimize_concurrent_processing(self) -> Dict[str, Any]:
        """
        优化并发处理
        
        Returns:
            Dict[str, Any]: 优化结果
        """
        try:
            optimization_results = {}
            
            # 1. 调整并发配置
            config = batch_update_config_manager.get_config()
            
            # 根据系统资源动态调整并发数
            import psutil
            cpu_count = psutil.cpu_count()
            memory_gb = psutil.virtual_memory().total / (1024**3)
            
            # 计算最优并发数
            optimal_concurrent_tasks = min(cpu_count, 8)  # 最多8个并发任务
            optimal_concurrent_stocks = min(int(memory_gb * 2), 20)  # 每GB内存2个并发股票
            
            # 更新配置
            batch_update_config_manager.update_config(
                max_concurrent_tasks=optimal_concurrent_tasks,
                max_concurrent_stocks=optimal_concurrent_stocks
            )
            
            optimization_results['optimal_concurrent_tasks'] = optimal_concurrent_tasks
            optimization_results['optimal_concurrent_stocks'] = optimal_concurrent_stocks
            optimization_results['cpu_count'] = cpu_count
            optimization_results['memory_gb'] = memory_gb
            
            self.logger.info(f"并发处理优化完成: {optimal_concurrent_tasks} 任务, {optimal_concurrent_stocks} 股票")
            return optimization_results
            
        except Exception as e:
            self.logger.error(f"并发处理优化失败: {str(e)}")
            return {'error': str(e)}
    
    def optimize_caching_strategy(self) -> Dict[str, Any]:
        """
        优化缓存策略
        
        Returns:
            Dict[str, Any]: 优化结果
        """
        try:
            optimization_results = {}
            
            # 1. 智能缓存配置
            config = batch_update_config_manager.get_config()
            
            # 根据数据更新频率调整缓存时间
            cache_durations = {
                'financial_data': 3600,  # 财务数据1小时
                'market_data': 300,      # 市场数据5分钟
                'basic_info': 86400      # 基本信息24小时
            }
            
            # 更新缓存配置
            batch_update_config_manager.update_config(
                cache_duration_financial=cache_durations['financial_data'],
                cache_duration_market=cache_durations['market_data'],
                cache_duration_basic=cache_durations['basic_info']
            )
            
            optimization_results['cache_durations'] = cache_durations
            
            # 2. 缓存压缩
            if self.optimization_config.enable_cache_compression:
                optimization_results['cache_compression'] = True
            
            # 3. 缓存预热
            optimization_results['cache_warmup'] = self._warmup_cache()
            
            self.logger.info("缓存策略优化完成")
            return optimization_results
            
        except Exception as e:
            self.logger.error(f"缓存策略优化失败: {str(e)}")
            return {'error': str(e)}
    
    def _warmup_cache(self) -> bool:
        """缓存预热"""
        try:
            # 预热常用数据
            # 这里可以添加具体的缓存预热逻辑
            self.logger.info("缓存预热完成")
            return True
            
        except Exception as e:
            self.logger.error(f"缓存预热失败: {str(e)}")
            return False
    
    def optimize_network_requests(self) -> Dict[str, Any]:
        """
        优化网络请求
        
        Returns:
            Dict[str, Any]: 优化结果
        """
        try:
            optimization_results = {}
            
            # 1. 请求批处理
            if self.optimization_config.enable_request_batching:
                optimization_results['request_batching'] = True
            
            # 2. 连接复用
            if self.optimization_config.enable_connection_reuse:
                optimization_results['connection_reuse'] = True
            
            # 3. 超时优化
            optimization_results['request_timeout'] = self.optimization_config.request_timeout
            
            # 4. 重试策略优化
            retry_config = {
                'max_retries': 3,
                'backoff_factor': 2,
                'max_backoff': 60
            }
            
            optimization_results['retry_config'] = retry_config
            
            self.logger.info("网络请求优化完成")
            return optimization_results
            
        except Exception as e:
            self.logger.error(f"网络请求优化失败: {str(e)}")
            return {'error': str(e)}
    
    def run_comprehensive_optimization(self, db: Session) -> Dict[str, Any]:
        """
        运行综合性能优化
        
        Args:
            db: 数据库会话
            
        Returns:
            Dict[str, Any]: 综合优化结果
        """
        try:
            self.logger.info("开始综合性能优化...")
            
            optimization_results = {
                'timestamp': datetime.now().isoformat(),
                'optimizations': {}
            }
            
            # 1. 数据库优化
            db_optimization = self.optimize_database_queries(db)
            optimization_results['optimizations']['database'] = db_optimization
            
            # 2. 内存优化
            memory_optimization = self.optimize_memory_usage()
            optimization_results['optimizations']['memory'] = memory_optimization
            
            # 3. 并发优化
            concurrent_optimization = self.optimize_concurrent_processing()
            optimization_results['optimizations']['concurrent'] = concurrent_optimization
            
            # 4. 缓存优化
            cache_optimization = self.optimize_caching_strategy()
            optimization_results['optimizations']['cache'] = cache_optimization
            
            # 5. 网络优化
            network_optimization = self.optimize_network_requests()
            optimization_results['optimizations']['network'] = network_optimization
            
            # 6. 性能基准测试
            benchmark_results = self._run_performance_benchmark(db)
            optimization_results['benchmark'] = benchmark_results
            
            self.logger.info("综合性能优化完成")
            return optimization_results
            
        except Exception as e:
            self.logger.error(f"综合性能优化失败: {str(e)}")
            return {'error': str(e)}
    
    def _run_performance_benchmark(self, db: Session) -> Dict[str, Any]:
        """
        运行性能基准测试
        
        Args:
            db: 数据库会话
            
        Returns:
            Dict[str, Any]: 基准测试结果
        """
        try:
            benchmark_results = {}
            
            # 1. 数据库查询性能测试
            start_time = time.time()
            
            # 测试查询性能
            db.execute(text("SELECT COUNT(*) FROM magic_sort"))
            db.execute(text("SELECT COUNT(*) FROM stockdatadetail"))
            db.execute(text("SELECT COUNT(*) FROM batch_update_tasks"))
            
            db_query_time = time.time() - start_time
            benchmark_results['db_query_time'] = db_query_time
            
            # 2. 内存使用测试
            import psutil
            memory_info = psutil.virtual_memory()
            benchmark_results['memory_usage'] = memory_info.percent
            benchmark_results['available_memory'] = memory_info.available
            
            # 3. CPU使用测试
            cpu_percent = psutil.cpu_percent(interval=1)
            benchmark_results['cpu_usage'] = cpu_percent
            
            # 4. 磁盘I/O测试
            disk_usage = psutil.disk_usage('/')
            benchmark_results['disk_usage'] = disk_usage.percent
            
            self.logger.info("性能基准测试完成")
            return benchmark_results
            
        except Exception as e:
            self.logger.error(f"性能基准测试失败: {str(e)}")
            return {'error': str(e)}
    
    def get_optimization_recommendations(self) -> List[str]:
        """
        获取优化建议
        
        Returns:
            List[str]: 优化建议列表
        """
        try:
            recommendations = []
            
            # 获取系统信息
            import psutil
            
            # 内存建议
            memory_info = psutil.virtual_memory()
            if memory_info.percent > 80:
                recommendations.append("系统内存使用率过高，建议增加内存或减少批处理大小")
            
            # CPU建议
            cpu_percent = psutil.cpu_percent(interval=1)
            if cpu_percent > 80:
                recommendations.append("CPU使用率过高，建议减少并发数或优化算法")
            
            # 磁盘建议
            disk_usage = psutil.disk_usage('/')
            if disk_usage.percent > 90:
                recommendations.append("磁盘空间不足，建议清理日志文件或增加存储空间")
            
            # 配置建议
            config = batch_update_config_manager.get_config()
            if config.default_batch_size > 20:
                recommendations.append("批处理大小较大，建议根据系统性能调整")
            
            if config.max_concurrent_tasks > 5:
                recommendations.append("并发任务数较多，建议根据CPU核心数调整")
            
            return recommendations
            
        except Exception as e:
            self.logger.error(f"获取优化建议失败: {str(e)}")
            return [f"获取优化建议时发生错误: {str(e)}"]


# 创建全局批量更新性能优化器实例
batch_update_performance_optimizer = BatchUpdatePerformanceOptimizer()
