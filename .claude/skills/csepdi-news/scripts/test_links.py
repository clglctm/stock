#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试脚本：查看页面上的链接结构
"""

from playwright.sync_api import sync_playwright
import time
import sys

# 认证信息
AUTH_CREDENTIALS = {
    'username': '1945',
    'password': 'Clglctm011235',
}

def main():
    print("正在获取页面链接...")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
            viewport={'width': 1920, 'height': 1080},
            ignore_https_errors=True,
            http_credentials=AUTH_CREDENTIALS
        )
        page = context.new_page()

        page.goto('http://10.64.133.221', wait_until='domcontentloaded', timeout=15000)
        time.sleep(3)

        # 获取所有链接
        links = page.evaluate('''() => {
            const links = Array.from(document.querySelectorAll('a'));
            return links.map(a => ({
                href: a.getAttribute('href'),
                text: a.textContent.trim(),
                title: a.getAttribute('title')
            })).filter(a => a.text && a.text.length > 3);
        }''')

        print(f"共找到 {len(links)} 个链接")

        # 打印前 20 个链接
        print("\n前 20 个链接:")
        for i, link in enumerate(links[:20]):
            print(f"{i+1}. [{link.get('text', '')[:40]}]")
            print(f"   href: {link.get('href', 'N/A')}")
            print()

        # 专门查找包含"通知"、"公告"、"新闻"等关键词的链接
        print("\n包含关键词的链接:")
        keywords = ['通知', '公告', '新闻', '活动', '会议']
        for i, link in enumerate(links):
            text = link.get('text', '')
            if any(kw in text for kw in keywords) and len(text) > 10:
                print(f"- {text}")
                print(f"  href: {link.get('href', 'N/A')}")
                print()

        context.close()
        browser.close()

if __name__ == "__main__":
    main()
