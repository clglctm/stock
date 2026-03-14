"""
新浪财经数据源服务
=================

基于新浪财经API的股票数据获取服务，作为AkShare的备用数据源。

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


class SinaService(DataSourceInterface):
    """新浪财经数据源服务"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.base_url = "http://money.finance.sina.com.cn/quotes_service/api/json_v2.php"
        self.session: Optional[aiohttp.ClientSession] = None
        self.timeout = aiohttp.ClientTimeout(total=15)
        
        # 请求头
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Referer': 'http://finance.sina.com.cn/',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive'
        }
        
        self.logger.info("新浪财经服务初始化完成")
    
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
        return DataSourceType.SINA
    
    async def health_check(self) -> bool:
        """健康检查"""
        try:
            session = await self._get_session()
            # 使用上证指数进行健康检查
            test_url = "http://hq.sinajs.cn/list=s_sh000001"
            
            async with session.get(test_url) as response:
                if response.status == 200:
                    text = await response.text()
                    # 检查返回的数据格式
                    return 'var hq_str_s_sh000001=' in text and len(text) > 50
                return False
        except Exception as e:
            self.logger.warning(f"新浪财经健康检查失败: {e}")
            return False
    
    async def get_kline_data(self, stock_code: str, period: str = "daily", 
                           start_date: Optional[str] = None, 
                           end_date: Optional[str] = None,
                           limit: int = 1000) -> Dict[str, Any]:
        """获取K线数据"""
        try:
            # 转换股票代码格式
            sina_code = self._convert_stock_code(stock_code)
            if not sina_code:
                raise ValueError(f"不支持的股票代码格式: {stock_code}")
            
            # 转换周期格式
            scale = self._convert_period(period)
            
            # 设置日期范围
            start_date, end_date = self._get_date_range(start_date, end_date)
            
            session = await self._get_session()
            
            # 使用新浪财经的K线数据API
            params = {
                'symbol': sina_code,
                'scale': scale,
                'ma': 'no',
                'datalen': min(limit, 1000)
            }
            
            url = f"http://money.finance.sina.com.cn/quotes_service/api/json_v2.php/CN_MarketDataService.getKLineData"
            self.logger.info(f"新浪财经API请求: {url}, 参数: {params}")
            async with session.get(url, params=params) as response:
                if response.status != 200:
                    raise Exception(f"HTTP请求失败: {response.status}")
                
                text = await response.text()
                self.logger.info(f"新浪财经API原始响应: {text[:500]}...")
                
                # 解析JSON数据
                try:
                    data = json.loads(text)
                    self.logger.info(f"新浪财经API返回JSON数据: {type(data)}, 长度: {len(data) if isinstance(data, (list, dict)) else 'N/A'}")
                    
                    # 检查是否为错误响应
                    if isinstance(data, dict):
                        if '__ERROR' in data or '__ERRORMSG' in data:
                            error_msg = data.get('__ERRORMSG', data.get('__ERROR', '未知错误'))
                            error_code = data.get('__ERROR', 'unknown')
                            self.logger.error(f"新浪财经API返回错误: {error_code} - {error_msg}")
                            raise Exception(f"新浪财经API错误: {error_msg}")
                            
                except json.JSONDecodeError:
                    # 如果不是JSON格式，尝试解析其他格式
                    self.logger.info(f"新浪财经API返回非JSON数据: {text[:200]}...")
                    data = self._parse_text_data(text)
                
                if not data:
                    raise Exception("API返回空数据")
                
                self.logger.info(f"解析后的数据: {type(data)}, 长度: {len(data) if isinstance(data, list) else 'N/A'}")
                
                # 解析K线数据
                kline_data = self._parse_kline_data(data, stock_code)
                self.logger.info(f"解析K线数据结果: {len(kline_data)}条记录")
                
                if len(kline_data) == 0:
                    raise Exception("API返回的有效K线数据为空")
                
                return {
                    'success': True,
                    'data': kline_data,
                    'source': 'sina',
                    'count': len(kline_data)
                }
                
        except Exception as e:
            self.logger.error(f"新浪财经获取K线数据失败 {stock_code}: {e}")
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
    
    def _convert_period(self, period: str) -> str:
        """转换周期格式"""
        period_map = {
            'daily': '240',      # 日K
            'weekly': '1200',     # 周K
            'monthly': '7200',    # 月K
            '1min': '1',         # 1分钟
            '5min': '5',         # 5分钟
            '15min': '15',       # 15分钟
            '30min': '30',       # 30分钟
            '60min': '60',       # 60分钟
        }
        return period_map.get(period, '240')
    
    def _get_date_range(self, start_date: Optional[str], end_date: Optional[str]) -> tuple:
        """获取日期范围"""
        if not start_date:
            start_date = (datetime.now() - timedelta(days=365)).strftime('%Y-%m-%d')
        else:
            try:
                start_date = datetime.strptime(start_date, '%Y-%m-%d').strftime('%Y-%m-%d')
            except ValueError:
                start_date = (datetime.now() - timedelta(days=365)).strftime('%Y-%m-%d')
        
        if not end_date:
            end_date = datetime.now().strftime('%Y-%m-%d')
        else:
            try:
                end_date = datetime.strptime(end_date, '%Y-%m-%d').strftime('%Y-%m-%d')
            except ValueError:
                end_date = datetime.now().strftime('%Y-%m-%d')
        
        return start_date, end_date
    
    def _parse_text_data(self, text: str) -> List[Dict[str, Any]]:
        """解析文本格式数据"""
        try:
            # 新浪财经可能返回文本格式的数据
            lines = text.strip().split('\n')
            data = []
            
            for line in lines:
                if line.strip():
                    try:
                        # 尝试解析为JSON
                        item = json.loads(line)
                        data.append(item)
                    except json.JSONDecodeError:
                        # 如果不是JSON，跳过
                        continue
            
            return data
        except Exception as e:
            self.logger.warning(f"解析文本数据失败: {e}")
            return []
    
    def _parse_kline_data(self, data: List[Dict[str, Any]], stock_code: str) -> List[Dict[str, Any]]:
        """解析K线数据"""
        try:
            parsed_data = []
            self.logger.info(f"开始解析K线数据，输入数据长度: {len(data)}")
            
            for i, item in enumerate(data):
                self.logger.info(f"处理第{i}条数据: {item}")
                
                # 尝试多种可能的字段名
                date_fields = ['day', 'date', 'trade_date', 'time']
                open_fields = ['open', 'open_price', 'o']
                close_fields = ['close', 'close_price', 'c']
                high_fields = ['high', 'high_price', 'h']
                low_fields = ['low', 'low_price', 'l']
                volume_fields = ['volume', 'vol', 'v']
                amount_fields = ['amount', 'turnover', 'ma_price5']
                
                # 查找日期字段
                trade_date = None
                for field in date_fields:
                    if field in item and item[field]:
                        trade_date = str(item[field])
                        break
                
                if not trade_date:
                    self.logger.info(f"跳过无日期字段的数据项: {item}")
                    continue
                
                # 解析其他字段
                def get_field_value(fields, default=0):
                    for field in fields:
                        if field in item and item[field] is not None:
                            try:
                                return float(item[field])
                            except (ValueError, TypeError):
                                continue
                    return default
                
                parsed_data.append({
                    'date': trade_date,
                    'open': get_field_value(open_fields),
                    'close': get_field_value(close_fields),
                    'high': get_field_value(high_fields),
                    'low': get_field_value(low_fields),
                    'volume': int(get_field_value(volume_fields)),
                    'amount': get_field_value(amount_fields),
                    'amplitude': 0,  # 新浪财经可能不提供振幅
                    'stock_code': stock_code,
                    'source': 'sina'
                })
            
            self.logger.info(f"K线数据解析完成，有效记录数: {len(parsed_data)}")
            return parsed_data
            
        except Exception as e:
            self.logger.error(f"解析K线数据失败: {e}")
            return []
    
    async def get_stock_basic_info(self, stock_code: str) -> Dict[str, Any]:
        """获取股票基本信息"""
        try:
            # 使用新浪财经的实时行情接口获取基本信息
            sina_code = self._convert_stock_code(stock_code)
            if not sina_code:
                raise ValueError(f"不支持的股票代码格式: {stock_code}")
            
            session = await self._get_session()
            url = f"http://hq.sinajs.cn/list={sina_code}"
            
            async with session.get(url) as response:
                if response.status != 200:
                    raise Exception(f"HTTP请求失败: {response.status}")
                
                text = await response.text()
                
                # 解析实时行情数据
                info = self._parse_realtime_data(text, stock_code)
                
                return {
                    'success': True,
                    'data': info,
                    'source': 'sina'
                }
                
        except Exception as e:
            self.logger.error(f"获取股票基本信息失败 {stock_code}: {e}")
            raise
    
    def _parse_realtime_data(self, text: str, stock_code: str) -> Dict[str, Any]:
        """解析实时行情数据"""
        try:
            # 新浪财经实时行情格式示例：
            # var hq_str_sh600519="贵州茅台,1678.000,1680.000,1675.000,1685.000,1675.000,1680.000,1685.000,1234567,89012345,100,1678.000,200,1677.000,300,1676.000,400,1675.000,500,1674.000,1234567,89012345,100,1679.000,200,1680.000,300,1681.000,400,1682.000,500,1683.000,2025-01-20,15:00:00,00";
            
            # 提取数据部分
            match = re.search(r'="([^"]+)"', text)
            if not match:
                return {'stock_code': stock_code, 'name': f'股票{stock_code}'}
            
            data_str = match.group(1)
            parts = data_str.split(',')
            
            if len(parts) >= 2:
                return {
                    'stock_code': stock_code,
                    'name': parts[0],
                    'current_price': float(parts[1]) if parts[1] else 0,
                    'open_price': float(parts[2]) if parts[2] else 0,
                    'yesterday_close': float(parts[3]) if parts[3] else 0,
                    'high_price': float(parts[4]) if parts[4] else 0,
                    'low_price': float(parts[5]) if parts[5] else 0,
                    'volume': int(float(parts[8])) if len(parts) > 8 and parts[8] else 0,
                    'amount': float(parts[9]) if len(parts) > 9 and parts[9] else 0,
                    'source': 'sina'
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
sina_service = SinaService()
