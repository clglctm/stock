"""
AkShare数据源服务 - 股票财务数据获取核心服务
==============================================

核心功能：
1. 提供AkShare数据源的统一接口
2. 实现智能字段映射和数据标准化
3. 支持多种数据类型的获取（K线、财务、指标等）
4. 提供数据质量验证和错误处理
5. 支持异步数据获取和缓存机制

技术特性：
- 智能字段映射：自动识别和映射不同数据源的字段
- 数据质量验证：确保获取的数据符合质量标准
- 异步处理：支持高并发的数据获取请求
- 错误恢复：自动重试和降级处理机制
- 缓存优化：减少重复请求，提高响应速度

支持的数据类型：
- 股票K线数据（日线、周线、月线）
- 财务指标数据（ROE、ROA、PE、PB等）
- 技术指标数据（MACD、RSI、KDJ等）
- 市场数据（成交量、成交额、换手率等）

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-14
最后更新: 2025-01-14
"""

import akshare as ak
import logging
import asyncio
import time
import random
import os
from typing import Dict, Any, Optional, List
from datetime import datetime, date, timedelta
import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from functools import partial  # 添加：用于传递kwargs到run_in_executor
from sqlalchemy.orm import Session

# 导入新的智能字段映射组件
from app.services.intelligent_field_mapper import intelligent_field_mapper
from app.services.field_discovery_service import field_discovery_service
from app.services.data_source_manager import DataSourceInterface, DataSourceType
from app.services.scheduler_manager import scheduler_manager
from app.services.network_rate_limiter import get_network_rate_limiter

logger = logging.getLogger(__name__)


USER_AGENT_POOL: List[str] = [
    # Chrome Windows
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.5993.90 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/117.0.5938.132 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.5845.187 Safari/537.36",
    # Edge Windows
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.5993.90 Safari/537.36 Edg/118.0.2088.46",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/117.0.5938.132 Safari/537.36 Edg/117.0.2045.47",
    # Chrome macOS
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.5993.88 Safari/537.36",
    # Safari macOS
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 13_5) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Safari/605.1.15",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 13_4) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.3 Safari/605.1.15",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 13_3) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
    # Firefox Windows
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:120.0) Gecko/20100101 Firefox/120.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:119.0) Gecko/20100101 Firefox/119.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:118.0) Gecko/20100101 Firefox/118.0",
    # Firefox Linux
    "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:120.0) Gecko/20100101 Firefox/120.0",
    "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:119.0) Gecko/20100101 Firefox/119.0",
    "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:118.0) Gecko/20100101 Firefox/118.0",
    # Chrome Linux
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    # 移动端（偶尔使用）
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (Linux; Android 13; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
]

ACCEPT_LANGUAGE_POOL: List[str] = [
    "zh-CN,zh;q=0.9,en;q=0.8",
    "zh-CN,zh;q=0.8,en-US;q=0.7,en;q=0.6",
    "zh-CN,zh;q=0.9,en-US;q=0.7,en;q=0.5",
    "zh-CN,zh;q=0.9",
    "zh-CN,zh;q=0.8,en-US;q=0.5,en;q=0.3",
    "zh-CN,zh;q=0.9,en-US;q=0.8,en;q=0.7",
    "zh,zh-CN;q=0.9,en;q=0.8",
    "zh-CN,zh;q=0.9,en-GB;q=0.8,en;q=0.7",
    "zh-CN,zh;q=0.9,en-US;q=0.8",
    "zh-CN,zh;q=0.95,en;q=0.9",
]

REFERER_POOL: List[str] = [
    "https://finance.sina.com.cn/",
    "https://vip.stock.finance.sina.com.cn/",
    "https://stockapp.finance.qq.com/",
    "https://finance.qq.com/",
    "https://www.eastmoney.com/",
    "https://quote.eastmoney.com/",
    "https://www.10jqka.com.cn/",
    "https://www.163.com/",
    "https://money.163.com/",
    "https://www.sohu.com/",
    "https://business.sohu.com/",
    "https://www.ifeng.com/",
    "https://finance.ifeng.com/",
    "https://www.hexun.com/",
    "https://stock.hexun.com/",
    "https://www.caijing.com.cn/",
    "https://www.jrj.com.cn/",
    "https://stock.jrj.com.cn/",
    "https://www.yicai.com/",
    "https://www.cs.com.cn/",
]

CONNECTION_POOL: List[str] = ["keep-alive", "close"]


def _generate_random_headers() -> Dict[str, str]:
    """生成随机浏览器指纹头（增强版）。"""

    # 随机选择User-Agent
    user_agent = random.choice(USER_AGENT_POOL)
    
    # 根据User-Agent类型选择相应的Accept头
    if "Chrome" in user_agent:
        accept = "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7"
        accept_encoding = "gzip, deflate, br"
    elif "Firefox" in user_agent:
        accept = "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8"
        accept_encoding = "gzip, deflate, br"
    elif "Safari" in user_agent:
        accept = "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
        accept_encoding = "gzip, deflate, br"
    else:
        accept = "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8"
        accept_encoding = "gzip, deflate"
    
    headers = {
        "User-Agent": user_agent,
        "Accept": accept,
        "Accept-Language": random.choice(ACCEPT_LANGUAGE_POOL),
        "Accept-Encoding": accept_encoding,
        "Referer": random.choice(REFERER_POOL),
        "Connection": random.choice(CONNECTION_POOL),
        "Cache-Control": random.choice(["max-age=0", "no-cache", "no-cache, no-store, must-revalidate"]),
        "Upgrade-Insecure-Requests": "1",
    }
    
    # 添加Sec-Fetch头（Chrome特有）
    if "Chrome" in user_agent and "Mobile" not in user_agent:
        headers["Sec-Fetch-Dest"] = random.choice(["document", "empty"])
        headers["Sec-Fetch-Mode"] = random.choice(["navigate", "cors"])
        headers["Sec-Fetch-Site"] = random.choice(["none", "same-origin", "cross-site"])
        headers["Sec-Fetch-User"] = "?1"
    
    return headers


