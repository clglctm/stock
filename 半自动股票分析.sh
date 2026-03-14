#!/usr/bin/env bash

set -euo pipefail

# ================================
# 配置
# ================================
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

# 数据库连接
DB_URL="postgresql://chenli:011235@127.0.0.1:5432/stock_analysis"

# Python路径配置
PYTHON_BIN="python3"
if [ -x "$SCRIPT_DIR/backend/venv_clean/bin/python" ]; then
    PYTHON_BIN="$SCRIPT_DIR/backend/venv_clean/bin/python"
elif [ -x "$SCRIPT_DIR/venv_clean/bin/python" ]; then
    PYTHON_BIN="$SCRIPT_DIR/venv_clean/bin/python"
fi

# ================================
# 工具函数
# ================================

# 打印带时间戳的消息
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1"
}

# 打印分隔线
separator() {
    echo "========================================"
}

# 打印步骤标题
step_title() {
    echo ""
    separator
    echo "$1"
    separator
    echo ""
}

# 打印成功消息
log_success() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] ✅ $1"
}

# 打印警告消息
log_warn() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] ⚠️  $1"
}

# 打印错误消息
log_error() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] ❌ $1" >&2
}

# ================================
# 执行流程
# ================================

separator
echo "半自动股票分析流程"
echo "开始时间: $(date '+%Y-%m-%d %H:%M:%S')"
separator

# 设置环境变量
export PYTHONPATH="$SCRIPT_DIR/backend${PYTHONPATH:+:$PYTHONPATH}"
export DB_URL_OVERRIDE="$DB_URL"
export DATABASE_URL="$DB_URL"

# ============================================================================
# Step 1: 交叉比对
# ============================================================================
step_title "Step 1/4: 交叉比对"

log "运行 重新交叉比对.sh..."
./重新交叉比对.sh
if [ $? -ne 0 ]; then
    log_error "交叉比对失败，流程终止"
    exit 1
fi
log_success "交叉比对完成"

# ============================================================================
# Step 2: AI分析
# ============================================================================
step_title "Step 2/4: AI分析"

log "运行 重新 AI 分析.sh..."
./"重新 AI 分析.sh"
if [ $? -ne 0 ]; then
    log_error "AI分析失败，流程终止"
    exit 1
fi
log_success "AI分析完成"

# ============================================================================
# Step 3: 神奇九转计算
# ============================================================================
step_title "Step 3/4: 神奇九转计算"

log "运行 神奇九转.sh..."
./神奇九转.sh
if [ $? -ne 0 ]; then
    log_error "神奇九转计算失败，流程终止"
    exit 1
fi
log_success "神奇九转计算完成"

# ============================================================================
# Step 4: DQN训练（10个终端并行）
# ============================================================================
step_title "Step 4/4: DQN训练（10个终端并行）"

# 获取股票代码
log "从 today_stocks 表获取最新日期的10支股票代码..."

STOCK_CODES=$(
"$PYTHON_BIN" - << 'PY'
import os
import sys
from sqlalchemy import create_engine, text

DB_URL = os.environ.get("DB_URL_OVERRIDE", "postgresql://chenli:011235@127.0.0.1:5432/stock_analysis")
engine = create_engine(DB_URL)

with engine.connect() as conn:
    result = conn.execute(text("SELECT stock_code FROM today_stocks ORDER BY created_at DESC LIMIT 10"))
    codes = [row[0] for row in result]
    print(" ".join(codes))
PY
)

if [ -z "$STOCK_CODES" ]; then
    log_warn "未找到股票代码，跳过DQN训练步骤"
    log_warn "可以稍后手动执行 DQN_Training.sh 进行训练"
else
    log "找到股票代码: $STOCK_CODES"
    log "正在打开10个新终端执行DQN训练..."

    # 为每个股票代码打开一个新终端
    INDEX=1
    for STOCK_CODE in $STOCK_CODES; do
        log "  [$INDEX/10] 打开终端训练股票: $STOCK_CODE"
        osascript -e "tell application \"Terminal\" to do script \"cd '$SCRIPT_DIR' && ./'DQN_Training.sh' '$STOCK_CODE'\"" &
        sleep 0.5  # 避免同时打开太多终端
        INDEX=$((INDEX + 1))
    done

    log_success "DQN训练终端已启动（共10个）"
fi

# ================================
# 完成
# ================================

echo ""
separator
log "半自动股票分析流程完成！"
log "结束时间: $(date '+%Y-%m-%d %H:%M:%S')"
if [ -n "$STOCK_CODES" ]; then
    log "注意: DQN训练正在10个独立终端中运行，请等待其完成"
fi
separator
