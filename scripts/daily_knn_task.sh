#!/bin/bash

# 每日KNN工作流定时任务脚本
# ===========================
# 
# 功能：每天15:30执行KNN完整工作流
# 1. 更新Magic Sort股票数据
# 2. 验证昨天的预测
# 3. 优化算法（条件触发）
# 4. 执行新一轮预测
#
# 使用方法：
# crontab -e
# 添加行: 30 15 * * * /Users/chenli/Desktop/AI\ 编程/股票分析/scripts/daily_knn_task.sh
#
# 作者: 股票分析大师团队
# 版本: v1.0
# 创建时间: 2025-10-14

# 设置项目路径
PROJECT_DIR="/Users/chenli/Desktop/AI 编程/股票分析"
BACKEND_DIR="$PROJECT_DIR/backend"
LOG_DIR="$PROJECT_DIR/logs"
PYTHON_BIN="python3"

# 创建日志目录
mkdir -p "$LOG_DIR"

# 设置日志文件
DATE_STR=$(date +%Y%m%d)
LOG_FILE="$LOG_DIR/daily_knn_workflow_${DATE_STR}.log"

# 记录开始时间
echo "========================================" >> "$LOG_FILE"
echo "每日KNN工作流开始: $(date '+%Y-%m-%d %H:%M:%S')" >> "$LOG_FILE"
echo "========================================" >> "$LOG_FILE"

# 进入后端目录
cd "$BACKEND_DIR" || {
    echo "❌ 错误: 无法进入后端目录 $BACKEND_DIR" >> "$LOG_FILE"
    exit 1
}

# 执行工作流脚本
$PYTHON_BIN -m app.tasks.daily_knn_workflow >> "$LOG_FILE" 2>&1
EXIT_CODE=$?

# 记录结束时间和状态
echo "" >> "$LOG_FILE"
echo "========================================" >> "$LOG_FILE"
if [ $EXIT_CODE -eq 0 ]; then
    echo "✅ 每日KNN工作流成功: $(date '+%Y-%m-%d %H:%M:%S')" >> "$LOG_FILE"
else
    echo "❌ 每日KNN工作流失败: $(date '+%Y-%m-%d %H:%M:%S')" >> "$LOG_FILE"
    echo "   错误码: $EXIT_CODE" >> "$LOG_FILE"
fi
echo "========================================" >> "$LOG_FILE"

# 保留最近7天的日志
find "$LOG_DIR" -name "daily_knn_workflow_*.log" -mtime +7 -delete

exit $EXIT_CODE

