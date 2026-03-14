"""
神奇九转计算工具函数
"""

import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)


def calculate_magic_nine_turn_signal(kline_data: List[Dict[str, Any]]) -> int:
    """
    计算神奇九转信号（修正版3）
    
    神奇九转规则：
    - 看跌高九：收盘价高于其前面第4根K线的收盘价
    - 计算最接近当前日期的一轮满足条件的信号值
    
    逻辑：
    1. 先检查最新日期是否满足条件（收盘价 > 4天前的收盘价）
    2. 如果不满足，直接返回0（不入选）
    3. 如果满足，向前查找最近一轮满足条件的起点
    4. 即使连续天数达到9，也要继续向前查找
    5. 直到遇到不满足条件的那一天，停止查找
    6. 计算从起点到最新日期的总连续天数
    7. 如果总连续天数 >= 4，返回总连续天数（可能超过9）；否则返回0
    
    需要至少13天的数据（当前日 + 前12天，用于计算前4天）
    
    Args:
        kline_data: K线数据列表，按日期升序排列，至少13条
                    每条数据应包含 'close_price' 或 'close' 字段
        
    Returns:
        int: 九转信号值（0 或 >= 4的整数，可能超过9）
             - 0: 不满足条件或数据不足
             - >= 4: 从最新日期开始连续满足条件的天数（至少4天才能入选，可能超过9）
    """
    try:
        # 检查数据量
        if len(kline_data) < 13:
            logger.warning(f"K线数据不足，需要至少13天，当前只有{len(kline_data)}天")
            return 0
        
        # 步骤1：检查最新日期是否满足条件
        latest_idx = len(kline_data) - 1
        latest_close = kline_data[latest_idx].get('close_price') or kline_data[latest_idx].get('close')
        if not latest_close or latest_close <= 0:
            return 0
        
        # 获取最新日期4天前的收盘价
        compare_idx = latest_idx - 4
        if compare_idx < 0:
            return 0
        
        compare_close = kline_data[compare_idx].get('close_price') or kline_data[compare_idx].get('close')
        if not compare_close or compare_close <= 0:
            return 0
        
        # 如果最新日期不满足条件，直接返回0
        if latest_close <= compare_close:
            return 0
        
        # 步骤2：最新日期满足条件，向前查找最近一轮满足条件的起点
        count = 1  # 最新日期已经满足条件，计数从1开始
        
        # 从最新日期的前一天开始向前遍历
        for i in range(latest_idx - 1, 3, -1):  # 从最新-1到第4天（索引从0开始）
            # 获取当前收盘价
            current_close = kline_data[i].get('close_price') or kline_data[i].get('close')
            if not current_close or current_close <= 0:
                # 数据无效，停止查找
                break
            
            # 获取4天前的收盘价
            compare_idx = i - 4
            if compare_idx < 0:
                break
            
            compare_close = kline_data[compare_idx].get('close_price') or kline_data[compare_idx].get('close')
            if not compare_close or compare_close <= 0:
                # 数据无效，停止查找
                break
            
            # 判断是否满足条件（当前价 > 4天前价）
            if current_close > compare_close:
                # 满足条件，计数加1
                count += 1
                # 即使达到9，也要继续向前查找，直到遇到不满足条件的那一天
            else:
                # 不满足条件，停止查找（已找到最近一轮满足条件的起点）
                break
        
        # 步骤3：返回结果（只有连续满足4天及以上才返回）
        return count if count >= 4 else 0
        
    except Exception as e:
        logger.error(f"计算神奇九转信号失败: {e}", exc_info=True)
        return 0
