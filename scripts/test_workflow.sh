#!/bin/bash

# 测试每日KNN工作流脚本
# =======================
#
# 功能：手动测试工作流，不需要等到15:30
# 使用方法：bash scripts/test_workflow.sh
#
# 作者: 股票分析大师团队
# 版本: v1.0
# 创建时间: 2025-10-14

PROJECT_DIR="/Users/chenli/Desktop/AI 编程/股票分析"
BACKEND_DIR="$PROJECT_DIR/backend"

echo "=========================================="
echo "🧪 测试每日KNN工作流"
echo "=========================================="
echo ""

cd "$BACKEND_DIR" || {
    echo "❌ 错误: 无法进入后端目录"
    exit 1
}

echo "执行工作流脚本..."
echo ""

python3 -m app.tasks.daily_knn_workflow

EXIT_CODE=$?

echo ""
if [ $EXIT_CODE -eq 0 ]; then
    echo "✅ 测试成功"
else
    echo "❌ 测试失败 (退出码: $EXIT_CODE)"
fi

exit $EXIT_CODE

