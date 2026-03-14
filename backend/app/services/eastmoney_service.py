"""
东方财富数据源服务
=================

基于东方财富API的股票数据获取服务，作为AkShare的备用数据源。

功能特性：
1. K线数据获取
2. 股票基本信息获取
3. 错误处理和重试机制
4. 数据格式标准化
5. 性能优化和缓存

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-20
"""

import asyncio
import logging
import aiohttp
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
import json
import time

from app.services.data_source_manager import DataSourceInterface, DataSourceType

logger = logging.getLogger(__name__)


class EastMoneyService(DataSourceInterface):
    """东方财富数据源服务"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.base_url = "http://push2his.eastmoney.com/api/qt/stock/kline/get"
        self.session: Optional[aiohttp.ClientSession] = None
        self.timeout = aiohttp.ClientTimeout(total=20)
        
        # 请求头
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Referer': 'http://quote.eastmoney.com/',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive'
        }
        
        self.logger.info("东方财富服务初始化完成")
    
    async def _get_session(self) -> aiohttp.ClientSession:
        """获取HTTP会话"""
        if self.session is None or self.session.closed:
            connector = aiohttp.TCPConnector(
                limit=100,
                limit_per_host=30,
                ttl_dns_cache=300,
                use_dns_cache=True,
            )
            self.session = aiohttp.ClientSession(
                connector=connector,
                timeout=self.timeout,
                headers=self.headers
            )
        return self.session
    
    async def close(self):
        """关闭服务"""
        if self.session and not self.session.closed:
            await self.session.close()
    
    def get_source_type(self) -> DataSourceType:
        """获取数据源类型"""
        return DataSourceType.EASTMONEY
    
    async def health_check(self) -> bool:
        """健康检查"""
        try:
            session = await self._get_session()
            # 使用一个简单的API进行健康检查
            test_url = "http://push2his.eastmoney.com/api/qt/stock/kline/get"
            params = {
                'secid': '1.000001',  # 上证指数
                'ut': 'fa5fd1943c7b386f172d6893dbfba10b',
                'fields1': 'f1,f2,f3,f4,f5,f6',
                'fields2': 'f51,f52,f53,f54,f55,f56,f57,f58',
                'klt': '101',  # 日K
                'fqt': '1',
                'beg': '20250101',
                'end': '20250102',
                '_': str(int(time.time() * 1000))
            }
            
            # 增加重试机制和超时处理
            max_retries = 2
            for attempt in range(max_retries):
                try:
                    async with session.get(test_url, params=params, timeout=aiohttp.ClientTimeout(total=5)) as response:
                        if response.status == 200:
                            data = await response.json()
                            return data.get('rc') == 0
                        elif attempt < max_retries - 1:
                            await asyncio.sleep(0.5)  # 短暂延迟后重试
                            continue
                        return False
                except asyncio.TimeoutError:
                    if attempt < max_retries - 1:
                        self.logger.debug(f"东方财富健康检查超时，重试 {attempt + 1}/{max_retries}")
                        await asyncio.sleep(0.5)
                        continue
                    return False
                except Exception as e:
                    if attempt < max_retries - 1:
                        self.logger.debug(f"东方财富健康检查异常，重试 {attempt + 1}/{max_retries}: {e}")
                        await asyncio.sleep(0.5)
                        continue
                    raise
            return False
        except Exception as e:
            self.logger.warning(f"东方财富健康检查失败: {e}")
            return False
    
    async def get_kline_data(self, stock_code: str, period: str = "daily", 
                           start_date: Optional[str] = None, 
                           end_date: Optional[str] = None,
                           limit: int = 1000) -> Dict[str, Any]:
        """获取K线数据"""
        try:
            # 转换股票代码格式
            secid = self._convert_stock_code(stock_code)
            if not secid:
                raise ValueError(f"不支持的股票代码格式: {stock_code}")
            
            # 转换周期格式
            klt = self._convert_period(period)
            
            # 设置日期范围
            beg_date, end_date = self._get_date_range(start_date, end_date)
            
            session = await self._get_session()
            
            params = {
                'secid': secid,
                'ut': 'fa5fd1943c7b386f172d6893dbfba10b',
                'fields1': 'f1,f2,f3,f4,f5,f6',
                'fields2': 'f51,f52,f53,f54,f55,f56,f57,f58',
                'klt': klt,
                'fqt': '1',  # 前复权
                'beg': beg_date,
                'end': end_date,
                '_': str(int(time.time() * 1000))
            }
            
            url = self.base_url
            async with session.get(url, params=params) as response:
                if response.status != 200:
                    raise Exception(f"HTTP请求失败: {response.status}")
                
                data = await response.json()
                
                if data.get('rc') != 0:
                    raise Exception(f"API返回错误: {data.get('message', '未知错误')}")
                
                # 解析K线数据
                kline_data = self._parse_kline_data(data, stock_code)
                
                return {
                    'success': True,
                    'data': kline_data,
                    'source': 'eastmoney',
                    'count': len(kline_data)
                }
                
        except Exception as e:
            self.logger.error(f"东方财富获取K线数据失败 {stock_code}: {e}")
            raise
    
    def _convert_stock_code(self, stock_code: str) -> Optional[str]:
        """转换股票代码格式"""
        if not stock_code:
            return None
        
        # 移除前缀和后缀
        code = stock_code.replace('sz', '').replace('sh', '').replace('.SZ', '').replace('.SH', '')
        
        # 判断市场
        if code.startswith(('000', '001', '002', '003', '300')):
            return f'0.{code}'  # 深市
        elif code.startswith(('600', '601', '603', '605', '688', '689')):
            return f'1.{code}'  # 沪市
        elif code.startswith(('8', '4')):
            return f'0.{code}'  # 新三板/北交所
        else:
            # 尝试默认格式
            if len(code) == 6:
                if code.startswith(('000', '001', '002', '003', '300')):
                    return f'0.{code}'
                elif code.startswith(('600', '601', '603', '605', '688', '689')):
                    return f'1.{code}'
        
        return None
    
    def _convert_period(self, period: str) -> str:
        """转换周期格式"""
        period_map = {
            'daily': '101',      # 日K
            'weekly': '102',      # 周K
            'monthly': '103',     # 月K
            '1min': '1',         # 1分钟
            '5min': '5',         # 5分钟
            '15min': '15',       # 15分钟
            '30min': '30',       # 30分钟
            '60min': '60',       # 60分钟
        }
        return period_map.get(period, '101')
    
    def _get_date_range(self, start_date: Optional[str], end_date: Optional[str]) -> tuple:
        """获取日期范围"""
        if not start_date:
            start_date = (datetime.now() - timedelta(days=365)).strftime('%Y%m%d')
        else:
            # 转换日期格式
            try:
                start_date = datetime.strptime(start_date, '%Y-%m-%d').strftime('%Y%m%d')
            except ValueError:
                start_date = (datetime.now() - timedelta(days=365)).strftime('%Y%m%d')
        
        if not end_date:
            end_date = datetime.now().strftime('%Y%m%d')
        else:
            try:
                end_date = datetime.strptime(end_date, '%Y-%m-%d').strftime('%Y%m%d')
            except ValueError:
                end_date = datetime.now().strftime('%Y%m%d')
        
        return start_date, end_date
    
    def _parse_kline_data(self, data: Dict[str, Any], stock_code: str) -> List[Dict[str, Any]]:
        """解析K线数据"""
        try:
            klines = data.get('data', {}).get('klines', [])
            if not klines:
                return []
            
            parsed_data = []
            for kline in klines:
                parts = kline.split(',')
                if len(parts) >= 8:
                    parsed_data.append({
                        'date': parts[0],
                        'open': float(parts[1]) if parts[1] else 0,
                        'close': float(parts[2]) if parts[2] else 0,
                        'high': float(parts[3]) if parts[3] else 0,
                        'low': float(parts[4]) if parts[4] else 0,
                        'volume': int(float(parts[5])) if parts[5] else 0,
                        'amount': float(parts[6]) if parts[6] else 0,
                        'amplitude': float(parts[7]) if parts[7] else 0,
                        'stock_code': stock_code,
                        'source': 'eastmoney'
                    })
            
            return parsed_data
            
        except Exception as e:
            self.logger.error(f"解析K线数据失败: {e}")
            return []
    
    async def get_stock_basic_info(self, stock_code: str) -> Dict[str, Any]:
        """获取股票基本信息"""
        try:
            # 这里可以实现获取股票基本信息的逻辑
            # 目前返回基本信息
            return {
                'success': True,
                'data': {
                    'stock_code': stock_code,
                    'name': f'股票{stock_code}',
                    'source': 'eastmoney'
                }
            }
        except Exception as e:
            self.logger.error(f"获取股票基本信息失败 {stock_code}: {e}")
            raise
    
    async def __aenter__(self):
        """异步上下文管理器入口"""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.close()


# 创建全局实例
eastmoney_service = EastMoneyService()
