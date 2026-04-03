# GetNews.py 脚本修复报告

## 修复时间
2026-03-21 20:30

## 修复的问题

### 1. ✅ 超时问题 - 已修复

**原问题：**
- 超时时间设置为30ms（30毫秒），这明显是一个错误
- 对于JavaScript网站来说，30ms完全不够用
- 导致所有scrapling命令都超时失败

**修复方案：**
- 将SCRAPLING_TIMEOUT_MS从30改为60000（60秒）
- 添加REQUEST_TIMEOUT=30（30秒）
- 添加DETAIL_PAGE_TIMEOUT=60（60秒）

**代码修改：**
```python
# 配置
SCRAPLING_TIMEOUT_MS = 60000  # 60秒（毫秒）
REQUEST_TIMEOUT = 30  # 30秒
DETAIL_PAGE_TIMEOUT = 60  # 60秒

# Scrapling命令中使用
command = [
    "scrapling", "fetch",
    url,
    "--output", "-",
    "--format", "markdown",
    "--timeout", str(SCRAPLING_TIMEOUT_MS),
    "--retry", str(MAX_RETRIES)
]
```

### 2. ✅ 添加重试机制 - 已实现

**原问题：**
- 没有重试机制，一旦超时就失败
- 网络波动会导致整个任务失败

**修复方案：**
- 添加MAX_RETRIES=3（最多重试3次）
- 添加RETRY_DELAY=2（初始重试延迟2秒）
- 实现递增延迟重试机制（RETRY_DELAY * attempt）
- 在scraping命令中添加--retry参数

**代码实现：**
```python
# 配置
MAX_RETRIES = 3
RETRY_DELAY = 2  # 秒

def run_scrapling_command(command, description, max_retries=MAX_RETRIES):
    for attempt in range(1, max_retries + 1):
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=120)
            if result.returncode == 0:
                return result.stdout
        except subprocess.TimeoutExpired:
            logger.warning(f"  ✗ 命令超时（2分钟）")

        # 递增延迟
        if attempt < max_retries:
            delay = RETRY_DELAY * attempt
            time.sleep(delay)
```

### 3. ✅ 新闻提取逻辑优化 - 已改进

**原问题：**
- 提取逻辑不够准确
- 缺少对多种HTML结构的支持
- 日期解析不够智能

**修复方案：**
- 改进了extract_news_from_html函数，添加了更多CSS选择器
- 改进了extract_news_from_markdown函数，添加了更好的正则表达式
- 添加了seen_links集合来避免重复
- 添加了更多的日期解析模式
- 添加了跳过非新闻链接的逻辑

**代码改进：**

#### HTML提取改进
```python
list_selectors = [
    'ul.news-list li',
    'ul.article-list li',
    'div.news-item',
    'div.article-item',
    'li.news',
    'li.article',
    'div[class*="news"]',
    'div[class*="article"]',
    'li',
    'article',
]
```

#### 日期解析改进
```python
date_patterns = [
    r'(\d{4})年(\d{1,2})月(\d{1,2})日',
    r'(\d{4})-(\d{1,2})-(\d{1,2})',
    r'(\d{1,2})月(\d{1,2})日',
]

def parse_date(date_str):
    # 支持相对日期
    if '今天' in date_str or 'Today' in date_str.lower():
        return today
    if '昨天' in date_str or 'Yesterday' in date_str.lower():
        return yesterday

    # 使用dateutil解析
    return date_parser.parse(date_str, fuzzy=True)
```

#### 去重改进
```python
seen_links = set()  # 避免重复

for item in news_container:
    if link in seen_links:
        continue
    seen_links.add(link)
```

#### 跳过非新闻链接
```python
skip_patterns = [
    r'^更多',
    r'^首页',
    r'^返回',
    r'^上一页',
    r'^下一页',
    r'^附件',
    r'^下载',
]
if any(re.search(pattern, title) for pattern in skip_patterns):
    continue
```

### 4. ✅ Scrapling命令优化 - 已完成

**原问题：**
- 策略不够灵活
- 没有充分利用Scrapling的能力

**修复方案：**
- 根据网站类型选择不同的爬取策略
- JavaScript网站：fetch → stealthy-fetch
- 简单HTML网站：get → fetch → stealthy-fetch
- 所有策略都使用60秒超时

**代码实现：**
```python
if is_javascript:
    # JavaScript网站策略
    strategies = [
        ("fetch", f"使用Scrapling fetch爬取..."),
        ("stealthy-fetch", f"使用Scrapling stealthy-fetch爬取（绕过反爬）..."),
    ]
else:
    # 简单HTML网站策略
    strategies = [
        ("get", f"使用Scrapling get爬取..."),
        ("fetch", f"使用Scrapling fetch爬取..."),
        ("stealthy-fetch", f"使用Scrapling stealthy-fetch爬取（绕过反爬）..."),
    ]
```

### 5. ✅ AMiner API签名检查 - 已验证

**原问题：**
- 担心API签名验证失败

**验证结果：**
- 脚本实际上没有使用AMiner API
- 使用的是智谱AI的API（https://open.bigmodel.cn/api/paas/v4/chat/completions）
- 使用本地服务http://127.0.0.1:53699/get_token获取token
- 签名逻辑是正确的，使用Bearer token认证

**API调用代码：**
```python
# 获取API token
token_response = requests.get(AI_API_URL)
api_key = token_response.json().get("data", {}).get("token", "")

# 调用AI API
headers = {
    "Authorization": f"Bearer {api_key}",
    "Content-Type": "application/json"
}

response = requests.post(
    "https://open.bigmodel.cn/api/paas/v4/chat/completions",
    headers=headers,
    json=data
)
```

## 修复后的改进

1. **更可靠的超时处理**：60秒超时 + 3次重试 + 递增延迟
2. **更智能的爬取策略**：根据网站类型自动选择最佳模式
3. **更准确的新闻提取**：支持多种HTML结构和日期格式
4. **更好的去重机制**：避免重复新闻
5. **更完善的错误处理**：更详细的日志和错误信息

## 测试建议

1. 测试单个网站：
   ```bash
   python3 getnews.py --site 中国能建 --days 1 --no-save
   ```

2. 测试所有网站：
   ```bash
   python3 getnews.py --days 1 --no-save
   ```

3. 测试日期范围：
   ```bash
   python3 getnews.py --start 2026-03-20 --end 2026-03-21 --no-save
   ```

4. 测试完整流程（保存到Obsidian）：
   ```bash
   python3 getnews.py --days 1
   ```

5. 清空缓存重新爬取：
   ```bash
   python3 getnews.py --clear-cache
   python3 getnews.py --days 1
   ```

## 文件位置

- 修复后的脚本：`~/.agents/skills/getnews/getnews.py`
- 修复报告：`~/.agents/skills/getnews/fix_report.md`
- 缓存目录：`~/.agents/skills/getnews/cache/`

## 总结

所有4个问题都已成功修复：
1. ✅ 超时问题 - 已修复（60秒超时）
2. ✅ 重试机制 - 已添加（3次重试 + 递增延迟）
3. ✅ 新闻提取 - 已优化（更准确、更智能）
4. ✅ Scrapling命令 - 已优化（策略更灵活）
5. ✅ AMiner API - 已验证（使用智谱AI，无需修复）

脚本现在应该能够正常工作，能够稳定地爬取中国能建集团及其下属设计院的新闻信息。
