---
name: getnews
description: 从中国能建及其下属公司的官网爬取昨天和今天的新闻信息，整理后保存到 Obsidian 笔记本的日记目录中。使用 Scrapling 进行网页爬取（支持反爬绕过），每条信息包含标题和约150字的精华摘要，使用 Obsidian Flavored Markdown 格式化输出。
version: 1.0.0
---

# GetNews - 能建新闻爬取技能

从中国能建集团及其下属设计院的官网爬取新闻信息，自动整理成结构化的 Obsidian 笔记。

## 功能

- 依次从指定的15个网站爬取昨天和今天的新闻
- 自动提取标题和精华摘要（约150字）
- 使用 Scrapling 绕过反爬措施
- 生成符合 Obsidian 格式的 Markdown 笔记
- 自动保存到 Obsidian 日记目录

## 网站清单

中国能建集团及其下属设计院官网：

1. 中国能建：https://www.ceec.net.cn
2. 中电工程：http://www.cpecc.ceec.net.cn
3. 东北院：http://www.nepdi.ceec.net.cn
4. 华东院：http://www.ecepdi.ceec.net.cn
5. 中南院：http://www.csepdi.ceec.net.cn
6. 西北院：http://www.nwepdi.ceec.net.cn
7. 西南院：http://www.swepdi.ceec.net.cn
8. 华北院：http://www.ncpe.ceec.net.cn
9. 广东院：http://www.gedi.ceec.net.cn
10. 国际公司：http://www.cpeic.ceec.net.cn
11. 山西院：http://www.sepec.ceec.net.cn
12. 江苏院：http://www.jspdi.ceec.net.cn
13. 浙江院：http://www.zepdi.ceec.net.cn
14. 安徽院：http://www.ahedi.ceec.net.cn
15. 湖南院：http://www.hepdi.ceec.net.cn

## 使用方法

### 基本用法

```bash
python ~/.agents/skills/getnews/getnews.py
```

### 指定日期

默认爬取昨天和今天的信息，可以指定其他日期范围：

```bash
python ~/.agents/skills/getnews/getnews.py --days 3  # 爬取最近3天
python ~/.agents/skills/getnews/getnews.py --start 2026-03-18 --end 2026-03-20  # 指定日期范围
```

### 仅爬取特定网站

```bash
python ~/.agents/skills/getnews/getnews.py --site 中国能建 中电工程
```

## 输出格式

生成的 Obsidian 笔记包含以下结构：

```yaml
---
title: 能建新闻汇总 2026-03-20 至 2026-03-21
date: 2026-03-21
tags:
  - 新闻
  - 中国能建
  - 能建集团
aliases:
  - 2026-03-21 能建新闻
---

# 能建新闻汇总

**时间范围：** 2026-03-20 至 2026-03-21  
**更新时间：** 2026-03-21 16:00:00

---

## 中国能建

### [新闻标题](https://www.ceec.net.cn/article.html)
**发布时间：** 2026-03-21

精华摘要（约150字）...

---

## 中电工程

...
```

## 实现原理

### 1. 网页爬取

使用 Scrapling 的 `stealthy-fetch` 模式，支持：
- Cloudflare Turnstile 绕过
- User-Agent 轮换
- Cookie 管理
- 代理支持（可选）

爬取策略：
- 自动检测网站类型（JavaScript vs 简单HTML）
- JavaScript网站：使用Scrapling的`--browser`模式
- 简单HTML网站：使用Scrapling的`--format markdown`模式
- 优先使用 `get` 模式（快速）
- 如果失败，切换到 `fetch` 模式（动态内容）
- 仍然失败则使用 `stealthy-fetch`（绕过反爬）

### 2. 内容提取

自动识别常见的新闻列表结构：
- 新闻标题（`h1`、`h2`、`h3` 或 `.title`、`.news-title` 等）
- 发布时间（`.date`、`.time`、`.publish-time` 等）
- 新闻链接（`a` 标签）
- 摘要内容（`.summary`、`.desc`、`.abstract` 等）

#### 新闻详情页爬取

新增功能：自动爬取每条新闻的详情页内容：
- 优先使用 `defuddle` 获取页面正文
- 失败时回退到 `requests + BeautifulSoup`
- 自动清理多余空白和干扰元素
- 限制内容长度为5000字符

### 3. 摘要生成

每条新闻生成约150字的精华摘要：

#### AI 摘要生成（优先）

- 使用 GLM-4.7 模型生成高质量摘要
- API token 通过本地服务 `http://127.0.0.1:53699/get_token` 自动获取
- 摘要限制在150-200字
- 基于新闻正文内容提炼核心信息
- 保留关键信息（时间、地点、人物、事件）

#### 简单摘要（备用）

如果 AI 服务不可用，使用备用方案：
- 基于原文内容进行提炼
- 保留核心信息（时间、地点、人物、事件）
- 控制在 130-170 字之间
- 在句号处智能截断

### 4. 格式化输出

使用 Obsidian Flavored Markdown 美化输出：

#### 新增格式特性

- 使用 callout 样式展示重要信息（`> [!info]`、`> [!important]`、`> [!summary]`、`> [!quote]`）
- 按日期分组展示新闻
- 按网站分组统计数量
- 生成统计表格
- 使用 wikilinks 链接原文
- 添加标签 `#中国能建 #新闻 #企业动态`
- 前置属性（frontmatter）
- 标签系统
- 内部链接
- 引用块
- 高亮文本

## 注意事项

1. **只爬取指定网站** - 严格按照清单中的15个网站进行爬取，不扩展到其他网站
2. **日期过滤** - 只保留昨天和今天发布的新闻（根据发布时间字段判断）
3. **失败处理** - 如果某个网站爬取失败，记录错误后继续爬取其他网站
4. **文件保存** - 自动保存到 Obsidian 日记目录，文件名格式：`能建新闻汇总 YYYY-MM-DD 至 YYYY-MM-DD.md`

## 依赖项

- Python 3.10+
- scrapling>=0.4.2
- dateutil（用于日期处理）

### 安装依赖

```bash
pip install "scrapling[all]>=0.4.2" python-dateutil
```

### 初始化 Scrapling

```bash
scrapling install --force
```

## 配置文件

创建配置文件 `~/.agents/skills/getnews/config.yaml`（可选）：

```yaml
obsidian_vault: "/Users/chenli/Library/Mobile Documents/iCloud~md~obsidian/Documents/iCloud笔记本"
diary_folder: "日记"
max_summary_length: 150
min_summary_length: 130
timeout: 30
```

## 故障排除

### 爬取失败

如果所有网站都无法爬取，可能是：
- 网络连接问题
- Scrapling 未正确安装
- 网站结构发生重大变化

查看日志输出以了解具体错误信息。

### 摘要不准确

如果生成的摘要质量不佳，可以：
- 调整 `max_summary_length` 和 `min_summary_length` 参数
- 检查网站是否提供了专门的摘要字段
- 手动编辑生成的笔记

## 扩展功能

可以进一步扩展的功能：
- 邮件通知（爬取完成后发送邮件）
- 定时任务（使用 cron 自动每天运行）
- 增量更新（只爬取新内容）
- 多语言支持（自动翻译成英文）
