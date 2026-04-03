"""
新闻数据获取服务
==================

通过 AkShare 获取真实财经新闻数据

功能：
1. 东方财富个股新闻
2. 新浪财经个股新闻
3. 数据清洗和去重
4. 时间范围过滤

作者: 股票分析大师团队
版本: v1.0
创建时间: 2026-03-28
"""

import logging
import asyncio
import hashlib
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import pandas as pd

logger = logging.getLogger(__name__)


class NewsFetcherService:
    """新闻数据获取服务"""

    def __init__(self):
        """初始化服务"""
        self._cache = {}
        self._cache_ttl = 3600  # 1小时缓存
        logger.info("新闻获取服务初始化完成")

    async def fetch_stock_news(
        self,
        stock_code: str,
        days: int = 7,
        sources: List[str] = None
    ) -> List[Dict]:
        """
        获取股票相关新闻

        Args:
            stock_code: 股票代码 (如 "000001" 或 "600000")
            days: 获取最近几天的新闻
            sources: 数据源列表 ["em"=东方财富, "sina"=新浪]

        Returns:
            标准化的新闻列表
        """
        if sources is None:
            sources = ["em"]  # 默认只使用东方财富，数据更全

        all_news = []

        # 确保股票代码格式正确
        pure_code = self._normalize_stock_code(stock_code)

        for source in sources:
            try:
                if source == "em":
                    news = await self._fetch_em_news(pure_code)
                elif source == "sina":
                    news = await self._fetch_sina_news(pure_code)
                else:
                    logger.warning(f"未知的数据源: {source}")
                    continue

                all_news.extend(news)
                logger.info(f"从 {source} 获取到 {len(news)} 条新闻")

            except Exception as e:
                logger.error(f"从 {source} 获取新闻失败: {e}")
                continue

        # 去重
        unique_news = self._deduplicate_news(all_news)
        logger.info(f"去重后剩余 {len(unique_news)} 条新闻")

        # 过滤时间范围
        cutoff_date = datetime.now() - timedelta(days=days)
        filtered_news = [
            n for n in unique_news
            if n.get('publish_time') and n['publish_time'] >= cutoff_date
        ]
        logger.info(f"时间过滤后剩余 {len(filtered_news)} 条新闻")

        return filtered_news

    async def fetch_market_news(self, days: int = 7) -> List[Dict]:
        """
        获取市场整体新闻

        Args:
            days: 获取最近几天的新闻

        Returns:
            新闻列表
        """
        try:
            # 使用东方财富市场新闻
            news = await self._fetch_em_market_news()

            # 过滤时间范围
            cutoff_date = datetime.now() - timedelta(days=days)
            filtered_news = [
                n for n in news
                if n.get('publish_time') and n['publish_time'] >= cutoff_date
            ]

            return filtered_news

        except Exception as e:
            logger.error(f"获取市场新闻失败: {e}")
            return []

    async def _fetch_em_news(self, stock_code: str) -> List[Dict]:
        """获取东方财富个股新闻"""
        try:
            import akshare as ak

            # AkShare 同步调用，需要在事件循环中执行
            df = await asyncio.to_thread(ak.stock_news_em, symbol=stock_code)

            if df is None or df.empty:
                return []

            return self._parse_em_news_df(df)

        except Exception as e:
            logger.error(f"东方财富新闻获取失败: {e}")
            return []

    async def _fetch_em_market_news(self) -> List[Dict]:
        """获取东方财富市场新闻"""
        try:
            import akshare as ak

            # 获取财经新闻
            df = await asyncio.to_thread(ak.stock_news_em)

            if df is None or df.empty:
                return []

            return self._parse_em_news_df(df)

        except Exception as e:
            logger.error(f"东方财富市场新闻获取失败: {e}")
            return []

    async def _fetch_sina_news(self, stock_code: str) -> List[Dict]:
        """获取新浪财经个股新闻"""
        try:
            import akshare as ak

            df = await asyncio.to_thread(ak.stock_news_sh, symbol=stock_code)

            if df is None or df.empty:
                return []

            return self._parse_sina_news_df(df)

        except Exception as e:
            logger.error(f"新浪新闻获取失败: {e}")
            return []

    def _parse_em_news_df(self, df: pd.DataFrame) -> List[Dict]:
        """解析东方财富新闻 DataFrame"""
        if df.empty:
            return []

        news_list = []

        # 东方财富新闻可能的列名
        for _, row in df.iterrows():
            try:
                # 尝试不同的列名组合
                title = (
                    row.get('新闻标题') or
                    row.get('标题') or
                    row.get('title') or
                    row.get('新闻') or
                    ''
                )

                content = (
                    row.get('新闻内容') or
                    row.get('内容') or
                    row.get('content') or
                    row.get('摘要') or
                    ''
                )

                url = (
                    row.get('新闻链接') or
                    row.get('链接') or
                    row.get('url') or
                    row.get('href') or
                    ''
                )

                date_str = (
                    row.get('发布时间') or
                    row.get('时间') or
                    row.get('date') or
                    row.get('publish_time') or
                    ''
                )

                publish_time = self._parse_date(date_str)

                news = {
                    'title': str(title).strip(),
                    'content': str(content).strip() if content else str(title).strip(),
                    'url': str(url).strip(),
                    'source': 'eastmoney',
                    'publish_time': publish_time,
                    'source_id': self._generate_id(url or title)
                }

                # 过滤无效数据
                if news['title'] and len(news['title']) > 5:
                    news_list.append(news)

            except Exception as e:
                logger.warning(f"解析新闻行失败: {e}")
                continue

        return news_list

    def _parse_sina_news_df(self, df: pd.DataFrame) -> List[Dict]:
        """解析新浪财经新闻 DataFrame"""
        if df.empty:
            return []

        news_list = []

        for _, row in df.iterrows():
            try:
                title = (
                    row.get('标题') or
                    row.get('title') or
                    row.get('新闻标题') or
                    ''
                )

                content = (
                    row.get('内容') or
                    row.get('content') or
                    row.get('新闻内容') or
                    ''
                )

                url = (
                    row.get('链接') or
                    row.get('url') or
                    row.get('新闻链接') or
                    ''
                )

                date_str = (
                    row.get('时间') or
                    row.get('发布时间') or
                    row.get('date') or
                    ''
                )

                publish_time = self._parse_date(date_str)

                news = {
                    'title': str(title).strip(),
                    'content': str(content).strip() if content else str(title).strip(),
                    'url': str(url).strip(),
                    'source': 'sina',
                    'publish_time': publish_time,
                    'source_id': self._generate_id(url or title)
                }

                if news['title'] and len(news['title']) > 5:
                    news_list.append(news)

            except Exception as e:
                logger.warning(f"解析新浪新闻行失败: {e}")
                continue

        return news_list

    def _normalize_stock_code(self, stock_code: str) -> str:
        """标准化股票代码"""
        if not stock_code:
            return ""

        # 移除可能的前缀
        code = stock_code.upper().replace('SH', '').replace('SZ', '').replace('BJ', '')

        # 确保是6位数字
        if code.isdigit() and len(code) == 6:
            return code

        # 补齐6位
        if code.isdigit() and len(code) < 6:
            return code.zfill(6)

        return stock_code

    def _parse_date(self, date_str: str) -> datetime:
        """解析日期字符串"""
        if not date_str:
            return datetime.now()

        date_str = str(date_str).strip()

        # 尝试多种日期格式
        formats = [
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d %H:%M",
            "%Y-%m-%d",
            "%Y/%m/%d %H:%M:%S",
            "%Y/%m/%d %H:%M",
            "%Y/%m/%d",
            "%m-%d %H:%M",  # 如 "03-28 10:30"
            "%m月%d日 %H:%M",  # 如 "3月28日 10:30"
        ]

        for fmt in formats:
            try:
                parsed = datetime.strptime(date_str, fmt)
                # 处理没有年份的情况
                if parsed.year == 1900:
                    parsed = parsed.replace(year=datetime.now().year)
                return parsed
            except ValueError:
                continue

        # 尝试解析相对时间（如"2小时前"）
        if "小时前" in date_str:
            try:
                hours = int(''.join(filter(str.isdigit, date_str)))
                return datetime.now() - timedelta(hours=hours)
            except:
                pass

        if "分钟前" in date_str:
            try:
                minutes = int(''.join(filter(str.isdigit, date_str)))
                return datetime.now() - timedelta(minutes=minutes)
            except:
                pass

        if "天前" in date_str:
            try:
                days = int(''.join(filter(str.isdigit, date_str)))
                return datetime.now() - timedelta(days=days)
            except:
                pass

        # 默认返回当前时间
        logger.warning(f"无法解析日期: {date_str}")
        return datetime.now()

    def _generate_id(self, text: str) -> str:
        """根据文本生成唯一ID"""
        if not text:
            return ""
        return hashlib.md5(text.encode('utf-8')).hexdigest()

    def _deduplicate_news(self, news_list: List[Dict]) -> List[Dict]:
        """基于 URL 和标题去重"""
        seen = set()
        unique = []

        for news in news_list:
            # 使用 URL 或标题的 hash 作为唯一标识
            identifier = news.get('source_id') or self._generate_id(news.get('url') or news.get('title', ''))

            if identifier and identifier not in seen:
                seen.add(identifier)
                unique.append(news)
            elif not identifier:
                # 没有标识符的新闻也保留
                unique.append(news)

        return unique

    async def search_news_by_keyword(
        self,
        keyword: str,
        days: int = 7,
        limit: int = 50
    ) -> List[Dict]:
        """
        根据关键词搜索新闻

        Args:
            keyword: 搜索关键词
            days: 时间范围
            limit: 返回数量限制

        Returns:
            新闻列表
        """
        try:
            import akshare as ak

            # 获取新闻数据
            df = await asyncio.to_thread(ak.stock_news_em)

            if df is None or df.empty:
                return []

            news_list = self._parse_em_news_df(df)

            # 关键词过滤
            keyword_lower = keyword.lower()
            filtered = [
                n for n in news_list
                if keyword_lower in n.get('title', '').lower() or
                   keyword_lower in n.get('content', '').lower()
            ]

            # 时间过滤
            cutoff_date = datetime.now() - timedelta(days=days)
            filtered = [
                n for n in filtered
                if n.get('publish_time') and n['publish_time'] >= cutoff_date
            ]

            # 限制数量
            return filtered[:limit]

        except Exception as e:
            logger.error(f"关键词搜索失败: {e}")
            return []


# 全局实例
news_fetcher_service = NewsFetcherService()
