import re
import logging
from typing import List, Optional, Dict, Any
from datetime import datetime, date

logger = logging.getLogger(__name__)

def build_api_response(
    data: Any = None,
    message: str = None,
    success: bool = True,
    meta: Optional[Dict[str, Any]] = None,
    pagination: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """构建统一的 API 响应格式

    自动将 Pydantic 模型转换为字典，避免 ResponseValidationError。
    """
    # 自动转换 Pydantic 模型为字典
    if hasattr(meta, '__dict__'):
        meta = meta.__dict__
    if hasattr(pagination, '__dict__'):
        pagination = pagination.__dict__

    return {
        "success": success,
        "data": data,
        "message": message,
        "meta": meta,
        "pagination": pagination
    }

def validate_stock_code(code: str) -> bool:
    """验证股票代码格式"""
    if not code:
        return False

    # A 股代码格式：6 位数字
    a_stock_pattern = r'^\d{6}$'
    if re.match(a_stock_pattern, code):
        return True

    # 美股代码格式：1-5 位字母，可能包含数字
    us_stock_pattern = r'^[A-Z]{1,5}$'
    if re.match(us_stock_pattern, code):
        return True

    # 港股代码格式：4-5 位数字
    hk_stock_pattern = r'^\d{4,5}$'
    if re.match(hk_stock_pattern, code):
        return True

    # 其他国际股票代码：字母数字组合，长度 2-10 位
    international_pattern = r'^[A-Z0-9]{2,10}$'
    if re.match(international_pattern, code):
        return True

    return False

def normalize_stock_code(code: str) -> str:
    """标准化股票代码"""
    if not code:
        return ""

    # 转换为大写，移除空格
    normalized = code.strip().upper()

    # 对于 A 股代码，处理各种格式
    # 格式 1: 000001.SZ, 000001.SH
    if re.match(r'^\d{6}\.(SZ|SH)$', normalized):
        return normalized[:6]  # 只返回前 6 位数字

    # 格式 2: SZ000001, SH000001
    if re.match(r'^(SZ|SH)\d{6}$', normalized):
        return normalized[2:]  # 去掉前缀，返回 6 位数字

    # 格式 3: 直接的 6 位数字
    if re.match(r'^\d{6}$', normalized):
        return normalized

    # 对于美股代码，移除非字母数字字符
    if re.match(r'^[A-Z]{1,5}$', normalized):
        return normalized

    # 对于港股代码，移除非数字字符并确保 4-5 位
    if re.match(r'^\d{4,5}$', normalized):
        return normalized

    # 对于其他国际股票代码，移除特殊字符，保留字母数字
    cleaned = re.sub(r'[^A-Z0-9]', '', normalized)
    if len(cleaned) >= 2 and len(cleaned) <= 10:
        return cleaned

    return ""

def format_price(price: float, precision: int = 2) -> float:
    """格式化价格数据"""
    if price is None:
        return 0.0

    try:
        return round(float(price), precision)
    except (ValueError, TypeError):
        return 0.0

def format_volume(volume: int) -> int:
    """格式化成交量数据"""
    if volume is None:
        return 0

    try:
        return int(volume)
    except (ValueError, TypeError):
        return 0

def calculate_change_rate(current: float, previous: float) -> float:
    """计算涨跌幅"""
    if not previous or previous == 0:
        return 0.0

    try:
        return round(((current - previous) / previous) * 100, 2)
    except (ValueError, TypeError, ZeroDivisionError):
        return 0.0

def date_to_string(date_obj: date) -> str:
    """日期转字符串"""
    if isinstance(date_obj, str):
        return date_obj

    if isinstance(date_obj, date):
        return date_obj.strftime('%Y-%m-%d')

    return ""

def string_to_date(date_str: str) -> Optional[date]:
    """字符串转日期"""
    if not date_str:
        return None

    try:
        return datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError:
        try:
            return datetime.strptime(date_str, '%Y%m%d').date()
        except ValueError:
            logger.warning(f"无法解析日期：{date_str}")
            return None

def clean_data_dict(data: Dict[str, Any]) -> Dict[str, Any]:
    """清理数据字典，移除 None 值"""
    return {k: v for k, v in data.items() if v is not None}

def safe_float(value: Any, default: float = 0.0) -> float:
    """安全转换为浮点数"""
    if value is None:
        return default

    try:
        return float(value)
    except (ValueError, TypeError):
        return default

def safe_int(value: Any, default: int = 0) -> int:
    """安全转换为整数"""
    if value is None:
        return default

    try:
        return int(value)
    except (ValueError, TypeError):
        return default

def generate_search_keywords(text: str) -> List[str]:
    """生成搜索关键词"""
    if not text:
        return []

    # 移除特殊字符，保留中英文和数字
    cleaned = re.sub(r'[^\w\u4e00-\u9fff]', ' ', text)

    # 分割并过滤空字符串
    keywords = [keyword.strip() for keyword in cleaned.split() if keyword.strip()]

    return keywords

def format_market_name(market: str) -> str:
    """格式化市场名称"""
    market_mapping = {
        'SH': '上海证券交易所',
        'SZ': '深圳证券交易所',
        'BJ': '北京证券交易所',
        'sh': '上海证券交易所',
        'sz': '深圳证券交易所',
        'bj': '北京证券交易所'
    }

    return market_mapping.get(market, market)

def get_market_from_code(code: str) -> str:
    """根据股票代码判断市场"""
    if not code or len(code) != 6:
        return ""

    # 上海证券交易所：60 开头
    if code.startswith('60'):
        return 'SH'

    # 深圳证券交易所：00、30 开头
    if code.startswith(('00', '30')):
        return 'SZ'

    # 北京证券交易所：43、83、87 开头
    if code.startswith(('43', '83', '87')):
        return 'BJ'

    return ""

def validate_date_range(start_date: str, end_date: str, max_days: int = 365) -> bool:
    """验证日期范围"""
    try:
        start = string_to_date(start_date)
        end = string_to_date(end_date)

        if not start or not end:
            return False

        if start > end:
            return False

        # 检查日期范围不超过最大天数
        if (end - start).days > max_days:
            return False

        return True

    except Exception:
        return False
