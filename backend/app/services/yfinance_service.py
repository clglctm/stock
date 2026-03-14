"""
YFinance数据源服务
=================

基于yfinance库的股票数据获取服务，作为备用数据源。

功能特性：
1. K线数据获取（支持时间范围查询）
2. 股票基本信息获取
3. 错误处理和重试机制
4. 数据格式标准化
5. A股代码格式转换

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-27
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List

from app.services.data_source_manager import DataSourceInterface, DataSourceType

logger = logging.getLogger(__name__)

try:
    import yfinance as yf
    YFINANCE_AVAILABLE = True
except ImportError:
    YFINANCE_AVAILABLE = False
    logger.warning("yfinance库未安装，YFinance服务将不可用")


class YFinanceService(DataSourceInterface):
    """YFinance数据源服务"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.base_timeout = 25.0
        
        if not YFINANCE_AVAILABLE:
            self.logger.warning("yfinance库未安装，YFinance服务不可用")
        
        self.logger.info("YFinance服务初始化完成")
    
    def _convert_stock_code(self, stock_code: str) -> Optional[str]:
        """转换A股代码格式为YFinance格式
        
        YFinance格式：
        - 上海股票：000001.SS (例如：000001.SS)
        - 深圳股票：000001.SZ (例如：000001.SZ)
        """
        if not stock_code:
            return None
        
        # 移除前缀和后缀
        code = stock_code.replace('sz', '').replace('sh', '').replace('.SZ', '').replace('.SH', '').replace('.SS', '').replace('.sz', '').replace('.sh', '')
        
        if len(code) != 6:
            return None
        
        # 判断市场并转换格式
        if code.startswith(('000', '001', '002', '003', '300')):
            return f"{code}.SZ"  # 深市
        elif code.startswith(('600', '601', '603', '605', '688', '689')):
            return f"{code}.SS"  # 沪市
        elif code.startswith(('8', '4')):
            return f"{code}.SZ"  # 新三板/北交所
        else:
            # 尝试默认格式
            if code.startswith(('000', '001', '002', '003', '300')):
                return f"{code}.SZ"
            elif code.startswith(('600', '601', '603', '605', '688', '689')):
                return f"{code}.SS"
        
        return None
    
    async def get_kline_data(self, stock_code: str, period: str = "daily", 
                           start_date: Optional[str] = None, 
                           end_date: Optional[str] = None,
                           limit: int = 1000) -> Dict[str, Any]:
        """获取K线数据"""
        if not YFINANCE_AVAILABLE:
            raise Exception("yfinance库未安装")
        
        try:
            # 转换股票代码格式
            yf_code = self._convert_stock_code(stock_code)
            if not yf_code:
                raise ValueError(f"不支持的股票代码格式: {stock_code}")
            
            self.logger.info(f"YFinance获取K线数据: {yf_code}, 周期: {period}, 时间范围: {start_date} 至 {end_date}")
            
            # 创建股票对象
            ticker = yf.Ticker(yf_code)
            
            # 确定时间范围
            if start_date and end_date:
                # 使用指定的时间范围
                try:
                    start_dt = datetime.strptime(start_date, '%Y-%m-%d')
                    end_dt = datetime.strptime(end_date, '%Y-%m-%d')
                    # yfinance的end_date需要加1天，因为它不包含结束日期
                    end_dt = end_dt + timedelta(days=1)
                except ValueError as e:
                    raise ValueError(f"日期格式错误: {e}")
            else:
                # 默认获取最近的数据
                end_dt = datetime.now()
                start_dt = end_dt - timedelta(days=min(limit, 365))
            
            # 映射周期格式
            period_map = {
                'daily': '1d',
                'weekly': '1wk',
                'monthly': '1mo'
            }
            yf_period = period_map.get(period, '1d')
            
            # 在线程池中执行yfinance调用（因为yfinance是同步的）
            loop = asyncio.get_event_loop()
            hist_data = await loop.run_in_executor(
                None,
                lambda: ticker.history(start=start_dt, end=end_dt, interval=yf_period)
            )
            
            if hist_data.empty:
                self.logger.warning(f"YFinance返回空数据: {yf_code}")
                return {
                    'success': False,
                    'data': [],
                    'source': 'yfinance',
                    'count': 0,
                    'error': '返回空数据'
                }
            
            # 转换数据格式
            kline_data = []
            for idx, row in hist_data.iterrows():
                # 确保索引是日期格式
                trade_date = idx
                if isinstance(trade_date, str):
                    trade_date = datetime.strptime(trade_date, '%Y-%m-%d').date()
                elif hasattr(trade_date, 'date'):
                    trade_date = trade_date.date()
                else:
                    trade_date = datetime.now().date()
                
                kline_data.append({
                    'trade_date': trade_date.strftime('%Y-%m-%d'),
                    'open_price': float(row.get('Open', 0) or 0),
                    'close_price': float(row.get('Close', 0) or 0),
                    'high_price': float(row.get('High', 0) or 0),
                    'low_price': float(row.get('Low', 0) or 0),
                    'volume': int(float(row.get('Volume', 0) or 0)),
                    'turnover': float(row.get('Open', 0) or 0) * float(row.get('Volume', 0) or 0)  # 估算成交额
                })
            
            self.logger.info(f"YFinance获取K线数据成功: {yf_code}, 返回 {len(kline_data)} 条记录")
            
            return {
                'success': True,
                'data': kline_data,
                'source': 'yfinance',
                'count': len(kline_data)
            }
                
        except Exception as e:
            self.logger.error(f"YFinance获取K线数据失败 {stock_code}: {e}")
            raise
    
    async def get_stock_basic_info(self, stock_code: str) -> Dict[str, Any]:
        """获取股票基本信息"""
        if not YFINANCE_AVAILABLE:
            raise Exception("yfinance库未安装")
        
        try:
            yf_code = self._convert_stock_code(stock_code)
            if not yf_code:
                raise ValueError(f"不支持的股票代码格式: {stock_code}")
            
            ticker = yf.Ticker(yf_code)
            
            # 在线程池中执行yfinance调用
            loop = asyncio.get_event_loop()
            info = await loop.run_in_executor(None, lambda: ticker.info)
            
            return {
                'success': True,
                'data': info,
                'source': 'yfinance'
            }
            
        except Exception as e:
            self.logger.error(f"YFinance获取股票基本信息失败 {stock_code}: {e}")
            return {
                'success': False,
                'data': {},
                'source': 'yfinance',
                'error': str(e)
            }
    
    def get_source_type(self) -> DataSourceType:
        """获取数据源类型"""
        return DataSourceType.YFINANCE
    
    async def health_check(self) -> bool:
        """健康检查"""
        if not YFINANCE_AVAILABLE:
            return False
        
        try:
            # 测试获取一个常见股票的数据
            test_code = "000001.SZ"  # 平安银行
            ticker = yf.Ticker(test_code)
            
            loop = asyncio.get_event_loop()
            hist = await loop.run_in_executor(
                None,
                lambda: ticker.history(period="5d")
            )
            
            return not hist.empty
            
        except Exception as e:
            self.logger.warning(f"YFinance健康检查失败: {e}")
            return False

