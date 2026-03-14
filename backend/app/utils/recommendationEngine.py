"""
操作建议生成引擎
==================

基于预测涨跌幅和置信度生成投资操作建议

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-10-13
"""

from typing import Dict


# 默认建议阈值
DEFAULT_THRESHOLDS = {
    'strong_buy': 5,          # 涨幅 > 5%
    'buy': 2,                 # 涨幅 2-5%
    'hold': 2,                # 涨跌幅 -2% ~ 2%
    'sell': -2,               # 跌幅 -5% ~ -2%
    'strong_sell': -5,        # 跌幅 < -5%
    'caution_threshold': 60   # 置信度 < 60% 添加"谨慎"前缀
}


def generate_recommendation(
    change_percent: float,
    confidence: float,
    thresholds: Dict = None
) -> str:
    """
    生成投资操作建议
    
    Args:
        change_percent: 预测涨跌幅百分比（如 5.2 表示 5.2%）
        confidence: 置信度（0-1之间，如 0.75 表示 75%）
        thresholds: 自定义阈值配置
        
    Returns:
        str: 操作建议文本
    """
    if thresholds is None:
        thresholds = DEFAULT_THRESHOLDS
    
    # 将置信度转换为百分比
    confidence_percent = confidence * 100
    
    # 判断是否需要谨慎前缀
    needs_caution = confidence_percent < thresholds['caution_threshold']
    
    # 根据涨跌幅确定基础建议
    if change_percent > thresholds['strong_buy']:
        base_recommendation = '强烈买入'
    elif change_percent > thresholds['buy']:
        base_recommendation = '买入'
    elif change_percent >= -thresholds['hold']:
        base_recommendation = '持有'
    elif change_percent >= thresholds['strong_sell']:
        base_recommendation = '卖出'
    else:
        base_recommendation = '强烈卖出'
    
    # 如果需要谨慎且不是持有，添加谨慎前缀
    if needs_caution and base_recommendation != '持有':
        return f"谨慎{base_recommendation}"
    
    return base_recommendation


def get_recommendation_color(recommendation: str) -> str:
    """
    获取操作建议对应的颜色
    
    Args:
        recommendation: 操作建议
        
    Returns:
        str: 十六进制颜色代码
    """
    if '强烈买入' in recommendation:
        return '#4caf50'  # 深绿色
    if '买入' in recommendation:
        return '#8bc34a'  # 浅绿色
    if '持有' in recommendation:
        return '#9e9e9e'  # 灰色
    if '卖出' in recommendation and '强烈' not in recommendation:
        return '#ff9800'  # 橙色
    if '强烈卖出' in recommendation:
        return '#f44336'  # 红色
    return '#000000'  # 默认黑色


def get_recommendation_priority(recommendation: str) -> int:
    """
    获取操作建议的优先级（用于排序）
    
    Args:
        recommendation: 操作建议
        
    Returns:
        int: 优先级数字（越大越优先）
    """
    if '强烈买入' in recommendation:
        return 5
    if '买入' in recommendation:
        return 4
    if '持有' in recommendation:
        return 3
    if '卖出' in recommendation and '强烈' not in recommendation:
        return 2
    if '强烈卖出' in recommendation:
        return 1
    return 0


def get_recommendation_description(
    recommendation: str,
    change_percent: float,
    confidence: float
) -> str:
    """
    获取操作建议的详细说明
    
    Args:
        recommendation: 操作建议
        change_percent: 涨跌幅
        confidence: 置信度
        
    Returns:
        str: 详细说明文本
    """
    confidence_percent = round(confidence * 100, 1)
    change_text = f"上涨{change_percent:.2f}%" if change_percent > 0 else f"下跌{abs(change_percent):.2f}%"
    
    descriptions = {
        '强烈买入': f"预测{change_text}，置信度{confidence_percent}%，建议积极买入",
        '买入': f"预测{change_text}，置信度{confidence_percent}%，建议适量买入",
        '持有': f"预测波动较小（{change_percent:.2f}%），置信度{confidence_percent}%，建议继续持有",
        '卖出': f"预测{change_text}，置信度{confidence_percent}%，建议减仓",
        '强烈卖出': f"预测{change_text}，置信度{confidence_percent}%，建议尽快卖出",
    }
    
    # 处理谨慎前缀
    for key, value in descriptions.items():
        if key in recommendation:
            if '谨慎' in recommendation:
                return f"{value}（注意：置信度较低，请谨慎操作）"
            return value
    
    return f"{change_text}，置信度{confidence_percent}%"

