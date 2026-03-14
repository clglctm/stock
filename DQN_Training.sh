#!/bin/bash

# DQN模型训练脚本
# ================
# 独立执行DQN模型训练的Shell脚本
#
# 功能：
# 1. 用户输入股票代码
# 2. 用户输入训练步数（默认：200000）
# 3. 用户输入最大步数max_steps（默认：252）
# 4. 验证数据可用性（需要至少200天数据）
# 5. 执行模型训练
# 6. 模型命名：股票名称_YYYYMMDD
# 7. 保存模型到数据库供后续使用
#
# 使用方法：
# ./DQN_Training.sh
#   交互式输入所有参数
#
# 或直接指定股票代码（其他参数交互式输入）：
# ./DQN_Training.sh 600519
#
# 作者: 股票分析系统
# 版本: v2.0
# 创建时间: 2025-11-06
# 更新说明: v2.0 - 集成方向准确性优化方案，大幅提升方向预测准确率

# 设置项目路径
PROJECT_DIR="/Users/chenli/Desktop/AI 编程/股票分析"
BACKEND_DIR="$PROJECT_DIR/backend"
LOG_DIR="$PROJECT_DIR/logs"
PYTHON_BIN="$BACKEND_DIR/venv/bin/python"

# 创建日志目录
mkdir -p "$LOG_DIR"

# 设置日志文件
DATE_STR=$(date +%Y%m%d_%H%M%S)
LOG_FILE="$LOG_DIR/dqn_training_${DATE_STR}.log"

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 打印带颜色的消息
print_info() {
    echo -e "${BLUE}[信息]${NC} $1" | tee -a "$LOG_FILE"
}

print_success() {
    echo -e "${GREEN}[成功]${NC} $1" | tee -a "$LOG_FILE"
}

print_warning() {
    echo -e "${YELLOW}[警告]${NC} $1" | tee -a "$LOG_FILE"
}

print_error() {
    echo -e "${RED}[错误]${NC} $1" | tee -a "$LOG_FILE"
}

# 记录开始时间
echo "========================================" | tee -a "$LOG_FILE"
echo "DQN模型训练脚本 v2.0" | tee -a "$LOG_FILE"
echo "方向准确性优化版本" | tee -a "$LOG_FILE"
echo "开始时间: $(date '+%Y-%m-%d %H:%M:%S')" | tee -a "$LOG_FILE"
echo "========================================" | tee -a "$LOG_FILE"
echo "" | tee -a "$LOG_FILE"

# 显示优化方案说明
print_info "✅ 方向准确性优化方案已启用："
echo "  - 方向准确性奖励权重: 75% (主导)" | tee -a "$LOG_FILE"
echo "  - 资产变化奖励权重: 25%" | tee -a "$LOG_FILE"
echo "  - 多步方向评估: T+1天、T+3天、T+5天" | tee -a "$LOG_FILE"
echo "  - 方向特征增强: 7个新特征（方向一致性、趋势强度、动量等）" | tee -a "$LOG_FILE"
echo "  - 评估指标: 包含详细的方向准确率统计" | tee -a "$LOG_FILE"
echo "" | tee -a "$LOG_FILE"

# 检查Python环境
if ! command -v "$PYTHON_BIN" &> /dev/null; then
    print_error "未找到Python3，请先安装Python3"
    exit 1
fi

# 进入后端目录
cd "$BACKEND_DIR" || {
    print_error "无法进入后端目录 $BACKEND_DIR"
    exit 1
}

# 固定配置参数（简化版，无需用户选择）
TOTAL_TIMESTEPS=200000
MAX_STEPS=252
REQUIRED_DAYS=200

