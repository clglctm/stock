"""
行业名称翻译服务
=================

提供中英文行业名称映射功能：
1. 行业ID到中文名称的映射
2. 中文名称到英文ID的映射
3. 支持常见行业的自动翻译
4. 支持动态添加新行业

作者: 股票分析大师团队
版本: v1.0
创建时间: 2026-03-05
"""

import logging
from typing import Dict, Optional

logger = logging.getLogger(__name__)


class TranslationService:
    """行业名称翻译服务"""

    # 行业ID到中文名称的映射
    INDUSTRY_ID_TO_NAME: Dict[str, str] = {
        'technology': '科技',
        'military': '军工',
        'energy': '能源',
        'securities': '证券',
        'tourism': '旅游及酒店',
        'banking': '银行',
        'semiconductor': '半导体',
        'battery': '电池',
        'real_estate': '房地产',
        'liquor': '白酒',
        'auto_parts': '汽车零部件',
        'auto_service': '汽车服务',
        'retail': '零售',
        'pharmaceutical': '医药',
        'communication': '通信设备',
        'entertainment': '影视院线',
        'gaming': '游戏',
        'motor': '电机',
        'consumer_electronics': '消费电子',
        'photovoltaic': '光伏设备',
        'insurance': '保险',
        'nonferrous_metals': '有色金属',
        'media': '文化传媒',
        'steel': '钢铁',
        'chemical': '化工',
        'machinery': '机械',
        'coal': '煤炭',
        'power': '电力',
        'environment': '环保',
        'transport': '交通运输',
        'building_materials': '建材',
        'textile': '纺织服装',
        'food': '食品饮料',
        'agriculture': '农林牧渔',
        'light_manufacturing': '轻工制造',
        'commerce': '商业贸易',
        'integrated_circuit': '集成电路',
        'software': '软件服务',
        'internet': '互联网',
        'education': '教育',
        'sports': '体育',
    }

    # 中文名称到行业ID的映射（反向映射）
    INDUSTRY_NAME_TO_ID: Dict[str, str] = {v: k for k, v in INDUSTRY_ID_TO_NAME.items()}

    # 支持的行业名称变体映射
    INDUSTRY_NAME_VARIANTS: Dict[str, str] = {
        '科技': 'technology',
        '军工': 'military',
        '能源': 'energy',
        '证券': 'securities',
        '旅游': 'tourism',
        '酒店': 'tourism',
        '旅游及酒店': 'tourism',
        '银行': 'banking',
        '半导体': 'semiconductor',
        '电池': 'battery',
        '房地产': 'real_estate',
        '白酒': 'liquor',
        '汽车零部件': 'auto_parts',
        '汽车服务': 'auto_service',
        '零售': 'retail',
        '医药': 'pharmaceutical',
        '通信设备': 'communication',
        '影视': 'entertainment',
        '院线': 'entertainment',
        '影视院线': 'entertainment',
        '游戏': 'gaming',
        '电机': 'motor',
        '消费电子': 'consumer_electronics',
        '光伏': 'photovoltaic',
        '光伏设备': 'photovoltaic',
        '保险': 'insurance',
        '有色金属': 'nonferrous_metals',
        '文化传媒': 'media',
        '钢铁': 'steel',
        '化工': 'chemical',
        '机械': 'machinery',
        '煤炭': 'coal',
        '电力': 'power',
        '环保': 'environment',
        '交通运输': 'transport',
        '建材': 'building_materials',
        '纺织': 'textile',
        '服装': 'textile',
        '纺织服装': 'textile',
        '食品': 'food',
        '饮料': 'food',
        '食品饮料': 'food',
        '农业': 'agriculture',
        '林业': 'agriculture',
        '牧业': 'agriculture',
        '渔业': 'agriculture',
        '农林牧渔': 'agriculture',
        '轻工': 'light_manufacturing',
        '轻工制造': 'light_manufacturing',
        '商业': 'commerce',
        '贸易': 'commerce',
        '商业贸易': 'commerce',
        '集成电路': 'integrated_circuit',
        '软件': 'software',
        '软件服务': 'software',
        '互联网': 'internet',
        '教育': 'education',
        '体育': 'sports',
    }

    def __init__(self):
        logger.info("行业名称翻译服务初始化完成")

    def get_industry_name(self, industry_id: str) -> Optional[str]:
        """
        获取行业中文名称

        Args:
            industry_id: 行业英文ID

        Returns:
            行业中文名称，如果不存在则返回 None
        """
        return self.INDUSTRY_ID_TO_NAME.get(industry_id)

    def get_industry_id(self, industry_name: str) -> Optional[str]:
        """
        获取行业英文ID

        Args:
            industry_name: 行业中文名称

        Returns:
            行业英文ID，如果不存在则返回 None
        """
        # 首先尝试精确匹配
        industry_id = self.INDUSTRY_NAME_TO_ID.get(industry_name)
        if industry_id:
            return industry_id

        # 尝试模糊匹配（检查是否包含关键词）
        for name, id_ in self.INDUSTRY_NAME_TO_ID.items():
            if industry_name in name or name in industry_name:
                logger.info(f"模糊匹配行业名称: {industry_name} -> {name}")
                return id_

        # 尝试变体匹配
        return self.INDUSTRY_NAME_VARIANTS.get(industry_name)

    def is_chinese_text(self, text: str) -> bool:
        """
        检查文本是否包含中文字符

        Args:
            text: 待检查的文本

        Returns:
            是否包含中文字符
        """
        for char in text:
            if '\u4e00' <= char <= '\u9fff':
                return True
        return False

    def normalize_industry_name(self, industry_name: str) -> str:
        """
        标准化行业名称
        - 如果是中文，转换为英文ID
        - 如果是英文，验证是否有效

        Args:
            industry_name: 原始行业名称

        Returns:
            标准化后的行业名称（英文ID）
        """
        # 如果已经是英文，检查是否在映射中
        if not self.is_chinese_text(industry_name):
            if industry_name.lower() in self.INDUSTRY_ID_TO_NAME:
                return industry_id.lower()
            logger.warning(f"未知的行业英文ID: {industry_name}")
            return industry_name

        # 如果是中文，转换为英文ID
        industry_id = self.get_industry_id(industry_name)
        if industry_id:
            return industry_id

        # 如果找不到映射，使用拼音或原始英文
        logger.warning(f"未找到行业名称映射: {industry_name}")
        return industry_name

    def add_industry_mapping(self, industry_id: str, industry_name: str) -> None:
        """
        动态添加新的行业映射

        Args:
            industry_id: 行业英文ID
            industry_name: 行业中文名称
        """
        self.INDUSTRY_ID_TO_NAME[industry_id] = industry_name
        self.INDUSTRY_NAME_TO_ID[industry_name] = industry_id
        self.INDUSTRY_NAME_VARIANTS[industry_name] = industry_id
        logger.info(f"添加行业映射: {industry_id} <-> {industry_name}")

    def get_all_industries(self) -> Dict[str, str]:
        """
        获取所有行业映射

        Returns:
            行业ID到中文名称的映射字典
        """
        return self.INDUSTRY_ID_TO_NAME.copy()


# 全局实例
translation_service = TranslationService()
