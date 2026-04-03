# GetNews - 能建新闻爬取技能

自动爬取中国能建集团及其下属设计院的官网新闻，整理成结构化的 Obsidian 笔记。

## 📋 功能特点

- ✅ 支持 15 个中国能建相关网站
- ✅ 自动提取标题和精华摘要（约150字）
- ✅ 使用 Scrapling 绕过反爬措施
- ✅ 生成 Obsidian Flavored Markdown 格式
- ✅ 自动保存到 Obsidian 日记目录
- ✅ 支持自定义日期范围

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install "scrapling[all]>=0.4.2" python-dateutil
```

### 2. 初始化 Scrapling

```bash
scrapling install --force
```

### 3. 运行脚本

```bash
python ~/.agents/skills/getnews/getnews.py
```

## 📖 使用方法

### 基本用法

爬取最近 2 天（昨天和今天）的新闻：

```bash
python ~/.agents/skills/getnews/getnews.py
```

### 指定天数

爬取最近 3 天的新闻：

```bash
python ~/.agents/skills/getnews/getnews.py --days 3
```

### 指定日期范围

```bash
python ~/.agents/skills/getnews/getnews.py --start 2026-03-18 --end 2026-03-20
```

### 只爬取特定网站

```bash
python ~/.agents/skills/getnews/getnews.py --site 中国能建 中电工程
```

## 📁 输出位置

笔记自动保存到：
```
/Users/chenli/Library/Mobile Documents/iCloud~md~obsidian/Documents/iCloud笔记本/日记/
```

文件名格式：`能建新闻汇总 YYYY-MM-DD 至 YYYY-MM-DD.md`

## 🌐 支持的网站

1. 中国能建
2. 中电工程
3. 东北院
4. 华东院
5. 中南院
6. 西北院
7. 西南院
8. 华北院
9. 广东院
10. 国际公司
11. 山西院
12. 江苏院
13. 浙江院
14. 安徽院
15. 湖南院

## 🔧 配置

可以编辑 `config.yaml` 文件来自定义配置（可选）：

```yaml
obsidian_vault: "/Users/chenli/Library/Mobile Documents/iCloud~md~obsidian/Documents/iCloud笔记本"
diary_folder: "日记"
max_summary_length: 150
min_summary_length: 130
timeout: 30
```

## 📝 输出格式示例

```markdown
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

```

## ⚠️ 注意事项

1. **只爬取指定网站** - 严格按照清单中的15个网站进行爬取
2. **依赖 Scrapling** - 确保 scrapling 已正确安装和初始化
3. **网络连接** - 需要稳定的网络连接
4. **日期过滤** - 根据发布时间自动过滤，只保留指定日期范围内的新闻

## 🐛 故障排除

### 爬取失败

如果所有网站都无法爬取：

1. 检查网络连接
2. 确保 scrapling 已安装：`pip install scrapling[all]`
3. 初始化 scrapling：`scrapling install --force`
4. 查看日志输出以了解具体错误

### 摘要质量不佳

如果生成的摘要质量不佳：

1. 调整配置文件中的 `max_summary_length` 和 `min_summary_length`
2. 检查网站是否提供了专门的摘要字段
3. 手动编辑生成的 Obsidian 笔记

### 找不到新闻

如果没有找到符合条件的新闻：

1. 检查日期范围是否正确
2. 查看日志，确认哪些网站成功爬取
3. 某些网站可能暂时没有更新新闻

## 🔄 扩展功能

可以进一步扩展的功能：

- 邮件通知（爬取完成后发送邮件）
- 定时任务（使用 cron 自动每天运行）
- 增量更新（只爬取新内容）
- 多语言支持（自动翻译成英文）
- 图片下载（保存新闻中的图片）

## 📄 文件说明

- `SKILL.md` - 技能文档（详细说明）
- `getnews.py` - 主脚本
- `config.yaml` - 配置文件（可选）
- `README.md` - 使用说明（本文件）

## 📞 支持

如果遇到问题，请查看：
1. SKILL.md - 详细的实现说明
2. 日志输出 - 查看具体错误信息
3. Scrapling 文档 - https://github.com/D4Vinci/Scrapling

## 📜 许可证

此技能仅供个人学习使用，请遵守相关网站的robots.txt和版权声明。