# 获取股票代码
if [ $# -ge 1 ]; then
    # 从命令行参数获取股票代码
    STOCK_CODE=$(echo "$1" | tr '[:lower:]' '[:upper:]')
    print_info "使用命令行参数中的股票代码: $STOCK_CODE"
else
    # 交互式输入股票代码
    echo ""
    print_info "请输入股票代码（6位或8位字母数字组合，例如：600519、SZ000001）:"
    read -r STOCK_CODE
    STOCK_CODE=$(echo "$STOCK_CODE" | tr '[:lower:]' '[:upper:]')
fi

# 验证股票代码格式
if [ -z "$STOCK_CODE" ]; then
    print_error "股票代码不能为空"
    exit 1
fi

if ! [[ "$STOCK_CODE" =~ ^[A-Z0-9]{6}$ || "$STOCK_CODE" =~ ^[A-Z0-9]{8}$ ]]; then
    print_error "无效的股票代码格式: $STOCK_CODE"
    print_error "股票代码需为6位或8位字母数字组合（不区分大小写）"
    exit 1
fi

# 显示训练配置信息
echo ""
print_info "训练配置信息:"
echo "  - 股票代码: $STOCK_CODE" | tee -a "$LOG_FILE"
echo "  - 训练步数: $TOTAL_TIMESTEPS" | tee -a "$LOG_FILE"
echo "  - 最大步数: $MAX_STEPS" | tee -a "$LOG_FILE"
echo "  - 数据要求: 至少 ${REQUIRED_DAYS} 天历史数据" | tee -a "$LOG_FILE"
echo "  - 模型命名: 股票名称_YYYYMMDD" | tee -a "$LOG_FILE"
echo ""
print_info "优化配置参数:"
echo "  - 奖励类型: 方向准确性主导 (direction_accuracy_focused)" | tee -a "$LOG_FILE"
echo "  - 方向准确性权重: 75%" | tee -a "$LOG_FILE"
echo "  - 资产变化权重: 25%" | tee -a "$LOG_FILE"
echo "  - 方向评估窗口: 1天、3天、5天" | tee -a "$LOG_FILE"
echo "  - 状态特征维度: 33维（包含7个方向特征）" | tee -a "$LOG_FILE"
echo "  - 训练模式: 启用（支持方向准确性奖励计算）" | tee -a "$LOG_FILE"
echo ""
print_info "训练完成后将自动执行方向预测并更新 today_stocks 表"
echo ""

# 执行训练脚本
print_info "开始执行训练..."
echo ""

"$PYTHON_BIN" "$BACKEND_DIR/scripts/dqn_training.py" "$STOCK_CODE" "$TOTAL_TIMESTEPS" "$MAX_STEPS" "$REQUIRED_DAYS" 2>&1 | tee -a "$LOG_FILE"
EXIT_CODE=${PIPESTATUS[0]}

echo ""
echo "========================================" | tee -a "$LOG_FILE"
if [ $EXIT_CODE -eq 0 ]; then
    print_success "训练完成: $(date '+%Y-%m-%d %H:%M:%S')"
    print_success "日志文件: $LOG_FILE"
    echo "" | tee -a "$LOG_FILE"
    print_info "训练结果已保存，请查看以下信息："
    echo "  - 模型文件: backend/models/dqn/${STOCK_CODE}/" | tee -a "$LOG_FILE"
    echo "  - 数据库记录: dqn_model_versions 表" | tee -a "$LOG_FILE"
    echo "  - 方向准确率指标: 见 evaluation_metrics（含 direction_accuracy_*）" | tee -a "$LOG_FILE"
    echo "" | tee -a "$LOG_FILE"
    print_info "可以使用评估API查看详细的方向准确率统计"
else
    print_error "训练失败: $(date '+%Y-%m-%d %H:%M:%S')"
    print_error "错误码: $EXIT_CODE"
    print_error "请查看日志文件: $LOG_FILE"
    echo "" | tee -a "$LOG_FILE"
    print_warning "常见问题排查："
    echo "  1. 检查数据是否充足（当前档位需至少 ${REQUIRED_DAYS} 天历史数据）" | tee -a "$LOG_FILE"
    echo "  2. 检查数据库连接是否正常" | tee -a "$LOG_FILE"
    echo "  3. 检查Python环境和依赖包是否正确安装" | tee -a "$LOG_FILE"
fi
echo "========================================" | tee -a "$LOG_FILE"

# 保留最近30天的日志
find "$LOG_DIR" -name "dqn_training_*.log" -mtime +30 -delete 2>/dev/null

exit $EXIT_CODE

