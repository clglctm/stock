#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
中南电力设计院新闻爬虫脚本（增强版）
从 http://10.64.133.221 爬取昨天和今天发布的信息
支持访问每条新闻的详情页面获取完整内容
"""

from playwright.sync_api import sync_playwright
from datetime import datetime, timedelta
import time
import re
import sys
import os
from typing import List, Dict, Optional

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


def parse_date(text: str, year: int = None) -> Optional[datetime]:
    """解析日期字符串，支持多种格式"""
    # 首先尝试匹配带年份的格式
    patterns = [
        (r'(\d{4})-(\d{1,2})-(\d{1,2})', '%Y-%m-%d'),
        (r'(\d{4})年(\d{1,2})月(\d{1,2})日', '%Y-%m-%d'),
        (r'(\d{4})/(\d{1,2})/(\d{1,2})', '%Y-%m-%d'),
        (r'(\d{4})\.(\d{1,2})\.(\d{1,2})', '%Y-%m-%d'),
    ]

    for pattern, _ in patterns:
        match = re.search(pattern, text)
        if match:
            try:
                y, m, d = map(int, match.groups())
                return datetime(y, m, d)
            except ValueError:
                continue

    # 尝试匹配只有月日的格式（如03.11、03-12）
    month_day_patterns = [
        r'(\d{1,2})\.(\d{1,2})',  # 03.11
        r'(\d{1,2})-(\d{1,2})',  # 03-11
    ]

    for pattern in month_day_patterns:
        match = re.search(pattern, text)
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


def format_date_key(date_obj: datetime) -> str:
    """将日期对象格式化为标准的日期键（用于分组）"""
    return date_obj.strftime('%m月%d日')


def extract_news_from_text(text: str, target_dates: List[datetime]) -> List[Dict]:
    """
    从文本内容中提取新闻信息
    """
    news_list = []
    lines = text.split('\n')

    # 获取当前年份，用于解析只有月日的日期
    current_year = datetime.now().year

    # 目标日期集合（用于快速查找）
    target_date_set = {d.date() for d in target_dates}

    print(f"  目标日期: {[d.strftime('%Y-%m-%d') for d in target_dates]}")

    # 停止词列表
    stop_words = ['---', '更多', '工作通知', '培训通知', '公告栏', '会议通知', '会议管理',
                 '工作台', '待办', '待阅', '信息报道', '企业要闻', '能建要闻', '中电工程要闻',
                 '首页', '企业概况', '知识管理', '专题子站']

    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # 跳过停止词
        if stripped in stop_words:
            i += 1
            continue

        # 检查是否是日期行
        date_match = re.search(r'(\d{4}-\d{2}-\d{2}|\d{1,2}\.\d{1,2}|\d{1,2}-\d{1,2}|\d{1,2}月\d{1,2}日)', stripped)
        if date_match:
            date_text = date_match.group()
            date_obj = parse_date(date_text, year=current_year)

            if date_obj and date_obj.date() in target_date_set:
                print(f"  ✓ 找到匹配日期: {date_text} -> {date_obj.date()}")

                # 查找后续的所有新闻标题
                j = i + 1
                while j < len(lines) and j < i + 50:
                    next_line = lines[j].strip()

                    # 遇到新日期或停止词，停止
                    next_date = re.search(r'(\d{4}-\d{2}-\d{2}|\d{1,2}\.\d{1,2}|\d{1,2}-\d{1,2}|\d{1,2}月\d{1,2}日)', next_line)
                    if next_date or next_line in stop_words:
                        break

                    # 遇到空行，跳过
                    if not next_line or len(next_line) < 5:
                        j += 1
                        continue

                    # 判断是通知还是新闻
                    is_notice = next_line.startswith('◆')

                    # 提取标题（移除 ◆ 符号）
                    clean_title = next_line.replace('◆', '').strip()
                    clean_title = re.sub(r'\s+', ' ', clean_title)

                    # 如果有意义，加入列表
                    if clean_title and len(clean_title) > 5:
                        news_list.append({
                            'title': clean_title[:200],
                            'content': clean_title,  # 使用标题本身作为内容
                            'date': date_obj,
                            'date_text': format_date_key(date_obj),
                            'is_notice': is_notice,
                        })

                    j += 1

                i = j
            else:
                i += 1
        else:
            i += 1

    return news_list


def summarize_content(content: str, title: str) -> str:
    """对标题内容进行智能概括"""
    # content 实际上就是标题本身，我们基于标题进行智能概括

    # 移除特殊符号
    clean_content = re.sub(r'[—–\-\[\]（）、。]', '，', content)
    clean_content = re.sub(r'[,，]{2,}', '，', clean_content)

    # 尝试提取关键信息
    # 提取部门/公司名称
    departments = re.findall(r'(勘测|工程经济|市场开投|管理咨询|数智科技|华润|唐河|工程经济公司)', clean_content)

    # 提取活动类型
    activity_types = re.findall(r'(主题党日|组织生活会|座谈会|培训|交流|活动|会议|慰问|复工复产|吊装)', clean_content)

    # 构建摘要
    summary_parts = []

    # 添加活动类型（如果有）
    if activity_types:
        activities = '、'.join(list(dict.fromkeys(activity_types)))
        summary_parts.append(f"**活动类型：** {activities}")

    # 添加部门（如果有）
    if departments:
        dept = list(dict.fromkeys(departments))[0] if departments else ''
        summary_parts.append(f"**涉及部门：** {dept}")

    # 提取关键时间（如果有）
    time_match = re.search(r'(\d{4})年|(\d{1,2})月|(\d+)日', content)
    if time_match:
        summary_parts.append(f"**时间：** {time_match.group()}")

    # 添加简短描述
    desc = clean_content[:100]
    if desc and not summary_parts:
        summary_parts.append(f"**简述：** {desc}")

    # 如果没有提取到结构化信息，使用原始内容
    if not summary_parts:
        return clean_content[:150]

    return '\n'.join(summary_parts)


def format_daily_report(news_list: List[Dict]) -> str:
    """将所有新闻汇总成日报格式"""
    if not news_list:
        return "# 中南院新闻日报\n\n今日暂无信息。\n"

    md_lines = [
        "# 中南院新闻日报",
        "",
        f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        f"数据来源：[[http://10.64.133.221|中南电力设计院官网]]",
        "",
        "---",
        "",
    ]

    # 按日期分组
    news_by_date = {}
    for news in news_list:
        date_key = news.get('date_text') or '未知日期'
        if date_key not in news_by_date:
            news_by_date[date_key] = []
        news_by_date[date_key].append(news)

    # 按日期顺序输出
    for date in sorted(news_by_date.keys()):
        md_lines.append(f"## 📅 {date}")
        md_lines.append("")

        items = news_by_date[date]

        # 分组显示：新闻和通知
        notices = [item for item in items if item.get('is_notice')]
        news_items = [item for item in items if not item.get('is_notice')]

        if news_items:
            md_lines.append("### 📰 新闻")
            md_lines.append("")
            for item in news_items:
                md_lines.append(f"#### {item['title']}")
                md_lines.append("")
                if item.get('summary'):
                    md_lines.append(item['summary'])
                    md_lines.append("")
                else:
                    md_lines.append("(内容获取失败)")
                    md_lines.append("")
                md_lines.append("---")
                md_lines.append("")

        if notices:
            md_lines.append("### 📢 通知公告")
            md_lines.append("")
            for item in notices:
                md_lines.append(f"#### {item['title']}")
                md_lines.append("")
                if item.get('summary'):
                    md_lines.append(item['summary'])
                    md_lines.append("")
                else:
                    md_lines.append("(内容获取失败)")
                    md_lines.append("")
                md_lines.append("---")
                md_lines.append("")

    # 添加汇总统计
    total_count = len(news_list)
    md_lines.append(f"## 📊 统计汇总")
    md_lines.append("")
    md_lines.append(f"- **总计信息数：** {total_count}")

    for date, items in news_by_date.items():
        count = len(items)
        md_lines.append(f"- **{date}：** {count} 条")

    md_lines.append("")
    md_lines.append("*本报告由 csepdi-news skill 自动生成*")

    return '\n'.join(md_lines)


def main():
    """主函数"""

    try:
        print(f"🌐 正在访问 {TARGET_SITE['name']} 主页...")

        with sync_playwright() as p:
            try:
                browser = p.chromium.launch(headless=True)
                context = browser.new_context(
                    user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
                    viewport={'width': 1920, 'height': 1080},
                    ignore_https_errors=True,
                    http_credentials=AUTH_CREDENTIALS
                )
                page = context.new_page()

                print(f"  加载页面: {TARGET_SITE['url']}")
                page.goto(TARGET_SITE['url'], wait_until='domcontentloaded', timeout=15000)

                time.sleep(3)

                # 滚动加载更多内容
                print("  滚动页面加载更多内容...")
                for i in range(10):
                    page.evaluate('() => window.scrollBy(0, 800)')
                    time.sleep(0.15)
                    if (i + 1) % 5 == 0:
                        print(f"    进度: {i+1}/10")

                # 获取页面内容
                text = page.evaluate('() => document.body.innerText')

                # 提取新闻
                print()
                news_items = extract_news_from_text(text, [datetime.now(), datetime.now() - timedelta(days=1)])

                context.close()
                browser.close()

            except Exception as e:
                print(f"  爬取过程出错: {e}", file=sys.stderr)
                raise

        # 对每条新闻进行内容概括
        print()
        print("📝 开始对每条新闻进行内容概括...")
        for item in news_items:
            summary = summarize_content(item.get('content', ''), item.get('title', ''))
            item['summary'] = summary
            print(f"    ✓ 已概括: {item['title'][:30]}...")

        # 格式化为日报
        markdown = format_daily_report(news_items)

        # 输出结果
        print()
        print("=" * 60)
        print("📋 爬取完成！")
        print("=" * 60)
        print()
        print(markdown)

    except KeyboardInterrupt:
        print("\n\n⚠️ 用户中断执行", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 执行失败: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