class AkShareService(DataSourceInterface):
    """AkShare数据源服务类"""
    
    def __init__(self, db: Optional[Session] = None):
        self.name = "akshare"
        self.max_retries = 3  # 减少重试次数
        self.retry_delay = 2  # 增加重试延迟时间
        self.db = db
        self.smart_cache = None  # 延迟初始化
        
        # IP封禁检测器
        try:
            from app.services.ip_ban_detector import IPBanDetector
            self.ban_detector = IPBanDetector()
        except Exception as e:
            logger.warning(f"初始化IP封禁检测器失败: {e}")
            self.ban_detector = None
        
        # 增强代理禁用：Monkey Patch requests和urllib3
        try:
            import urllib3
            urllib3.disable_warnings()
            # 强制禁用urllib3的代理环境变量信任
            import urllib3.util.ssl_
            urllib3.util.ssl_.DEFAULT_CIPHERS = 'ALL:@SECLEVEL=1'
            
            import requests
            # 强制所有session实例默认不信任环境变量
            original_session_init = requests.sessions.Session.__init__

            def patched_session_init(self, *args, **kwargs):
                original_session_init(self, *args, **kwargs)
                self.trust_env = False
                self.proxies = {'http': None, 'https': None}
                self.headers.update(_generate_random_headers())

            requests.sessions.Session.__init__ = patched_session_init

            original_default_headers = requests.utils.default_headers

            def patched_default_headers():
                headers = original_default_headers()
                headers.update(_generate_random_headers())
                return headers

            requests.utils.default_headers = patched_default_headers
            
            logger.info("✅ 已应用增强代理禁用（Monkey Patch）")
        except Exception as e:
            logger.warning(f"⚠️ 增强代理禁用应用失败: {e}")
        
        # 禁用全局代理环境变量（避免VPN/代理干扰）
        os.environ.pop('HTTP_PROXY', None)
        os.environ.pop('HTTPS_PROXY', None)
        os.environ.pop('http_proxy', None)
        os.environ.pop('https_proxy', None)
        os.environ.pop('ALL_PROXY', None)
        os.environ.pop('all_proxy', None)
        logger.info("✅ 已禁用全局代理环境变量")

        # 快速启动模式（由启动脚本控制）
        self.fast_mode = os.getenv("FAST_START_MODE", "false").lower() == "true"
        self._fast_mode_bootstrap_pending = self.fast_mode
        self._fast_mode_job_scheduled = False
        self._fast_mode_job_id = f"akshare_fast_bootstrap_{os.getpid()}"
        if self.fast_mode:
            logger.warning("FAST_START_MODE=true，AkShare启动阶段将跳过外部行情拉取，稍后异步补齐。")
        
        # 从配置文件读取实时数据开关，默认启用
        try:
            from app.core.config_manager import config_manager
            self.enable_realtime_data = config_manager.get_config(
                'data_sources.akshare.enable_realtime_data',
                default=True
            )
        except Exception as e:
            logger.warning(f"读取实时数据配置失败，使用默认值True: {e}")
            self.enable_realtime_data = True
        
        self._request_jitter_range = (0.5, 3.0)  # 增加抖动范围，降低固定节奏
        self._last_request_jitter = 0.0
        self._rate_limiter = get_network_rate_limiter()

        # ============================================
        # 网络配置和超时设置
        # ============================================
        # 配置网络请求的超时参数，确保数据获取的稳定性
        # 增加超时时间以应对网络延迟和数据量大的情况
        # ============================================
        
        # 网络配置
        self.timeout = 60  # 增加请求超时时间（秒）
        self.connect_timeout = 20  # 增加连接超时时间（秒）
        self.read_timeout = 60  # 增加读取超时时间（秒）
        
        # ============================================
        # 配置requests会话
        # ============================================
        # 初始化HTTP会话，配置重试策略和连接池
        # 确保网络请求的稳定性和性能
        # ============================================
        
        # 配置requests会话
        self._setup_session()
        
        # 初始化智能缓存服务（如果提供了db）
        if self.db is not None:
            try:
                from app.services.smart_cache_service import SmartCacheService
                self.smart_cache = SmartCacheService(self.db)
                logger.info("智能缓存服务已初始化")
            except Exception as e:
                logger.warning(f"初始化智能缓存服务失败: {e}")
                self.smart_cache = None
        
        logger.info(f"AkShare服务初始化完成，实时数据获取: {'启用' if self.enable_realtime_data else '禁用'}")

        if self.fast_mode:
            self._schedule_fast_mode_warmup()

    def _schedule_fast_mode_warmup(self):
        """在快速启动模式下安排后台补数任务"""
        if not self.fast_mode or self._fast_mode_job_scheduled:
            return
        try:
            run_time = datetime.now() + timedelta(seconds=5)
            scheduler_manager.scheduler.add_job(
                self._run_fast_mode_warmup,
                trigger='date',
                run_date=run_time,
                id=self._fast_mode_job_id,
                replace_existing=True
            )
            self._fast_mode_job_scheduled = True
            logger.info(f"已安排AkShare后台补数任务（FAST_START_MODE），执行时间: {run_time.strftime('%Y-%m-%d %H:%M:%S')}")
        except Exception as exc:
            self._fast_mode_bootstrap_pending = False
            logger.error(f"无法安排AkShare后台补数任务: {exc}")

    def _run_fast_mode_warmup(self):
        """后台补齐行情数据，避免阻塞启动流程（同步包装，内部使用异步）"""
        if not self.fast_mode:
            return
        logger.info("FAST_START_MODE后台补数任务开始执行...")
        self._fast_mode_bootstrap_pending = False
        
        # 使用 asyncio.run 在同步上下文中运行异步代码
        import asyncio
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        async def _async_warmup():
            sample_codes = ["000001", "600000"]
            for code in sample_codes:
                try:
                    logger.info(f"FAST模式补数任务正在拉取示例股票: {code}")
                    await self._get_historical_kline_data(code, period="daily", limit=600)
                except Exception as exc:
                    logger.warning(f"FAST模式补数任务拉取 {code} 失败: {exc}")
        
        if loop.is_running():
            # 如果事件循环已经在运行，创建任务
            asyncio.create_task(_async_warmup())
        else:
            # 否则直接运行
            loop.run_until_complete(_async_warmup())
        
        logger.info("FAST_START_MODE后台补数任务执行完成")
    
    def _safe_int_convert(self, value) -> int:
        """安全的整数转换，处理非数字字符"""
        try:
            if pd.isna(value) or value is None:
                return 0
            
            # 转换为字符串并清理
            str_value = str(value).strip()
            
            # 如果为空字符串
            if not str_value:
                return 0
            
            # 尝试直接转换
            return int(str_value)
        except (ValueError, TypeError):
            try:
                # 尝试提取数字部分
                import re
                numbers = re.findall(r'\d+', str_value)
                if numbers:
                    return int(numbers[0])
                return 0
            except:
                logger.warning(f"无法转换数值: {value}，使用默认值0")
                return 0
    
    def _safe_float_convert(self, value) -> float:
        """安全的浮点数转换，处理非数字字符"""
        try:
            if pd.isna(value) or value is None:
                return 0.0
            
            # 转换为字符串并清理
            str_value = str(value).strip()
            
            # 如果为空字符串
            if not str_value:
                return 0.0
            
            # 尝试直接转换
            return float(str_value)
        except (ValueError, TypeError):
            try:
                # 尝试提取数字部分（包括小数点）
                import re
                numbers = re.findall(r'\d+\.?\d*', str_value)
                if numbers:
                    return float(numbers[0])
                return 0.0
            except:
                logger.warning(f"无法转换数值: {value}，使用默认值0.0")
                return 0.0
    
    def get_source_type(self) -> DataSourceType:
        """获取数据源类型"""
        from app.services.data_source_manager import DataSourceType
        return DataSourceType.AKSHARE
    
    async def get_stock_basic_info(self, stock_code: str) -> Dict[str, Any]:
        """获取股票基本信息"""
        try:
            # AkShare 暂时不提供股票基本信息，返回空结果
            return {
                'success': True,
                'data': {},
                'source': 'akshare'
            }
        except Exception as e:
            logger.error(f"获取股票基本信息失败 {stock_code}: {e}")
            return {
                'success': False,
                'error': str(e),
                'source': 'akshare'
            }
    
    async def health_check(self) -> bool:
        """健康检查"""
        try:
            # 简单的健康检查：尝试获取一个股票的基本信息
            test_code = "000001"
            result = await self.get_kline_data(test_code, "daily", limit=1)
            
            return result.get('success', False)
        except Exception as e:
            self.logger.error(f"AkShare健康检查失败: {e}")
            return False
    
    
    def _setup_session(self):
        """配置requests会话，增加重试和超时设置"""
        try:
            # 创建会话
            self.session = requests.Session()
            
            # 配置重试策略
            retry_strategy = Retry(
                total=self.max_retries,
                status_forcelist=[429, 500, 502, 503, 504],  # 需要重试的HTTP状态码
                allowed_methods=["HEAD", "GET", "OPTIONS"],  # 允许重试的HTTP方法（新版本使用allowed_methods）
                backoff_factor=1,  # 重试间隔倍数
                raise_on_status=False
            )
            
            # 禁用代理（避免VPN/代理干扰）
            self.session.trust_env = False
            self.session.proxies = {'http': None, 'https': None}
            
            # 配置HTTP适配器
            adapter = HTTPAdapter(max_retries=retry_strategy)
            self.session.mount("http://", adapter)
            self.session.mount("https://", adapter)
            
            # 设置默认超时
            self.session.timeout = (self.connect_timeout, self.read_timeout)
            
            # 设置请求头
            self.session.headers.update({
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
                'Accept-Encoding': 'gzip, deflate',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1'
            })
            
            logger.info(f"AkShare网络配置完成 - 超时: {self.timeout}s, 重试: {self.max_retries}次")
            
        except Exception as e:
            logger.warning(f"AkShare网络配置失败: {e}")
            self.session = None
    
    def set_realtime_data_enabled(self, enabled: bool):
        """设置是否启用实时行情数据获取"""
        self.enable_realtime_data = enabled
        logger.info(f"实时行情数据获取{'启用' if enabled else '禁用'}")
    
    async def _make_robust_request(self, func, *args, **kwargs):
        """
        执行网络请求，包含智能重试和超时处理
        
        Args:
            func: 要执行的函数
            *args: 函数参数
            **kwargs: 函数关键字参数
            
        Returns:
            函数执行结果
            
        Raises:
            Exception: 请求失败时抛出异常
        """
        # 使用智能重试管理器执行请求
        try:
            result = await self._execute_request_with_timeout(func, *args, **kwargs)
            return result
        except Exception as e:
            logger.error(f"AkShare请求失败: {e}")
            raise
    
    async def _execute_request_with_timeout(self, func, *args, **kwargs):
        """执行带超时的请求"""
        try:
            logger.debug(f"AkShare请求执行: {func.__name__}")
            
            # 配置网络环境变量（如果需要）
            self._configure_network_environment()
            
            wrapped_func = partial(self._execute_with_session, func, *args, **kwargs)

            attempt = 0
            last_error: Optional[Exception] = None
            result = None

            while attempt < self.max_retries:
                attempt += 1
                await self._apply_request_jitter()
                await self._rate_limiter.acquire()
                self._refresh_session_headers()

                try:
                    result = await asyncio.wait_for(
                        asyncio.get_event_loop().run_in_executor(None, wrapped_func),
                        timeout=self.timeout
                    )
                    await self._rate_limiter.release()
                    # 记录成功（自适应限流器）
                    if hasattr(self._rate_limiter, 'record_success'):
                        self._rate_limiter.record_success()
                    break
                except Exception as req_error:
                    await self._rate_limiter.release()
                    # 记录失败（自适应限流器）
                    if hasattr(self._rate_limiter, 'record_failure'):
                        self._rate_limiter.record_failure()
                    
                    # 检测IP封禁
                    if self.ban_detector:
                        try:
                            from app.core.config_manager import config_manager
                            ban_detection_enabled = config_manager.get_config('akshare_anti_ban.ban_detection_enabled', True)
                            if ban_detection_enabled:
                                is_banned = self.ban_detector.detect_ban(None, req_error)
                                if is_banned:
                                    from app.core.exceptions import IPBannedException
                                    raise IPBannedException("akshare")
                        except IPBannedException:
                            raise
                        except Exception:
                            pass  # 忽略检测异常，继续原有流程
                    
                    last_error = req_error
                    if attempt >= self.max_retries:
                        raise Exception(f"重试失败: {last_error}")
                    backoff = min(2 ** (attempt - 1), 8)
                    logger.warning(
                        f"AkShare请求尝试 {attempt}/{self.max_retries} 失败: {req_error}，"
                        f"将在 {backoff:.2f}s 后重试"
                    )
                    await asyncio.sleep(backoff)
            
            # 验证结果
            if result is None:
                raise Exception("API返回空结果")
            
            # 检查pandas DataFrame结果
            if hasattr(result, 'empty') and result.empty:
                raise Exception("API返回空数据")
            
            # 检测IP封禁（如果启用）
            if self.ban_detector:
                try:
                    from app.core.config_manager import config_manager
                    ban_detection_enabled = config_manager.get_config('akshare_anti_ban.ban_detection_enabled', True)
                    if ban_detection_enabled:
                        is_banned = self.ban_detector.detect_ban(result, None)
                        if is_banned:
                            from app.core.exceptions import IPBannedException
                            raise IPBannedException("akshare")
                except IPBannedException:
                    raise
                except Exception as ban_check_error:
                    logger.warning(f"封禁检测异常: {ban_check_error}")
            
            logger.debug(f"AkShare请求成功: {func.__name__}")
            return result
            
        except asyncio.TimeoutError:
            raise Exception(f"请求超时（{self.timeout}秒）")
        except Exception as e:
            raise Exception(f"AkShare请求失败: {str(e)}")
    
    def get_network_health_status(self) -> Dict[str, Any]:
        """获取网络健康状态"""
        try:
            from app.services.smart_retry_manager import smart_retry_manager
            retry_stats = smart_retry_manager.get_retry_statistics()
            
            return {
                'network_health_score': retry_stats.get('network_health_score', 1.0),
                'success_rate': retry_stats.get('success_rate', 0.0),
                'total_attempts': retry_stats.get('total_attempts', 0),
                'error_type_distribution': retry_stats.get('error_type_distribution', {}),
                'recent_attempts': retry_stats.get('recent_attempts', [])
            }
        except Exception as e:
            logger.error(f"获取网络健康状态失败: {e}")
            return {
                'network_health_score': 0.5,
                'success_rate': 0.0,
                'total_attempts': 0,
                'error_type_distribution': {},
                'recent_attempts': []
            }
    
    def reset_network_health_stats(self):
        """重置网络健康统计"""
        try:
            from app.services.smart_retry_manager import smart_retry_manager
            smart_retry_manager.reset_statistics()
            logger.info("网络健康统计已重置")
        except Exception as e:
            logger.error(f"重置网络健康统计失败: {e}")
    
    def _configure_network_environment(self):
        """配置网络环境变量"""
        try:
            import os
            # 设置网络相关环境变量
            os.environ['REQUESTS_CA_BUNDLE'] = ''  # 禁用SSL验证（如果需要）
            os.environ['CURL_CA_BUNDLE'] = ''
            
            # 设置超时环境变量
            if hasattr(self, 'session') and self.session:
                self.session.timeout = (self.connect_timeout, self.read_timeout)
                
        except Exception as e:
            logger.debug(f"网络环境配置失败: {e}")
    
    async def _apply_request_jitter(self) -> None:
        """在请求前注入随机抖动，降低固定访问节奏。"""

        low, high = self._request_jitter_range
        jitter = random.uniform(low, high)
        self._last_request_jitter = jitter
        await asyncio.sleep(jitter)

    def _refresh_session_headers(self) -> None:
        """为当前会话刷新随机指纹头。"""

        if hasattr(self, 'session') and self.session:
            self.session.headers.update(_generate_random_headers())

    def _execute_with_session(self, func, *args, **kwargs):  # 修复：添加 **kwargs
        """使用配置的会话执行函数 - 简化版，不干预AkShare的网络配置"""
        # 如果func是可调用对象（lambda），直接调用（无参数）
        if callable(func) and not args and not kwargs:
            # 这是一个lambda函数，直接调用
            return func()
        # 否则作为普通函数调用
        return func(*args, **kwargs)
    
    async def _check_cache_first(
        self, 
        stock_code: str, 
        period: str, 
        start_date: Optional[str], 
        end_date: Optional[str],
        limit: Optional[int]
    ) -> Optional[List[Dict[str, Any]]]:
        """
        第一层：缓存优先 - 检查缓存中是否有有效数据
        
        Args:
            stock_code: 股票代码
            period: 数据周期
            start_date: 开始日期
            end_date: 结束日期
            limit: 限制数量
            
        Returns:
            Optional[List[Dict]]: 如果缓存有效则返回数据，否则返回None
        """
        if not self.smart_cache:
            return None
        
        try:
            cached_data = await self.smart_cache.get_cached_kline_data(
                stock_code=stock_code,
                period=period,
                start_date=start_date,
                end_date=end_date,
                limit=limit
            )
            
            if cached_data:
                # 转换数据格式以匹配AkShare返回格式
                formatted_data = []
                for item in cached_data:
                    formatted_data.append({
                        'trade_date': item.get('trade_date'),
                        'open_price': item.get('open_price', 0),
                        'close_price': item.get('close_price', 0),
                        'high_price': item.get('high_price', 0),
                        'low_price': item.get('low_price', 0),
                        'volume': item.get('volume', 0),
                        'turnover': item.get('turnover', 0)
                    })
                return formatted_data
            
            return None
            
        except Exception as e:
            logger.warning(f"检查缓存失败: {stock_code}, period={period}, 错误: {e}")
            return None
    
    def _generate_user_friendly_error(self, error_msg: str) -> str:
        """生成用户友好的错误信息"""
        error_lower = error_msg.lower()
        
        if 'timeout' in error_lower or '超时' in error_lower or 'read timed out' in error_lower:
            return f"网络连接超时，请检查网络连接后重试。如果问题持续，可能是AkShare服务器繁忙，请稍后再试。"
        elif 'connection' in error_lower or '网络' in error_lower or 'httpsconnectionpool' in error_lower:
            return f"网络连接失败，请检查网络连接。如果使用VPN，请尝试关闭VPN后重试。"
        elif 'ssl' in error_lower or 'certificate' in error_lower:
            return f"SSL证书验证失败，请检查系统时间是否正确。"
        elif 'permission' in error_lower or 'forbidden' in error_lower:
            return f"访问被拒绝，可能是IP被限制或需要认证。"
        elif 'not found' in error_lower or '404' in error_lower:
            return f"请求的资源不存在，请检查股票代码是否正确。"
        else:
            return f"AkShare数据获取失败: {error_msg}。请稍后重试，或联系技术支持。"
    
    def _generate_enhanced_error_message(self, error_msg: str, error_details: List[str]) -> str:
        """生成增强的错误消息"""
        error_lower = error_msg.lower()
        
        # 基础错误分类
        if 'timeout' in error_lower or '超时' in error_lower or 'read timed out' in error_lower:
            base_message = "网络连接超时"
            suggestion = "请检查网络连接后重试。如果问题持续，可能是AkShare服务器繁忙，请稍后再试。"
        elif 'connection' in error_lower or '网络' in error_lower or 'httpsconnectionpool' in error_lower:
            base_message = "网络连接失败"
            suggestion = "请检查网络连接。如果使用VPN，请尝试关闭VPN后重试。"
        elif 'empty' in error_lower or '空数据' in error_lower:
            base_message = "数据源返回空数据"
            suggestion = "可能是股票代码不存在或数据源暂时无数据。请检查股票代码是否正确，或稍后重试。"
        elif 'ssl' in error_lower or 'certificate' in error_lower:
            base_message = "SSL证书验证失败"
            suggestion = "请检查系统时间是否正确。"
        elif 'permission' in error_lower or 'forbidden' in error_lower:
            base_message = "访问被拒绝"
            suggestion = "可能是IP被限制或需要认证。"
        elif 'not found' in error_lower or '404' in error_lower:
            base_message = "请求的资源不存在"
            suggestion = "请检查股票代码是否正确。"
        else:
            base_message = "AkShare数据获取失败"
            suggestion = "请稍后重试，或联系技术支持。"
        
        # 构建详细错误信息
        detailed_message = f"{base_message}: {error_msg}"
        
        # 添加重试详情
        if error_details:
            detailed_message += f"\n重试详情: {'; '.join(error_details)}"
        
        # 添加建议
        detailed_message += f"\n建议: {suggestion}"
        
        return detailed_message
    
    async def detect_time_range(self, stock_code: str) -> Dict[str, str]:
        """
        检测股票数据的时间范围
        
        Args:
            stock_code: 股票代码
            
        Returns:
            Dict[str, str]: 包含最早和最晚日期的字典
        """
        try:
            logger.info(f"开始检测股票 {stock_code} 的时间范围")
            
            # 获取历史K线数据来检测时间范围，不限制时间范围
            kline_data = await self.get_kline_data(
                stock_code=stock_code,
                period="daily",
                limit=100,  # 获取更多数据来检测范围
                start_date=None,  # 不限制开始时间
                end_date=None     # 不限制结束时间
            )
            
            if not kline_data.get('data'):
                raise Exception("无法获取数据来检测时间范围")
            
            data = kline_data['data']
            dates = []
            
            # 提取日期并统一格式
            for item in data:
                if 'trade_date' in item:
                    trade_date = item['trade_date']
                    # 如果包含时间，只取日期部分
                    if ' ' in trade_date:
                        trade_date = trade_date.split(' ')[0]
                    dates.append(trade_date)
            
            if not dates:
                raise Exception("数据中没有找到日期信息")
            
            # 排序日期
            dates.sort()
            earliest_date = dates[0]
            latest_date = dates[-1]
            
            logger.info(f"股票 {stock_code} 时间范围检测完成: {earliest_date} 到 {latest_date}")
            
            return {
                "earliest_date": earliest_date,
                "latest_date": latest_date,
                "total_records": len(data)
            }
            
        except Exception as e:
            logger.error(f"检测股票 {stock_code} 时间范围失败: {str(e)}")
            # 返回默认范围
            return {
                "earliest_date": "2020-01-01",
                "latest_date": datetime.now().strftime("%Y-%m-%d"),
                "total_records": 0
            }
    
    async def _retry_api_call(self, api_func, *args, **kwargs):
        """带重试机制的API调用 - 已弃用，请使用_make_robust_request"""
        logger.warning("_retry_api_call方法已弃用，请使用_make_robust_request")
        return await self._make_robust_request(api_func, *args, **kwargs)
    
    # ==================== 旧版本已注释（保留备份） ====================
    # async def get_financial_data(self, stock_code: str) -> Dict[str, Any]:
    #     """获取财务数据 - 完全从外部数据源获取（旧版本）"""
    #     ...（已注释，见文件历史）
    # ==================== 旧版本已注释（保留备份） ====================
    
    async def get_financial_data(self, stock_code: str) -> Dict[str, Any]:
        """
        简化版：获取完整的19项财务数据
        
        数据获取策略（极简流程）：
        1. 股票名称：从stocks表查询
        2. 财务数据（15项）：从stock_balance_sheet_by_report_em获取
        3. 净利润：从stock_profit_sheet_by_report_em获取
        4. 交易数据（4项）+ 市值：从stock_zh_a_spot_em获取
        
        Args:
            stock_code: 股票代码（6位数字）
            
        Returns:
            包含19项数据的字典，缺失字段值为None
        """
        logger.info(f"====== 简化版数据获取开始: {stock_code} ======")
        
        # 1. 初始化结果字典，包含所有19个字段（默认值None）
        result = {
            'stock_code': stock_code,
            'stock_name': None,
            # 交易数据 (4项)
            'closing_price': None,
            'highest_price': None,
            'lowest_price': None,
            'trading_volume': None,
            # 基础财务数据 (3项)
            'market_cap': None,
            'net_profit': None,
            'fixed_assets': None,
            # 流动资产 (4项)
            'accounts_receivable': None,
            'other_receivables': None,
            'prepaid_expenses': None,
            'inventory': None,
            # 流动负债 (3项)
            'current_liabilities': None,
            'short_term_debt': None,
            'non_current_liabilities': None,
            # 长期负债 (3项)
            'notes_payable': None,
            'long_term_debt': None,
            'bonds_payable': None,
            # 现金资产 (2项)
            'cash_and_equivalents': None,
            'trading_securities': None,
            # 元数据
            'data_source': 'akshare',
            'timestamp': datetime.now().isoformat()
        }
        
        # 2. 从stocks表获取股票名称（快速，不会失败）
        stock_name = await self._get_stock_name_from_db(stock_code)
        if stock_name:
            result['stock_name'] = stock_name
            logger.info(f"✅ 从数据库获取股票名称: {stock_name}")
        
        # 3. 获取资产负债表数据（15项财务指标）
        balance_sheet_data = await self._fetch_balance_sheet_data(stock_code)
        result.update(balance_sheet_data)
        logger.info(f"✅ 资产负债表数据: 获取 {len(balance_sheet_data)} 项")
        
        # 4. 获取利润表数据（净利润）
        profit_data = await self._fetch_profit_data(stock_code)
        result.update(profit_data)
        logger.info(f"✅ 利润表数据: 获取 {len(profit_data)} 项")
        
        # 5. 获取实时行情数据（4项交易数据 + 市值）
        realtime_data = await self._fetch_realtime_quote(stock_code)
        result.update(realtime_data)
        logger.info(f"✅ 实时行情数据: 获取 {len(realtime_data)} 项")
        
        # 6. 如果市值缺失，单独获取（关键数据补救）
        if not result.get('market_cap'):
            logger.warning(f"⚠️ 市值缺失，尝试单独获取...")
            market_cap = await self._fetch_market_cap(stock_code)
            if market_cap:
                result['market_cap'] = market_cap
        
        # 7. 如果stock_name仍为空，使用默认值
        if not result['stock_name']:
            result['stock_name'] = f"股票{stock_code}"
            logger.warning(f"⚠️ 使用默认股票名称: {result['stock_name']}")
        
        # 7. 统计数据完整度
        data_fields = [k for k in result.keys() if k not in ['stock_code', 'stock_name', 'data_source', 'timestamp']]
        available_count = sum(1 for k in data_fields if result[k] is not None)
        
        logger.info(f"====== 数据获取完成: {stock_code} | {result['stock_name']} | {available_count}/19 项 ======")
        
        return result
    
    async def _fetch_market_cap(self, stock_code: str) -> Optional[float]:
        """单独获取股票总市值（使用更稳定的API）"""
        try:
            logger.info(f"尝试单独获取总市值: {stock_code}")
            stock_info = await self._make_robust_request(
                ak.stock_individual_info_em, 
                symbol=stock_code
            )
            
            if not stock_info.empty:
                # 转换为字典格式
                info_dict = {}
                for _, row in stock_info.iterrows():
                    info_dict[row['item']] = row['value']
                
                if '总市值' in info_dict and pd.notna(info_dict['总市值']):
                    raw_market_cap = info_dict['总市值']
                    market_cap = self._parse_number(raw_market_cap)
                    logger.info(f"✅ 总市值: 原始={raw_market_cap}, 转换后={market_cap} ({market_cap/100000000:.2f}亿)")
                    return market_cap
                else:
                    logger.warning(f"总市值字段不存在或为空")
        except Exception as e:
            logger.warning(f"获取总市值失败: {e}")
        
        return None
    
    async def _get_stock_name_from_db(self, stock_code: str) -> Optional[str]:
        """从stocks表获取股票名称"""
        try:
            from app.models.stock import Stock
            from app.core.database_manager import database_manager
            from sqlalchemy.orm import Session

            engine = database_manager.get_engine()
            SessionLocal = database_manager.get_session_factory()
            db = SessionLocal()
            try:
                stock_info = db.query(Stock).filter(Stock.code == stock_code).first()

                if stock_info and stock_info.name:
                    return stock_info.name
                return None
            finally:
                db.close()
        except Exception as e:
            logger.warning(f"从数据库获取股票名称失败: {e}")
            return None
    
    async def _fetch_balance_sheet_data(self, stock_code: str) -> Dict[str, Any]:
        """获取资产负债表数据（使用智能字段映射）"""
        result = {}
        start_time = time.time()
        
        try:
            balance_sheet = await self._make_robust_request(
                ak.stock_balance_sheet_by_report_em, 
                symbol=stock_code
            )
            
            if not balance_sheet.empty:
                latest = balance_sheet.iloc[0]
                
                # 记录API返回的所有字段（用于调试）
                logger.debug(f"资产负债表API返回字段数量: {len(latest.index)}")
                logger.debug(f"前10个字段: {list(latest.index)[:10]}")
                
                # 定义需要映射的目标字段
                target_fields = [
                    'cash_and_equivalents',      # 货币资金
                    'trading_securities',        # 交易性金融资产
                    'accounts_receivable',       # 应收账款
                    'other_receivables',         # 其他应收款
                    'prepaid_expenses',          # 预付账款
                    'inventory',                 # 存货
                    'fixed_assets',              # 固定资产
                    'short_term_debt',           # 短期借款
                    'notes_payable',             # 应付票据
                    'long_term_debt',            # 长期借款
                    'bonds_payable',             # 应付债券
                    'current_liabilities',       # 流动负债
                    'non_current_liabilities'    # 一年内到期非流动负债
                ]
                
                # 使用智能字段映射器进行映射
                for target_field in target_fields:
                    try:
                        # 将pandas Series转换为字典
                        available_fields = latest.to_dict()
                        
                        # 使用智能字段映射器
                        mapped_field, confidence, method = await intelligent_field_mapper.map_field(
                            target_field, available_fields
                        )
                        
                        if mapped_field and confidence > 0:
                            value = self._parse_number(available_fields[mapped_field])
                            result[target_field] = value
                            
                            if value > 0:
                                logger.debug(f"  {mapped_field} → {target_field}: {value/100000000:.2f}亿 (置信度: {confidence:.2f}, 方法: {method})")
                            else:
                                logger.debug(f"  {mapped_field} → {target_field}: 0 (置信度: {confidence:.2f}, 方法: {method})")
                        else:
                            # 映射失败，设置为0
                            result[target_field] = 0
                            logger.debug(f"  ⚠️ 字段 {target_field} 映射失败，设置为0")
                            
                    except Exception as field_error:
                        logger.warning(f"字段 {target_field} 映射异常: {field_error}")
                        result[target_field] = 0
                
                # 记录处理时间
                processing_time = (time.time() - start_time) * 1000
                logger.info(f"智能字段映射完成: {len(result)}项数据, 耗时: {processing_time:.2f}ms")
                        
        except Exception as e:
            logger.error(f"获取资产负债表数据失败: {e}")
        
        return result
    
    async def _fetch_profit_data(self, stock_code: str) -> Dict[str, Any]:
        """获取利润表数据（净利润）"""
        result = {}
        try:
            profit_sheet = await self._make_robust_request(
                ak.stock_profit_sheet_by_report_em,
                symbol=stock_code
            )
            
            if not profit_sheet.empty:
                latest = profit_sheet.iloc[0]
                if 'PARENT_NETPROFIT' in latest and pd.notna(latest['PARENT_NETPROFIT']):
                    value = self._parse_number(latest['PARENT_NETPROFIT'])
                    result['net_profit'] = value
                    if value != 0:
                        logger.debug(f"  PARENT_NETPROFIT → net_profit: {value/100000000:.2f}亿")
                        
        except Exception as e:
            logger.error(f"获取利润表数据失败: {e}")
        
        return result
    
    async def _fetch_realtime_quote(self, stock_code: str) -> Dict[str, Any]:
        """获取实时行情数据（4项交易数据 + 市值）- 带降级方案"""
        result = {}
        
        # ========== 方案1：实时行情API（快速但不稳定） ==========
        try:
            logger.debug(f"尝试方案1: 实时行情API...")
            spot_data = await self._make_robust_request(ak.stock_zh_a_spot_em)
            
            if not spot_data.empty:
                stock_row = spot_data[spot_data['代码'] == stock_code]
                
                if not stock_row.empty:
                    data = stock_row.iloc[0]
                    
                    # 提取交易数据
                    if '最新价' in data and pd.notna(data['最新价']):
                        result['closing_price'] = self._parse_number(data['最新价'])
                    if '最高' in data and pd.notna(data['最高']):
                        result['highest_price'] = self._parse_number(data['最高'])
                    if '最低' in data and pd.notna(data['最低']):
                        result['lowest_price'] = self._parse_number(data['最低'])
                    if '成交量' in data and pd.notna(data['成交量']):
                        result['trading_volume'] = self._parse_number(data['成交量'])
                    if '总市值' in data and pd.notna(data['总市值']):
                        result['market_cap'] = self._parse_number(data['总市值'])
                    
                    if result:
                        logger.info(f"✅ 实时行情API成功，获取 {len(result)} 项数据")
                        return result
                        
        except Exception as e:
            logger.warning(f"⚠️ 实时行情API失败: {str(e)[:100]}")
        
        # ========== 方案2：历史数据最新一条（稳定备用方案） ==========
        try:
            logger.info(f"尝试方案2: 使用历史数据，参数 symbol={stock_code}, period=daily, adjust=qfq")
            hist_data = await self._make_robust_request(
                ak.stock_zh_a_hist, 
                symbol=stock_code, 
                period="daily", 
                adjust="qfq"
            )
            
            if not hist_data.empty:
                latest = hist_data.iloc[-1]
                logger.info(f"历史数据最新日期: {latest.get('日期', 'N/A')}, 数据量: {len(hist_data)}")
                
                # 提取交易数据
                if '收盘' in latest and pd.notna(latest['收盘']):
                    raw_value = latest['收盘']
                    result['closing_price'] = self._parse_number(raw_value)
                    logger.info(f"  收盘价: 原始={raw_value}, 转换后={result['closing_price']}")
                if '最高' in latest and pd.notna(latest['最高']):
                    raw_value = latest['最高']
                    result['highest_price'] = self._parse_number(raw_value)
                    logger.info(f"  最高价: 原始={raw_value}, 转换后={result['highest_price']}")
                if '最低' in latest and pd.notna(latest['最低']):
                    raw_value = latest['最低']
                    result['lowest_price'] = self._parse_number(raw_value)
                    logger.info(f"  最低价: 原始={raw_value}, 转换后={result['lowest_price']}")
                if '成交量' in latest and pd.notna(latest['成交量']):
                    raw_value = latest['成交量']
                    result['trading_volume'] = self._parse_number(raw_value)
                    logger.info(f"  成交量: 原始={raw_value}, 转换后={result['trading_volume']}")
                
                if result:
                    logger.info(f"✅ 历史数据备用方案成功，获取 {len(result)} 项数据")
                    
        except Exception as e:
            logger.error(f"❌ 历史数据备用方案也失败: {e}")
        
        return result
    
    async def get_kline_data(self, stock_code: str, period: str = "daily", 
                           start_date: Optional[str] = None, 
                           end_date: Optional[str] = None,
                           limit: int = 6000) -> Dict[str, Any]:
        """
        获取股票K线数据
        
        从AkShare数据源获取指定股票的K线数据，支持多种时间周期和日期范围过滤。
        
        Args:
            stock_code (str): 股票代码，格式如"000001"或"000001.SZ"
            period (str, optional): K线周期，支持"daily"、"weekly"、"monthly"。默认为"daily"
            start_date (str, optional): 开始日期，格式"YYYY-MM-DD"。默认为None，表示不限制开始时间
            end_date (str, optional): 结束日期，格式"YYYY-MM-DD"。默认为None，表示不限制结束时间
            limit (int, optional): 最大数据条数，默认6000条。用于控制返回数据量
            
        Returns:
            Dict[str, Any]: 包含K线数据的字典，结构如下：
                {
                    "success": bool,  # 是否成功获取数据
                    "data": List[Dict],  # K线数据列表，每个元素包含：
                        {
                            "date": str,  # 交易日期
                            "open": float,  # 开盘价
                            "close": float,  # 收盘价
                            "high": float,  # 最高价
                            "low": float,  # 最低价
                            "volume": int,  # 成交量
                            "turnover": float  # 成交额
                        }
                    "source": str,  # 数据源标识
                    "count": int,  # 实际返回的数据条数
                    "period": str,  # K线周期
                    "stock_code": str  # 股票代码
                }
                
        Raises:
            Exception: 当数据获取失败时抛出异常
            
        Example:
            >>> service = AkShareService()
            >>> result = await service.get_kline_data("000001", "daily", "2024-01-01", "2024-12-31", 1000)
            >>> print(result["success"])  # True
            >>> print(len(result["data"]))  # 实际数据条数
        """
        try:
            logger.info(f"开始从AkShare获取K线数据: {stock_code}, 周期: {period}, 数量: {limit}, 时间区间: {start_date} 到 {end_date}")
            
            # 第一层：缓存优先 - 先检查缓存
            cached_data = await self._check_cache_first(stock_code, period, start_date, end_date, limit)
            if cached_data is not None:
                logger.info(f"从缓存获取K线数据成功: {stock_code}, period={period}, 数量={len(cached_data)}")
                result = {
                    'stock_code': stock_code,
                    'period': period,
                    'data': cached_data,
                    'data_source': 'akshare_cache',
                    'timestamp': datetime.now().isoformat(),
                    'data_quality_score': 0.95,
                    'data_freshness': '缓存数据',
                    'total_count': len(cached_data)
                }
                return result
            
            # 缓存未命中，从AkShare获取
            kline_data = await self._get_historical_kline_data(stock_code, period, limit, start_date, end_date)
            
            # 缓存获取到的数据
            if self.smart_cache and kline_data:
                try:
                    await self.smart_cache.cache_kline_data(stock_code, period, kline_data)
                except Exception as cache_error:
                    logger.warning(f"缓存K线数据失败: {cache_error}")
            
            result = {
                'stock_code': stock_code,
                'period': period,
                'data': kline_data,
                'data_source': 'akshare',
                'timestamp': datetime.now().isoformat(),
                'data_quality_score': 0.95,
                'data_freshness': '实时数据',
                'total_count': len(kline_data)
            }
            
            logger.info(f"AkShare K线数据获取成功: {stock_code}, 数据量: {len(kline_data)}")
            return result
            
        except Exception as e:
            logger.error(f"AkShare获取K线数据失败 {stock_code}: {e}")
            raise Exception(f"AkShare K线数据获取失败: {str(e)}")
    
    # ==================== 旧版辅助方法已注释（保留备份） ====================
    # 以下方法已被简化版本替代，保留作为备份参考
    # async def _get_stock_info(...)
    # async def _get_financial_indicators(...)  
    # async def _get_realtime_data(...)
    # ==================== 旧版辅助方法已注释（保留备份） ====================
    
    async def _get_stock_info(self, stock_code: str) -> Dict[str, Any]:
        """严格模式：获取股票基本信息，不使用默认值（保留用于其他功能）"""
        try:
            logger.info(f"[_get_stock_info] 开始获取基本信息: {stock_code}")
            
            # 获取股票基本信息 - 使用网络请求包装方法
            stock_basic_info = await self._make_robust_request(
                ak.stock_individual_info_em, 
                symbol=stock_code
            )
            
            logger.info(f"[_get_stock_info] API返回数据形状: {stock_basic_info.shape if not stock_basic_info.empty else 'empty'}")
            
            if stock_basic_info.empty:
                raise Exception(f"无法获取股票 {stock_code} 的基本信息：API返回空数据")
            
            # 打印原始DataFrame用于调试
            logger.info(f"[_get_stock_info] 原始DataFrame:\n{stock_basic_info.to_string()}")
            
            # 转换为字典格式
            stock_info = {}
            for _, row in stock_basic_info.iterrows():
                stock_info[row['item']] = row['value']
            
            logger.info(f"[_get_stock_info] 字典数据: 股票代码={stock_info.get('股票代码')}, 股票简称={stock_info.get('股票简称')}, 总市值={stock_info.get('总市值')}")
            
            # 验证股票代码是否匹配
            if '股票代码' in stock_info:
                actual_code = str(stock_info['股票代码']).replace('.SH', '').replace('.SZ', '').strip()
                expected_code = stock_code.replace('.SH', '').replace('.SZ', '').strip()
                logger.info(f"[_get_stock_info] 验证股票代码: 期望={expected_code}, 实际={actual_code}")
                if actual_code != expected_code:
                    raise Exception(f"stock_individual_info_em返回的股票代码不匹配！期望: {expected_code}, 实际: {actual_code}, 返回的股票名称: {stock_info.get('股票简称')}")
                logger.info(f"[_get_stock_info] ✅ 股票代码验证通过")
            else:
                logger.warning(f"[_get_stock_info] 未找到股票代码字段，无法验证")
            
            # 验证必要字段存在
            required_fields = ['股票简称', '行业', '总市值']
            missing_fields = [field for field in required_fields if field not in stock_info]
            
            if missing_fields:
                raise Exception(f"缺少必要字段: {missing_fields}")
            
            # 只返回真实获取到的数据
            result = {
                'stock_code': stock_code,
                'stock_name': stock_info['股票简称'],
                'industry': stock_info['行业'],
                'market_cap': self._parse_number(stock_info['总市值'])
            }
            
            logger.info(f"[_get_stock_info] 返回结果: stock_code={result['stock_code']}, stock_name={result['stock_name']}, market_cap={result['market_cap']} (约{result['market_cap']/100000000:.2f}亿)")
            
            # 可选字段：只有存在时才添加
            if '市盈率-动态' in stock_info:
                result['pe_ratio'] = self._parse_number(stock_info['市盈率-动态'])
            if '市净率' in stock_info:
                result['pb_ratio'] = self._parse_number(stock_info['市净率'])
            
            # 验证关键字段不为空
            if not result['stock_name'] or not result['industry']:
                raise Exception(f"关键字段为空：股票名称或行业信息")
            
            logger.info(f"成功获取股票 {stock_code} 的真实基本信息")
            return result
            
        except Exception as e:
            logger.error(f"获取股票基本信息失败 {stock_code}: {e}")
            raise Exception(f"无法获取股票 {stock_code} 的基本信息: {str(e)}")
    
    async def _get_financial_indicators(self, stock_code: str) -> Dict[str, Any]:
        """严格模式：获取财务指标，不使用默认值"""
        try:
            # 分别获取不同类型的财务数据
            result = {}
            financial_data_sources = []  # 记录成功的数据源
            
            # 第一步：设置基本信息
            result['stock_code'] = stock_code  # 固定使用请求的代码
            
            # 第二步：从stocks表获取股票名称（这只是一个代码-名称映射表）
            try:
                from app.models.stock import Stock
                from app.core.database_manager import database_manager
                from sqlalchemy.orm import Session

                engine = database_manager.get_engine()
                SessionLocal = database_manager.get_session_factory()
                db = SessionLocal()
                try:
                    stock_info = db.query(Stock).filter(Stock.code == stock_code).first()
                    if stock_info and stock_info.name:
                        result['stock_name'] = stock_info.name
                        logger.info(f"✅ 从stocks表获取股票名称: {result['stock_name']}")
                    else:
                        result['stock_name'] = f"股票{stock_code}"
                        logger.warning(f"stocks表中未找到股票 {stock_code}，使用默认名称")
                finally:
                    db.close()
            except Exception as e:
                logger.warning(f"从stocks表获取股票名称失败: {e}")
                result['stock_name'] = f"股票{stock_code}"
            
            # 优先使用 stock_balance_sheet_by_report_em API（数据最可靠）
            logger.info(f"🎯 优先尝试使用stock_balance_sheet_by_report_em获取完整财务数据: {stock_code}")
            try:
                balance_sheet_em = await self._make_robust_request(
                    ak.stock_balance_sheet_by_report_em, 
                    symbol=stock_code
                )
                
                if not balance_sheet_em.empty:
                    latest_data = balance_sheet_em.iloc[0]
                    
                    # 验证返回的股票代码（不覆盖stock_code和stock_name）
                    if 'SECURITY_CODE' in latest_data:
                        api_stock_code = str(latest_data['SECURITY_CODE']).strip()
                        if api_stock_code != stock_code:
                            logger.error(f"❌ stock_balance_sheet_by_report_em返回了错误的股票数据！请求: {stock_code}, 返回: {api_stock_code}")
                            # 保留stock_code和stock_name，只清空其他数据
                            saved_stock_name = result.get('stock_name')
                            result = {'stock_name': saved_stock_name, 'stock_code': stock_code}
                            raise Exception(f"stock_balance_sheet_by_report_em返回了错误的股票数据！")
                    
                    # 提取所有可用的财务数据
                    field_mappings = {
                        # 资产类
                        'MONETARYFUNDS': 'cash_and_equivalents',  # 货币资金
                        'TRADE_FINASSET': 'trading_securities',    # 交易性金融资产
                        'ACCOUNTS_RECE': 'accounts_receivable',    # 应收账款
                        'OTHER_RECE': 'other_receivables',         # 其他应收款
                        'PREPAYMENT': 'prepaid_expenses',          # 预付款项
                        'INVENTORY': 'inventory',                  # 存货
                        'FIXED_ASSET': 'fixed_assets',             # 固定资产
                        'TOTAL_ASSETS': 'total_assets',            # 总资产
                        # 负债类
                        'SHORT_LOAN': 'short_term_debt',           # 短期借款
                        'ACCOUNTS_PAYABLE': 'accounts_payable',    # 应付账款
                        'NOTE_PAYABLE': 'notes_payable',           # 应付票据
                        'LONG_LOAN': 'long_term_debt',             # 长期借款
                        'BOND_PAYABLE': 'bonds_payable',           # 应付债券
                        'TOTAL_CURRENT_LIAB': 'current_liabilities',  # 流动负债合计
                        'NONCURRENT_LIAB_1YEAR': 'non_current_liabilities',  # 一年内到期的非流动负债
                    }
                    
                    for api_field, our_field in field_mappings.items():
                        if api_field in latest_data:
                            value = latest_data[api_field]
                            if pd.notna(value):  # 允许值为0的字段（0是有效值）
                                parsed_value = self._parse_number(value)
                                result[our_field] = parsed_value
                                if parsed_value > 0:
                                    logger.info(f"  {api_field} -> {our_field}: {parsed_value/100000000:.2f}亿")
                                else:
                                    logger.info(f"  {api_field} -> {our_field}: 0")
                    
                    financial_data_sources.append("stock_balance_sheet_by_report_em(主数据源)")
                    logger.info(f"✅ 从stock_balance_sheet_by_report_em成功提取 {len([k for k in result if k not in ['stock_code', 'stock_name']])} 个财务指标")
                else:
                    raise Exception("stock_balance_sheet_by_report_em返回空数据")
                    
            except Exception as e:
                logger.error(f"stock_balance_sheet_by_report_em获取失败: {e}")
                # stock_code和stock_name已在方法开始时设置，无需处理
            
            # 补充：使用 stock_financial_analysis_indicator 获取部分资产数据
            logger.info(f"尝试从财务分析指标获取资产数据: {stock_code}")
            try:
                financial_indicator = await self._make_robust_request(
                    ak.stock_financial_analysis_indicator,
                    symbol=stock_code,
                    start_year="2024"
                )
                
                if not financial_indicator.empty:
                    latest_indicator = financial_indicator.iloc[0]
                    
                    # 提取总资产（可作为参考）
                    if '总资产(元)' in latest_indicator and pd.notna(latest_indicator['总资产(元)']):
                        value = self._parse_number(latest_indicator['总资产(元)'])
                        if value > 0:
                            result['total_assets'] = value
                            logger.info(f"  ✅ 总资产: {value/100000000:.2f}亿")
                    
                    # 提取长期债券投资（可能对应交易性金融资产）
                    if '长期债券投资(元)' in latest_indicator and pd.notna(latest_indicator['长期债券投资(元)']):
                        value = self._parse_number(latest_indicator['长期债券投资(元)'])
                        if value > 0:
                            result['trading_securities'] = value
                            logger.info(f"  ✅ 长期债券投资: {value/100000000:.2f}亿")
                    
                    financial_data_sources.append("stock_financial_analysis_indicator(财务分析指标)")
                    logger.info(f"从财务分析指标获取到部分资产数据")
            except Exception as e:
                logger.warning(f"获取财务分析指标失败: {e}")
            
            # 补充：获取利润表数据（净利润等）
            logger.info(f"尝试获取利润表数据: {stock_code}")
            try:
                profit_statement = await self._make_robust_request(
                    ak.stock_profit_sheet_by_report_em,
                    symbol=stock_code
                )
                
                if not profit_statement.empty:
                    latest_profit = profit_statement.iloc[0]
                    
                    # 提取净利润
                    if 'PARENT_NETPROFIT' in latest_profit:
                        value = latest_profit['PARENT_NETPROFIT']
                        if pd.notna(value) and value != 0:
                            result['net_profit'] = self._parse_number(value)
                            logger.info(f"  ✅ 净利润（PARENT_NETPROFIT）: {result['net_profit']/100000000:.2f}亿")
                    
                    # 提取营业收入
                    if 'TOTAL_OPERATE_INCOME' in latest_profit:
                        value = latest_profit['TOTAL_OPERATE_INCOME']
                        if pd.notna(value) and value != 0:
                            result['revenue'] = self._parse_number(value)
                            logger.info(f"  ✅ 营业收入（TOTAL_OPERATE_INCOME）: {result['revenue']/100000000:.2f}亿")
                    
                    financial_data_sources.append("stock_profit_sheet_by_report_em(利润表)")
                else:
                    logger.warning("利润表数据为空")
                    
            except Exception as e:
                logger.warning(f"获取利润表数据失败: {e}")
            
            # 1. 补充：获取财务摘要数据（净利润、营收等）
            try:
                # 使用同花顺财务摘要API替代失效的原始API，带重试机制
                financial_abstract = await self._make_robust_request(
                    ak.stock_financial_abstract_ths, 
                    symbol=stock_code
                )
                
                if financial_abstract.empty:
                    raise Exception("同花顺财务摘要API返回空数据")
                
                logger.info(f"同花顺财务摘要数据获取成功: {stock_code}")
                
                # 验证股票代码是否匹配
                if not self._verify_stock_code_in_dataframe(
                    financial_abstract, 
                    stock_code, 
                    "stock_financial_abstract_ths"
                ):
                    raise Exception(f"stock_financial_abstract_ths返回的数据股票代码不匹配，请求: {stock_code}")
                
                # 按报告期排序，获取最新数据
                financial_abstract['报告期'] = pd.to_datetime(financial_abstract['报告期'])
                financial_abstract_sorted = financial_abstract.sort_values('报告期', ascending=False)
                latest_data = financial_abstract_sorted.iloc[0]
                
                # 只提取财务比率指标，不覆盖净利润和营收（已从可靠的利润表API获取）
                logger.info(f"从同花顺财务摘要提取比率指标（不覆盖净利润和营收）")
                
                # 如果净利润和营收还没有值，才从这里获取（作为备用）
                if 'net_profit' not in result or result.get('net_profit') == 0:
                    if pd.notna(latest_data.get('净利润')) and latest_data.get('净利润') != 0:
                        result['net_profit'] = self._parse_number(latest_data['净利润'])
                        logger.info(f"  备用：净利润: {result['net_profit']/100000000:.2f}亿")
                
                if 'revenue' not in result or result.get('revenue') == 0:
                    if pd.notna(latest_data.get('营业总收入')) and latest_data.get('营业总收入') != 0:
                        result['revenue'] = self._parse_number(latest_data['营业总收入'])
                        logger.info(f"  备用：营业收入: {result['revenue']/100000000:.2f}亿")
                
                if pd.notna(latest_data.get('净资产收益率')) and latest_data.get('净资产收益率') != 0:
                    # 净资产收益率通常以百分比形式存储，需要转换
                    roe_str = str(latest_data['净资产收益率'])
                    if '%' in roe_str:
                        roe_value = float(roe_str.replace('%', '')) / 100
                        result['roe'] = roe_value
                        logger.debug(f"净资产收益率: {roe_value}")
                
                if pd.notna(latest_data.get('资产负债率')) and latest_data.get('资产负债率') != 0:
                    # 资产负债率通常以百分比形式存储，需要转换
                    debt_ratio_str = str(latest_data['资产负债率'])
                    if '%' in debt_ratio_str:
                        debt_ratio_value = float(debt_ratio_str.replace('%', '')) / 100
                        result['debt_ratio'] = debt_ratio_value
                        logger.debug(f"资产负债率: {debt_ratio_value}")
                
                financial_data_sources.append("同花顺财务摘要")
                logger.info(f"从同花顺财务摘要获取到 {len([k for k, v in result.items() if v != 0])} 个有效指标")
                
            except Exception as e:
                logger.error(f"同花顺财务摘要数据获取失败: {e}")
                # 继续尝试其他数据源
            
            # 2. 旧的stock_financial_debt_ths API已废弃（返回错误数据，已用stock_balance_sheet_by_report_em替代）
            logger.info(f"跳过不可靠的stock_financial_debt_ths API，已使用stock_balance_sheet_by_report_em")
            
            # 3. 旧的重复调用已废弃（已在上面优先调用过stock_balance_sheet_by_report_em）
            logger.info(f"跳过重复的stock_balance_sheet_by_report_em调用，数据已在主数据源中获取")
            
            # 补全缺失的关键字段
            logger.info("🔧 开始补全缺失的关键字段...")
            
            # 1. 补全 market_cap（总市值）- 如果缺失，尝试从 stock_info 获取
            if 'market_cap' not in result or not result.get('market_cap'):
                try:
                    logger.info(f"market_cap缺失，尝试从stock_info补全...")
                    stock_info_result = await self._get_stock_info(stock_code)
                    if 'market_cap' in stock_info_result and stock_info_result['market_cap']:
                        result['market_cap'] = stock_info_result['market_cap']
                        logger.info(f"✅ 从stock_info补全总市值: {result['market_cap']/100000000:.2f}亿")
                        financial_data_sources.append("stock_info(总市值补全)")
                except Exception as e:
                    logger.warning(f"从stock_info补全market_cap失败: {e}")
            
            # 2. 对于值为0但实际可能有数据的字段，记录日志
            zero_value_fields = [k for k, v in result.items() if isinstance(v, (int, float)) and v == 0 and k not in ['data_quality_score', 'debt_ratio', 'roe']]
            if zero_value_fields:
                logger.info(f"以下字段值为0（可能是真实值）: {zero_value_fields}")
            
            # 渐进式数据验证 - 降低要求，允许部分字段缺失
            # 核心字段：必须有至少一个
            core_fields = ['net_profit', 'fixed_assets']
            core_available = [field for field in core_fields if field in result and result[field] != 0]
            
            if not core_available:
                logger.error(f"核心财务指标全部缺失或为零，无法进行计算")
                raise Exception(f"核心财务指标全部缺失或为零，无法进行计算")
            
            # 重要字段：强烈建议有，但允许缺失
            important_fields = ['accounts_receivable', 'notes_payable', 'revenue']
            important_available = [field for field in important_fields if field in result and result[field] != 0]
            
            # 辅助字段：可选
            auxiliary_fields = ['other_receivables', 'prepaid_expenses', 'inventory', 'current_liabilities']
            auxiliary_available = [field for field in auxiliary_fields if field in result and result[field] != 0]
            
            # 计算数据完整性评分
            total_expected = len(core_fields) + len(important_fields) + len(auxiliary_fields)
            total_available = len(core_available) + len(important_available) + len(auxiliary_available)
            completeness_score = (total_available / total_expected) * 100 if total_expected > 0 else 0
            
            logger.info(f"数据完整性评分: {completeness_score:.1f}% (核心:{len(core_available)}, 重要:{len(important_available)}, 辅助:{len(auxiliary_available)})")
            
            # 设置数据质量分数
            result['data_quality_score'] = min(0.95, completeness_score / 100)  # 最高0.95分
            
            # 记录数据源信息
            result['data_sources'] = financial_data_sources
            
            # 最终验证：确保返回的股票代码正确
            if result.get('stock_code') != stock_code:
                logger.error(f"❌ 最终数据验证失败！请求: {stock_code}, 结果中的代码: {result.get('stock_code')}")
                result['stock_code'] = stock_code  # 强制使用正确的代码
            
            # 如果仍然没有股票名称，使用临时名称
            if not result.get('stock_name'):
                result['stock_name'] = f"股票{stock_code}"
                logger.warning(f"未获取到股票名称，使用默认值: {result['stock_name']}")
            
            logger.info(f"成功解析财务指标: {len([k for k, v in result.items() if isinstance(v, (int, float)) and v != 0])}个非零指标，数据源: {financial_data_sources}")
            logger.info(f"最终返回: stock_code={result.get('stock_code')}, stock_name={result.get('stock_name')}")
            return result
            
        except Exception as e:
            logger.error(f"获取财务指标失败 {stock_code}: {e}")
            raise Exception(f"无法获取股票 {stock_code} 的财务指标: {str(e)}")
    
    async def _get_historical_kline_data(self, stock_code: str, period: str = "daily", limit: int = 6000, start_date: Optional[str] = None, end_date: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取历史K线数据 - 增强错误处理版本

        关键约束：
        - 只要 period 为 daily，就不调用分钟级 API；
        - 在进入 AkShare 前统一规范化股票代码为 000001.SZ/600000.SH；
        - stock_zh_a_hist_tx 按其签名传参（不传入不兼容的 adjust 参数）；
        - 对易抖动错误（如 RemoteDisconnected/Timeout）做指数退避重试；
        - 结束日期不得晚于今日。
        """
        if self.fast_mode and self._fast_mode_bootstrap_pending:
            self._schedule_fast_mode_warmup()
            logger.warning(f"FAST_START_MODE 启用，启动阶段跳过 AkShare 历史数据请求: {stock_code}")
            return []

        try:
            logger.info(f"开始获取历史K线数据: {stock_code}, 周期: {period}, 时间区间: {start_date} 到 {end_date}")
            
            # 处理季K和年K的数据聚合
            if period in ["quarterly", "yearly"]:
                return self._aggregate_kline_data(stock_code, period, limit, start_date, end_date)
            
            # 验证输入参数
            if not stock_code or len(stock_code) < 6:
                raise Exception(f"股票代码格式错误: {stock_code}")
            
            # 规范化股票代码到 AkShare 期望格式（如 000001.SZ/600000.SH）
            try:
                normalized_symbol = self._format_stock_code_for_akshare(stock_code)
            except Exception:
                normalized_symbol = stock_code

            # 验证时间范围并裁剪未来日期
            if start_date and end_date:
                try:
                    start_dt = datetime.strptime(start_date, "%Y-%m-%d")
                    end_dt = datetime.strptime(end_date, "%Y-%m-%d")
                    if start_dt > end_dt:
                        raise Exception(f"开始日期不能晚于结束日期: {start_date} > {end_date}")
                    # 裁剪未来日期为今日
                    if end_dt > datetime.now():
                        end_dt = datetime.now()
                        end_date = end_dt.strftime('%Y-%m-%d')
                except ValueError as e:
                    raise Exception(f"日期格式错误: {e}")
            
            # 构建API调用参数
            api_params = {
                'symbol': normalized_symbol,
                'period': period
            }
            
            # 添加时间参数（如果提供）
            if start_date:
                api_params['start_date'] = start_date.replace('-', '')
            if end_date:
                api_params['end_date'] = end_date.replace('-', '')
            
            logger.info(f"AkShare API参数: {api_params}")
            
            # 构建调用序列：日线不允许走分钟接口
            apis_to_try: List[Any] = []
            # 方式1：标准API（支持时间范围）
            apis_to_try.append(lambda: ak.stock_zh_a_hist(
                symbol=api_params['symbol'],
                period=period,
                adjust="qfq",
                start_date=api_params.get('start_date'),
                end_date=api_params.get('end_date')
            ))
            # 方式2：腾讯日线API（不传入不兼容参数）
            apis_to_try.append(lambda: ak.stock_zh_a_hist_tx(
                symbol=api_params['symbol'],
                start_date=api_params.get('start_date', '19000101'),
                end_date=api_params.get('end_date', '20500101')
            ))
            # 方式3（仅当非 daily 时才考虑分钟接口）
            if period != 'daily':
                apis_to_try.append(lambda: ak.stock_zh_a_hist_min_em(
                    symbol=api_params['symbol'],
                    period=period,
                    start_date=api_params.get('start_date', '19000101'),
                    end_date=api_params.get('end_date', '20500101'),
                    adjust="qfq"
                ))
            
            hist_data = None
            api_errors = []
            
            # 使用 _make_robust_request 替代直接调用，以集成限流和封禁检测
            for i, api_call in enumerate(apis_to_try):
                try:
                    logger.info(f"尝试API方式 {i+1}")
                    # 使用 _make_robust_request 以集成限流、自适应限流和IP封禁检测
                    hist_data = await self._make_robust_request(api_call)
                    
                    if hist_data is not None and hasattr(hist_data, 'empty') and not hist_data.empty:
                        logger.info(f"API方式 {i+1} 成功获取数据，数据量: {len(hist_data)}")
                        break
                    elif hist_data is not None and not hasattr(hist_data, 'empty'):
                        # 某些接口返回非DataFrame结构（极少见），统一视为空
                        error_msg = f"API方式 {i+1} 返回非表格数据"
                        logger.warning(error_msg)
                        api_errors.append(error_msg)
                    else:
                        error_msg = f"API方式 {i+1} 返回空数据"
                        logger.warning(error_msg)
                        api_errors.append(error_msg)
                except Exception as api_error:
                    # 检查是否是IP封禁异常，如果是则直接抛出
                    from app.core.exceptions import IPBannedException
                    if isinstance(api_error, IPBannedException):
                        logger.error(f"检测到IP封禁，停止尝试其他API方式")
                        raise
                    
                    error_msg = f"API方式 {i+1} 失败: {str(api_error)}"
                    logger.warning(error_msg)
                    api_errors.append(error_msg)
                    continue
            
            if hist_data is None or hist_data.empty:
                error_summary = "; ".join(api_errors)
                raise Exception(f"所有API都返回空数据。错误详情: {error_summary}")
            
            logger.info(f"AkShare返回数据形状: {hist_data.shape}")
            
            if hist_data.empty:
                logger.warning(f"未获取到K线数据: {stock_code}")
                return []
            
            # 限制数据量 - 优先考虑时间范围，然后考虑limit
            if start_date or end_date:
                # 如果有时间范围限制，先按时间过滤，再按limit限制
                logger.info(f"有时间范围限制，先进行时间过滤")
            else:
                # 如果没有时间范围限制，直接按limit限制
                if limit < 5000 and len(hist_data) > limit:
                    hist_data = hist_data.tail(limit)
                    logger.info(f"数据量限制为 {limit} 条，实际获取 {len(hist_data)} 条")
                else:
                    logger.info(f"获取所有可用数据，共 {len(hist_data)} 条")
            
            # 打印列名用于调试
            logger.info(f"AkShare返回的列名: {list(hist_data.columns)}")
                
            # 转换数据格式
            kline_data = []
            for _, row in hist_data.iterrows():
                # 处理日期格式 - 尝试多种可能的列名
                trade_date = None
                for date_col in ['日期', 'date', 'Date', '交易日期', '时间']:
                    if date_col in row:
                        trade_date = row[date_col]
                        break
                
                if trade_date is None:
                    logger.warning(f"未找到日期列，跳过该行数据")
                    continue
                    
                if hasattr(trade_date, 'strftime'):
                    trade_date_str = trade_date.strftime('%Y-%m-%d')
                elif hasattr(trade_date, 'date'):
                    trade_date_str = trade_date.date().strftime('%Y-%m-%d')
                else:
                    trade_date_str = str(trade_date)
                
                # 尝试多种可能的列名
                def get_value(row, possible_names, default=0):
                    for name in possible_names:
                        if name in row:
                            return self._parse_number(row[name])
                    return default
                
                kline_data.append({
                    'trade_date': trade_date_str,
                    'open_price': get_value(row, ['开盘', 'open', 'Open', '开盘价'], 0),
                    'close_price': get_value(row, ['收盘', 'close', 'Close', '收盘价'], 0),
                    'high_price': get_value(row, ['最高', 'high', 'High', '最高价'], 0),
                    'low_price': get_value(row, ['最低', 'low', 'Low', '最低价'], 0),
                    'volume': get_value(row, ['成交量', 'volume', 'Volume'], 0),
                    'turnover': get_value(row, ['成交额', 'turnover', 'Turnover', '成交金额'], 0),
                    'amplitude': get_value(row, ['振幅', 'amplitude', 'Amplitude'], 0),
                    'change_percent': get_value(row, ['涨跌幅', 'change_percent', 'ChangePercent', '涨跌幅(%)'], 0),
                    'change_amount': get_value(row, ['涨跌额', 'change_amount', 'ChangeAmount'], 0),
                    'turnover_rate': get_value(row, ['换手率', 'turnover_rate', 'TurnoverRate', '换手率(%)'], 0)
                })
            
            # 根据时间区间过滤数据
            if start_date or end_date:
                filtered_kline_data = []
                start_datetime = None
                end_datetime = None
                
                # 解析开始日期
                if start_date:
                    try:
                        start_datetime = datetime.strptime(start_date, "%Y-%m-%d").date()
                        logger.info(f"开始日期解析成功: {start_datetime}")
                    except ValueError:
                        logger.warning(f"开始日期格式错误: {start_date}，跳过时间过滤")
                        start_datetime = None
                
                # 解析结束日期
                if end_date:
                    try:
                        end_datetime = datetime.strptime(end_date, "%Y-%m-%d").date()
                        logger.info(f"结束日期解析成功: {end_datetime}")
                    except ValueError:
                        logger.warning(f"结束日期格式错误: {end_date}，跳过时间过滤")
                        end_datetime = None
                
                # 过滤数据
                for data_item in kline_data:
                    try:
                        trade_date_str = data_item['trade_date']
                        trade_date = datetime.strptime(trade_date_str, "%Y-%m-%d").date()
                        
                        # 检查是否在时间区间内
                        in_range = True
                        if start_datetime and trade_date < start_datetime:
                            in_range = False
                        if end_datetime and trade_date > end_datetime:
                            in_range = False
                        
                        if in_range:
                            filtered_kline_data.append(data_item)
                            
                    except (ValueError, KeyError) as e:
                        logger.warning(f"日期解析失败，跳过该条数据: {data_item.get('trade_date', 'N/A')}, 错误: {e}")
                        continue
                
                logger.info(f"时间区间过滤完成: {stock_code}, 原始数据量: {len(kline_data)}, 过滤后数据量: {len(filtered_kline_data)}")
                kline_data = filtered_kline_data
                
                # 时间过滤后，再按limit限制数据量
                if limit > 0 and len(kline_data) > limit:
                    kline_data = kline_data[-limit:]  # 取最新的limit条数据
                    logger.info(f"时间过滤后按limit限制数据量: {limit} 条，实际返回 {len(kline_data)} 条")
            
            logger.info(f"历史K线数据获取成功: {stock_code}, 最终数据量: {len(kline_data)}")
            return kline_data
            
        except Exception as e:
            logger.error(f"获取历史K线数据失败 {stock_code}: {e}")
            import traceback
            logger.error(f"详细错误信息: {traceback.format_exc()}")
            return []
    
    async def _get_realtime_data(self, stock_code: str) -> Dict[str, Any]:
        """获取实时行情数据"""
        try:
            # 方法1: 获取实时行情完整数据
            realtime_data_full = None
            stock_basic_info = {}  # 存储股票基本信息
            
            try:
                realtime_data_full = await self._make_robust_request(
                    ak.stock_zh_a_spot_em
                )
                logger.info(f"实时行情完整数据获取成功，股票总数: {len(realtime_data_full)}")
                
                # 立即从完整数据中提取目标股票的名称和市值
                if not realtime_data_full.empty:
                    stock_row = realtime_data_full[realtime_data_full['代码'] == stock_code]
                    if not stock_row.empty:
                        stock_info = stock_row.iloc[0]
                        if '名称' in stock_info and pd.notna(stock_info['名称']):
                            stock_basic_info['stock_name'] = str(stock_info['名称']).strip()
                            logger.info(f"✅ [实时行情] 提取股票名称: {stock_basic_info['stock_name']}")
                        if '总市值' in stock_info and pd.notna(stock_info['总市值']):
                            stock_basic_info['market_cap'] = self._parse_number(stock_info['总市值'])
                            logger.info(f"✅ [实时行情] 提取总市值: {stock_basic_info['market_cap']/100000000:.2f}亿")
            except Exception as e:
                logger.warning(f"实时行情数据获取失败: {e}")
            
            # 方法2: 如果实时行情失败，尝试获取历史数据的最新一条
            if realtime_data_full is None or realtime_data_full.empty:
                try:
                    # 获取最近5天的数据，取最新一条
                    hist_data = await self._make_robust_request(
                        ak.stock_zh_a_hist, 
                        symbol=stock_code, 
                        period="daily", 
                        adjust="qfq"
                    )
                    if not hist_data.empty:
                        logger.info(f"[历史K线] 获取到数据，数据量: {len(hist_data)}, 列名: {list(hist_data.columns)}")
                        latest_data = hist_data.iloc[-1]  # 最新一条数据
                        logger.info(f"[历史K线] 最新数据日期: {latest_data.get('日期')}, 收盘价: {latest_data.get('收盘')}")
                        
                        # 严格模式：只返回有效的数据
                        result = {}
                        if '收盘' in latest_data and pd.notna(latest_data['收盘']):
                            result['closing_price'] = self._parse_number(latest_data['收盘'])
                        if '最高' in latest_data and pd.notna(latest_data['最高']):
                            result['highest_price'] = self._parse_number(latest_data['最高'])
                        if '最低' in latest_data and pd.notna(latest_data['最低']):
                            result['lowest_price'] = self._parse_number(latest_data['最低'])
                        if '成交量' in latest_data and pd.notna(latest_data['成交量']):
                            result['trading_volume'] = self._parse_number(latest_data['成交量'])
                        if '成交额' in latest_data and pd.notna(latest_data['成交额']):
                            result['turnover'] = self._parse_number(latest_data['成交额'])
                        
                        # 合并之前提取的股票基本信息
                        result.update(stock_basic_info)
                        
                        if not result:
                            raise Exception("历史数据中没有有效的行情信息")
                        
                        logger.info(f"[历史K线回退] 返回数据包含stock_name: {result.get('stock_name', 'N/A')}, market_cap: {result.get('market_cap', 'N/A')}")
                        return result
                except Exception as e:
                    logger.warning(f"历史数据获取失败: {e}")
            
            # 筛选目标股票
            if realtime_data_full is not None and not realtime_data_full.empty:
                logger.info(f"[实时行情] 开始筛选股票代码: {stock_code}, 总数据量: {len(realtime_data_full)}")
                stock_data = realtime_data_full[realtime_data_full['代码'] == stock_code]
                
                if not stock_data.empty:
                    data = stock_data.iloc[0]
                    logger.info(f"[实时行情] 找到匹配数据，股票代码: {data.get('代码')}, 股票名称: {data.get('名称')}, 最新价: {data.get('最新价')}")
                    
                    # 验证股票代码是否匹配
                    actual_code = str(data.get('代码', '')).strip()
                    if actual_code != stock_code:
                        logger.error(f"[实时行情] 股票代码不匹配！期望: {stock_code}, 实际: {actual_code}")
                        raise Exception(f"实时行情数据股票代码不匹配：期望 {stock_code}，实际 {actual_code}")
                    
                    # 严格模式：只返回有效的实时数据
                    result = {}
                    # 股票基本信息
                    if '名称' in data and pd.notna(data['名称']):
                        result['stock_name'] = str(data['名称']).strip()
                        logger.info(f"[实时行情] 提取股票名称: {result['stock_name']}")
                    if '总市值' in data and pd.notna(data['总市值']):
                        result['market_cap'] = self._parse_number(data['总市值'])
                        logger.info(f"[实时行情] 提取总市值: {result['market_cap']/100000000:.2f}亿")
                    # 交易数据
                    if '最新价' in data and pd.notna(data['最新价']):
                        result['closing_price'] = self._parse_number(data['最新价'])
                    if '最高' in data and pd.notna(data['最高']):
                        result['highest_price'] = self._parse_number(data['最高'])
                    if '最低' in data and pd.notna(data['最低']):
                        result['lowest_price'] = self._parse_number(data['最低'])
                    if '成交量' in data and pd.notna(data['成交量']):
                        result['trading_volume'] = self._parse_number(data['成交量'])
                    if '成交额' in data and pd.notna(data['成交额']):
                        result['turnover'] = self._parse_number(data['成交额'])
                    if '涨跌幅' in data and pd.notna(data['涨跌幅']):
                        result['change_percent'] = self._parse_number(data['涨跌幅'])
                    
                    # 合并之前提取的股票基本信息
                    result.update(stock_basic_info)
                    
                    if not result:
                        raise Exception("实时行情数据中没有有效信息")
                    
                    return result
            
            logger.warning(f"未找到实时行情数据: {stock_code}，交易数据将为空")
            # 即使没有交易数据，也返回之前提取的股票基本信息
            return stock_basic_info
            
        except Exception as e:
            logger.warning(f"获取实时行情失败 {stock_code}: {e}，将继续获取财务数据")
            # 返回之前可能提取到的股票基本信息
            return stock_basic_info if stock_basic_info else {}
    
    def _format_stock_code_for_akshare(self, stock_code: str) -> str:
        """将股票代码转换为AkShare需要的格式"""
        if not stock_code:
            return stock_code
        
        # 移除可能的空格和特殊字符
        code = stock_code.strip()
        
        # 如果已经是正确格式（包含.SH或.SZ），直接返回
        if '.' in code:
            return code
        
        # 根据股票代码判断交易所
        if code.startswith('6'):
            return f"{code}.SH"  # 上海证券交易所
        elif code.startswith('0') or code.startswith('3'):
            return f"{code}.SZ"  # 深圳证券交易所
        else:
            # 默认使用上海证券交易所
            return f"{code}.SH"
    
    def _parse_number(self, value: Any) -> float:
        """解析数字字符串"""
        if pd.isna(value) or value is None:
            return 0.0
        
        # 支持numpy数据类型
        if isinstance(value, (int, float)) or hasattr(value, 'dtype'):
            return float(value)
        
        if isinstance(value, str):
            str_value = str(value).strip()
            
            # 处理万亿单位
            if '万亿' in str_value:
                number_part = str_value.replace('万亿', '')
                try:
                    return float(number_part) * 1000000000000
                except ValueError:
                    return 0.0
            
            # 处理亿单位
            elif '亿' in str_value:
                number_part = str_value.replace('亿', '')
                try:
                    return float(number_part) * 100000000
                except ValueError:
                    return 0.0
            
            # 处理万单位
            elif '万' in str_value:
                number_part = str_value.replace('万', '')
                try:
                    return float(number_part) * 10000
                except ValueError:
                    return 0.0
            
            # 处理百分比
            elif '%' in str_value:
                number_part = str_value.replace('%', '')
                try:
                    return float(number_part)
                except ValueError:
                    return 0.0
            
            # 处理普通数字
            else:
                # 清理字符串，移除所有非数字字符（除了小数点和负号）
                cleaned = ''.join(c for c in str_value.replace(',', '') if c.isdigit() or c in '.-')
                if not cleaned:
                    return 0.0
                try:
                    return float(cleaned)
                except ValueError:
                    # 如果仍然失败，尝试更宽松的解析
                    try:
                        # 只保留数字和小数点
                        digits_only = ''.join(c for c in str_value if c.isdigit() or c == '.')
                        if digits_only:
                            return float(digits_only)
                    except ValueError:
                        pass
                    return 0.0
        
        return 0.0
    
    def _find_accounts_receivable(self, data: pd.Series) -> float:
        """查找应收账款字段，支持多种字段名称"""
        # 可能的应收账款字段名称
        receivable_field_names = [
            '应收账款',           # 标准名称
            '应收款项',           # 变体名称
            'ACCOUNTS_RECE',     # 英文名称
            'ACCOUNTS_RECEIVABLE', # 完整英文名称
            '应收账款净额',       # 净额
            '应收账款合计',       # 合计
            '应收票据及应收账款',   # 复合字段
        ]
        
        # 遍历所有可能的字段名称
        for field_name in receivable_field_names:
            if field_name in data:
                value = data[field_name]
                if pd.notna(value) and value != 0 and value != False:
                    parsed_value = self._parse_number(value)
                    logger.info(f"找到应收账款字段 '{field_name}': {value} -> {parsed_value}")
                    return parsed_value
                else:
                    logger.debug(f"字段 '{field_name}' 存在但值为空或0: {value}")
        
        # 如果没有找到明确的应收账款字段，尝试模糊匹配
        logger.debug("未找到明确的应收账款字段，尝试模糊匹配...")
        for field_name in data.index:
            if any(keyword in str(field_name) for keyword in ['应收', '账款', '款项', 'ACCOUNTS', 'RECE']):
                value = data[field_name]
                if pd.notna(value) and value != 0 and value != False:
                    parsed_value = self._parse_number(value)
                    logger.info(f"模糊匹配找到应收账款相关字段 '{field_name}': {value} -> {parsed_value}")
                    return parsed_value
        
        logger.warning("未找到任何应收账款相关字段，设置为0")
        return 0.0
    
    def _find_fixed_assets(self, data: pd.Series) -> float:
        """查找固定资产字段，支持多种字段名称，按优先级处理"""
        # 可能的固定资产字段名称，按优先级排序
        fixed_asset_field_names = [
            '固定资产合计',           # 最高优先级 - 包含最完整的固定资产信息
            '固定资产',               # 标准名称
            '固定投资',               # 变体名称
            'FIXED_ASSET',           # 英文名称
            'FIXED_ASSETS',          # 复数形式
            '固定资产净额',           # 净额
            '固定资产原值',           # 原值
        ]
        
        # 遍历所有可能的字段名称，按优先级处理
        for field_name in fixed_asset_field_names:
            if field_name in data:
                value = data[field_name]
                if pd.notna(value) and value != 0 and value != False:
                    parsed_value = self._parse_number(value)
                    logger.info(f"找到固定资产字段 '{field_name}': {value} -> {parsed_value}")
                    return parsed_value
                else:
                    logger.debug(f"字段 '{field_name}' 存在但值为空或0: {value}")
        
        # 如果没有找到明确的固定资产字段，尝试模糊匹配
        logger.debug("未找到明确的固定资产字段，尝试模糊匹配...")
        for field_name in data.index:
            if any(keyword in str(field_name) for keyword in ['固定', '资产', 'FIXED', 'ASSET']):
                value = data[field_name]
                if pd.notna(value) and value != 0 and value != False:
                    parsed_value = self._parse_number(value)
                    logger.info(f"模糊匹配找到固定资产相关字段 '{field_name}': {value} -> {parsed_value}")
                    return parsed_value
        
        logger.warning("未找到任何固定资产相关字段，设置为0")
        return 0.0
    
    def _find_long_term_debt(self, data: pd.Series) -> float:
        """查找长期借款字段，支持指定的字段名称"""
        # 指定的长期借款字段名称（不进行模糊匹配）
        long_term_debt_field_names = [
            '长期借款',           # 标准名称
            '长期借款合计',       # 合计
            '长期借款净额',       # 净额
            '长期借款余额',       # 余额
            '长期借款总额',       # 总额
            '长期借款期末余额',   # 期末余额
            '长期借款账面价值',   # 账面价值
            '长期借款期末数',     # 期末数
            '长期借款期初数',     # 期初数
            '长期借款本期增加',   # 本期增加
            '长期借款本期减少',   # 本期减少
            '长期负债',           # 变体名称
            'LONG_LOAN',        # 英文名称
            'LONG_TERM_DEBT',   # 完整英文名称
        ]
        
        # 调试：显示所有字段及其值
        logger.info(f"查找长期借款字段，所有字段及其值:")
        for field_name in data.index:
            value = data[field_name]
            if pd.notna(value) and value != 0 and value != False:
                logger.info(f"  {field_name}: {value}")
        
        # 遍历指定的字段名称
        for field_name in long_term_debt_field_names:
            if field_name in data:
                value = data[field_name]
                logger.info(f"找到字段 '{field_name}': {value}")
                if pd.notna(value) and value != 0 and value != False:
                    parsed_value = self._parse_number(value)
                    logger.info(f"找到长期借款字段 '{field_name}': {value} -> {parsed_value}")
                    return parsed_value
                else:
                    logger.debug(f"字段 '{field_name}' 存在但值为空或0: {value}")
        
        logger.warning("未找到指定的长期借款字段，设置为0")
        return 0.0
    
    async def get_historical_data(self, stock_code: str, start_date: str, end_date: str) -> Dict[str, Any]:
        """获取历史数据"""
        try:
            logger.info(f"获取历史数据: {stock_code} {start_date} to {end_date}")
            
            # 获取历史行情数据
            hist_data = ak.stock_zh_a_hist(symbol=stock_code, period="daily", 
                                         start_date=start_date.replace('-', ''), 
                                         end_date=end_date.replace('-', ''))
            
            if hist_data.empty:
                return {'historical_data': [], 'message': '未找到历史数据'}
            
            # 转换为列表格式
            historical_data = []
            for _, row in hist_data.iterrows():
                historical_data.append({
                    'date': row['日期'].strftime('%Y-%m-%d'),
                    'open': float(row['开盘']),
                    'high': float(row['最高']),
                    'low': float(row['最低']),
                    'close': float(row['收盘']),
                    'volume': self._safe_int_convert(row['成交量']),
                    'turnover': float(row['成交额'])
                })
            
            return {
                'historical_data': historical_data,
                'data_source': 'akshare',
                'message': f'成功获取{len(historical_data)}条历史数据'
            }
            
        except Exception as e:
            logger.error(f"获取历史数据失败 {stock_code}: {e}")
            raise Exception(f"历史数据获取失败: {str(e)}")
    
    async def get_multi_period_data(self, stock_code: str, periods: list = None) -> Dict[str, Any]:
        """获取多周期K线数据"""
        if periods is None:
            periods = ['daily', 'weekly', 'monthly']
        
        try:
            logger.info(f"获取多周期数据: {stock_code}, 周期: {periods}")
            
            result = {}
            
            for period in periods:
                try:
                    # 获取指定周期的历史数据
                    hist_data = ak.stock_zh_a_hist(
                        symbol=stock_code, 
                        period=period, 
                        adjust="qfq"
                    )
                    
                    if hist_data.empty:
                        logger.warning(f"未找到{period}周期数据: {stock_code}")
                        result[period] = []
                        continue
                    
                    # 转换为标准格式
                    period_data = []
                    for _, row in hist_data.iterrows():
                        period_data.append({
                            'date': row['日期'].strftime('%Y-%m-%d'),
                            'open': float(row['开盘']),
                            'high': float(row['最高']),
                            'low': float(row['最低']),
                            'close': float(row['收盘']),
                            'volume': self._safe_int_convert(row['成交量']),
                            'turnover': float(row['成交额']),
                            'period': period
                        })
                    
                    result[period] = period_data
                    logger.info(f"成功获取{period}周期数据: {len(period_data)}条")
                    
                except Exception as e:
                    logger.error(f"获取{period}周期数据失败: {e}")
                    result[period] = []
            
            return {
                'multi_period_data': result,
                'data_source': 'akshare',
                'message': f'成功获取多周期数据，包含{len([k for k, v in result.items() if v])}个有效周期'
            }
            
        except Exception as e:
            logger.error(f"获取多周期数据失败 {stock_code}: {e}")
            raise Exception(f"多周期数据获取失败: {str(e)}")
    
    def aggregate_data(self, daily_data: list, target_period: str) -> list:
        """数据聚合：日K -> 周K/月K/季K/年K"""
        try:
            if not daily_data:
                return []
            
            # 转换为DataFrame便于处理
            df = pd.DataFrame(daily_data)
            df['date'] = pd.to_datetime(df['date'])
            df = df.sort_values('date')
            
            if target_period == 'weekly':
                return self._aggregate_to_weekly(df)
            elif target_period == 'monthly':
                return self._aggregate_to_monthly(df)
            elif target_period == 'quarterly':
                return self._aggregate_to_quarterly(df)
            elif target_period == 'yearly':
                return self._aggregate_to_yearly(df)
            else:
                logger.warning(f"不支持的聚合周期: {target_period}")
                return []
                
        except Exception as e:
            logger.error(f"数据聚合失败: {e}")
            return []
    
    def _aggregate_to_weekly(self, df: pd.DataFrame) -> list:
        """聚合为周K数据"""
        try:
            # 按周分组
            df['week'] = df['date'].dt.to_period('W')
            weekly_data = []
            
            for week, group in df.groupby('week'):
                if len(group) == 0:
                    continue
                    
                weekly_data.append({
                    'date': week.start_time.strftime('%Y-%m-%d'),
                    'open': float(group.iloc[0]['open']),
                    'high': float(group['high'].max()),
                    'low': float(group['low'].min()),
                    'close': float(group.iloc[-1]['close']),
                    'volume': self._safe_int_convert(group['volume'].sum()),
                    'turnover': float(group['turnover'].sum()),
                    'period': 'weekly'
                })
            
            return weekly_data
            
        except Exception as e:
            logger.error(f"周K数据聚合失败: {e}")
            return []
    
    def _aggregate_to_monthly(self, df: pd.DataFrame) -> list:
        """聚合为月K数据"""
        try:
            # 按月分组
            df['month'] = df['date'].dt.to_period('M')
            monthly_data = []
            
            for month, group in df.groupby('month'):
                if len(group) == 0:
                    continue
                    
                monthly_data.append({
                    'date': month.start_time.strftime('%Y-%m-%d'),
                    'open': float(group.iloc[0]['open']),
                    'high': float(group['high'].max()),
                    'low': float(group['low'].min()),
                    'close': float(group.iloc[-1]['close']),
                    'volume': self._safe_int_convert(group['volume'].sum()),
                    'turnover': float(group['turnover'].sum()),
                    'period': 'monthly'
                })
            
            return monthly_data
            
        except Exception as e:
            logger.error(f"月K数据聚合失败: {e}")
            return []
    
    def _aggregate_to_quarterly(self, df: pd.DataFrame) -> list:
        """聚合为季K数据"""
        try:
            # 按季度分组
            df['quarter'] = df['date'].dt.to_period('Q')
            quarterly_data = []
            
            for quarter, group in df.groupby('quarter'):
                if len(group) == 0:
                    continue
                    
                quarterly_data.append({
                    'date': quarter.start_time.strftime('%Y-%m-%d'),
                    'open': float(group.iloc[0]['open']),
                    'high': float(group['high'].max()),
                    'low': float(group['low'].min()),
                    'close': float(group.iloc[-1]['close']),
                    'volume': self._safe_int_convert(group['volume'].sum()),
                    'turnover': float(group['turnover'].sum()),
                    'period': 'quarterly'
                })
            
            return quarterly_data
            
        except Exception as e:
            logger.error(f"季K数据聚合失败: {e}")
            return []
    
    def _aggregate_to_yearly(self, df: pd.DataFrame) -> list:
        """聚合为年K数据"""
        try:
            # 按年分组
            df['year'] = df['date'].dt.to_period('Y')
            yearly_data = []
            
            for year, group in df.groupby('year'):
                if len(group) == 0:
                    continue
                    
                yearly_data.append({
                    'date': year.start_time.strftime('%Y-%m-%d'),
                    'open': float(group.iloc[0]['open']),
                    'high': float(group['high'].max()),
                    'low': float(group['low'].min()),
                    'close': float(group.iloc[-1]['close']),
                    'volume': self._safe_int_convert(group['volume'].sum()),
                    'turnover': float(group['turnover'].sum()),
                    'period': 'yearly'
                })
            
            return yearly_data
            
        except Exception as e:
            logger.error(f"年K数据聚合失败: {e}")
            return []
    
    def validate_data_quality(self, data: list) -> Dict[str, Any]:
        """数据质量验证和清洗"""
        try:
            if not data:
                return {
                    'quality_score': 0.0,
                    'issues': ['数据为空'],
                    'cleaned_data': [],
                    'validation_summary': '无数据可验证'
                }
            
            issues = []
            cleaned_data = []
            
            for item in data:
                # 检查必要字段
                required_fields = ['date', 'open', 'high', 'low', 'close', 'volume']
                missing_fields = [field for field in required_fields if field not in item]
                
                if missing_fields:
                    issues.append(f"缺少字段: {missing_fields}")
                    continue
                
                # 检查数值有效性
                try:
                    open_price = float(item['open'])
                    high_price = float(item['high'])
                    low_price = float(item['low'])
                    close_price = float(item['close'])
                    volume = self._safe_int_convert(item['volume'])
                    
                    # 价格合理性检查
                    if high_price < low_price:
                        issues.append(f"最高价低于最低价: {item['date']}")
                        continue
                    
                    if not (low_price <= open_price <= high_price):
                        issues.append(f"开盘价超出范围: {item['date']}")
                        continue
                    
                    if not (low_price <= close_price <= high_price):
                        issues.append(f"收盘价超出范围: {item['date']}")
                        continue
                    
                    # 成交量检查
                    if volume < 0:
                        issues.append(f"成交量为负数: {item['date']}")
                        continue
                    
                    # 数据清洗
                    cleaned_item = {
                        'date': item['date'],
                        'open': open_price,
                        'high': high_price,
                        'low': low_price,
                        'close': close_price,
                        'volume': volume,
                        'turnover': float(item.get('turnover', 0)),
                        'period': item.get('period', 'daily')
                    }
                    
                    cleaned_data.append(cleaned_item)
                    
                except (ValueError, TypeError) as e:
                    issues.append(f"数据格式错误: {item['date']} - {str(e)}")
                    continue
            
            # 计算质量评分
            total_items = len(data)
            valid_items = len(cleaned_data)
            quality_score = valid_items / total_items if total_items > 0 else 0.0
            
            return {
                'quality_score': quality_score,
                'issues': issues,
                'cleaned_data': cleaned_data,
                'validation_summary': f'验证{total_items}条数据，有效{valid_items}条，质量评分{quality_score:.2f}'
            }
            
        except Exception as e:
            logger.error(f"数据质量验证失败: {e}")
            return {
                'quality_score': 0.0,
                'issues': [f'验证过程出错: {str(e)}'],
                'cleaned_data': [],
                'validation_summary': '验证失败'
            }
    
    def _find_notes_payable(self, data: pd.Series) -> float:
        """查找应付票据字段，支持多种字段名称，按优先级处理"""
        # 可能的应付票据字段名称，按优先级排序
        notes_payable_field_names = [
            '其中：应付票据',           # 最高优先级 - 单独的应付票据字段
            '应付票据及应付账款',       # 复合字段 - 包含应付票据和应付账款
            '应付票据',               # 标准名称
            'NOTE_ACCOUNTS_PAYABLE', # 英文名称
            '应付票据净额',           # 净额
            '应付票据合计',           # 合计
        ]
        
        # 遍历所有可能的字段名称，按优先级处理
        for field_name in notes_payable_field_names:
            if field_name in data:
                value = data[field_name]
                if pd.notna(value) and value != 0 and value != False:
                    parsed_value = self._parse_number(value)
                    logger.info(f"找到应付票据字段 '{field_name}': {value} -> {parsed_value}")
                    return parsed_value
                else:
                    logger.debug(f"字段 '{field_name}' 存在但值为空或0: {value}")
        
        # 如果没有找到明确的应付票据字段，尝试模糊匹配
        logger.debug("未找到明确的应付票据字段，尝试模糊匹配...")
        for field_name in data.index:
            if any(keyword in str(field_name) for keyword in ['应付', '票据', 'PAYABLE', 'NOTE']):
                value = data[field_name]
                if pd.notna(value) and value != 0 and value != False:
                    parsed_value = self._parse_number(value)
                    logger.info(f"模糊匹配找到应付票据相关字段 '{field_name}': {value} -> {parsed_value}")
                    return parsed_value
        
        logger.warning("未找到任何应付票据相关字段，设置为0")
        return 0.0
    
    def _aggregate_kline_data(self, stock_code: str, period: str, limit: int = 6000, start_date: Optional[str] = None, end_date: Optional[str] = None) -> List[Dict[str, Any]]:
        """聚合月K数据生成季K或年K数据"""
        try:
            logger.info(f"开始聚合K线数据: {stock_code}, 目标周期: {period}")
            
            # 获取月K数据作为基础数据（直接调用AkShare，避免递归）
            monthly_data = self._get_raw_kline_data(stock_code, "monthly", limit * 12, start_date, end_date)
            
            if not monthly_data:
                logger.warning(f"未获取到月K数据，无法聚合{period}数据")
                return []
            
            logger.info(f"获取到{len(monthly_data)}条月K数据，开始聚合为{period}数据")
            
            # 按时间排序
            monthly_data.sort(key=lambda x: x['trade_date'])
            
            aggregated_data = []
            current_group = []
            
            for data_point in monthly_data:
                try:
                    trade_date = datetime.strptime(data_point['trade_date'], '%Y-%m-%d')
                    
                    # 判断是否开始新的聚合周期
                    should_start_new_group = False
                    
                    if period == "quarterly":
                        # 季K：每个季度的第一个月
                        quarter = (trade_date.month - 1) // 3 + 1
                        should_start_new_group = (not current_group or 
                                                current_group[0]['year'] != trade_date.year or 
                                                current_group[0]['quarter'] != quarter)
                    elif period == "yearly":
                        # 年K：每年的第一个月
                        should_start_new_group = (not current_group or 
                                                current_group[0]['year'] != trade_date.year)
                    
                    if should_start_new_group and current_group:
                        # 聚合当前组的数据
                        aggregated_point = self._aggregate_group_data(current_group, period)
                        if aggregated_point:
                            aggregated_data.append(aggregated_point)
                        current_group = []
                    
                    # 添加年份和季度信息
                    data_point['year'] = trade_date.year
                    data_point['quarter'] = (trade_date.month - 1) // 3 + 1
                    data_point['month'] = trade_date.month
                    current_group.append(data_point)
                    
                except Exception as e:
                    logger.warning(f"处理数据点时出错: {e}")
                    continue
            
            # 处理最后一组数据
            if current_group:
                aggregated_point = self._aggregate_group_data(current_group, period)
                if aggregated_point:
                    aggregated_data.append(aggregated_point)
            
            # 限制数据量
            if len(aggregated_data) > limit:
                aggregated_data = aggregated_data[-limit:]
            
            logger.info(f"成功聚合{len(aggregated_data)}条{period}数据")
            return aggregated_data
            
        except Exception as e:
            logger.error(f"聚合K线数据失败 {stock_code}: {e}")
            raise Exception(f"无法聚合股票 {stock_code} 的{period}数据: {str(e)}")
    
    def _aggregate_group_data(self, group_data: List[Dict[str, Any]], period: str) -> Optional[Dict[str, Any]]:
        """聚合一组数据为一个K线点"""
        try:
            if not group_data:
                return None
            
            # 按时间排序
            group_data.sort(key=lambda x: x['trade_date'])
            
            # 获取开盘价（第一天的开盘价）
            open_price = group_data[0]['open_price']
            
            # 获取收盘价（最后一天的收盘价）
            close_price = group_data[-1]['close_price']
            
            # 获取最高价（整个期间的最高价）
            high_price = max(point['high_price'] for point in group_data)
            
            # 获取最低价（整个期间的最低价）
            low_price = min(point['low_price'] for point in group_data)
            
            # 聚合成交量
            total_volume = sum(point['volume'] for point in group_data)
            
            # 聚合成交额
            total_turnover = sum(point['turnover'] for point in group_data)
            
            # 计算涨跌幅
            if open_price > 0:
                change_percent = ((close_price - open_price) / open_price) * 100
                change_amount = close_price - open_price
            else:
                change_percent = 0
                change_amount = 0
            
            # 计算振幅
            if open_price > 0:
                amplitude = ((high_price - low_price) / open_price) * 100
            else:
                amplitude = 0
            
            # 确定交易日期
            if period == "quarterly":
                # 季K：使用季度的最后一天
                trade_date = group_data[-1]['trade_date']
            elif period == "yearly":
                # 年K：使用年份的最后一天
                trade_date = group_data[-1]['trade_date']
            else:
                trade_date = group_data[-1]['trade_date']
            
            return {
                'trade_date': trade_date,
                'open_price': open_price,
                'close_price': close_price,
                'high_price': high_price,
                'low_price': low_price,
                'volume': total_volume,
                'turnover': total_turnover,
                'amplitude': amplitude,
                'change_percent': change_percent,
                'change_amount': change_amount,
                'turnover_rate': 0  # 聚合数据暂不计算换手率
            }
            
        except Exception as e:
            logger.error(f"聚合组数据失败: {e}")
            return None
    
    def _convert_index_code_to_akshare_format(self, index_code: str) -> str:
        """
        将系统指数代码转换为AkShare API需要的格式
        
        Args:
            index_code: 系统指数代码 (如: 1A0001, 399001)
            
        Returns:
            str: AkShare API格式的指数代码 (如: sh000001, sz399001)
        """
        index_mapping = {
            '1A0001': 'sh000001',  # 上证指数
            '399001': 'sz399001',  # 深证成指
            '1B0300': 'sh000300',  # 沪深300
            '399006': 'sz399006'   # 创业板指
        }
        
        return index_mapping.get(index_code, index_code)

    async def get_market_index_data(self, index_code: str, start_date: str, end_date: str) -> List[Dict[str, Any]]:
        """
        获取指数数据
        
        Args:
            index_code: 指数代码 (如: 1A0001, 399001)
            start_date: 开始日期 (YYYY-MM-DD)
            end_date: 结束日期 (YYYY-MM-DD)
            
        Returns:
            List[Dict[str, Any]]: 指数数据列表
        """
        try:
            logger.info(f"获取指数数据: {index_code}, 时间区间: {start_date} 至 {end_date}")
            
            # 转换指数代码格式
            akshare_symbol = self._convert_index_code_to_akshare_format(index_code)
            logger.info(f"转换后的AkShare指数代码: {akshare_symbol}")
            
            # 使用AkShare获取指数数据
            hist_data = None
            try:
                logger.info(f"AkShare指数数据API参数: symbol={akshare_symbol} (原始代码: {index_code})")
                
                # 调用AkShare指数数据API (使用stock_zh_index_daily_tx，避免网络连接问题)
                hist_data = ak.stock_zh_index_daily_tx(symbol=akshare_symbol)
                
                if hist_data is None or hist_data.empty:
                    raise Exception(f"获取指数数据为空: {index_code}")
                
                logger.info(f"成功获取指数数据: {index_code}, 数据量: {len(hist_data)}")
                
                # 根据日期范围过滤数据
                if start_date and end_date:
                    # 转换日期格式进行过滤
                    hist_data['date_str'] = hist_data['date'].astype(str)
                    filtered_data = hist_data[
                        (hist_data['date_str'] >= start_date) & 
                        (hist_data['date_str'] <= end_date)
                    ]
                    if not filtered_data.empty:
                        hist_data = filtered_data
                        logger.info(f"日期过滤后数据量: {len(hist_data)}")
                    else:
                        logger.warning(f"日期范围内无数据: {start_date} 至 {end_date}")
                        return []
                
            except Exception as ak_error:
                logger.error(f"AkShare获取指数数据失败: {index_code}, 错误: {ak_error}")
                raise Exception(f"获取指数数据失败: {str(ak_error)}")
            
            # 数据预处理和格式化
            data_list = []
            for _, row in hist_data.iterrows():
                try:
                    # 处理日期格式
                    trade_date = row['date']
                    if hasattr(trade_date, 'strftime'):
                        trade_date_str = trade_date.strftime('%Y-%m-%d')
                    else:
                        trade_date_str = str(trade_date)
                    
                    # 处理字段名映射（stock_zh_index_daily_tx使用英文字段名）
                    data_item = {
                        'trade_date': trade_date_str,
                        'open_price': float(row['open']) if pd.notna(row['open']) else None,
                        'close_price': float(row['close']) if pd.notna(row['close']) else None,
                        'high_price': float(row['high']) if pd.notna(row['high']) else None,
                        'low_price': float(row['low']) if pd.notna(row['low']) else None,
                        'volume': self._safe_int_convert(row['amount']) if pd.notna(row['amount']) else None,  # stock_zh_index_daily_tx使用amount字段
                        'turnover': float(row['amount']) if pd.notna(row['amount']) else None  # stock_zh_index_daily_tx使用amount字段
                    }
                    data_list.append(data_item)
                    
                except Exception as row_error:
                    logger.warning(f"处理指数数据行失败: {index_code}, 错误: {row_error}")
                    continue
            
            logger.info(f"指数数据预处理完成: {index_code}, 有效数据: {len(data_list)}条")
            return data_list
            
        except Exception as e:
            logger.error(f"获取指数数据失败: {index_code}, 错误: {e}")
            raise Exception(f"获取指数数据失败: {str(e)}")
    
    def _get_raw_kline_data(self, stock_code: str, period: str = "daily", limit: int = 6000, start_date: Optional[str] = None, end_date: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取原始K线数据（不进行聚合处理）"""
        try:
            logger.info(f"获取原始K线数据: {stock_code}, 周期: {period}")
            
            # 直接调用AkShare
            hist_data = None
            try:
                # 尝试多种AkShare API调用方式
                apis_to_try = [
                    # 方式1：标准API（支持时间范围）
                    lambda: ak.stock_zh_a_hist(
                        symbol=stock_code, 
                        period=period, 
                        start_date=start_date.replace('-', '') if start_date else '19700101',
                        end_date=end_date.replace('-', '') if end_date else '20500101',
                        adjust="qfq"
                    ),
                    # 方式2：东方财富分钟数据API（支持时间范围）
                    lambda: ak.stock_zh_a_hist_min_em(
                        symbol=stock_code, 
                        period=period, 
                        start_date=start_date.replace('-', '') if start_date else '19700101',
                        end_date=end_date.replace('-', '') if end_date else '20500101',
                        adjust="qfq"
                    ),
                    # 方式3：腾讯API（支持时间范围）
                    lambda: ak.stock_zh_a_hist_tx(
                        symbol=stock_code, 
                        period=period,
                        start_date=start_date.replace('-', '') if start_date else '19700101',
                        end_date=end_date.replace('-', '') if end_date else '20500101',
                        adjust="qfq"
                    ),
                ]
                
                for i, api_call in enumerate(apis_to_try):
                    try:
                        logger.info(f"尝试API方式 {i+1}")
                        hist_data = api_call()
                        if not hist_data.empty:
                            logger.info(f"API方式 {i+1} 成功获取数据，数据量: {len(hist_data)}")
                            break
                        else:
                            logger.warning(f"API方式 {i+1} 返回空数据")
                    except Exception as api_error:
                        logger.warning(f"API方式 {i+1} 失败: {api_error}")
                        continue
                
                if hist_data is None or hist_data.empty:
                    raise Exception("所有API都返回空数据")
                    
            except Exception as ak_error:
                logger.error(f"所有AkShare API调用失败: {ak_error}")
                raise ak_error
            
            if hist_data.empty:
                logger.warning(f"未获取到K线数据: {stock_code}")
                return []
            
            # 限制数据量
            if limit < 5000 and len(hist_data) > limit:
                hist_data = hist_data.tail(limit)
                logger.info(f"数据量限制为 {limit} 条，实际获取 {len(hist_data)} 条")
            else:
                logger.info(f"获取所有可用数据，共 {len(hist_data)} 条")
            
            # 转换数据格式
            kline_data = []
            for _, row in hist_data.iterrows():
                # 处理日期格式
                trade_date = None
                for date_col in ['日期', 'date', 'Date', '交易日期']:
                    if date_col in row:
                        trade_date = row[date_col]
                        break
                
                if trade_date is None:
                    logger.warning(f"未找到日期列，跳过该行数据")
                    continue
                    
                if hasattr(trade_date, 'strftime'):
                    trade_date_str = trade_date.strftime('%Y-%m-%d')
                elif hasattr(trade_date, 'date'):
                    trade_date_str = trade_date.date().strftime('%Y-%m-%d')
                else:
                    trade_date_str = str(trade_date)
                
                # 尝试多种可能的列名
                def get_value(row, possible_names, default=0):
                    for name in possible_names:
                        if name in row:
                            return self._parse_number(row[name])
                    return default
                
                kline_data.append({
                    'trade_date': trade_date_str,
                    'open_price': get_value(row, ['开盘', 'open', 'Open', '开盘价'], 0),
                    'close_price': get_value(row, ['收盘', 'close', 'Close', '收盘价'], 0),
                    'high_price': get_value(row, ['最高', 'high', 'High', '最高价'], 0),
                    'low_price': get_value(row, ['最低', 'low', 'Low', '最低价'], 0),
                    'volume': get_value(row, ['成交量', 'volume', 'Volume'], 0),
                    'turnover': get_value(row, ['成交额', 'turnover', 'Turnover', '成交金额'], 0),
                    'amplitude': get_value(row, ['振幅', 'amplitude', 'Amplitude'], 0),
                    'change_percent': get_value(row, ['涨跌幅', 'change_percent', 'ChangePercent', '涨跌幅(%)'], 0),
                    'change_amount': get_value(row, ['涨跌额', 'change_amount', 'ChangeAmount'], 0),
                    'turnover_rate': get_value(row, ['换手率', 'turnover_rate', 'TurnoverRate', '换手率(%)'], 0)
                })
            
            # 根据时间区间过滤数据
            if start_date or end_date:
                filtered_kline_data = []
                start_datetime = None
                end_datetime = None
                
                # 解析开始日期
                if start_date:
                    try:
                        start_datetime = datetime.strptime(start_date, "%Y-%m-%d").date()
                    except ValueError:
                        logger.warning(f"开始日期格式错误: {start_date}，跳过时间过滤")
                        start_datetime = None
                
                # 解析结束日期
                if end_date:
                    try:
                        end_datetime = datetime.strptime(end_date, "%Y-%m-%d").date()
                    except ValueError:
                        logger.warning(f"结束日期格式错误: {end_date}，跳过时间过滤")
                        end_datetime = None
                
                # 过滤数据
                for data_point in kline_data:
                    try:
                        trade_date = datetime.strptime(data_point['trade_date'], '%Y-%m-%d').date()
                        
                        # 检查日期范围
                        if start_datetime and trade_date < start_datetime:
                            continue
                        if end_datetime and trade_date > end_datetime:
                            continue
                            
                        filtered_kline_data.append(data_point)
                        
                    except ValueError:
                        logger.warning(f"日期格式错误，跳过数据点: {data_point.get('trade_date', 'unknown')}")
                        continue
                
                kline_data = filtered_kline_data
                logger.info(f"时间过滤后剩余 {len(kline_data)} 条数据")
            
            return kline_data
            
        except Exception as e:
            logger.error(f"获取原始K线数据失败 {stock_code}: {e}")
            raise Exception(f"无法获取股票 {stock_code} 的原始K线数据: {str(e)}")
    
    def _verify_stock_code_in_dataframe(
        self, 
        df: pd.DataFrame, 
        expected_code: str, 
        api_name: str
    ) -> bool:
        """
        验证DataFrame中的股票代码是否与期望代码匹配
        
        Args:
            df: 从AkShare API返回的DataFrame
            expected_code: 期望的股票代码（如：600519）
            api_name: API名称，用于日志记录
            
        Returns:
            bool: 如果代码匹配返回True，否则返回False
        """
        try:
            # 可能的股票代码字段名
            possible_code_fields = [
                '股票代码', '代码', 'symbol', 'code', 
                'stock_code', '证券代码', 'Symbol', 'Code'
            ]
            
            # 标准化期望代码（移除可能的后缀）
            expected_code_normalized = expected_code.replace('.SH', '').replace('.SZ', '').strip()
            
            logger.info(f"[{api_name}] 开始验证股票代码，期望代码: {expected_code_normalized}")
            logger.info(f"[{api_name}] DataFrame列名: {list(df.columns)}")
            
            # 尝试找到股票代码字段
            found_code_field = None
            for field in possible_code_fields:
                if field in df.columns:
                    found_code_field = field
                    logger.info(f"[{api_name}] 找到股票代码字段: {field}")
                    break
            
            if not found_code_field:
                logger.warning(f"[{api_name}] 未找到股票代码字段，跳过验证")
                # 如果找不到股票代码字段，打印前几行数据供调试
                logger.info(f"[{api_name}] DataFrame前3行数据:\n{df.head(3).to_string()}")
                return True  # 无法验证时暂时允许通过
            
            # 获取第一行的股票代码
            if len(df) == 0:
                logger.warning(f"[{api_name}] DataFrame为空")
                return False
            
            actual_code = str(df.iloc[0][found_code_field]).strip()
            # 标准化实际代码（移除可能的后缀）
            actual_code_normalized = actual_code.replace('.SH', '').replace('.SZ', '').strip()
            
            logger.info(f"[{api_name}] API返回的股票代码: {actual_code} (标准化: {actual_code_normalized})")
            logger.info(f"[{api_name}] 期望的股票代码: {expected_code} (标准化: {expected_code_normalized})")
            
            # 比较代码
            if actual_code_normalized == expected_code_normalized:
                logger.info(f"[{api_name}] ✅ 股票代码验证通过")
                return True
            else:
                logger.error(f"[{api_name}] ❌ 股票代码不匹配！期望: {expected_code_normalized}, 实际: {actual_code_normalized}")
                return False
                
        except Exception as e:
            logger.error(f"[{api_name}] 股票代码验证失败: {e}")
            return False


# 创建单例实例
akshare_service = AkShareService()