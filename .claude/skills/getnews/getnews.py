#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
中国能建及其下属公司官网新闻爬虫
使用 Scrapling 绕过反爬虫保护，自动提取昨天和今天的新闻
保存到 Obsidian 笔记本
"""

import os
import re
import json
import subprocess
from datetime import datetime, timedelta
from pathlib import Path
from bs4 import BeautifulSoup
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
import time

# 配置日志
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 配置参数
OBSIDIAN_VAULT_PATH = "/Users/chenli/Library/Mobile Documents/iCloud~md~obsidian/Documents/iCloud笔记本"
NOTES_DIR = "日记"
CACHE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache")

# 创建缓存目录
os.makedirs(CACHE_DIR, exist_ok=True)

# 网站清单
WEBSITES = [
    {
        "name": "中国能建",
        "base_url": "https://www.ceec.net.cn",
        "list_pages": [
            "https://www.ceec.net.cn/col/col8237/index.html",  # 要闻
            "https://www.ceec.net.cn/col/col8238/index.html",  # 动态
        ],
        "strategy": "stealthy-fetch",  # 使用反爬虫模式
    },
    {
        "name": "中电工程",
        "base_url": "http://www.cpecc.ceec.net.cn",
        "list_pages": [
            "http://www.cpecc.ceec.net.cn/",  # 主页
        ],
        "strategy": "fetch",  # 使用动态加载
    },
    {
        "name": "东北院",
        "base_url": "http://www.nepdi.ceec.net.cn",
        "list_pages": [
            "http://www.nepdi.ceec.net.cn/",  # 主页
        ],
        "strategy": "get",  # 静态页面
    },
    {
        "name": "华东院",
        "base_url": "http://www.ecepdi.ceec.net.cn",
        "list_pages": [
            "http://www.ecepdi.ceec.net.cn/",  # 主页
        ],
        "strategy": "get",
    },
    {
        "name": "中南院",
        "base_url": "http://www.csepdi.ceec.net.cn",
        "list_pages": [
            "http://www.csepdi.ceec.net.cn/",  # 主页
        ],
        "strategy": "get",
    },
    {
        "name": "西北院",
        "base_url": "http://www.nwepdi.ceec.net.cn",
        "list_pages": [
            "http://www.nwepdi.ceec.net.cn/",  # 主页
        ],
        "strategy": "get",
    },
    {
        "name": "西南院",
        "base_url": "http://www.swepdi.ceec.net.cn",
        "list_pages": [
            "http://www.swepdi.ceec.net.cn/",  # 主页
        ],
        "strategy": "get",
    },
    {
        "name": "华北院",
        "base_url": "http://www.ncpe.ceec.net.cn",
        "list_pages": [
            "http://www.ncpe.ceec.net.cn/",  # 主页
        ],
        "strategy": "get",
    },
    {
        "name": "广东院",
        "base_url": "http://www.gedi.ceec.net.cn",
        "list_pages": [
            "http://www.gedi.ceec.net.cn/",  # 主页
        ],
        "strategy": "get",
    },
    {
        "name": "国际公司",
        "base_url": "http://www.cpeic.ceec.net.cn",
        "list_pages": [
            "http://www.cpeic.ceec.net.cn/",  # 主页
        ],
        "strategy": "get",
    },
    {
        "name": "山西院",
        "base_url": "http://www.sepec.ceec.net.cn",
        "list_pages": [
            "http://www.sepec.ceec.net.cn/",  # 主页
        ],
        "strategy": "get",
    },
    {
        "name": "江苏院",
        "base_url": "http://www.jspdi.ceec.net.cn",
        "list_pages": [
            "http://www.jspdi.ceec.net.cn/",  # 主页
        ],
        "strategy": "get",
    },
    {
        "name": "浙江院",
        "base_url": "http://www.zepdi.ceec.net.cn",
        "list_pages": [
            "http://www.zepdi.ceec.net.cn/",  # 主页
        ],
        "strategy": "get",
    },
    {
        "name": "安徽院",
        "base_url": "http://www.ahedi.ceec.net.cn",
        "list_pages": [
            "http://www.ahedi.ceec.net.cn/",  # 主页
        ],
        "strategy": "get",
    },
    {
        "name": "湖南院",
        "base_url": "http://www.hepdi.ceec.net.cn",
        "list_pages": [
            "http://www.hepdi.ceec.net.cn/",  # 主页
        ],
        "strategy": "get",
    },
]


def run_scrapling(url, output_file, strategy="get"):
    """
    使用 Scrapling 爬取网页
    
    Args:
        url: 要爬取的URL
        output_file: 输出文件路径
        strategy: 爬取策略 (get/fetch/stealthy-fetch)
    
    Returns:
        str: 页面HTML内容，失败返回None
    """
    logger.debug(f"使用 Scrapling {strategy} 爬取: {url}")
    
    # 确保输出目录存在
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    
    # 构建 Scrapling 命令
    if strategy == "get":
        cmd = ["scrapling", "extract", "get", url, output_file]
    elif strategy == "fetch":
        cmd = ["scrapling", "extract", "fetch", url, output_file]
    elif strategy == "stealthy-fetch":
        # 启用 Cloudflare 挑战解决
        cmd = [
            "scrapling", "extract", "stealthy-fetch",
            "--solve-cloudflare",
            "--headless",
            "--network-idle",
            url, output_file
        ]
    else:
        logger.error(f"未知的策略: {strategy}")
        return None
    
    try:
        start_time = time.time()
        logger.debug(f"开始爬取: {url} (策略: {strategy})")

        # 执行 Scrapling 命令
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30  # 降低到30秒超时
        )

        elapsed_time = time.time() - start_time

        if result.returncode == 0:
            # 读取输出文件
            if os.path.exists(output_file):
                with open(output_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                logger.info(f"✓ 爬取成功: {url} (耗时: {elapsed_time:.1f}s, 内容: {len(content)} 字符)")
                return content
            else:
                logger.error(f"输出文件不存在: {output_file}")
                return None
        else:
            logger.error(f"Scrapling 失败: {result.stderr}")
            return None

    except subprocess.TimeoutExpired:
        logger.warning(f"⏱️ 爬取超时(30s): {url}")
        return None
    except Exception as e:
        logger.error(f"爬取异常: {e}")
        return None


def extract_date_from_url(url):
    """
    从URL中提取日期

    Args:
        url: 包含日期的URL

    Returns:
        datetime: 提取的日期，失败返回None
    """
    # 尝试多种URL日期格式
    url_patterns = [
        r'/(\d{4})/(\d{1,2})/(\d{1,2})/',  # /2026/3/20/
        r'/(\d{4})-(\d{1,2})-(\d{1,2})/',  # /2026-3-20/
        r'(\d{4})/(\d{1,2})/(\d{1,2})',  # 2026/3/20
        r'(\d{4})-(\d{1,2})-(\d{1,2})',  # 2026-3-20
    ]

    for pattern in url_patterns:
        match = re.search(pattern, url)
        if match:
            try:
                year, month, day = map(int, match.groups())
                return datetime(year, month, day)
            except:
                continue

    return None


def extract_date_from_text(text):
    """
    从文本中提取日期

    Args:
        text: 包含日期的文本

    Returns:
        datetime: 提取的日期，失败返回None
    """
    # 尝试多种日期格式
    date_patterns = [
        r'(\d{4})-(\d{1,2})-(\d{1,2})',  # 2025-03-20
        r'(\d{4})年(\d{1,2})月(\d{1,2})日',  # 2025年03月20日
        r'(\d{1,2})-(\d{1,2})-(\d{4})',  # 03-20-2025
        r'(\d{1,2})/(\d{1,2})/(\d{4})',  # 03/20/2025
        r'(\d{1,2})月(\d{1,2})日',  # 03月20日 (假设当年)
    ]

    for pattern in date_patterns:
        match = re.search(pattern, text)
        if match:
            try:
                if pattern == date_patterns[4]:  # 月日格式
                    month = int(match.group(1))
                    day = int(match.group(2))
                    year = datetime.now().year
                    return datetime(year, month, day)
                else:
                    groups = match.groups()
                    if len(groups) == 3:
                        year, month, day = map(int, groups)
                        return datetime(year, month, day)
            except:
                continue

    return None


def is_target_date(text_or_url, yesterday, today):
    """
    检查文本或URL中的日期是否是目标日期（昨天或今天）

    Args:
        text_or_url: 文本或URL字符串
        yesterday: 昨天的日期对象
        today: 今天的日期对象

    Returns:
        bool: 是否是目标日期
    """
    if not text_or_url:
        return False

    # 先尝试从文本中提取日期
    date_obj = extract_date_from_text(text_or_url)
    if date_obj:
        date_only = date_obj.date()
        return date_only == yesterday.date() or date_only == today.date()

    # 再尝试从URL中提取日期
    date_obj = extract_date_from_url(text_or_url)
    if date_obj:
        date_only = date_obj.date()
        return date_only == yesterday.date() or date_only == today.date()

    # 尝试直接比较字符串（宽松匹配）
    today_str = today.strftime('%Y-%m-%d')
    yesterday_str = yesterday.strftime('%Y-%m-%d')
    today_str_alt = today.strftime('%Y/%m/%d')
    yesterday_str_alt = yesterday.strftime('%Y/%m/%d')

    if (today_str in text_or_url or yesterday_str in text_or_url or
        today_str_alt in text_or_url or yesterday_str_alt in text_or_url):
        return True

    return False


def extract_news_from_list_page(html, base_url, yesterday, today):
    """
    从列表页提取新闻链接和日期
    
    Args:
        html: 列表页HTML
        base_url: 网站基础URL
        yesterday: 昨天的日期
        today: 今天的日期
    
    Returns:
        list: 新闻列表，每项包含 url, title, date
    """
    news_list = []
    
    if not html:
        return news_list
    
    soup = BeautifulSoup(html, 'html.parser')
    
    # 尝试多种新闻列表选择器
    selectors = [
        'a[href*="/art/"]',  # 常见的文章路径
        'a[href*="art"]',    # 文章链接
        'a[href*="detail"]', # 详情页
        'a[href*="view"]',   # 查看页
        'a[href*="content"]', # 内容页
        'li a',              # 列表项链接
        'tr a',              # 表格行链接
        '.news-item a',      # 新闻项
        '.news-list a',      # 新闻列表
        'div[class*="news"] a',  # 包含news的div中的链接
    ]
    
    for selector in selectors:
        links = soup.select(selector)
        if links:
            logger.debug(f"找到 {len(links)} 个链接（选择器: {selector}）")
            break
    else:
        logger.warning("未找到任何新闻链接")
        return news_list
    
    for link in links:
        try:
            href = link.get('href')
            title = link.get_text(strip=True)
            
            if not href or not title:
                continue
            
            # 处理相对URL
            if href.startswith('/'):
                url = base_url + href
            elif not href.startswith('http'):
                url = base_url + '/' + href
            else:
                url = href
            
            # 过滤掉非新闻链接
            skip_patterns = ['#', 'javascript:', 'mailto:', 'tel:', 'index.html', '.css', '.js', '.png', '.jpg', '.gif']
            if any(pattern in href.lower() for pattern in skip_patterns):
                continue
            
            # 检查标题或URL中是否包含今天或昨天的日期
            if is_target_date(title, yesterday, today) or is_target_date(href, yesterday, today) or is_target_date(url, yesterday, today):
                # 尝试从URL中提取日期
                date_from_url = extract_date_from_url(url)
                date_str = date_from_url.strftime('%Y-%m-%d') if date_from_url else None

                news_list.append({
                    'url': url,
                    'title': title,
                    'date': date_str  # 优先使用URL中的日期
                })
                
        except Exception as e:
            logger.debug(f"处理链接失败: {e}")
            continue
    
    logger.info(f"从列表页提取到 {len(news_list)} 条可能的新闻")
    if news_list:
        logger.debug(f"新闻列表: {news_list[:3]}")  # 只打印前3条作为示例
    return news_list


def crawl_url_concurrent(url_list, strategy, max_workers=3):
    """
    并发爬取多个URL

    Args:
        url_list: URL列表（包含 'url' 和 'cache_file' 的字典）
        strategy: Scrapling策略（fast/stealthy）
        max_workers: 最大并发数

    Returns:
        dict: {url: html_content}
    """
    results = {}

    def crawl_single(item):
        url = item['url']
        cache_file = item['cache_file']
        html = run_scrapling(url, cache_file, strategy)
        return url, html

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        # 提交所有任务
        future_to_url = {
            executor.submit(crawl_single, item): item['url']
            for item in url_list
        }

        # 等待任务完成并收集结果
        for future in as_completed(future_to_url):
            url = future_to_url[future]
            try:
                result_url, html = future.result()
                if html:
                    results[result_url] = html
            except Exception as e:
                logger.error(f"并发爬取异常 {url}: {e}")

    return results


def extract_news_detail(html):
    """
    从新闻详情页提取内容
    
    Args:
        html: 新闻详情页HTML
    
    Returns:
        dict: 包含 title, content, date, summary
    """
    if not html:
        return None
    
    soup = BeautifulSoup(html, 'html.parser')
    
    # 提取标题
    title_selectors = [
        'h1',
        '.title',
        '#title',
        'h2',
        '.article-title',
    ]
    
    title = ""
    for selector in title_selectors:
        element = soup.select_one(selector)
        if element:
            title = element.get_text(strip=True)
            break
    
    # 提取内容
    content_selectors = [
        '.content',
        '#content',
        '.article-content',
        '.detail-content',
        'article',
        '.main-content',
    ]
    
    content = ""
    for selector in content_selectors:
        element = soup.select_one(selector)
        if element:
            # 移除script和style标签
            for script in element(["script", "style"]):
                script.decompose()
            content = element.get_text(separator='\n', strip=True)
            break
    
    if not content:
        # 如果没有找到内容区域，尝试提取整个body的文本
        body = soup.find('body')
        if body:
            for script in body(["script", "style", "nav", "footer", "header"]):
                script.decompose()
            content = body.get_text(separator='\n', strip=True)
    
    # 提取日期
    date = None
    date_patterns = [
        r'\d{4}-\d{1,2}-\d{1,2}',
        r'\d{4}年\d{1,2}月\d{1,2}日',
    ]
    
    date_text = html  # 从原始HTML中查找日期
    for pattern in date_patterns:
        match = re.search(pattern, date_text)
        if match:
            date_obj = extract_date_from_text(match.group())
            if date_obj:
                date = date_obj.strftime('%Y-%m-%d')
                break
    
    # 生成摘要（约150字）
    if content:
        # 清理无关信息
        lines_to_remove = ['来源：', '发布时间：', '作者：', '分享：', '分享到微信', '用微信"扫一扫"',
                            '点击右上角', '即可将网页分享', '扫一扫二维码']
        cleaned_lines = []
        for line in content.split('\n'):
            # 移除包含无关信息的行
            if not any(removal in line for removal in lines_to_remove):
                # 移除过短的行（可能是噪音）
                if len(line.strip()) > 10:
                    cleaned_lines.append(line.strip())
        cleaned_content = '\n'.join(cleaned_lines)

        # 提取前300个字符作为摘要
        summary = cleaned_content[:300]
        # 在句子边界截断
        if len(cleaned_content) > 300:
            last_period = max(summary.rfind('。'), summary.rfind('！'), summary.rfind('？'))
            if last_period > 0:
                summary = summary[:last_period+1]
    else:
        summary = title
    
    return {
        'title': title,
        'content': content,
        'date': date,
        'summary': summary
    }


def save_to_obsidian(news_items):
    """
    保存新闻到 Obsidian 笔记本
    
    Args:
        news_items: 新闻列表
    """
    if not news_items:
        logger.info("没有新闻需要保存")
        return
    
    # 确保日记目录存在
    notes_dir = os.path.join(OBSIDIAN_VAULT_PATH, NOTES_DIR)
    os.makedirs(notes_dir, exist_ok=True)
    
    # 生成文件名（使用今天的日期）
    today = datetime.now()
    filename = f"{today.strftime('%Y-%m-%d')}.md"
    filepath = os.path.join(notes_dir, filename)
    
    # 构建Markdown内容
    md_content = f"""# {today.strftime('%Y年%m月%d日')} 中国能建新闻

