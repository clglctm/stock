#!/bin/bash

# Cron定时任务安装脚本
# =====================
#
# 功能：安装每日KNN工作流的定时任务
# 执行时间：每天15:30
#
# 使用方法：
# bash scripts/install_cron.sh
#
# 作者: 股票分析大师团队
# 版本: v1.0
# 创建时间: 2025-10-14

# 设置项目路径（使用绝对路径）
PROJECT_DIR="/Users/chenli/Desktop/AI 编程/股票分析"
SCRIPT_PATH="$PROJECT_DIR/scripts/daily_knn_task.sh"

echo "=========================================="
echo "📅 安装KNN每日工作流定时任务"
echo "=========================================="
echo ""
echo "项目路径: $PROJECT_DIR"
echo "脚本路径: $SCRIPT_PATH"
echo "执行时间: 每天 15:30"
echo ""

# 检查脚本是否存在
if [ ! -f "$SCRIPT_PATH" ]; then
    echo "❌ 错误: 脚本文件不存在 $SCRIPT_PATH"
    exit 1
fi

# 确保脚本有执行权限
chmod +x "$SCRIPT_PATH"
echo "✓ 脚本执行权限已设置"

# 创建临时cron配置文件
TEMP_CRON=$(mktemp)

# 获取当前crontab（如果存在）
crontab -l > "$TEMP_CRON" 2>/dev/null || true

# 检查是否已存在相同的任务
if grep -q "daily_knn_task.sh" "$TEMP_CRON"; then
    echo ""
    echo "⚠️  警告: 检测到已存在的KNN定时任务"
    echo ""
    echo "当前crontab中的相关任务:"
    grep "daily_knn_task.sh" "$TEMP_CRON"
    echo ""
    read -p "是否替换现有任务? (y/n): " -n 1 -r
    echo ""
    
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        # 删除旧任务
        grep -v "daily_knn_task.sh" "$TEMP_CRON" > "${TEMP_CRON}.new"
        mv "${TEMP_CRON}.new" "$TEMP_CRON"
        echo "✓ 已删除旧任务"
    else
        echo "取消安装"
        rm "$TEMP_CRON"
        exit 0
    fi
fi

# 添加新的cron任务
# 格式: 分 时 日 月 星期 命令
# 30 15 * * * = 每天15:30执行
echo "30 15 * * * $SCRIPT_PATH" >> "$TEMP_CRON"

# 安装新的crontab
crontab "$TEMP_CRON"

if [ $? -eq 0 ]; then
    echo ""
    echo "=========================================="
    echo "✅ 定时任务安装成功"
    echo "=========================================="
    echo ""
    echo "📋 当前定时任务列表:"
    crontab -l | grep -v "^#" | grep -v "^$"
    echo ""
    echo "⏰ 下次执行时间: 今天/明天 15:30"
    echo ""
    echo "📝 日志位置: $PROJECT_DIR/logs/"
    echo ""
    echo "🔧 管理命令:"
    echo "   查看定时任务: crontab -l"
    echo "   编辑定时任务: crontab -e"
    echo "   删除定时任务: crontab -r"
    echo "   查看日志: tail -f $PROJECT_DIR/logs/daily_knn_workflow_*.log"
    echo ""
else
    echo ""
    echo "❌ 定时任务安装失败"
    echo ""
fi

# 清理临时文件
rm "$TEMP_CRON"

