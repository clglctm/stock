"""
财务数据相关模型
支持19项财务指标获取和神奇排序功能
"""

from sqlalchemy import Column, Integer, String, DECIMAL, BigInteger, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models.base import TimestampMixin
from datetime import datetime
from typing import Optional


class StockDataDetail(Base, TimestampMixin):
    """股票财务数据详情表 - 存储19项核心财务指标"""
    __tablename__ = "stockdatadetail"
    
    id = Column(Integer, primary_key=True, index=True)
    stock_code = Column(String(10), unique=True, nullable=False, index=True, comment="股票代码")
    stock_name = Column(String(100), nullable=False, comment="股票名称")
    
    # 基础财务数据
    market_cap = Column(DECIMAL(20, 2), comment="股票总市值")
    net_profit = Column(DECIMAL(20, 2), comment="净利润")
    net_assets = Column(DECIMAL(20, 2), comment="净资产")
    revenue = Column(DECIMAL(20, 2), comment="营业收入")
    operating_cost = Column(DECIMAL(20, 2), comment="营业成本")
    operating_cash_flow = Column(DECIMAL(20, 2), comment="经营现金流")
    goodwill = Column(DECIMAL(20, 2), comment="商誉")
    eps = Column(DECIMAL(10, 4), comment="每股收益")
    bps = Column(DECIMAL(10, 4), comment="每股净资产")
    roe = Column(DECIMAL(8, 4), comment="净资产收益率")
    roa = Column(DECIMAL(8, 4), comment="总资产报酬率")
    gross_margin = Column(DECIMAL(8, 4), comment="毛利率")
    net_margin = Column(DECIMAL(8, 4), comment="净利率")
    debt_ratio = Column(DECIMAL(8, 4), comment="资产负债率")
    fixed_assets = Column(DECIMAL(20, 2), comment="固定资产")
    
    # 流动资产
    accounts_receivable = Column(DECIMAL(20, 2), comment="应收账款")
    other_receivables = Column(DECIMAL(20, 2), comment="其他应收款")
    prepaid_expenses = Column(DECIMAL(20, 2), comment="预付账款")
    inventory = Column(DECIMAL(20, 2), comment="存货")
    
    # 流动负债
    current_liabilities = Column(DECIMAL(20, 2), comment="流动负债")
    short_term_debt = Column(DECIMAL(20, 2), comment="短期借债")
    non_current_liabilities = Column(DECIMAL(20, 2), comment="一年内到期的非流动负债")
    
    # 长期负债
    notes_payable = Column(DECIMAL(20, 2), comment="应付票据")
    long_term_debt = Column(DECIMAL(20, 2), comment="长期借款")
    bonds_payable = Column(DECIMAL(20, 2), comment="应付债券")
    
    # 现金资产
    cash_and_equivalents = Column(DECIMAL(20, 2), comment="货币资金")
    trading_securities = Column(DECIMAL(20, 2), comment="交易性金融资产")
    
    # 交易数据
    closing_price = Column(DECIMAL(10, 3), comment="当天收盘价")
    highest_price = Column(DECIMAL(10, 3), comment="当天最高价")
    lowest_price = Column(DECIMAL(10, 3), comment="当天最低价")
    trading_volume = Column(BigInteger, comment="当天成交量")
    turnover = Column(DECIMAL(20, 2), comment="成交额")
    change_percent = Column(DECIMAL(8, 4), comment="涨跌幅")
    
    # AkShare特定字段
    industry = Column(String(100), comment="行业")
    pe_ratio = Column(DECIMAL(10, 4), comment="市盈率")
    pb_ratio = Column(DECIMAL(10, 4), comment="市净率")
    
    # 数据质量信息
    data_source = Column(String(50), comment="数据源")
    data_quality_score = Column(DECIMAL(3, 2), comment="数据质量评分 (0.00-1.00)")
    data_freshness = Column(DateTime, comment="数据新鲜度")
    
    # A股特定字段
    data_source_primary = Column(String(50), comment="主要数据源")
    data_source_backup = Column(String(50), comment="备用数据源")
    data_fusion_method = Column(String(50), comment="数据融合方法")
    data_confidence_score = Column(DECIMAL(3, 2), comment="数据置信度评分 (0.00-1.00)")
    last_data_update = Column(DateTime, comment="最后数据更新时间")
    fusion_sources = Column(String(500), comment="融合数据源列表(JSON格式)")
    
    # 增强数据源跟踪字段
    primary_data_source = Column(String(50), comment="主要数据源")
    backup_data_sources = Column(String(1000), comment="备用数据源列表(JSON格式)")
    fusion_method = Column(String(50), comment="数据融合方法")
    fusion_confidence = Column(DECIMAL(3, 2), comment="融合置信度评分 (0.00-1.00)")
    contributing_sources = Column(String(1000), comment="贡献数据源列表(JSON格式)")
    quality_assessment = Column(String(2000), comment="质量评估详情(JSON格式)")
    fusion_statistics = Column(String(2000), comment="融合统计信息(JSON格式)")
    last_fusion_time = Column(DateTime, comment="最后融合时间")
    data_source_weights = Column(String(1000), comment="数据源权重配置(JSON格式)")
    
    def __repr__(self):
        return f"<StockDataDetail(stock_code='{self.stock_code}', stock_name='{self.stock_name}')>"
    
    def to_dict(self) -> dict:
        """转换为字典格式 - 包含19个核心财务指标"""
        return {
            'id': self.id,
            'stock_code': self.stock_code,
            'stock_name': self.stock_name,
            
            # 19个核心财务指标
            # 基础财务数据 (7个指标)
            'net_profit': float(self.net_profit) if self.net_profit else 0.0,
            'net_assets': float(self.net_assets) if self.net_assets else 0.0,
            'revenue': float(self.revenue) if self.revenue else 0.0,
            'operating_cost': float(self.operating_cost) if self.operating_cost else 0.0,
            'operating_cash_flow': float(self.operating_cash_flow) if self.operating_cash_flow else 0.0,
            'goodwill': float(self.goodwill) if self.goodwill else 0.0,
            'fixed_assets': float(self.fixed_assets) if self.fixed_assets else 0.0,
            
            # 流动资产 (4个指标)
            'accounts_receivable': float(self.accounts_receivable) if self.accounts_receivable else 0.0,
            'other_receivables': float(self.other_receivables) if self.other_receivables else 0.0,
            'prepaid_expenses': float(self.prepaid_expenses) if self.prepaid_expenses else 0.0,
            'inventory': float(self.inventory) if self.inventory else 0.0,
            
            # 流动负债 (3个指标)
            'current_liabilities': float(self.current_liabilities) if self.current_liabilities else 0.0,
            'short_term_debt': float(self.short_term_debt) if self.short_term_debt else 0.0,
            'non_current_liabilities': float(self.non_current_liabilities) if self.non_current_liabilities else 0.0,
            
            # 长期负债 (3个指标)
            'notes_payable': float(self.notes_payable) if self.notes_payable else 0.0,
            'long_term_debt': float(self.long_term_debt) if self.long_term_debt else 0.0,
            'bonds_payable': float(self.bonds_payable) if self.bonds_payable else 0.0,
            
            # 现金资产 (2个指标)
            'cash_and_equivalents': float(self.cash_and_equivalents) if self.cash_and_equivalents else 0.0,
            'trading_securities': float(self.trading_securities) if self.trading_securities else 0.0,
            
            # 其他数据
            'market_cap': float(self.market_cap) if self.market_cap else 0.0,
            'closing_price': float(self.closing_price) if self.closing_price else 0.0,
            'highest_price': float(self.highest_price) if self.highest_price else 0.0,
            'lowest_price': float(self.lowest_price) if self.lowest_price else 0.0,
            'trading_volume': int(self.trading_volume) if self.trading_volume else 0,
            'turnover': float(self.turnover) if self.turnover else 0.0,
            'change_percent': float(self.change_percent) if self.change_percent else 0.0,
            'industry': self.industry,
            'pe_ratio': float(self.pe_ratio) if self.pe_ratio else 0.0,
            'pb_ratio': float(self.pb_ratio) if self.pb_ratio else 0.0,
            'data_source': self.data_source,
            'data_quality_score': float(self.data_quality_score) if self.data_quality_score else 0.0,
            'data_freshness': self.data_freshness.isoformat() if self.data_freshness else None,
            'data_source_primary': self.data_source_primary,
            'data_source_backup': self.data_source_backup,
            'data_fusion_method': self.data_fusion_method,
            'data_confidence_score': float(self.data_confidence_score) if self.data_confidence_score else 0.0,
            'last_data_update': self.last_data_update.isoformat() if self.last_data_update else None,
            'fusion_sources': self.fusion_sources,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    def calculate_roc(self) -> Optional[float]:
        """
        计算有形资本回报率 (ROC) - 使用新的计算引擎
        
        公式: ROC = 净利润/(固定资产+应收账款+其他应收款+预付账款+存货-流动负债)
        """
        try:
            from app.services.calculation_engine import calculation_engine
            result = calculation_engine.calculate_both_metrics(self)
            return result.roc_value if result.roc_valid else None
        except Exception as e:
            # 如果计算引擎不可用，返回None
            return None
    
    def calculate_roe(self) -> Optional[float]:
        """
        计算企业收益率 (ROE) - 使用新的计算引擎
        
        公式: ROE = 净利润/(股票总市值+短期借款+一年内到期的非流动负债+应付票据+长期借款+应付债券-货币资金-交易性金融资产)
        """
        try:
            from app.services.calculation_engine import calculation_engine
            result = calculation_engine.calculate_both_metrics(self)
            return result.roe_value if result.roe_valid else None
        except Exception as e:
            # 如果计算引擎不可用，返回None
            return None
    
    def calculate_confidence_score(self) -> float:
        """计算数据置信度评分"""
        try:
            # 基于数据质量评分和融合源数量计算置信度
            base_score = float(self.data_quality_score) if self.data_quality_score else 0.0
            
            # 如果有融合源，增加置信度
            if self.fusion_sources:
                import json
                try:
                    sources = json.loads(self.fusion_sources)
                    if isinstance(sources, list) and len(sources) > 1:
                        base_score += 0.1  # 多源融合增加10%置信度
                except:
                    pass
            
            # 如果有主要和备用数据源，增加置信度
            if self.data_source_primary and self.data_source_backup:
                base_score += 0.05  # 双源备份增加5%置信度
            
            return min(max(base_score, 0.0), 1.0)
        except Exception:
            return 0.0
    
    def get_data_source_info(self) -> dict:
        """获取数据源信息"""
        return {
            'primary_source': self.data_source_primary,
            'backup_source': self.data_source_backup,
            'fusion_method': self.data_fusion_method,
            'fusion_sources': self.fusion_sources,
            'confidence_score': self.calculate_confidence_score(),
            'last_update': self.last_data_update.isoformat() if self.last_data_update else None
        }


class FinancialDataSource(Base, TimestampMixin):
    """财务数据源状态监控表"""
    __tablename__ = "financial_data_sources"
    
    id = Column(Integer, primary_key=True, index=True)
    source_name = Column(String(50), unique=True, nullable=False, index=True, comment="数据源名称")
    is_active = Column(Boolean, default=True, comment="是否激活")
    success_rate = Column(DECIMAL(5, 2), default=1.0, comment="成功率 (0.00-1.00)")
    avg_response_time = Column(DECIMAL(10, 3), default=0.0, comment="平均响应时间 (毫秒)")
    data_quality_score = Column(DECIMAL(5, 2), default=0.8, comment="数据质量分数 (0.00-1.00)")
    last_success_at = Column(DateTime, comment="最后成功时间")
    last_error_at = Column(DateTime, comment="最后错误时间")
    error_count = Column(Integer, default=0, comment="错误次数")
    success_count = Column(Integer, default=0, comment="成功次数")
    
    def __repr__(self):
        return f"<FinancialDataSource(source_name='{self.source_name}', is_active={self.is_active})>"
    
    def to_dict(self) -> dict:
        """转换为字典格式"""
        return {
            'id': self.id,
            'source_name': self.source_name,
            'is_active': self.is_active,
            'success_rate': float(self.success_rate) if self.success_rate else 0.0,
            'avg_response_time': float(self.avg_response_time) if self.avg_response_time else 0.0,
            'data_quality_score': float(self.data_quality_score) if self.data_quality_score else 0.0,
            'last_success_at': self.last_success_at.isoformat() if self.last_success_at else None,
            'last_error_at': self.last_error_at.isoformat() if self.last_error_at else None,
            'error_count': self.error_count,
            'success_count': self.success_count,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class ROC(Base, TimestampMixin):
    """有形资本回报率排序表 - 股票代码为主键"""
    __tablename__ = "roc"
    
    stock_code = Column(String(10), primary_key=True, comment="股票代码（主键）")
    stock_name = Column(String(100), nullable=False, comment="股票名称")
    roc_value = Column(DECIMAL(15, 6), nullable=False, default=0.000000, comment="有形资本回报率")
    sequence_number = Column(Integer, nullable=False, default=0, comment="排序序号（按ROC值降序排列）")
    
    def __repr__(self):
        return f"<ROC(stock_code='{self.stock_code}', roc_value={self.roc_value}, sequence={self.sequence_number})>"
    
    def to_dict(self) -> dict:
        """转换为字典格式"""
        return {
            'stock_code': self.stock_code,
            'stock_name': self.stock_name,
            'roc_value': float(self.roc_value) if self.roc_value else 0.0,
            'sequence_number': self.sequence_number,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class ROE(Base, TimestampMixin):
    """企业收益率排序表 - 股票代码为主键"""
    __tablename__ = "roe"
    
    stock_code = Column(String(10), primary_key=True, comment="股票代码（主键）")
    stock_name = Column(String(100), nullable=False, comment="股票名称")
    roe_value = Column(DECIMAL(15, 6), nullable=False, default=0.000000, comment="企业收益率")
    sequence_number = Column(Integer, nullable=False, default=0, comment="排序序号（按ROE值降序排列）")
    
    def __repr__(self):
        return f"<ROE(stock_code='{self.stock_code}', roe_value={self.roe_value}, sequence={self.sequence_number})>"
    
    def to_dict(self) -> dict:
        """转换为字典格式"""
        return {
            'stock_code': self.stock_code,
            'stock_name': self.stock_name,
            'roe_value': float(self.roe_value) if self.roe_value else 0.0,
            'sequence_number': self.sequence_number,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class MagicSort(Base, TimestampMixin):
    """神奇得分综合排序表 - 股票代码为主键"""
    __tablename__ = "magic_sort"
    
    stock_code = Column(String(10), primary_key=True, comment="股票代码（主键）")
    stock_name = Column(String(100), nullable=False, comment="股票名称")
    magic_score = Column(Integer, nullable=False, default=0, comment="神奇得分 = ROC序号 + ROE序号")
    roc_rank = Column(Integer, nullable=False, default=0, comment="ROC排名")
    roe_rank = Column(Integer, nullable=False, default=0, comment="ROE排名")
    sequence_number = Column(Integer, nullable=False, default=0, comment="排序序号（按神奇得分升序排列）")
    
    def __repr__(self):
        return f"<MagicSort(stock_code='{self.stock_code}', magic_score={self.magic_score}, sequence={self.sequence_number})>"
    
    def to_dict(self) -> dict:
        """转换为字典格式"""
        return {
            'stock_code': self.stock_code,
            'stock_name': self.stock_name,
            'magic_score': self.magic_score,
            'roc_rank': self.roc_rank,
            'roe_rank': self.roe_rank,
            'sequence_number': self.sequence_number,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