## 📰 新闻汇总

"""
    
    # 按公司分组
    news_by_company = {}
    for item in news_items:
        company = item['company']
        if company not in news_by_company:
            news_by_company[company] = []
        news_by_company[company].append(item)
    
    # 写入每个公司的新闻
    for company, items in news_by_company.items():
        md_content += f"\n### {company}\n\n"
        for i, item in enumerate(items, 1):
            md_content += f"#### {i}. {item['title']}\n\n"
            if item['date']:
                md_content += f"**日期：** {item['date']}\n\n"
            md_content += f"**摘要：** {item['summary']}\n\n"
            md_content += f"**链接：** [{item['url']}]({item['url']})\n\n"
            # 不再显示内容预览，避免太长
            md_content += "---\n\n"
    
    # 写入文件
    try:
        # 如果文件已存在，先读取现有内容并合并
        if os.path.exists(filepath):
            with open(filepath, 'r', encoding='utf-8') as f:
                existing_content = f.read()
            
            # 在文件末尾追加新内容（避免重复）
            if f"中国能建新闻" in existing_content:
                logger.info(f"文件已存在，追加内容到 {filepath}")
                # 移除文件末尾的 ---
                if existing_content.strip().endswith('---'):
                    existing_content = existing_content[:-3].rstrip()
                md_content = existing_content + "\n\n" + md_content.split('## 📰 新闻汇总\n\n', 1)[1]
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(md_content)
        
        logger.info(f"成功保存 {len(news_items)} 条新闻到 {filepath}")
        
    except Exception as e:
        logger.error(f"保存文件失败: {e}")


def main():
    """主函数"""
    logger.info("="*60)
    logger.info("开始爬取中国能建及其下属公司新闻")
    logger.info("="*60)

    # 计算昨天和今天的日期
    today = datetime.now()
    yesterday = today - timedelta(days=1)

    logger.info(f"目标日期：{yesterday.strftime('%Y-%m-%d')} 和 {today.strftime('%Y-%m-%d')}")

    all_news = []

    # 第一步：爬取所有列表页，收集新闻链接
    logger.info(f"\n{'='*60}")
    logger.info("第一步：爬取所有列表页")
    logger.info(f"{'='*60}")

    all_news_links = []  # 存储 (news_info, strategy) 元组

    for website in WEBSITES:
        name = website['name']
        base_url = website['base_url']
        list_pages = website['list_pages']
        strategy = website['strategy']

        logger.info(f"\n📋 爬取网站: {name}")
        logger.info(f"   基础URL: {base_url} | 策略: {strategy}")

        for page_url in list_pages:
            logger.info(f"   爬取列表页: {page_url}")

            # 生成缓存文件路径
            cache_key = re.sub(r'[^\w-]', '_', page_url)
            cache_file = os.path.join(CACHE_DIR, f"{cache_key}.html")

            # 使用 Scrapling 爬取页面
            html = run_scrapling(page_url, cache_file, strategy)

            if not html:
                logger.warning(f"   ⚠️ 爬取失败: {page_url}")
                continue

            # 从列表页提取新闻链接
            news_links = extract_news_from_list_page(html, base_url, yesterday, today)

            logger.info(f"   ✓ 找到 {len(news_links)} 条潜在新闻")

            # 收集新闻链接
            for news in news_links:
                news['company'] = name  # 添加公司名称
                all_news_links.append((news, strategy))

    logger.info(f"\n✓ 第一步完成，共收集 {len(all_news_links)} 条新闻链接")

    # 第二步：并发爬取所有新闻详情页
    logger.info(f"\n{'='*60}")
    logger.info("第二步：并发爬取新闻详情页")
    logger.info(f"{'='*60}")

    # 准备并发爬取的任务
    crawl_tasks = []
    for idx, (news, strategy) in enumerate(all_news_links, 1):
        detail_cache_key = re.sub(r'[^\w-]', '_', news['url'])
        detail_cache_file = os.path.join(CACHE_DIR, f"{detail_cache_key}.html")

        crawl_tasks.append({
            'url': news['url'],
            'cache_file': detail_cache_file
        })

    logger.info(f"准备并发爬取 {len(crawl_tasks)} 个详情页...")

    # 按策略分组并发爬取
    strategy_groups = {}
    for (news, strategy) in all_news_links:
        if strategy not in strategy_groups:
            strategy_groups[strategy] = []
        detail_cache_key = re.sub(r'[^\w-]', '_', news['url'])
        detail_cache_file = os.path.join(CACHE_DIR, f"{detail_cache_key}.html")
        strategy_groups[strategy].append({
            'url': news['url'],
            'cache_file': detail_cache_file,
            'info': news
        })

    html_results = {}  # {url: html_content}

    for strategy, tasks in strategy_groups.items():
        logger.info(f"\n🚀 并发爬取 [{strategy} 策略] {len(tasks)} 个页面...")
        crawl_results = crawl_url_concurrent(tasks, strategy, max_workers=3)
        html_results.update(crawl_results)

    logger.info(f"\n✓ 第二步完成，成功获取 {len(html_results)} 个页面内容")

    # 第三步：提取所有新闻详情
    logger.info(f"\n{'='*60}")
    logger.info("第三步：提取新闻详情")
    logger.info(f"{'='*60}")

    for news, strategy in all_news_links:
        detail_html = html_results.get(news['url'])

        if detail_html:
            # 提取新闻详情
            news_detail = extract_news_detail(detail_html)

            if news_detail:
                # 使用列表页的日期（更准确）
                news_date = news['date'] or news_detail['date']

                all_news.append({
                    'company': news.get('company'),
                    'url': news['url'],
                    'title': news_detail['title'] or news['title'],
                    'date': news_date,
                    'summary': news_detail['summary'],
                    'content': news_detail['content']
                })

                logger.info(f"✓ 成功提取: {news_detail['title'][:50]}... (日期: {news_date})")
            else:
                # 如果详情页提取失败，至少保存列表页的信息
                all_news.append({
                    'company': news.get('company'),
                    'url': news['url'],
                    'title': news['title'],
                    'date': news['date'],
                    'summary': f"[无详情] {news['title']}",
                    'content': None
                })
                logger.info(f"✓ 保存列表页信息: {news['title'][:50]}...")
        else:
            logger.warning(f"✗ 详情页获取失败: {news['url']}")

    # 输出统计
    logger.info(f"\n{'='*60}")
    logger.info("爬取完成")
    logger.info(f"{'='*60}")
    logger.info(f"总共提取到 {len(all_news)} 条新闻")

    # 去重：基于标题去重
    seen_titles = {}
    unique_news = []
    for news in all_news:
        title = news['title']
        # 如果标题已经出现过，保留第一次出现的
        if title not in seen_titles:
            seen_titles[title] = True
            unique_news.append(news)
        else:
            logger.debug(f"去重：跳过重复新闻 [{news['company']}] {title}")

    if unique_news:
        logger.info(f"\n📰 新闻列表（去重后）：")
        for i, news in enumerate(unique_news, 1):
            logger.info(f"{i}. [{news['company']}] {news['title']}")
            if news['date']:
                logger.info(f"   日期: {news['date']}")

    logger.info(f"\n✓ 去重后剩余 {len(unique_news)} 条新闻")

    # 保存到 Obsidian
    save_to_obsidian(unique_news)
    
    logger.info("\n✓ 所有任务完成！")


if __name__ == "__main__":
    main()
