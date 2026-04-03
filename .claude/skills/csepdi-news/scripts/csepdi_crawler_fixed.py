#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CSEPDI News - 中南电力设计院新闻爬取和总结技能（简化修复版）

从 http://10.64.133.221 爬取昨天和今天发布的信息
包括新闻和通知公告
"""

from playwright.sync_api import sync_playwright
from datetime import datetime, timedelta
import time
import re
import sys
from typing import List, Dict, Optional
import signal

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

# 全局浏览器引用
browser_ref = None

# 设置全局超时（3分钟）
def handle_timeout(signum, frame):
    print(f"\n❌ 脚本执行超时，正在清理资源...", file=sys.stderr)
    if browser_ref:
        try:
            browser_ref.close()
        except:
            pass
    sys.exit(1)

signal.signal(signal.SIGALRM, handle_timeout)
signal.alarm(180)

def parse_date(text: str, year: int = None) -> Optional[datetime]:
    """解析日期字符串"""
    # 首先尝试匹配带年份的格式
    if re.search(r'\d{4}', text):
        for pattern in [
            (r'(\d{4})-(\d{1,2})-(\d{1,2})', '%Y-%m-%d'),
            (r'(\d{4})年(\d{1,2})月(\d{1,2})日', '%Y-%m-%d'),
            (r'(\d{4})/(\d{1,2})/(\d{1,2})', '%Y-%m-%d'),
            (r'(\d{4})\.(\d{1,2})\.(\d{1,2})', '%Y-%m-%d'),
        ]:
            match = re.search(pattern[0], text)
            if match:
                try:
                    y, m, d = map(int, match.groups())
                    return datetime(y, m, d)
                except ValueError:
                    continue

    # 尝试匹配只有月日的格式（如03.11、03-12）
    for pattern, fmt in [
        (r'(\d{2})\.(\d{2})', '%m.%d'),
        (r'(\d{2})-(\d{2})', '%m-%d'),
    ]:
        match = re.search(pattern, text)
        if match and year:
            try:
                month, day = map(int, match.groups())
                return datetime(year, month, day)
            except ValueError:
                pass

    # 尝试匹配中文月日格式
    match = re.search(r'(\d{1,2})月(\d{1,2})日', text)
    if match and year:
        try:
            month, day = map(int, match.groups())
            return datetime(year, month, day)
        except ValueError:
            pass

    return None

def extract_news_list_from_page(page) -> List[Dict]:
    """从页面提取所有新闻和通知"""
    news_items = []

    print("  等待页面完全加载...")
    time.sleep(2)

    # 滚动加载更多内容
    print("  滚动页面加载更多内容...")
    for i in range(8):
        page.evaluate('() => window.scrollBy(0, 800)')
        time.sleep(0.2)

    # 获取页面文本
    text = page.evaluate('() => document.body.innerText')
    lines = text.split('\n')

    current_year = datetime.now().year
    target_dates = [datetime.now(), datetime.now() - timedelta(days=1)]
    target_date_set = {d.date() for d in target_dates}

    print(f"  目标日期: {[d.strftime('%Y-%m-%d') for d in target_dates]}")

    # 停止词列表
    stop_words = ['---', '更多', '工作通知', '培训通知', '公告栏', '会议通知', '会议管理', '工作台', '待办', '待阅',
                 '信息报道', '企业要闻', '能建要闻', '中电工程要闻', '首页', '企业概况', '知识管理', '专题子站']

    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # 跳过停止词
        if stripped in stop_words:
            i += 1
            continue

        # 跳过纯数字行
        if stripped.isdigit() or (stripped.replace('.', '').replace('-', '').isdigit()):
            i += 1
            continue

        # 检查是否是日期行
        date_match = re.search(r'(\d{4}-\d{2}-\d{2}|\d{1,2}\.\d{1,2}|\d{1,2}-\d{1,2}|\d{1,2}月\d{1,2}日)', stripped)
        if date_match:
            date_text = date_match.group()
            date_obj = parse_date(date_text, year=current_year)

            if date_obj and date_obj.date() in target_date_set:
                print(f"  ✓ 找到匹配日期 [{i}]: {date_text} -> {date_obj.date()}")

                # 查找后续几行，寻找标题
                found_item = None
                for j in range(i + 1, min(i + 30, len(lines))):
                    next_line = lines[j].strip()

                    # 遇到新日期或停止词，停止查找
                    next_date = re.search(r'(\d{4}-\d{2}-\d{2}|\d{1,2}\.\d{1,2}|\d{1,2}-\d{1,2}|\d{1,2}月\d{1,2}日)', next_line)
                    if next_date or next_line in stop_words:
                        break

                    # 跳过空行、纯数字行
                    if not next_line or next_line.isdigit() or (next_line.replace('.', '').replace('-', '').isdigit()):
                        continue

                    # 判断是通知还是新闻（以 ◆ 开头的是通知）
                    is_notice = next_line.startswith('◆')

                    # 提取标题（移除 ◆ 符号）
                    clean_title = next_line.replace('◆', '').strip()
                    clean_title = re.sub(r'\s+', ' ', clean_title)

                    if clean_title and len(clean_title) > 5:
                        found_item = {
                            'title': clean_title[:200],
                            'date': date_obj,
                            'date_text': date_obj.strftime('%m月%d日'),
                            'is_notice': is_notice,
                        }
                        break

                if found_item:
                    news_items.append(found_item)

        i += 1

    print(f"  提取到 {len(news_items)} 条信息")
    return news_items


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

        if notices:
            md_lines.append("### 📢 通知公告")
            md_lines.append("")
            for item in notices:
                md_lines.append(f"#### {item['title']}")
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
    md_lines.append(f"*本报告由 csepdi-news skill 自动生成*")

    return '\n'.join(md_lines)


def main():
    """主函数"""
    global browser_ref

    try:
        # 1. 爬取信息
        print(f"🌐 正在访问 {TARGET_SITE['name']} 主页...")

        with sync_playwright() as p:
            try:
                browser = p.chromium.launch(headless=True, timeout=15000)
                browser_ref = browser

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
                for i in range(15):
                    page.evaluate('() => window.scrollBy(0, 800)')
                    time.sleep(0.15)
                    if (i + 1) % 5 == 0:
                        print(f"    进度: {i+1}/15")

                # 提取新闻列表
                print()
                news_items = extract_news_list_from_page(page)

                context.close()
                browser.close()
                browser_ref = None

            except Exception as e:
                print(f"  爬取过程出错: {e}", file=sys.stderr)
                if browser_ref:
                    try:
                        browser_ref.close()
                    except:
                        pass
                raise

        # 格式化为日报
        markdown = format_daily_report(news_items)

        # 输出结果
        print()
        print("=" * 60)
        print("📋 爬取完成！")
        print("=" * 60)
        print()
        print(markdown)

        # 取消超时闹钟
        signal.alarm(0)

    except KeyboardInterrupt:
        print("\n\n⚠️ 用户中断执行", file=sys.stderr)
        if browser_ref:
            try:
                browser_ref.close()
            except:
                pass
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 执行失败: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        if browser_ref:
            try:
                browser_ref.close()
            except:
                pass
        sys.exit(1)


if __name__ == "__main__":
    main()
