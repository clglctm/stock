#!/usr/bin/env bash

# 全自动股票分析脚本
# ==================
# 依次执行完整的股票分析流程：
# 1. 数据下载
# 2. KNN 预测 + LSTM 预测（并行）
# 3. 交叉比对
# 4. AI 分析
# 5. 神奇九转计算
# 6. DQN 训练（10 个终端并行）
#
# 使用方法：
# ./全自动股票分析.sh
#   不指定参数：智能模式（根据 17:30 时间自动判断）
# 或指定数据下载选项：
# ./全自动股票分析.sh [1|2|3]
#   1: 全量下载（2022-01-01 到今天）
#   2: 本年下载
#   3: 最近 7 天（默认）
#
# 作者：股票分析系统
# 版本：v1.0

set -euo pipefail

# ================================
# 配置
# ================================
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

# 数据库连接
DB_URL="postgresql://chenli:011235@127.0.0.1:5432/stock_analysis"

# 数据下载选项（默认：智能模式 - 根据当前时间自动判断）
# 1: 强制全量下载（2022-01-01 到今天）
# 2: 强制本年下载
# 3: 强制最近 7 天下载
# 不指定：智能模式（根据 17:30 时间自动判断）
DOWNLOAD_OPTION="${1:-}"

# Python 路径配置
PYTHON_BIN="python3"
if [ -x "$SCRIPT_DIR/backend/venv_clean/bin/python" ]; then
    PYTHON_BIN="$SCRIPT_DIR/backend/venv_clean/bin/python"
elif [ -x "$SCRIPT_DIR/venv_clean/bin/python" ]; then
    PYTHON_BIN="$SCRIPT_DIR/venv_clean/bin/python"
fi

# 后端目录
BACKEND_DIR="$SCRIPT_DIR/backend"
VENV_DIR="$BACKEND_DIR/venv_clean"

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

# 在新终端中打开脚本
run_in_new_terminal() {
    local script_name="$1"
    local title="${2:-$script_name}"
    osascript -e "tell application \"Terminal\" to do script \"cd '$SCRIPT_DIR' && ./'$script_name'\"" 2>/dev/null || true
}

# ================================
# 执行流程
# ================================

separator
echo "全自动股票分析流程"
echo "开始时间：$(date '+%Y-%m-%d %H:%M:%S')"
separator

# 设置环境变量
export PYTHONPATH="$SCRIPT_DIR/backend${PYTHONPATH:+:$PYTHONPATH}"
export DB_URL_OVERRIDE="$DB_URL"
export DATABASE_URL="$DB_URL"

# ============================================================================
# Step 1: 数据下载
# ============================================================================
step_title "Step 1/6: 数据下载"

# 判断下载模式
if [ -n "$DOWNLOAD_OPTION" ]; then
    # 用户指定了选项，使用传统模式
    if [ "$DOWNLOAD_OPTION" = "1" ]; then
        START_DATE="2022-01-01"
        log "使用全量下载：2022-01-01 到今天"
    elif [ "$DOWNLOAD_OPTION" = "2" ]; then
        START_DATE="$("$PYTHON_BIN" -c 'from datetime import date; print(f"{date.today().year}-01-01")')"
        log "使用本年下载：${START_DATE} 到今天"
    else
        START_DATE="$("$PYTHON_BIN" -c 'from datetime import date, timedelta; print((date.today() - timedelta(days=6)).isoformat())')"
        log "使用最近 7 天下载：${START_DATE} 到今天"
    fi
    END_DATE="$("$PYTHON_BIN" -c 'from datetime import date; print(date.today().isoformat())')"
    export WINDOW_START="$START_DATE"
    export WINDOW_END="$END_DATE"
    log "下载范围：${START_DATE} 至 ${END_DATE}"
else
    # 智能模式：由 Python 脚本根据当前时间自动判断
    log "使用智能下载模式（根据当前时间自动判断）"
    log "规则：17:30 后下载 3 天内数据，17:30 前检查并补充 7 天内缺失数据"
fi

log "正在下载数据..."

# 调用优化版下载脚本
"$PYTHON_BIN" "$BACKEND_DIR/scripts/optimized_data_download.py"
DOWNLOAD_EXIT_CODE=$?

if [ $DOWNLOAD_EXIT_CODE -ne 0 ]; then
    log_error "数据下载失败（退出码：$DOWNLOAD_EXIT_CODE），流程终止"
    exit 1
fi
log_success "数据下载完成"

# ============================================================================
# Step 2: KNN 预测 + LSTM-KNN 预测（并行）
# ============================================================================
step_title "Step 2/6: KNN 预测 + LSTM 预测（并行）"

# 信号处理函数：优雅终止子进程
cleanup_subprocesses() {
    log_warn "收到中断信号，正在停止预测进程..."

    # 使用进程组终止（确保子进程也被终止）
    if [ -n "${KNN_PID:-}" ] && kill -0 "$KNN_PID" 2>/dev/null; then
        log "停止 KNN 预测进程 (PID: $KNN_PID)..."
        # 尝试使用进程组终止
        PGID=$(ps -o pgid= ${KNN_PID} 2>/dev/null | tr -d ' ' || echo "")
        if [ -n "$PGID" ] && [ "$PGID" != "$$" ]; then
            kill -15 -"$PGID" 2>/dev/null || true
        fi
        # 如果进程组终止失败，尝试直接终止
        kill -15 "$KNN_PID" 2>/dev/null || kill -9 "$KNN_PID" 2>/dev/null || true
    fi

    if [ -n "${LSTM_PID:-}" ] && kill -0 "$LSTM_PID" 2>/dev/null; then
        log "停止 LSTM 预测进程 (PID: $LSTM_PID)..."
        # 尝试使用进程组终止
        PGID=$(ps -o pgid= ${LSTM_PID} 2>/dev/null | tr -d ' ' || echo "")
        if [ -n "$PGID" ] && [ "$PGID" != "$$" ]; then
            kill -15 -"$PGID" 2>/dev/null || true
        fi
        # 如果进程组终止失败，尝试直接终止
        kill -15 "$LSTM_PID" 2>/dev/null || kill -9 "$LSTM_PID" 2>/dev/null || true
    fi

    # 等待子进程退出
    wait ${KNN_PID:-} 2>/dev/null || true
    wait ${LSTM_PID:-} 2>/dev/null || true

    log_warn "预测进程已停止"
    exit 130  # 130 是 Ctrl+C 的标准退出码
}

