"""
个股分析专家预测结果模型
==================
"""

from sqlalchemy import Column, Integer, String, Date, DECIMAL, TIMESTAMP, UniqueConstraint
from app.core.database import Base
from datetime import date
from typing import Dict, Any, Optional


class StockExpertAnalysis(Base):
    """个股分析专家预测结果记录"""

    __tablename__ = "stock_expert_analysis"

    id = Column(Integer, primary_key=True, index=True)
    stock_code = Column(String(10), nullable=False, index=True, comment="股票代码")
    stock_name = Column(String(100), nullable=False, comment="股票名称")
    analysis_date = Column(Date, nullable=False, index=True, comment="分析日期（自然日）")
    
    # 当前价格信息
    current_price = Column(DECIMAL(12, 4), nullable=False, comment="当前价格")
    current_trade_date = Column(Date, nullable=True, comment="当前价格所在的交易日期")
    
    # KNN预测数据（1天、2天、3天）
    knn_prediction_1d_price = Column(DECIMAL(12, 4), nullable=True, comment="KNN 1天预测价格")
    knn_change_percent_1d = Column(DECIMAL(8, 4), nullable=True, comment="KNN 1天预测涨跌幅")
    knn_prediction_2d_price = Column(DECIMAL(12, 4), nullable=True, comment="KNN 2天预测价格")
    knn_change_percent_2d = Column(DECIMAL(8, 4), nullable=True, comment="KNN 2天预测涨跌幅")
    knn_prediction_3d_price = Column(DECIMAL(12, 4), nullable=True, comment="KNN 3天预测价格")
    knn_change_percent_3d = Column(DECIMAL(8, 4), nullable=True, comment="KNN 3天预测涨跌幅")
    knn_confidence_3d = Column(DECIMAL(5, 4), nullable=True, comment="KNN 3天预测置信度")
    
    # LSTM-KNN预测数据（1天、2天、3天）
    lstm_prediction_1d_price = Column(DECIMAL(12, 4), nullable=True, comment="LSTM-KNN 1天预测价格")
    lstm_change_percent_1d = Column(DECIMAL(8, 4), nullable=True, comment="LSTM-KNN 1天预测涨跌幅")
    lstm_prediction_2d_price = Column(DECIMAL(12, 4), nullable=True, comment="LSTM-KNN 2天预测价格")
    lstm_change_percent_2d = Column(DECIMAL(8, 4), nullable=True, comment="LSTM-KNN 2天预测涨跌幅")
    lstm_prediction_3d_price = Column(DECIMAL(12, 4), nullable=True, comment="LSTM-KNN 3天预测价格")
    lstm_change_percent_3d = Column(DECIMAL(8, 4), nullable=True, comment="LSTM-KNN 3天预测涨跌幅")
    lstm_confidence_3d = Column(DECIMAL(5, 4), nullable=True, comment="LSTM-KNN 3天预测置信度")
    
    # 时间戳
    created_at = Column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default="CURRENT_TIMESTAMP",
        comment="创建时间",
    )
    updated_at = Column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default="CURRENT_TIMESTAMP",
        comment="更新时间",
    )
    
    # 表级约束
    __table_args__ = (
        UniqueConstraint('analysis_date', 'stock_code', name='uq_stock_expert_analysis_date_code'),
    )

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        def safe_float(value: Optional[Any]) -> Optional[float]:
            """安全转换为float"""
            if value is None:
                return None
            try:
                return float(value)
            except (ValueError, TypeError):
                return None
        
        return {
            "stock_code": self.stock_code,
            "stock_name": self.stock_name,
            "analysis_date": self.analysis_date.isoformat() if self.analysis_date else None,
            "current_price": safe_float(self.current_price) or 0.0,
            "current_trade_date": self.current_trade_date.isoformat() if self.current_trade_date else None,
            "knn_predictions": {
                "1d": {
                    "price": safe_float(self.knn_prediction_1d_price),
                    "change_percent": safe_float(self.knn_change_percent_1d),
                },
                "2d": {
                    "price": safe_float(self.knn_prediction_2d_price),
                    "change_percent": safe_float(self.knn_change_percent_2d),
                },
                "3d": {
                    "price": safe_float(self.knn_prediction_3d_price),
                    "change_percent": safe_float(self.knn_change_percent_3d),
                    "confidence": safe_float(self.knn_confidence_3d),
                },
            },
            "lstm_predictions": {
                "1d": {
                    "price": safe_float(self.lstm_prediction_1d_price),
                    "change_percent": safe_float(self.lstm_change_percent_1d),
                },
                "2d": {
                    "price": safe_float(self.lstm_prediction_2d_price),
                    "change_percent": safe_float(self.lstm_change_percent_2d),
                },
                "3d": {
                    "price": safe_float(self.lstm_prediction_3d_price),
                    "change_percent": safe_float(self.lstm_change_percent_3d),
                    "confidence": safe_float(self.lstm_confidence_3d),
                },
            },
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
    
    @staticmethod
    def from_prediction_results(
        stock_code: str,
        stock_name: str,
        analysis_date: date,
        current_price: float,
        current_trade_date: Optional[date],
        knn_results: Dict[str, Any],
        lstm_results: Dict[str, Any],
    ) -> 'StockExpertAnalysis':
        """
        从预测结果创建StockExpertAnalysis记录
        
        Args:
            stock_code: 股票代码
            stock_name: 股票名称
            analysis_date: 分析日期（自然日）
            current_price: 当前价格
            current_trade_date: 当前交易日期
            knn_results: KNN预测结果字典
            lstm_results: LSTM-KNN预测结果字典
            
        Returns:
            StockExpertAnalysis: 新的预测记录
        """
        # 辅助函数：安全获取值
        def safe_get(data_dict: Dict[str, Any], key: str, field: str):
            """安全获取嵌套字典的值"""
            item = data_dict.get(key, {})
            if not isinstance(item, dict):
                return None
            return item.get(field)
        
        return StockExpertAnalysis(
            stock_code=stock_code,
            stock_name=stock_name,
            analysis_date=analysis_date,
            current_price=current_price,
            current_trade_date=current_trade_date,
            # KNN预测数据
            knn_prediction_1d_price=safe_get(knn_results, "1d", "price"),
            knn_change_percent_1d=safe_get(knn_results, "1d", "change_percent"),
            knn_prediction_2d_price=safe_get(knn_results, "2d", "price"),
            knn_change_percent_2d=safe_get(knn_results, "2d", "change_percent"),
            knn_prediction_3d_price=safe_get(knn_results, "3d", "price"),
            knn_change_percent_3d=safe_get(knn_results, "3d", "change_percent"),
            knn_confidence_3d=safe_get(knn_results, "3d", "confidence"),
            # LSTM-KNN预测数据
            lstm_prediction_1d_price=safe_get(lstm_results, "1d", "price"),
            lstm_change_percent_1d=safe_get(lstm_results, "1d", "change_percent"),
            lstm_prediction_2d_price=safe_get(lstm_results, "2d", "price"),
            lstm_change_percent_2d=safe_get(lstm_results, "2d", "change_percent"),
            lstm_prediction_3d_price=safe_get(lstm_results, "3d", "price"),
            lstm_change_percent_3d=safe_get(lstm_results, "3d", "change_percent"),
            lstm_confidence_3d=safe_get(lstm_results, "3d", "confidence"),
        )

    def __repr__(self):
        return f"<StockExpertAnalysis(stock_code='{self.stock_code}', analysis_date='{self.analysis_date}')>"
