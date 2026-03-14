"""
短线技术选股服务
================

提供短线技术选股功能：
- 巨力飞天选股逻辑
- 强暴技术选股逻辑
- 一四涨停选股逻辑
- 获取选股清单
- 重新选股（异步任务）

作者: 股票分析大师团队
版本: v1.1
创建时间: 2026-01-26
更新时间: 2026-01-27
"""

import logging
import uuid
import asyncio
from datetime import date, datetime, timedelta
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import text, desc, and_
from collections import defaultdict

from app.models.short_term_investing import ShortTermInvesting
from app.models.stock import StockKlineData, Stock
from app.core.database import SessionLocal

logger = logging.getLogger(__name__)

# 任务状态存储（内存中，实际生产环境可以使用Redis）
_task_status: Dict[str, Dict[str, Any]] = {}


class ShortTermInvestingService:
    """短线技术选股服务类"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.logger.info("短线技术选股服务初始化完成")
    
    async def get_stock_list(
        self,
        db: Session,
        technique: str,
        selected_date: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        获取选股清单
        
        Args:
            db: 数据库会话
            technique: 短线技术名称（如：巨力飞天）
            selected_date: 选中的日期（YYYY-MM-DD格式），如果为None则返回最新日期
            
        Returns:
            包含选股清单的字典
        """
        try:
            query = db.query(ShortTermInvesting).filter(
                ShortTermInvesting.short_term_technique == technique
            )
            
            # 如果指定了日期，筛选该日期的数据
            if selected_date:
                try:
                    target_date = datetime.strptime(selected_date, '%Y-%m-%d').date()
                    # 筛选该日期的数据（created_at在同一天）
                    query = query.filter(
                        text("DATE(created_at) = :target_date")
                    ).params(target_date=target_date)
                except ValueError:
                    self.logger.warning(f"日期格式错误: {selected_date}")
                    return {
                        "success": False,
                        "data": [],
                        "total": 0,
                        "message": "日期格式错误"
                    }
            else:
                # 不指定日期时，返回所有数据（按创建日期筛选功能保留在日期选择器中）
                # 直接使用已有的query，不添加日期过滤条件
                pass
            
            records = query.order_by(desc(ShortTermInvesting.created_at)).all()
            
            data = [record.to_dict() for record in records]
            
            return {
                "success": True,
                "data": data,
                "total": len(data),
                "selected_date": selected_date,
                "message": "获取选股清单成功"
            }
            
        except Exception as e:
            self.logger.error(f"获取选股清单失败: {e}", exc_info=True)
            return {
                "success": False,
                "data": [],
                "total": 0,
                "message": f"获取选股清单失败: {str(e)}"
            }
    
    async def reselect_stocks(
        self,
        db: Session,
        technique: str
    ) -> Dict[str, Any]:
        """
        重新选股（异步任务）
        
        Args:
            db: 数据库会话
            technique: 短线技术名称（如：巨力飞天）
            
        Returns:
            包含任务ID的字典
        """
        try:
            # 生成任务ID
            task_id = str(uuid.uuid4())
            
            # 初始化任务状态
            _task_status[task_id] = {
                "status": "running",
                "progress": 0.0,
                "current": 0,
                "total": 0,
                "found": 0,
                "message": "选股任务已启动"
            }
            
            # 在后台启动选股任务
            asyncio.create_task(self._reselect_stocks_task(db, technique, task_id))
            
            return {
                "success": True,
                "task_id": task_id,
                "message": "选股任务已启动"
            }
            
        except Exception as e:
            self.logger.error(f"启动选股任务失败: {e}", exc_info=True)
            return {
                "success": False,
                "task_id": None,
                "message": f"启动选股任务失败: {str(e)}"
            }
    
    async def _reselect_stocks_task(
        self,
        db: Session,
        technique: str,
        task_id: str
    ):
        """
        选股任务（后台执行）
        
        Args:
            db: 数据库会话
            technique: 短线技术名称
            task_id: 任务ID
        """
        try:
            self.logger.info(f"开始执行选股任务: {technique}, task_id: {task_id}")
            
            # 更新任务状态
            _task_status[task_id]["message"] = "正在获取股票列表..."
            
            # 获取全市场股票列表
            stock_codes = await self._get_all_stocks(db)
            
            if not stock_codes:
                _task_status[task_id]["status"] = "failed"
                _task_status[task_id]["message"] = "未找到股票数据"
                return
            
            total = len(stock_codes)
            _task_status[task_id]["total"] = total
            _task_status[task_id]["message"] = f"开始筛选 {total} 只股票..."
            
            # 不清空旧数据，允许同一股票多次入选，新数据将追加到数据库
            
            # 符合条件的股票列表
            selected_stocks = []
            
            # 分批处理股票（每批100只）
            batch_size = 100
            for i in range(0, total, batch_size):
                batch_codes = stock_codes[i:i + batch_size]
                
                for stock_code in batch_codes:
                    try:
                        # 检查股票是否符合条件
                        result = await self._check_stock_conditions(db, stock_code, technique)
                        
                        if result:
                            selected_stocks.append(result)
                            _task_status[task_id]["found"] = len(selected_stocks)
                        
                        # 更新进度
                        _task_status[task_id]["current"] = min(i + batch_codes.index(stock_code) + 1, total)
                        _task_status[task_id]["progress"] = (_task_status[task_id]["current"] / total) * 100
                        _task_status[task_id]["message"] = f"已处理 {_task_status[task_id]['current']}/{total} 只股票，找到 {_task_status[task_id]['found']} 只符合条件的股票"
                        
                    except Exception as e:
                        self.logger.warning(f"检查股票 {stock_code} 失败: {e}")
                        continue
                
                # 每批处理完后提交一次
                db.commit()
            
            # 保存选中的股票到数据库
            if selected_stocks:
                for stock in selected_stocks:
                    record = ShortTermInvesting(
                        stock_code=stock["stock_code"],
                        stock_name=stock["stock_name"],
                        current_price=stock["current_price"],
                        short_term_technique=technique
                    )
                    db.add(record)
                
                db.commit()
                self.logger.info(f"保存 {len(selected_stocks)} 只符合条件的股票到数据库")
            
            # 更新任务状态为完成
            _task_status[task_id]["status"] = "completed"
            _task_status[task_id]["progress"] = 100.0
            _task_status[task_id]["message"] = f"选股完成，共找到 {len(selected_stocks)} 只符合条件的股票"
            
            self.logger.info(f"选股任务完成: {technique}, 找到 {len(selected_stocks)} 只股票")
            
        except Exception as e:
            self.logger.error(f"选股任务失败: {e}", exc_info=True)
            _task_status[task_id]["status"] = "failed"
            _task_status[task_id]["message"] = f"选股任务失败: {str(e)}"
        finally:
            db.close()
    
    async def _get_all_stocks(self, db: Session) -> List[str]:
        """
        获取全市场股票代码列表
        
        Args:
            db: 数据库会话
            
        Returns:
            股票代码列表
        """
        try:
            # 从stock_kline_data表获取有数据的股票代码（更高效）
            query = text("""
                SELECT DISTINCT stock_code
                FROM stock_kline_data
                WHERE period = 'daily'
                ORDER BY stock_code
            """)
            
            result = db.execute(query)
            stock_codes = [row[0] for row in result.fetchall()]
            
            self.logger.info(f"获取到 {len(stock_codes)} 只股票")
            return stock_codes
            
        except Exception as e:
            self.logger.error(f"获取股票列表失败: {e}", exc_info=True)
            return []
    
    async def _check_stock_conditions(
        self,
        db: Session,
        stock_code: str,
        technique: str
    ) -> Optional[Dict[str, Any]]:
        """
        检查股票是否符合选股条件
        
        巨力飞天条件：
        1. 第一天（前一个交易日）：一字板跌停（开盘=收盘=最高=最低=跌停价）
        2. 第二天（当前交易日）：跌停开盘，当天大幅上拉，留一个长影线（上影线最好大于10%）
        
        强暴技术条件：
        1. 股票经过连续下跌后，在相对底部位置，出现同价位（误差在2%以内）的2次放量涨停
        2. 2个涨停之间的时间间隔绝不可超过10天，越短越好
        3. 第2个涨停之后，股价在15个交易日内跌回启动点（15天时间为极限），这个时间越短越好
        
        一四涨停条件：
        1. 第一天（三天前）：涨停（收盘价相对涨停价误差≤0.1%）；且收盘价大于开盘价
        2. 第二天（昨天）：开盘价和收盘价都要小于第一天的收盘价；且接近十字星（开盘价与收盘价价差控制在±2%以内）
        3. 第三天（今天）：开盘价和收盘价都要小于第一天的收盘价；且接近十字星（开盘价与收盘价价差控制在±2%以内）
        
        三阳开泰条件：
        1. 第一天（三天前）：涨停
        2. 第二天（昨天）：跳空高开（开盘价≥第一天收盘价×1.03），且最低价>第一天收盘价，且收盘价>开盘价
        3. 第三天（今天）：大幅低开（开盘价≤第二天收盘价×0.97，即低开至少3%），且收盘价<第二天开盘价，且收盘价>开盘价
        
        Args:
            db: 数据库会话
            stock_code: 股票代码
            technique: 短线技术名称
            
        Returns:
            如果符合条件，返回股票信息字典；否则返回None
        """
        try:
            # 根据技术类型选择不同的检查逻辑
            if technique == "强暴技术":
                return await self._check_qiangbao_conditions(db, stock_code)
            elif technique == "一四涨停":
                return await self._check_yisizhangting_conditions(db, stock_code)
            elif technique == "三阳开泰":
                return await self._check_sanyangkaitai_conditions(db, stock_code)
            elif technique == "巨力飞天":
                # 获取最近2个交易日的K线数据（按日期降序）
                kline_data = db.query(StockKlineData).filter(
                    and_(
                        StockKlineData.stock_code == stock_code,
                        StockKlineData.period == 'daily'
                    )
                ).order_by(desc(StockKlineData.trade_date)).limit(2).all()
                
                # 需要至少2天的数据
                if len(kline_data) < 2:
                    return None
                
                # 按日期升序排列（第一天到第二天）
                kline_data = list(reversed(kline_data))
                
                # 检查每一天的数据是否有效
                for day_data in kline_data:
                    if not day_data.open_price or not day_data.close_price or \
                       not day_data.high_price or not day_data.low_price:
                        return None
                
                day1 = kline_data[0]  # 第一天（前一个交易日）
                day2 = kline_data[1]  # 第二天（当前交易日）
                
                # 获取第一天的前一日收盘价（用于计算跌停价）
                prev_day = db.query(StockKlineData).filter(
                    and_(
                        StockKlineData.stock_code == stock_code,
                        StockKlineData.period == 'daily',
                        StockKlineData.trade_date < day1.trade_date
                    )
                ).order_by(desc(StockKlineData.trade_date)).first()
                
                if not prev_day or not prev_day.close_price:
                    return None
                
                prev_close = float(prev_day.close_price)
                
                # 判断是否为ST股票（5%限制）
                is_st = stock_code.startswith('ST') or 'ST' in stock_code
                limit_percent = 0.05 if is_st else 0.10
                
                # 条件1：第一天一字板跌停
                if not self._is_one_word_limit_down(day1, prev_close, limit_percent):
                    return None
                
                # 条件2：第二天跌停开盘，大幅上拉，留长上影线（上影线>10%）
                # 使用第一天的收盘价（跌停价）作为第二天计算的前一日收盘价
                day1_close = float(day1.close_price)
                if not self._check_day2_condition(day2, day1_close, limit_percent):
                    return None
                
                # 所有条件都满足，获取股票名称和当前价格
                stock_name = await self._get_stock_name(db, stock_code)
                current_price = float(day2.close_price)  # 使用第二天的收盘价作为当前价格
                
                return {
                    "stock_code": stock_code,
                    "stock_name": stock_name,
                    "current_price": current_price
                }
            else:
                self.logger.warning(f"未知的技术类型: {technique}")
                return None
            
        except Exception as e:
            self.logger.warning(f"检查股票 {stock_code} 条件失败: {e}")
            return None
    
    def _is_one_word_limit_down(
        self,
        day_data: StockKlineData,
        prev_close: float,
        limit_percent: float
    ) -> bool:
        """
        判断是否为一字板跌停
        
        Args:
            day_data: 当日K线数据
            prev_close: 前一日收盘价
            limit_percent: 涨跌停限制（0.05或0.10）
            
        Returns:
            是否为一字板跌停
        """
        try:
            open_price = float(day_data.open_price)
            close_price = float(day_data.close_price)
            high_price = float(day_data.high_price)
            low_price = float(day_data.low_price)
            
            # 计算跌停价
            limit_down_price = prev_close * (1 - limit_percent)
            
            # 判断：开盘=收盘=最高=最低=跌停价
            tolerance = 0.01  # 允许0.01的误差
            if abs(open_price - limit_down_price) > tolerance:
                return False
            if abs(close_price - limit_down_price) > tolerance:
                return False
            if abs(high_price - limit_down_price) > tolerance:
                return False
            if abs(low_price - limit_down_price) > tolerance:
                return False
            
            return True
            
        except Exception as e:
            self.logger.warning(f"判断一字板跌停失败: {e}")
            return False
    
    def _check_day2_condition(
        self,
        day_data: StockKlineData,
        prev_close: float,
        limit_percent: float
    ) -> bool:
        """
        检查第二天条件：跌停开盘，大幅上拉，留长上影线（上影线>10%）
        
        Args:
            day_data: 第二天K线数据
            prev_close: 前一日收盘价（用于计算跌停价）
            limit_percent: 涨跌停限制
            
        Returns:
            是否符合条件
        """
        try:
            open_price = float(day_data.open_price)
            close_price = float(day_data.close_price)
            high_price = float(day_data.high_price)
            low_price = float(day_data.low_price)
            
            # 计算跌停价
            limit_down_price = prev_close * (1 - limit_percent)
            
            # 条件1：跌停开盘（允许0.01的误差）
            tolerance = 0.01
            if abs(open_price - limit_down_price) > tolerance:
                return False
            
            # 条件2：大幅上拉（收盘价应该高于开盘价）
            if close_price <= open_price:
                return False
            
            # 条件3：留长上影线（上影线>10%）
            # 上影线 = (最高价 - max(开盘价, 收盘价)) / 前一日收盘价
            upper_shadow = (high_price - max(open_price, close_price)) / prev_close
            
            if upper_shadow <= 0.10:  # 上影线必须>10%
                return False
            
            return True
            
        except Exception as e:
            self.logger.warning(f"检查第二天条件失败: {e}")
            return False
    
    def _is_limit_up(
        self,
        day_data: StockKlineData,
        prev_close: float,
        limit_percent: float
    ) -> bool:
        """
        判断是否涨停
        
        Args:
            day_data: 当日K线数据
            prev_close: 前一日收盘价
            limit_percent: 涨跌停限制
            
        Returns:
            是否涨停
        """
        try:
            close_price = float(day_data.close_price)
            
            # 计算涨停价
            limit_up_price = prev_close * (1 + limit_percent)
            
            # 判断收盘价是否接近涨停价（允许0.01的误差）
            tolerance = 0.01
            return abs(close_price - limit_up_price) <= tolerance
            
        except Exception as e:
            self.logger.warning(f"判断涨停失败: {e}")
            return False
    
    async def _get_stock_name(self, db: Session, stock_code: str) -> str:
        """
        获取股票名称
        
        Args:
            db: 数据库会话
            stock_code: 股票代码
            
        Returns:
            股票名称
        """
        try:
            stock = db.query(Stock).filter(Stock.code == stock_code).first()
            if stock and stock.name:
                return stock.name
            return stock_code  # 如果找不到名称，返回代码
        except Exception as e:
            self.logger.warning(f"获取股票名称失败: {stock_code}, {e}")
            return stock_code
    
    async def get_progress(self, task_id: str) -> Dict[str, Any]:
        """
        获取选股任务进度
        
        Args:
            task_id: 任务ID
            
        Returns:
            进度信息字典
        """
        if task_id not in _task_status:
            return {
                "success": False,
                "message": "任务不存在"
            }
        
        status = _task_status[task_id]
        return {
            "success": True,
            "task_id": task_id,
            "status": status["status"],
            "progress": status["progress"],
            "current": status["current"],
            "total": status["total"],
            "found": status["found"],
            "message": status["message"]
        }
    
    async def _check_qiangbao_conditions(
        self,
        db: Session,
        stock_code: str
    ) -> Optional[Dict[str, Any]]:
        """
        检查股票是否符合强暴技术选股条件
        
        强暴技术条件：
        1. 股票经过连续下跌后，在相对底部位置，出现同价位（误差在2%以内）的2次放量涨停
        2. 2个涨停之间的时间间隔绝不可超过10天，越短越好
        3. 第2个涨停之后，股价在15个交易日内跌回启动点（15天时间为极限），这个时间越短越好
        
        Args:
            db: 数据库会话
            stock_code: 股票代码
            
        Returns:
            如果符合条件，返回股票信息字典；否则返回None
        """
        try:
            # 获取最近60天的K线数据（确保覆盖前两个月+最近半个月+2个涨停+15天）
            kline_data = db.query(StockKlineData).filter(
                and_(
                    StockKlineData.stock_code == stock_code,
                    StockKlineData.period == 'daily'
                )
            ).order_by(desc(StockKlineData.trade_date)).limit(60).all()
            
            # 需要足够的数据
            if len(kline_data) < 30:
                return None
            
            # 按日期升序排列（从早到晚）
            kline_data = list(reversed(kline_data))
            
            # 检查数据完整性
            for day_data in kline_data:
                if not day_data.open_price or not day_data.close_price or \
                   not day_data.high_price or not day_data.low_price or \
                   not day_data.volume:
                    return None
            
            # 判断是否为ST股票（5%限制）
            is_st = stock_code.startswith('ST') or 'ST' in stock_code
            limit_percent = 0.05 if is_st else 0.10
            
            # 条件1：检查是否处于相对底部（前两个月下跌，最近半个月震荡）
            if not self._is_relative_bottom(kline_data):
                return None
            
            # 条件2：查找2次同价位放量涨停
            limit_ups = await self._find_two_limit_ups(db, stock_code, kline_data, limit_percent)
            if not limit_ups:
                return None
            
            first_limit_up_idx = limit_ups["first_idx"]
            second_limit_up_idx = limit_ups["second_idx"]
            
            # 条件3：检查2个涨停之间的时间间隔是否≤10天
            if not self._check_time_interval(kline_data, first_limit_up_idx, second_limit_up_idx, max_days=10):
                return None
            
            # 条件4：检查第2个涨停后是否在15天内跌回启动点
            start_point = float(kline_data[first_limit_up_idx].open_price)  # 启动点：第1个涨停的开盘价
            if not self._check_price_drop_back(kline_data, second_limit_up_idx, start_point, max_days=15):
                return None
            
            # 所有条件都满足，获取股票名称和当前价格
            stock_name = await self._get_stock_name(db, stock_code)
            current_price = float(kline_data[-1].close_price)  # 使用最新收盘价作为当前价格
            
            return {
                "stock_code": stock_code,
                "stock_name": stock_name,
                "current_price": current_price
            }
            
        except Exception as e:
            self.logger.warning(f"检查股票 {stock_code} 强暴技术条件失败: {e}")
            return None
    
    async def _check_yisizhangting_conditions(
        self,
        db: Session,
        stock_code: str
    ) -> Optional[Dict[str, Any]]:
        """
        检查股票是否符合一四涨停选股条件
        
        一四涨停条件：
        1. 第一天（三天前）：涨停（收盘价相对涨停价误差≤0.1%）；且收盘价大于开盘价
        2. 第二天（昨天）：开盘价和收盘价都要小于第一天的收盘价；且接近十字星（开盘价与收盘价价差控制在±2%以内）
        3. 第三天（今天）：开盘价和收盘价都要小于第一天的收盘价；且接近十字星（开盘价与收盘价价差控制在±2%以内）
        
        Args:
            db: 数据库会话
            stock_code: 股票代码
            
        Returns:
            如果符合条件，返回股票信息字典；否则返回None
        """
        try:
            # 获取最近3天的K线数据（按日期降序）
            kline_data = db.query(StockKlineData).filter(
                and_(
                    StockKlineData.stock_code == stock_code,
                    StockKlineData.period == 'daily'
                )
            ).order_by(desc(StockKlineData.trade_date)).limit(3).all()
            
            # 需要至少3天的数据
            if len(kline_data) < 3:
                return None
            
            # 按日期升序排列（第1天=三天前，第2天=昨天，第3天=今天）
            kline_data = list(reversed(kline_data))
            
            # 检查每一天的数据是否有效
            for day_data in kline_data:
                if not day_data.open_price or not day_data.close_price:
                    return None
            
            day1 = kline_data[0]  # 第1天（三天前）
            day2 = kline_data[1]  # 第2天（昨天）
            day3 = kline_data[2]  # 第3天（今天）
            
            # 获取第1天的前一日收盘价（用于判断涨停）
            prev_day = db.query(StockKlineData).filter(
                and_(
                    StockKlineData.stock_code == stock_code,
                    StockKlineData.period == 'daily',
                    StockKlineData.trade_date < day1.trade_date
                )
            ).order_by(desc(StockKlineData.trade_date)).first()
            
            if not prev_day or not prev_day.close_price:
                return None
            
            prev_close = float(prev_day.close_price)
            
            # 判断是否为ST股票（5%限制）
            is_st = stock_code.startswith('ST') or 'ST' in stock_code
            limit_percent = 0.05 if is_st else 0.10
            
            # 条件1：第1天涨停（收盘价相对涨停价误差≤0.1%）且收盘价>开盘价
            day1_open = float(day1.open_price)
            day1_close = float(day1.close_price)
            limit_up_price = prev_close * (1 + limit_percent)
            if limit_up_price <= 0:
                return None
            if abs(day1_close - limit_up_price) / limit_up_price > 0.001:
                return None
            if day1_close <= day1_open:
                return None
            
            # 条件2：第2天开盘价和收盘价都<第1天收盘价，且价格差距≤2%
            day2_open = float(day2.open_price)
            day2_close = float(day2.close_price)
            
            if day2_open >= day1_close or day2_close >= day1_close:
                return None
            
            if not self._check_price_gap_within_2_percent(day2_open, day2_close):
                return None
            
            # 条件3：第3天开盘价和收盘价都<第1天收盘价，且价格差距≤2%
            day3_open = float(day3.open_price)
            day3_close = float(day3.close_price)
            
            if day3_open >= day1_close or day3_close >= day1_close:
                return None
            
            if not self._check_price_gap_within_2_percent(day3_open, day3_close):
                return None
            
            # 所有条件都满足，获取股票名称和当前价格（第3天收盘价）
            stock_name = await self._get_stock_name(db, stock_code)
            current_price = day3_close
            
            return {
                "stock_code": stock_code,
                "stock_name": stock_name,
                "current_price": current_price
            }
            
        except Exception as e:
            self.logger.warning(f"检查股票 {stock_code} 一四涨停条件失败: {e}")
            return None
    
    def _check_price_gap_within_2_percent(
        self,
        open_price: float,
        close_price: float
    ) -> bool:
        """
        检查价格差距是否在±2%以内
        
        Args:
            open_price: 开盘价
            close_price: 收盘价
            
        Returns:
            价格差距是否在±2%以内（abs(收盘价 - 开盘价) / 开盘价 <= 0.02）
        """
        try:
            if open_price <= 0:
                return False
            
            price_gap = abs(close_price - open_price) / open_price
            return price_gap <= 0.02
            
        except Exception as e:
            self.logger.warning(f"检查价格差距失败: {e}")
            return False
    
    def _is_relative_bottom(self, kline_data: List[StockKlineData]) -> bool:
        """
        检查是否处于相对底部位置
        
        相对底部定义：
        - 前两个月（约40个交易日）处于下跌态势
        - 最近半个月（约10个交易日）处于震荡行情
        
        Args:
            kline_data: K线数据列表（按日期升序）
            
        Returns:
            是否处于相对底部
        """
        try:
            if len(kline_data) < 40:
                return False
            
            # 前两个月的数据（约40个交易日）
            two_months_data = kline_data[:40]
            
            # 最近半个月的数据（约10个交易日）
            recent_half_month_data = kline_data[-10:] if len(kline_data) >= 10 else kline_data
            
            # 检查前两个月是否下跌
            if len(two_months_data) < 2:
                return False
            
            first_price = float(two_months_data[0].close_price)
            last_price = float(two_months_data[-1].close_price)
            
            # 前两个月整体下跌（跌幅至少5%）
            if (last_price - first_price) / first_price >= -0.05:
                return False
            
            # 检查最近半个月是否震荡（价格波动在一定范围内，无明显趋势）
            if len(recent_half_month_data) < 5:
                return False
            
            recent_prices = [float(d.close_price) for d in recent_half_month_data]
            max_price = max(recent_prices)
            min_price = min(recent_prices)
            avg_price = sum(recent_prices) / len(recent_prices)
            
            # 震荡判断：最高价和最低价的差异在平均价的10%以内
            price_range = (max_price - min_price) / avg_price if avg_price > 0 else 0
            if price_range > 0.10:  # 波动太大，不是震荡
                return False
            
            # 检查是否有明显趋势（线性回归斜率）
            # 如果斜率绝对值太大，说明有明显趋势，不是震荡
            if len(recent_prices) >= 5:
                x = list(range(len(recent_prices)))
                y = recent_prices
                n = len(x)
                sum_x = sum(x)
                sum_y = sum(y)
                sum_xy = sum(x[i] * y[i] for i in range(n))
                sum_x2 = sum(x[i] ** 2 for i in range(n))
                
                # 计算斜率
                denominator = n * sum_x2 - sum_x ** 2
                if denominator != 0:
                    slope = (n * sum_xy - sum_x * sum_y) / denominator
                    # 斜率绝对值应该较小（震荡）
                    if abs(slope) > avg_price * 0.01:  # 斜率太大，有明显趋势
                        return False
            
            return True
            
        except Exception as e:
            self.logger.warning(f"检查相对底部失败: {e}")
            return False
    
    async def _find_two_limit_ups(
        self,
        db: Session,
        stock_code: str,
        kline_data: List[StockKlineData],
        limit_percent: float
    ) -> Optional[Dict[str, Any]]:
        """
        查找2次同价位（误差2%以内）的放量涨停
        
        Args:
            db: 数据库会话
            stock_code: 股票代码
            kline_data: K线数据列表（按日期升序）
            limit_percent: 涨跌停限制
            
        Returns:
            如果找到，返回包含2个涨停索引的字典；否则返回None
        """
        try:
            limit_up_indices = []
            
            # 遍历K线数据，找到所有放量涨停
            for i in range(1, len(kline_data)):
                day_data = kline_data[i]
                prev_day_data = kline_data[i - 1]
                
                if not prev_day_data.close_price:
                    continue
                
                prev_close = float(prev_day_data.close_price)
                
                # 检查是否为涨停
                if not self._is_limit_up(day_data, prev_close, limit_percent):
                    continue
                
                # 检查是否为放量涨停
                if not await self._is_volume_surge(db, stock_code, kline_data, i, limit_percent):
                    continue
                
                limit_up_indices.append(i)
            
            # 需要至少2个涨停
            if len(limit_up_indices) < 2:
                return None
            
            # 查找2个同价位的涨停（误差2%以内）
            for i in range(len(limit_up_indices)):
                for j in range(i + 1, len(limit_up_indices)):
                    first_idx = limit_up_indices[i]
                    second_idx = limit_up_indices[j]
                    
                    first_price = float(kline_data[first_idx].close_price)
                    second_price = float(kline_data[second_idx].close_price)
                    
                    # 计算价格差异百分比
                    price_diff = abs(second_price - first_price) / first_price if first_price > 0 else 1.0
                    
                    # 同价位判断（误差2%以内）
                    if price_diff <= 0.02:
                        return {
                            "first_idx": first_idx,
                            "second_idx": second_idx,
                            "first_price": first_price,
                            "second_price": second_price
                        }
            
            return None
            
        except Exception as e:
            self.logger.warning(f"查找2次同价位涨停失败: {e}")
            return None
    
    async def _is_volume_surge(
        self,
        db: Session,
        stock_code: str,
        kline_data: List[StockKlineData],
        limit_up_idx: int,
        limit_percent: float
    ) -> bool:
        """
        检查是否为放量涨停
        
        放量标准：涨停当天的成交量是之前未涨停时成交量的3倍以上
        
        Args:
            db: 数据库会话
            stock_code: 股票代码
            kline_data: K线数据列表（按日期升序）
            limit_up_idx: 涨停日的索引
            limit_percent: 涨跌停限制
            
        Returns:
            是否为放量涨停
        """
        try:
            if limit_up_idx < 1:
                return False
            
            limit_up_day = kline_data[limit_up_idx]
            limit_up_volume = float(limit_up_day.volume) if limit_up_day.volume else 0
            
            if limit_up_volume <= 0:
                return False
            
            # 计算之前未涨停时的平均成交量（排除涨停日）
            avg_volume = await self._calculate_average_volume(
                db, stock_code, kline_data, limit_up_idx, limit_percent
            )
            
            if avg_volume <= 0:
                return False
            
            # 判断是否为3倍以上
            volume_ratio = limit_up_volume / avg_volume
            return volume_ratio >= 3.0
            
        except Exception as e:
            self.logger.warning(f"检查放量失败: {e}")
            return False
    
    async def _calculate_average_volume(
        self,
        db: Session,
        stock_code: str,
        kline_data: List[StockKlineData],
        before_idx: int,
        limit_percent: float,
        lookback_days: int = 30
    ) -> float:
        """
        计算之前未涨停时的平均成交量
        
        Args:
            db: 数据库会话
            stock_code: 股票代码
            kline_data: K线数据列表（按日期升序）
            before_idx: 截止索引（不包含）
            limit_percent: 涨跌停限制
            lookback_days: 回看天数
            
        Returns:
            平均成交量
        """
        try:
            volumes = []
            start_idx = max(0, before_idx - lookback_days)
            
            for i in range(start_idx, before_idx):
                if i < 1:
                    continue
                
                day_data = kline_data[i]
                prev_day_data = kline_data[i - 1]
                
                if not prev_day_data.close_price or not day_data.volume:
                    continue
                
                prev_close = float(prev_day_data.close_price)
                
                # 排除涨停日
                if self._is_limit_up(day_data, prev_close, limit_percent):
                    continue
                
                volume = float(day_data.volume)
                if volume > 0:
                    volumes.append(volume)
            
            if len(volumes) == 0:
                return 0.0
            
            return sum(volumes) / len(volumes)
            
        except Exception as e:
            self.logger.warning(f"计算平均成交量失败: {e}")
            return 0.0
    
    def _check_time_interval(
        self,
        kline_data: List[StockKlineData],
        first_idx: int,
        second_idx: int,
        max_days: int = 10
    ) -> bool:
        """
        检查2个涨停之间的时间间隔
        
        Args:
            kline_data: K线数据列表（按日期升序）
            first_idx: 第1个涨停的索引
            second_idx: 第2个涨停的索引
            max_days: 最大允许间隔天数
            
        Returns:
            时间间隔是否≤max_days
        """
        try:
            if first_idx >= second_idx:
                return False
            
            # 计算交易日数（索引差）
            trading_days = second_idx - first_idx
            
            return trading_days <= max_days
            
        except Exception as e:
            self.logger.warning(f"检查时间间隔失败: {e}")
            return False
    
    def _check_price_drop_back(
        self,
        kline_data: List[StockKlineData],
        second_limit_up_idx: int,
        start_point: float,
        max_days: int = 15,
        tolerance: float = 0.02
    ) -> bool:
        """
        检查第2个涨停后是否在max_days天内跌回启动点
        
        启动点：第1个涨停的开盘价
        跌回启动点：收盘价接近启动点，误差在tolerance（2%）以内
        
        Args:
            kline_data: K线数据列表（按日期升序）
            second_limit_up_idx: 第2个涨停的索引
            start_point: 启动点价格
            max_days: 最大允许天数
            tolerance: 价格误差容忍度（2%）
            
        Returns:
            是否在max_days天内跌回启动点
        """
        try:
            if second_limit_up_idx >= len(kline_data) - 1:
                return False
            
            # 检查第2个涨停后的max_days个交易日
            end_idx = min(len(kline_data), second_limit_up_idx + max_days + 1)
            
            for i in range(second_limit_up_idx + 1, end_idx):
                day_data = kline_data[i]
                
                if not day_data.close_price:
                    continue
                
                close_price = float(day_data.close_price)
                
                # 计算价格差异百分比
                price_diff = abs(close_price - start_point) / start_point if start_point > 0 else 1.0
                
                # 判断是否跌回启动点（误差在tolerance以内）
                if price_diff <= tolerance:
                    return True
            
            return False
            
        except Exception as e:
            self.logger.warning(f"检查跌回启动点失败: {e}")
            return False
    
    async def _check_sanyangkaitai_conditions(
        self,
        db: Session,
        stock_code: str
    ) -> Optional[Dict[str, Any]]:
        """
        检查股票是否符合三阳开泰选股条件
        
        三阳开泰条件：
        1. 第一天（三天前）：涨停
        2. 第二天（昨天）：跳空高开（开盘价≥第一天收盘价×1.03），且最低价>第一天收盘价，且收盘价>开盘价
        3. 第三天（今天）：大幅低开（开盘价≤第二天收盘价×0.97，即低开至少3%），且收盘价<第二天开盘价，且收盘价>开盘价
        
        Args:
            db: 数据库会话
            stock_code: 股票代码
            
        Returns:
            如果符合条件，返回股票信息字典；否则返回None
        """
        try:
            # 获取最近3天的K线数据（按日期降序）
            kline_data = db.query(StockKlineData).filter(
                and_(
                    StockKlineData.stock_code == stock_code,
                    StockKlineData.period == 'daily'
                )
            ).order_by(desc(StockKlineData.trade_date)).limit(3).all()
            
            # 需要至少3天的数据
            if len(kline_data) < 3:
                return None
            
            # 按日期升序排列（第1天=三天前，第2天=昨天，第3天=今天）
            kline_data = list(reversed(kline_data))
            
            # 检查每一天的数据是否有效
            for day_data in kline_data:
                if not day_data.open_price or not day_data.close_price or \
                   not day_data.high_price or not day_data.low_price:
                    return None
            
            day1 = kline_data[0]  # 第1天（三天前）
            day2 = kline_data[1]  # 第2天（昨天）
            day3 = kline_data[2]  # 第3天（今天）
            
            # 获取第1天的前一日收盘价（用于判断涨停）
            prev_day = db.query(StockKlineData).filter(
                and_(
                    StockKlineData.stock_code == stock_code,
                    StockKlineData.period == 'daily',
                    StockKlineData.trade_date < day1.trade_date
                )
            ).order_by(desc(StockKlineData.trade_date)).first()
            
            if not prev_day or not prev_day.close_price:
                return None
            
            prev_close = float(prev_day.close_price)
            
            # 判断是否为ST股票（5%限制）
            is_st = stock_code.startswith('ST') or 'ST' in stock_code
            limit_percent = 0.05 if is_st else 0.10
            
            # 条件1：第1天涨停
            if not self._is_limit_up(day1, prev_close, limit_percent):
                return None
            
            day1_close = float(day1.close_price)
            
            # 条件2：第2天跳空高开（开盘价≥第一天收盘价×1.03），且最低价>第一天收盘价，且收盘价>开盘价
            day2_open = float(day2.open_price)
            day2_close = float(day2.close_price)
            day2_low = float(day2.low_price)
            
            # 跳空高开至少3%
            if day2_open < day1_close * 1.03:
                return None
            
            # 最低价>第一天收盘价
            if day2_low <= day1_close:
                return None
            
            # 收盘价>开盘价
            if day2_close <= day2_open:
                return None
            
            # 条件3：第3天大幅低开（开盘价≤第二天收盘价×0.97，即低开至少3%），且收盘价<第二天开盘价，且收盘价>开盘价
            day3_open = float(day3.open_price)
            day3_close = float(day3.close_price)
            
            # 大幅低开至少3%（开盘价≤第二天收盘价×0.97）
            if day3_open > day2_close * 0.97:
                return None
            
            # 收盘价<第二天开盘价
            if day3_close >= day2_open:
                return None
            
            # 收盘价>开盘价
            if day3_close <= day3_open:
                return None
            
            # 所有条件都满足，获取股票名称和当前价格（第3天收盘价）
            stock_name = await self._get_stock_name(db, stock_code)
            current_price = day3_close
            
            return {
                "stock_code": stock_code,
                "stock_name": stock_name,
                "current_price": current_price
            }
            
        except Exception as e:
            self.logger.warning(f"检查股票 {stock_code} 三阳开泰条件失败: {e}")
            return None


# 创建服务实例
short_term_investing_service = ShortTermInvestingService()