# 注册信号处理
trap cleanup_subprocesses SIGINT SIGTERM

log "启动 KNN 预测..."
# 使用 v2 增强服务进行 KNN 预测（高级特征、多距离度量、自适应算法）
(echo "[KNN] 脚本启动时间：$(date '+%H:%M:%S.%3N')" && USE_V2_ENHANCED=true PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 /bin/bash "$SCRIPT_DIR/KNN.sh" 2>&1) &
KNN_PID=$!
log "KNN 预测进程 PID: $KNN_PID"

log "启动 LSTM 预测..."
(echo "[LSTM] 脚本启动时间：$(date '+%H:%M:%S.%3N')" && PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 /bin/bash "$SCRIPT_DIR/LSTM.sh" 2>&1) &
LSTM_PID=$!
log "LSTM 预测进程 PID: $LSTM_PID"

log "等待两个预测脚本完成..."
log "提示：按 Ctrl + C 可随时中断"

# 临时禁用 set -e 和 set -u，避免 wait 命令导致脚本提前退出
set +e
set +u

# 等待 KNN 进程（带超时检查）
wait ${KNN_PID} 2>/dev/null
KNN_EXIT_CODE=$?

# 等待 LSTM 进程（带超时检查）
wait ${LSTM_PID} 2>/dev/null
LSTM_EXIT_CODE=$?

set -e
set -u

# 打印进程退出状态
log "KNN 进程退出码: ${KNN_EXIT_CODE:-unknown}"
log "LSTM 进程退出码: ${LSTM_EXIT_CODE:-unknown}"

if [ "${KNN_EXIT_CODE:-0}" -ne 0 ]; then
    log_warn "KNN 预测失败（退出码：${KNN_EXIT_CODE}）"
fi

if [ "${LSTM_EXIT_CODE:-0}" -ne 0 ]; then
    log_warn "LSTM-KNN 预测失败（退出码：${LSTM_EXIT_CODE}）"
fi

if [ "${KNN_EXIT_CODE:-0}" -ne 0 ] || [ "${LSTM_EXIT_CODE:-0}" -ne 0 ]; then
    log_error "至少一个预测脚本失败，流程终止"
    exit 1
fi

log_success "KNN 预测 + LSTM 预测完成"

# ============================================================================
# Step 3: 交叉比对
# ============================================================================
step_title "Step 3/6: 交叉比对"

log "运行 重新交叉比对.sh..."
./重新交叉比对.sh
if [ $? -ne 0 ]; then
    log_error "交叉比对失败，流程终止"
    exit 1
fi
log_success "交叉比对完成"

# ============================================================================
# Step 4: AI 分析
# ============================================================================
step_title "Step 4/6: AI 分析"

log "运行 重新 AI 分析.sh..."
./"重新 AI 分析.sh"
if [ $? -ne 0 ]; then
    log_error "AI 分析失败，流程终止"
    exit 1
fi
log_success "AI 分析完成"

# ============================================================================
# Step 5: 神奇九转计算
# ============================================================================
step_title "Step 5/6: 神奇九转计算"

log "运行 神奇九转.sh..."
./神奇九转.sh
if [ $? -ne 0 ]; then
    log_error "神奇九转计算失败，流程终止"
    exit 1
fi
log_success "神奇九转计算完成"

# ============================================================================
# Step 6: DQN 训练（10 个终端并行）
# ============================================================================
step_title "Step 6/6: DQN 训练（10 个终端并行）"

# 获取股票代码
log "从 today_stocks 表获取最新 10 支股票代码..."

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
    log_warn "未找到股票代码，跳过 DQN 训练步骤"
    log_warn "可以稍后手动执行 DQN.sh 进行训练"
else
    log "找到股票代码：$STOCK_CODES"
    log "正在打开 10 个新终端执行 DQN 训练..."

    # 为每个股票代码打开一个新终端
    INDEX=1
    for STOCK_CODE in $STOCK_CODES; do
        log "  [$INDEX/10] 打开终端训练股票：$STOCK_CODE"
        osascript -e "tell application \"Terminal\" to do script \"cd '$SCRIPT_DIR' && ./'DQN.sh' '$STOCK_CODE'\"" &
        sleep 0.5  # 避免同时打开太多终端
        INDEX=$((INDEX + 1))
    done

    log_success "DQN 训练终端已启动（共 10 个）"
fi

# ================================
# 完成
# ================================

echo ""
separator
log "全自动股票分析流程完成！"
log "结束时间：$(date '+%Y-%m-%d %H:%M:%S')"
if [ -n "$STOCK_CODES" ]; then
    log "注意：DQN 训练正在 10 个独立终端中运行，请等待其完成"
fi
separator
