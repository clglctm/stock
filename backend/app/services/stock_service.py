import logging
from typing import List, Dict, Optional, Any
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_, desc
from app.models.stock import Stock, StockData
from app.schemas.stock import StockCreate, StockDataCreate
from app.services.technical_service import technical_service
from app.utils.helpers import (
    validate_stock_code, normalize_stock_code, 
    generate_search_keywords, get_market_from_code,
    validate_date_range, string_to_date
)

logger = logging.getLogger(__name__)

class StockDataService:
    """股票数据服务 - 整合数据库操作和外部数据源"""
    
    def __init__(self):
        self.cache_prefix = "stock_service"
        # 初始化新的数据源管理器
        self._data_source_manager = None
        self._hybrid_manager = None
        logger.info("股票数据服务初始化完成")
    
    # async def _get_data_source_manager(self):
    #     """获取数据源管理器实例"""
    #     if self._data_source_manager is None:
    #         config = config_manager.get_config()
    #         # 将 SimplifiedDataSourceConfig 转换为字典格式
    #         config_dict = {
    #             'data_sources': {
    #                 'alpha_vantage': config.alpha_vantage.dict(),
    #                 'akshare': config.akshare.dict()
    #             }
    #         }
    #         self._data_source_manager = FastDataSourceManager(config_dict)
    #         await self._data_source_manager.initialize()
    #     
    #     return self._data_source_manager
    
    # async def _get_hybrid_manager(self, db: Session):
    #     """获取混合数据源管理器实例"""
    #     if self._hybrid_manager is None:
    #         self._hybrid_manager = HybridDataSourceManager(db)
    #     return self._hybrid_manager
    
    async def search_stocks(
        self, 
        db: Session, 
        query: str, 
        limit: int = 10,
        data_source: str = "akshare",
        use_hybrid: bool = True
    ) -> Dict[str, Any]:
        """智能股票搜索"""
        if not query or len(query.strip()) < 1:
            return {"stocks": [], "total": 0}
        
        query = query.strip()
        
        # 混合策略功能已简化，直接使用数据库搜索
        logger.info(f"使用数据库搜索策略: {query}")
        
        # 生成搜索关键词
        keywords = generate_search_keywords(query)
        
        # 尝试从数据库搜索
        db_results = await self._search_from_database(db, query, keywords, limit)
        
        # 暂时只使用数据库搜索结果，外部数据源功能已简化
        logger.info(f"数据库搜索结果: {len(db_results)} 条")
        return {"stocks": db_results, "total": len(db_results)}
    
    async def get_stock_detail(
        self, 
        db: Session, 
        stock_code: str
    ) -> Optional[Dict[str, Any]]:
        """获取股票详细信息"""
        normalized_code = normalize_stock_code(stock_code)
        if not validate_stock_code(normalized_code):
            return None
        
        try:
            # 先从数据库查询
            db_stock = db.query(Stock).filter(Stock.code == normalized_code).first()
            
            if db_stock:
                result = {
                    "id": db_stock.id,
                    "code": db_stock.code,
                    "name": db_stock.name,
                    "market": db_stock.market,
                    "industry": db_stock.industry,
                    "created_at": db_stock.created_at.isoformat(),
                    "updated_at": db_stock.updated_at.isoformat()
                }
            else:
                # 数据源功能已简化，返回基础信息
                logger.info(f"股票 {normalized_code} 不在数据库中，数据源功能已简化")
                return None
        
            # 实时行情数据功能已简化
            logger.info(f"股票详情获取完成: {normalized_code}")
            
            return result
            
        except Exception as e:
            logger.error(f"获取股票详情失败: {e}")
            return None
    
    async def get_stock_history_data(
        self,
        db: Session,
        stock_code: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: int = 100
    ) -> Dict[str, Any]:
        """获取股票历史数据"""
        normalized_code = normalize_stock_code(stock_code)
        if not validate_stock_code(normalized_code):
            return {"data": [], "total": 0}
        
        # 验证日期范围
        if start_date and end_date:
            if not validate_date_range(start_date, end_date):
                return {"data": [], "total": 0, "error": "日期范围无效"}
        
        # 历史数据功能已简化
        logger.info(f"历史数据请求: {normalized_code}, 日期范围: {start_date} 到 {end_date}")
        
        return {
            "data": [],
            "total": 0,
            "stock_code": normalized_code,
            "date_range": {"start": start_date, "end": end_date},
            "message": "历史数据功能已简化"
        }
    
    async def get_technical_analysis(
        self,
        stock_code: str,
        indicators: List[str],
        period: str = "daily",
        limit: int = 100
    ) -> Dict[str, Any]:
        """获取技术分析结果"""
        normalized_code = normalize_stock_code(stock_code)
        if not validate_stock_code(normalized_code):
            return {"error": "股票代码无效"}
        
        if not indicators:
            return {"error": "请指定技术指标"}
        
        # 技术分析功能已简化
        logger.info(f"技术分析请求: {normalized_code}, 指标: {indicators}")
        
        # 返回简化的技术分析结果
        technical_result = {
            "stock_code": normalized_code,
            "indicators": indicators,
            "status": "simplified",
            "message": "技术分析功能已简化，请使用其他方式获取技术指标"
        }
        
        return technical_result
    
    async def get_stock_recommendations(
        self,
        db: Session,
        category: str = "hot",
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """获取股票推荐"""
        
        try:
            # 这里可以实现不同的推荐策略
            if category == "hot":
                # 获取热门股票 (简化版本，实际可以根据成交量、涨幅等)
                popular_codes = ["000001", "000002", "600000", "600519", "000858"]
            else:
                popular_codes = ["600036", "000001", "600519"]
            
            recommendations = []
            for code in popular_codes[:limit]:
                try:
                    stock_info = await self.get_stock_detail(db, code)
                    if stock_info:
                        recommendations.append(stock_info)
                except Exception as e:
                    logger.error(f"获取推荐股票 {code} 失败: {e}")
                    continue
            
            # 缓存功能已简化
            logger.info(f"推荐股票获取完成: {len(recommendations)} 只")
            
            return recommendations
            
        except Exception as e:
            logger.error(f"获取股票推荐失败: {e}")
            return []
    
    async def _search_from_database(
        self,
        db: Session,
        query: str,
        keywords: List[str],
        limit: int
    ) -> List[Dict[str, Any]]:
        """从数据库搜索股票"""
        try:
            # 构建搜索条件
            conditions = []

            # 数字输入：只匹配股票代码（避免名称匹配产生不相关结果）
            if query.isdigit():
                normalized = normalize_stock_code(query)
                logger.info(f"数字搜索: query={query}, normalized={normalized}, len={len(query)}")
                # 完整代码匹配（仅限6位数字的A股代码）
                if len(normalized) == 6 and normalized.isdigit():
                    conditions.append(Stock.code == normalized)
                    logger.info(f"完整代码匹配: {normalized}")
                # 部分代码匹配（支持输入部分代码，如"000"、"600"）
                elif len(query) <= 6:
                    conditions.append(Stock.code.like(f"{query}%"))
                    logger.info(f"部分代码匹配: {query}%")
            else:
                # 非数字输入：匹配股票名称
                logger.info(f"名称搜索: keywords={keywords}")
                for keyword in keywords:
                    conditions.append(Stock.name.like(f"%{keyword}%"))

            if not conditions:
                logger.warning(f"搜索条件为空: query={query}")
                return []

            logger.info(f"执行搜索: 条件数={len(conditions)}, limit={limit}")
            # 执行查询
            stocks = db.query(Stock).filter(or_(*conditions)).limit(limit).all()

            logger.info(f"搜索结果数: {len(stocks)}")
            results = []
            for stock in stocks:
                results.append({
                    "code": stock.code,
                    "name": stock.name,
                    "market": stock.market,
                    "industry": stock.industry,
                    "id": stock.id
                })

            return results

        except Exception as e:
            logger.error(f"数据库搜索失败: {e}")
            return []
    
    async def _save_new_stocks_to_db(
        self, 
        db: Session, 
        stocks: List[Dict[str, Any]]
    ):
        """将新股票保存到数据库"""
        for stock_data in stocks:
            try:
                # 检查是否已存在
                existing = db.query(Stock).filter(
                    Stock.code == stock_data['code']
                ).first()
                
                if not existing:
                    new_stock = Stock(
                        code=stock_data['code'],
                        name=stock_data['name'],
                        market=stock_data.get('market', ''),
                        industry=stock_data.get('industry', '待分类')
                    )
                    db.add(new_stock)
            
            except Exception as e:
                logger.error(f"保存股票失败: {e}")
                continue
        
        try:
            db.commit()
        except Exception as e:
            logger.error(f"批量保存股票失败: {e}")
            db.rollback()

# 创建全局股票数据服务实例
