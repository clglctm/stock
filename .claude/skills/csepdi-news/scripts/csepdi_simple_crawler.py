#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
中南电力设计院新闻爬虫脚本（简化版）
使用 requests + beautifulsoup4，不需要 Playwright
"""

import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
import time
import re
import sys
from typing import List, Dict

# 认证信息
AUTH_CREDENTIALS = {
    'username': '1945',
    'password': 'Clglctm011235',
}

# 目标网站配置
TARGET_SITE = {
    "name": "中南电力设计院",
    "url": "http://10.64.133.221",
}

# 常见的新闻页面关键词
NEWS_KEYWORDS = ['新闻', '资讯', '动态', '要闻', '公告', '通知', '座谈', '会议']


def parse_date(text: str, year: int = None):
    """
    解析日期字符串，支持多种格式
    """
    # 首先尝试匹配带年份的格式
    patterns = [
        r'(\d{4})-(\d{1,2})-(\d{1,2})',
        r'(\d{4})年(\d{1,2})月(\d{1,2})日',
        r'(\d{4})/(\d{1,2})/(\d{1,2})',
        r'(\d{4})\.(\d{1,2})\.(\d{1,2})',
        r'(\d{4})(\d{1,2})(\d{1,2})',
    ]

    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            try:
                y, m, d = map(int, match.groups())
                return datetime(y, m, d)
            except ValueError:
                continue

    # 尝试匹配只有月日的格式（如03.11、3.11）
    month_day_pattern = r'(\d{1,2})\.(\d{1,2})'
    match = re.search(month_day_pattern, text)
    if match and year:
        try:
            month, day = map(int, match.groups())
            return datetime(year, month, day)
        except ValueError:
            pass

    # 尝试匹配中文月日格式（如3月11日）
    cn_pattern = r'(\d{1,2})月(\d{1,2})日'
    match = re.search(cn_pattern, text)
    if match and year:
        try:
            month, day = map(int, match.groups())
            return datetime(year, month, day)
        except ValueError:
            pass

    return None


def extract_news_from_text(text: str, target_dates: List[datetime]) -> List[Dict]:
    """
    从文本内容中提取新闻信息
    """
    news_list = []
    lines = text.split('\n')

    # 获取当前年份，用于解析只有月日的日期
    current_year = datetime.now().year

    # 打印目标日期用于调试
    print(f"  目标日期: {[d.strftime('%Y-%m-%d') for d in target_dates]}")

    i = 0
    while i < len(lines):
        line = lines[i].strip()

        # 跳过空行和过短的行
        if not line or len(line) < 2:
            i += 1
            continue

        # 识别日期标记
        date_match = re.search(r'(\d{4}-\d{2}-\d{2}|\d{2}\.\d{2}|\d{4}年\d{1,2}月\d{1,2}日|\d{1,2}月\d{1,2}日)', line)
        news_date = None
        date_text = ""
        is_target_date = False

        if date_match:
            date_text = date_match.group()
            news_date = parse_date(date_text, year=current_year)
            if news_date:
                for td in target_dates:
                    if news_date.date() == td.date():
                        is_target_date = True
                        break

        # 处理日期行 + 内容行的情况
        if date_match and len(line) < 15 and i + 1 < len(lines):
            content_line = lines[i + 1].strip()
            # 跳过纯数字行
            if content_line.replace('.', '').replace('-', '').isdigit():
                i += 1
                if i + 1 < len(lines):
                    content_line = lines[i + 1].strip()
                else:
                    i += 2
                    continue

            # 如果内容行以中文日期开头，跳过
            if re.match(r'^\d{1,2}月\d{1,2}日', content_line):
                i += 2
                continue

            if content_line and len(content_line) > 3:
                title = f"{date_text} {content_line}"[:150]
                content = content_line

                # 清理标记
                content = re.sub(r'【[^】]*】', '', content)
                content = re.sub(r'◆.*?——', '', content)
                content = content.strip()

                news_list.append({
                    'title': title,
                    'content': content,
                    'date': news_date,
                    'date_text': date_text,
                    'url': TARGET_SITE['url']
                })
            i += 2
            continue

        # 检查是否包含日期且可能是新闻
        if is_target_date:
            content = re.sub(r'【[^】]*】', '', line)
            content = re.sub(r'◆.*?——', '', content)
            content = re.sub(r'^\d+\s+', '', content)
            content = content.strip()

            if content and len(content) > 3:
                has_news_keyword = any(kw in content for kw in NEWS_KEYWORDS)
                if has_news_keyword or len(content) > 10:
                    title = content[:150]
                    news_list.append({
                        'title': title,
                        'content': content,
                        'date': news_date,
                        'date_text': date_text,
                        'url': TARGET_SITE['url']
                    })
        i += 1

    return news_list


def crawl_with_requests(base_url: str, target_dates: List[datetime]) -> List[Dict]:
    """
    使用 requests 爬取页面
    """
    all_news = []

    try:
        print(f"正在访问: {base_url}")
        session = requests.Session()
        session.auth = (AUTH_CREDENTIALS['username'], AUTH_CREDENTIALS['password'])
        session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Connection': 'keep-alive',
        })

        response = session.get(base_url, timeout=30)
        response.raise_for_status()
        print(f"  响应状态码: {response.status_code}")

        # 解析 HTML
        soup = BeautifulSoup(response.content, 'html.parser')

        # 提取文本内容
        text = soup.get_text(separator='\n', strip=True)

        # 打印前 1000 个字符用于调试
        print(f"  页面内容预览（前500字符）:\n  {text[:500]}...")

        news_items = extract_news_from_text(text, target_dates)

        if news_items:
            for item in news_items:
                if not any(n['title'] == item['title'] for n in all_news):
                    all_news.append(item)

    except requests.exceptions.RequestException as e:
        print(f"  网络请求失败: {e}", file=sys.stderr)
    except Exception as e:
        print(f"  爬取失败: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()

    return all_news


def summarize_news(news_list: List[Dict]) -> str:
    """
    对新闻列表进行总结提炼
    """
    if not news_list:
        return "暂无符合条件的新闻。"

    summary_lines = []

    # 按日期分组
    news_by_date = {}
    for news in news_list:
        date_key = news.get('date_text') or '未知日期'
        if date_key not in news_by_date:
            news_by_date[date_key] = []
        news_by_date[date_key].append(news)

    # 按日期顺序输出
    for date, items in sorted(news_by_date.items()):
        summary_lines.append(f"### {date}")
        summary_lines.append("")
        for news in items:
            title = news['title']
            content = news.get('content', '')
            points = [p.strip() for p in content.split('。') if len(p.strip()) > 3]
            summary_lines.append(f"- **{title}**")
            for point in points[:5]:
                summary_lines.append(f"  · {point}")
            if len(points) > 5:
                summary_lines.append(f"  · ...（共 {len(points)} 个要点）")
            summary_lines.append("")

    return '\n'.join(summary_lines)


def format_news_as_markdown(news_data: Dict[str, List[Dict]]) -> str:
    """
    将新闻数据格式化为 Markdown
    """
    if not news_data:
        return "# 中南院新闻汇总\n\n暂无符合条件的新闻。\n"

    md_lines = [
        "# 中南院新闻汇总",
        "",
        f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        f"来源网站：{TARGET_SITE['name']} ({TARGET_SITE['url']})",
        "",
        "---",
        "",
    ]

    for site_name, news_list in news_data.items():
        md_lines.append(f"## {site_name}")
        md_lines.append("")
        if news_list:
            summary = summarize_news(news_list)
            md_lines.append(summary)

    return '\n'.join(md_lines)


def main():
    """
    主函数
    """
    news_data = {}
    today = datetime.now()
    target_dates = [today - timedelta(days=i) for i in range(2)]

    print(f"正在爬取 {TARGET_SITE['name']} 主页: {TARGET_SITE['url']}")
    news_list = crawl_with_requests(TARGET_SITE['url'], target_dates)

    if news_list:
        news_data[TARGET_SITE['name']] = news_list
        print(f"  共找到 {len(news_list)} 条新闻")
    else:
        print(f"  未找到符合条件的新闻")

    # 格式化输出
    markdown = format_news_as_markdown(news_data)
    print(markdown)


if __name__ == "__main__":
    main()
