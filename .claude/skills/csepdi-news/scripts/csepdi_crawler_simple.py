#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CSEPDI News - 中南电力设计院新闻爬取和总结技能（简化版）

从 http://10.64.133.221 爬取昨天和今天发布的信息
"""

from playwright.sync_api import sync_playwright
from datetime import datetime, timedelta
import time
import re
import sys
from typing import List, Dict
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

def extract_news_simple(lines: List[str]) -> List[Dict]:
    """简化版：从页面提取所有新闻和通知"""
    news_items = []

    current_year = datetime.now().year
    target_dates = [datetime.now(), datetime.now() - timedelta(days=1)]
    target_date_set = {d.date() for d in target_dates}

    print(f"  目标日期: {[d.strftime('%Y-%m-%d') for d in target_dates]}")

    i = 0
    while i < len(lines):
        line = lines[i].strip()
        i += 1

        # 跳过空行、停止词、纯数字
        if not line or len(line) < 3:
            continue
        if line in ['---', '更多', '首页', '企业概况', '知识管理', '专题子站', '工作通知', '培训通知', '公告栏', '会议通知', '会议管理', '工作台', '待办', '待阅', '信息报道', '企业要闻', '能建要闻', '中电工程要闻']:
            continue
        if line.isdigit() or (line.replace('.', '').replace('-', '').isdigit()):
            continue

        # 检查是否是日期行 (03.11 或 03-12 等)
        if re.match(r'^\d{1,2}[.-]\d{1,2}$', line):
            try:
                month, day = map(int, re.findall(r'\d+', line))
                date_obj = datetime(current_year, month, day)

                if date_obj.date() in target_date_set:
                    print(f"  ✓ 找到匹配日期: {line} -> {date_obj.date()}")

                    # 查找后续几行作为标题
                    j = i
                    while j < len(lines) and j < i + 20:
                        title_line = lines[j].strip()

                        # 跳过空行
                        if not title_line or len(title_line) < 3:
                            j += 1
                            continue

                        # 遇到新日期、停止词、纯数字，停止
                        if re.match(r'^\d{1,2}[.-]\d{1,2}$', title_line):
                            break
                        if title_line in ['---', '更多']:
                            break
                        if title_line.isdigit() or (title_line.replace('.', '').replace('-', '').isdigit()):
                            j += 1
                            continue

                        # 移除 ◆ 符号
                        clean_title = title_line.replace('◆', '').strip()

                        if len(clean_title) > 5:
                            news_items.append({
                                'title': clean_title[:200],
                                'date': date_obj,
                                'date_text': date_obj.strftime('%m月%d日'),
                                'is_notice': title_line.startswith('◆'),
                            })
                            j += 1
                            break

                    # 跳到已处理的行
                    i = j

            except ValueError:
                pass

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
                for scroll_idx in range(15):
                    page.evaluate('() => window.scrollBy(0, 800)')
                    time.sleep(0.15)
                    if (scroll_idx + 1) % 5 == 0:
                        print(f"    进度: {scroll_idx+1}/15")

                # 获取页面文本
                text = page.evaluate('() => document.body.innerText')
                lines = text.split('\n')

                # 提取新闻
                print()
                news_items = extract_news_simple(lines)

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
