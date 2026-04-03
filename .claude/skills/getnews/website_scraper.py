#!/usr/bin/env python3
"""
单个网站爬取脚本 - 由调度器调用
针对单个网站进行爬取，返回JSON格式的新闻数据
"""

import sys
import json
import os
import re
from datetime import datetime, timedelta
import subprocess
from bs4 import BeautifulSoup

# 导入主脚本中的函数和配置
sys.path.insert(0, os.path.dirname(__file__))
from getnews import (
    CACHE_DIR,
    WEBSITES,
    run_scrapling,
    fetch_with_scrapling,
    extract_date_from_text,
    extract_content_with_scrapling,
    get_site_specific_strategies
)


def scrape_single_website(website_name):
    """爬取单个网站的新闻"""
    # 找到对应的网站配置
    website_config = None
    for site in WEBSITES:
        if site['name'] == website_name:
            website_config = site
            break

    if not website_config:
        return {
            'success': False,
            'error': f'未找到网站配置: {website_name}',
            'news': []
        }

    try:
        base_url = website_config['url']
        name = website_config['name']
        print(f"📋 开始爬取网站: {name}")

        # 获取特定网站的策略
        strategies = get_site_specific_strategies(base_url)

        if not strategies:
            print(f"⚠️  未找到 {name} 的爬取策略")
            return {
                'success': True,
                'website': name,
                'news': []
            }

        # 收集新闻链接
        all_news_links = []

        for strategy in strategies:
            try:
                print(f"  🌐 爬取策略: {strategy['name']}")

                # 确定要爬取的页面
                if strategy['type'] == 'list':
                    url = strategy.get('url', base_url)
                else:
                    url = base_url

                print(f"  📥 爬取: {url}")

                # 使用run_scrapling获取页面
                cache_key = re.sub(r'[^\w-]', '_', base_url)
                cache_file = os.path.join(CACHE_DIR, f"{cache_key}.html")

                html = run_scrapling(url, cache_file, strategy.get('method', 'get'))

                if html and len(html) > 100:
                    # 提取新闻链接
                    news_links = fetch_with_scrapling(
                        html, base_url, strategy,
                        strategy.get('selectors', {})
                    )

                    print(f"  ✓ 找到 {len(news_links)} 条潜在新闻")

                    # 添加公司名称并收集
                    for news in news_links:
                        news['company'] = name
                        all_news_links.append((news, strategy))
                else:
                    print(f"  ⚠️  页面为空或过短: {url}")

            except Exception as e:
                print(f"  ❌ 策略失败: {strategy['name']} | 错误: {e}")
                continue

        print(f"📋 共收集 {len(all_news_links)} 条新闻链接")

        # 获取新闻详情
        all_news = []
        yesterday = datetime.now() - timedelta(days=1)
        today = datetime.now()

        for idx, (news, strategy) in enumerate(all_news_links, 1):
            try:
                url = news['url']
                print(f"  [{idx}/{len(all_news_links)}] 爬取详情: {url}")

                detail_cache_key = re.sub(r'[^\w-]', '_', url)
                detail_cache_file = os.path.join(CACHE_DIR, f"{detail_cache_key}.html")

                # 尝试获取详情页
                detail_html = run_scrapling(url, detail_cache_file, 'get')

                if detail_html and len(detail_html) > 100:
                    # 提取详情
                    news_detail = extract_content_with_scrapling(
                        detail_html,
                        strategy.get('detail_selectors', {})
                    )

                    # 使用详情页的日期，如果没有则使用列表页的
                    news_date = extract_date_from_text(
                        news_detail['title'] or '',
                        news_detail['content'] or ''
                    )
                    if not news_date:
                        news_date = news['date']

                    # 判断是否是昨天或今天的新闻
                    if news_date and (news_date.date() == today.date() or
                                      news_date.date() == yesterday.date()):
                        all_news.append({
                            'company': name,
                            'url': url,
                            'title': news_detail['title'] or news['title'],
                            'date': news_date.strftime('%Y-%m-%d'),
                            'summary': news_detail['summary'],
                            'content': news_detail['content']
                        })
                        print(f"  ✓ 符合日期要求: {news['title']}")
                    else:
                        print(f"  ⏭️  日期不符合: {news_date if news_date else '未知'}")
                else:
                    # 详情页失败，使用列表页信息
                    news_date = news['date']
                    if news_date and (news_date.date() == today.date() or
                                      news_date.date() == yesterday.date()):
                        all_news.append({
                            'company': name,
                            'url': url,
                            'title': news['title'],
                            'date': news_date.strftime('%Y-%m-%d'),
                            'summary': f"[无详情] {news['title']}",
                            'content': None
                        })
                        print(f"  ✓ 使用列表页信息")
                    else:
                        print(f"  ⏭️  日期不符合")

            except Exception as e:
                print(f"  ❌ 详情页失败: {url} | 错误: {e}")
                continue

        print(f"✅ {name} 爬取完成，共 {len(all_news)} 条有效新闻")

        return {
            'success': True,
            'website': name,
            'news': all_news
        }

    except Exception as e:
        print(f"❌ {website_name} 爬取失败: {e}")
        import traceback
        traceback.print_exc()
        return {
            'success': False,
            'error': str(e),
            'website': website_name,
            'news': []
        }


def main():
    """主函数"""
    if len(sys.argv) < 2:
        print("用法: python3 website_scraper.py <网站名称>")
        print("示例: python3 website_scraper.py '华北院'")
        sys.exit(1)

    website_name = sys.argv[1]
    result = scrape_single_website(website_name)

    # 输出JSON格式的结果
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
