"""
批量处理服务模块
================

实现四阶段批量更新系统：
1. 股票数据批量更新
2. ROC表批量更新
3. ROE表批量更新
4. 神奇排序表批量更新

作者: 股票分析大师团队
版本: v4.0
创建时间: 2025-01-25
"""

from .batch_stock_data_service import batch_stock_data_service
from .batch_roc_calculation_service import batch_roc_calculation_service
from .batch_roe_calculation_service import batch_roe_calculation_service
from .batch_magic_sort_service import batch_magic_sort_service
from .four_stage_progress_tracker import four_stage_progress_tracker

__all__ = [
    'batch_stock_data_service',
    'batch_roc_calculation_service', 
    'batch_roe_calculation_service',
    'batch_magic_sort_service',
    'four_stage_progress_tracker'
]
