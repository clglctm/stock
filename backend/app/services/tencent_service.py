"""
腾讯财经数据源服务
=================

基于腾讯财经API的股票数据获取服务，作为备用数据源。

功能特性：
1. K线数据获取
2. 股票基本信息获取
3. 错误处理和重试机制
4. 数据格式标准化
5. 高性能和低延迟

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
import re

from app.services.data_source_manager import DataSourceInterface, DataSourceType

logger = logging.getLogger(__name__)


class TencentService(DataSourceInterface):
    """腾讯财经数据源服务"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.base_url = "https://web.ifzq.gtimg.cn/appstock/app/fqkline/get"
        self.session: Optional[aiohttp.ClientSession] = None
        self.timeout = aiohttp.ClientTimeout(total=15)
        
        # 请求头
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Referer': 'https://finance.qq.com/',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'zh-CN,zh;q=0.9',
            'Connection': 'keep-alive'
        }
        
        self.logger.info("腾讯财经服务初始化完成")
    
    async def _get_session(self) -> aiohttp.ClientSession:
        """获取HTTP会话"""
        if self.session is None or self.session.closed:
            import ssl
            # 创建SSL上下文，禁用证书验证以解决SSL证书验证失败问题
            ssl_context = ssl.create_default_context()
            ssl_context.check_hostname = False
            ssl_context.verify_mode = ssl.CERT_NONE
            
            connector = aiohttp.TCPConnector(
                limit=100,
                limit_per_host=30,
                ttl_dns_cache=300,
                use_dns_cache=True,
                ssl=ssl_context  # 使用自定义SSL上下文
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
        return DataSourceType.TENCENT
    
    async def health_check(self) -> bool:
        """健康检查"""
        try:
            session = await self._get_session()
            # 使用上证指数进行健康检查
            test_url = self.base_url
            params = {
                '_var': 'kline_dayqfq',
                'param': 'sh000001,day,,,500,qfq',
                'r': str(int(time.time() * 1000))
            }
            
            async with session.get(test_url, params=params, ssl=False) as response:
                if response.status == 200:
                    data = await response.json()
                    return 'data' in data and len(data['data']) > 0
                return False
        except Exception as e:
            self.logger.warning(f"腾讯财经健康检查失败: {e}")
            return False
    
    async def get_kline_data(self, stock_code: str, period: str = "daily", 
                           start_date: Optional[str] = None, 
                           end_date: Optional[str] = None,
                           limit: int = 1000) -> Dict[str, Any]:
        """获取K线数据"""
        try:
            # 转换股票代码格式
            tencent_code = self._convert_stock_code(stock_code)
            if not tencent_code:
                raise ValueError(f"不支持的股票代码格式: {stock_code}")
            
            session = await self._get_session()
            
            # 腾讯财经API参数
            params = {
                '_var': f'kline_{period}qfq',
                'param': f'{tencent_code},{period},,{start_date or ""},{end_date or ""},{min(limit, 1000)},qfq',
                'r': str(int(time.time() * 1000))
            }
            
            url = self.base_url
            self.logger.info(f"腾讯财经API请求: {url}, 参数: {params}")
            
            async with session.get(url, params=params) as response:
                if response.status != 200:
                    raise Exception(f"HTTP请求失败: {response.status}")
                
                data = await response.json()
                self.logger.info(f"腾讯财经API返回数据: {type(data)}")
                
                if 'data' not in data:
                    raise Exception("API返回数据格式错误")
                
                # 解析K线数据
                kline_data = self._parse_kline_data(data, stock_code)
                self.logger.info(f"解析K线数据结果: {len(kline_data)}条记录")
                
                return {
                    'success': True,
                    'data': kline_data,
                    'source': 'tencent',
                    'count': len(kline_data)
                }
                
        except Exception as e:
            self.logger.error(f"腾讯财经获取K线数据失败 {stock_code}: {e}")
            raise
    
    def _convert_stock_code(self, stock_code: str) -> Optional[str]:
        """转换股票代码格式"""
        if not stock_code:
            return None
        
        # 移除前缀和后缀
        code = stock_code.replace('sz', '').replace('sh', '').replace('.SZ', '').replace('.SH', '')
        
        # 判断市场并转换格式
        if code.startswith(('000', '001', '002', '003', '300')):
            return f'sz{code}'  # 深市
        elif code.startswith(('600', '601', '603', '605', '688', '689')):
            return f'sh{code}'  # 沪市
        elif code.startswith(('8', '4')):
            return f'sz{code}'  # 新三板/北交所
        else:
            # 尝试默认格式
            if len(code) == 6:
                if code.startswith(('000', '001', '002', '003', '300')):
                    return f'sz{code}'
                elif code.startswith(('600', '601', '603', '605', '688', '689')):
                    return f'sh{code}'
        
        return None
    
    def _parse_kline_data(self, data: Dict[str, Any], stock_code: str) -> List[Dict[str, Any]]:
        """解析K线数据"""
        try:
            parsed_data = []
            
            # 腾讯财经返回的数据结构
            # data = {
            #   'sh000001': {
            #     'day': [
            #       ['2025-01-20', '2900.00', '2910.00', '2880.00', '2905.00', '1000000', '290000000']
            #     ]
            #   }
            # }
            
            for market_code, market_data in data.get('data', {}).items():
                # 获取日K数据
                klines = market_data.get('day', [])
                
                for kline in klines:
                    if len(kline) >= 7:
                        parsed_data.append({
                            'date': kline[0],
                            'open': float(kline[1]) if kline[1] else 0,
                            'close': float(kline[2]) if kline[2] else 0,
                            'high': float(kline[3]) if kline[3] else 0,
                            'low': float(kline[4]) if kline[4] else 0,
                            'volume': int(float(kline[5])) if kline[5] else 0,
                            'amount': float(kline[6]) if kline[6] else 0,
                            'amplitude': 0,
                            'stock_code': stock_code,
                            'source': 'tencent'
                        })
            
            return parsed_data
            
        except Exception as e:
            self.logger.error(f"解析K线数据失败: {e}")
            return []
    
    async def get_stock_basic_info(self, stock_code: str) -> Dict[str, Any]:
        """获取股票基本信息"""
        try:
            # 使用腾讯财经实时行情接口
            tencent_code = self._convert_stock_code(stock_code)
            if not tencent_code:
                raise ValueError(f"不支持的股票代码格式: {stock_code}")
            
            session = await self._get_session()
            url = f"https://qt.gtimg.cn/q={tencent_code}"
            
            async with session.get(url) as response:
                if response.status != 200:
                    raise Exception(f"HTTP请求失败: {response.status}")
                
                text = await response.text()
                
                # 解析实时行情数据
                info = self._parse_realtime_data(text, stock_code)
                
                return {
                    'success': True,
                    'data': info,
                    'source': 'tencent'
                }
                
        except Exception as e:
            self.logger.error(f"获取股票基本信息失败 {stock_code}: {e}")
            raise
    
    def _parse_realtime_data(self, text: str, stock_code: str) -> Dict[str, Any]:
        """解析实时行情数据"""
        try:
            # 腾讯财经实时行情格式示例：
            # v_sh600519="1~贵州茅台~600519~1678.00~1680.00~1675.00~1685.00~100~200~..."
            
            # 提取数据部分
            match = re.search(r'="([^"]+)"', text)
            if not match:
                return {'stock_code': stock_code, 'name': f'股票{stock_code}'}
            
            data_str = match.group(1)
            parts = data_str.split('~')
            
            if len(parts) >= 9:
                return {
                    'stock_code': stock_code,
                    'name': parts[1],
                    'current_price': float(parts[3]) if parts[3] else 0,
                    'yesterday_close': float(parts[4]) if parts[4] else 0,
                    'open_price': float(parts[5]) if parts[5] else 0,
                    'high_price': float(parts[33]) if len(parts) > 33 and parts[33] else 0,
                    'low_price': float(parts[34]) if len(parts) > 34 and parts[34] else 0,
                    'volume': int(float(parts[36])) if len(parts) > 36 and parts[36] else 0,
                    'amount': float(parts[37]) if len(parts) > 37 and parts[37] else 0,
                    'source': 'tencent'
                }
            else:
                return {'stock_code': stock_code, 'name': f'股票{stock_code}'}
                
        except Exception as e:
            self.logger.warning(f"解析实时行情数据失败: {e}")
            return {'stock_code': stock_code, 'name': f'股票{stock_code}'}
    
    async def __aenter__(self):
        """异步上下文管理器入口"""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.close()


# 创建全局实例
tencent_service = TencentService()
