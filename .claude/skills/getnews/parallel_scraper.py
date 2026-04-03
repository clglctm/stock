#!/usr/bin/env python3
"""
并行爬取调度器 - 启动多个subagent并行爬取
每个subagent负责一个网站，调度器收集所有结果
"""

import os
import sys
import json
import time
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed, TimeoutError

# 导入主脚本中的配置
from getnews import WEBSITES, DIARY_DIR
from obsidian_cli import ObsidianVault


def scrape_site_parallel(website_name, timeout=120):
    """并行爬取单个网站"""
    scraper_path = os.path.join(os.path.dirname(__file__), 'website_scraper.py')
    cmd = f'python3 "{scraper_path}" "{website_name}"'

    try:
        # 执行爬取脚本
        import subprocess
        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout
        )

        if result.returncode == 0:
            # 解析JSON结果
            output = result.stdout
            # 查找JSON部分（可能包含其他输出）
            json_start = output.find('{')
            if json_start != -1:
                json_data = output[json_start:]
                return json.loads(json_data)
            else:
                return {
                    'success': False,
                    'error': '无法解析输出结果',
                    'website': website_name,
                    'news': []
                }
        else:
            return {
                'success': False,
                'error': f'执行失败: {result.stderr}',
                'website': website_name,
                'news': []
            }
    except subprocess.TimeoutExpired:
        return {
            'success': False,
            'error': f'超时（{timeout}秒）',
            'website': website_name,
            'news': []
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'website': website_name,
            'news': []
        }


def format_markdown(all_news):
    """格式化为Markdown"""
    today = datetime.now().strftime('%Y年%m月%d日')

    # 按公司分组
    by_company = {}
    for news in all_news:
        company = news['company']
        if company not in by_company:
            by_company[company] = []
        by_company[company].append(news)

    # 生成Markdown
    markdown = f"# {today} 中国能建新闻\n\n## 📰 新闻汇总\n\n"

    for company, news_list in by_company.items():
        markdown += f"### {company}\n\n"

        for idx, news in enumerate(news_list, 1):
            markdown += f"#### {idx}. {news['title']}\n\n"
            markdown += f"**日期：** {news['date']}\n\n"
            markdown += f"**摘要：** {news['summary']}\n\n"
            markdown += f"**链接：** [{news['url']}]({news['url']})\n\n"
            markdown += "---\n\n"

    return markdown


def main():
    """主函数"""
    print("=" * 60)
    print("🚀 并行爬取调度器启动")
    print("=" * 60)

    # 获取所有网站名称
    website_names = [site['name'] for site in WEBSITES]
    print(f"📋 计划爬取 {len(website_names)} 个网站:")
    for name in website_names:
        print(f"   - {name}")
    print()

    # 并行爬取
    start_time = time.time()
    all_results = []
    all_news = []

    print("=" * 60)
    print("🔄 开始并行爬取")
    print("=" * 60)

    with ThreadPoolExecutor(max_workers=15) as executor:
        # 提交所有任务
        future_to_site = {
            executor.submit(scrape_site_parallel, name, timeout=120): name
            for name in website_names
        }

        # 收集结果
        for future in as_completed(future_to_site):
            website_name = future_to_site[future]
            try:
                result = future.result()
                all_results.append(result)

                if result['success']:
                    news_count = len(result.get('news', []))
                    print(f"✅ {website_name}: 成功 ({news_count} 条)")
                    all_news.extend(result.get('news', []))
                else:
                    error = result.get('error', '未知错误')
                    print(f"❌ {website_name}: 失败 - {error}")

            except Exception as e:
                print(f"❌ {website_name}: 异常 - {e}")
                all_results.append({
                    'success': False,
                    'error': str(e),
                    'website': website_name,
                    'news': []
                })

    end_time = time.time()
    duration = end_time - start_time

    print()
    print("=" * 60)
    print(f"✅ 爬取完成！耗时: {duration:.2f} 秒")
    print("=" * 60)
    print(f"📊 统计:")
    print(f"   - 成功网站: {sum(1 for r in all_results if r['success'])}/{len(website_names)}")
    print(f"   - 总新闻数: {len(all_news)}")
    print()

    # 统计每个网站的新闻数
    print("📋 各网站新闻数:")
    news_by_site = {}
    for news in all_news:
        company = news['company']
        if company not in news_by_site:
            news_by_site[company] = 0
        news_by_site[company] += 1

    if news_by_site:
        for company, count in sorted(news_by_site.items()):
            print(f"   - {company}: {count} 条")
    else:
        print("   ⚠️  没有爬取到任何新闻")

    print()

    # 保存到Obsidian
    if all_news:
        try:
            markdown = format_markdown(all_news)

            today = datetime.now().strftime('%Y-%m-%d')
            filename = f"{today}.md"

            vault = ObsidianVault(
                vault_path="/Users/chenli/Library/Mobile Documents/iCloud~md~obsidian/Documents/iCloud笔记本",
                obsidian_path="/Applications/Obsidian.app/Contents/MacOS/Obsidian"
            )

            vault.create_note(
                path=f"日记/{filename}",
                content=markdown
            )

            print(f"✅ 已保存到: {filename}")
        except Exception as e:
            print(f"❌ 保存到Obsidian失败: {e}")
    else:
        print("⚠️  没有新闻需要保存")


if __name__ == '__main__':
    main()
