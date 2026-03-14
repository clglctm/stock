"""
统计分析服务模块
==================

提供knn_analysis表的数据操作和统计计算功能

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-10-27
"""

from typing import List, Dict
from sqlalchemy.orm import Session
from sqlalchemy import or_
from app.models.knn_analysis import KNNAnalysis
from app.models.stock import Stock
from app.schemas.knn_analysis import KNNAnalysisCreate


def get_all_analyses(db: Session) -> List[KNNAnalysis]:
    """获取所有分析记录"""
    results = db.query(KNNAnalysis).order_by(KNNAnalysis.created_at.desc()).all()
    # 确保confidence字段被正确序列化
    for result in results:
        if hasattr(result, 'confidence') and result.confidence is not None:
            # 将DECIMAL转换为float以确保JSON序列化正常
            result.confidence = float(result.confidence)
    return results


def create_analysis(db: Session, analysis_data: KNNAnalysisCreate) -> KNNAnalysis:
    """创建新的分析记录"""
    print(f"[SERVICE DEBUG] 创建分析记录: confidence={analysis_data.confidence}")
    db_analysis = KNNAnalysis(
        stock_code=analysis_data.stock_code,
        stock_name=analysis_data.stock_name,
        direction=analysis_data.direction,
        percent_20=analysis_data.percent_20,
        percent_40=analysis_data.percent_40,
        percent_60=analysis_data.percent_60,
        percent_80=analysis_data.percent_80,
        percent_100=analysis_data.percent_100,
        confidence=analysis_data.confidence
    )
    print(f"[SERVICE DEBUG] ORM对象创建: confidence={db_analysis.confidence}")
    db.add(db_analysis)
    db.commit()
    db.refresh(db_analysis)
    print(f"[SERVICE DEBUG] 保存后从数据库读取: confidence={db_analysis.confidence}")
    # 确保confidence字段被正确序列化
    if hasattr(db_analysis, 'confidence') and db_analysis.confidence is not None:
        db_analysis.confidence = float(db_analysis.confidence)
    print(f"[SERVICE DEBUG] 转换后的confidence: {db_analysis.confidence}")
    return db_analysis


def calculate_statistics(db: Session) -> Dict:
    """
    计算统计数据
    返回各字段的平均值（以百分比形式）
    """
    all_analyses = db.query(KNNAnalysis).all()
    
    total_count = len(all_analyses)
    
    if total_count == 0:
        return {
            'direction': 0,
            'percent_20': 0,
            'percent_40': 0,
            'percent_60': 0,
            'percent_80': 0,
            'percent_100': 0,
            'total_count': 0
        }
    
    # 计算各字段的总和
    direction_sum = sum(a.direction for a in all_analyses)
    percent_20_sum = sum(a.percent_20 for a in all_analyses)
    percent_40_sum = sum(a.percent_40 for a in all_analyses)
    percent_60_sum = sum(a.percent_60 for a in all_analyses)
    percent_80_sum = sum(a.percent_80 for a in all_analyses)
    percent_100_sum = sum(a.percent_100 for a in all_analyses)
    
    # 计算百分比
    return {
        'direction': round((direction_sum / total_count) * 100, 2),
        'percent_20': round((percent_20_sum / total_count) * 100, 2),
        'percent_40': round((percent_40_sum / total_count) * 100, 2),
        'percent_60': round((percent_60_sum / total_count) * 100, 2),
        'percent_80': round((percent_80_sum / total_count) * 100, 2),
        'percent_100': round((percent_100_sum / total_count) * 100, 2),
        'total_count': total_count
    }


def search_stocks_from_database(db: Session, query: str, limit: int = 20) -> List[Dict]:
    """
    从stocks表搜索股票
    支持模糊搜索股票代码和股票名称
    """
    if not query or len(query.strip()) < 1:
        return []
    
    query = query.strip()
    
    # 模糊搜索stocks表
    stocks = db.query(Stock).filter(
        or_(
            Stock.code.ilike(f'%{query}%'),
            Stock.name.ilike(f'%{query}%')
        )
    ).limit(limit).all()
    
    return [{
        'code': stock.code,
        'name': stock.name,
        'market': stock.market,
        'industry': stock.industry
    } for stock in stocks]

