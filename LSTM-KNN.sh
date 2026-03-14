#!/bin/bash

# LSTM-KNN 混合模型批量预测脚本
# 功能：
# 1. 从数据库 stock_kline_data 读取历史数据进行批量建模
# 2. 执行 LSTM-KNN 训练与预测流程
# 3. 严格验证股票是否有最新交易日或上一个交易日数据，只有符合条件的股票才参与预测
# 4. 将强烈买入信号写入 lstm_knn_yc 表（每识别到10个信号自动保存一次），并输出统计信息
# 
# 注意：
# - 只有拥有最新交易日或上一个交易日数据的股票才参与预测，否则直接跳过
# - 优先使用最新交易日的数据，如果没有则使用上一个交易日的数据
# - 当前价格基于最新交易日或上一个交易日的数据，确保预测的准确性
# - 如果股票停牌或缺少最新交易日和上一个交易日的数据，将自动跳过该股票
# - 强烈买入信号采用分批保存机制：每识别到10个信号就自动保存一次，降低数据丢失风险

set -euo pipefail

# ----------------------------
# 通用函数
# ----------------------------

CURRENT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$CURRENT_DIR"
BACKEND_DIR="$PROJECT_ROOT/backend"
VENV_DIR="$BACKEND_DIR/venv_clean"
PYTHON_BIN="$VENV_DIR/bin/python"
LOG_DIR="$PROJECT_ROOT/logs"
TIMESTAMP="$(date '+%Y%m%d_%H%M%S')"
LOG_FILE="$LOG_DIR/lstm_knn_prediction_${TIMESTAMP}.log"
OUTPUT_JSON="$LOG_DIR/lstm_knn_prediction_${TIMESTAMP}.json"
PID_FILE="$LOG_DIR/lstm_knn_prediction.pid"

mkdir -p "$LOG_DIR"

exec > >(tee -a "$LOG_FILE") 2>&1

log_info() {
    echo "[INFO] $(date '+%Y-%m-%d %H:%M:%S') - $1"
}

log_warn() {
    echo "[WARN] $(date '+%Y-%m-%d %H:%M:%S') - $1"
}

log_error() {
    echo "[ERROR] $(date '+%Y-%m-%d %H:%M:%S') - $1" >&2
}

cleanup() {
    # 清理PID文件
    if [ -f "$PID_FILE" ]; then
        rm -f "$PID_FILE"
        log_info "已清理进程锁文件"
    fi
    # 清理虚拟环境
    deactivate || true
}

# 注册退出时的清理函数
trap cleanup EXIT INT TERM

check_running_instance() {
    # 检查是否有正在运行的实例
    if [ -f "$PID_FILE" ]; then
        local old_pid=$(cat "$PID_FILE" 2>/dev/null || echo "")
        if [ -n "$old_pid" ] && kill -0 "$old_pid" 2>/dev/null; then
            log_error "检测到已有实例正在运行 (PID: $old_pid)"
            log_error "如果确认该进程已停止，请删除锁文件: $PID_FILE"
            exit 1
        else
            # PID文件存在但进程不存在，清理过期的PID文件
            log_warn "发现过期的PID文件，正在清理..."
            rm -f "$PID_FILE"
        fi
    fi
    
    # 检查是否有同名Python进程在运行
    local running_pids=$(pgrep -f "run_lstm_knn_prediction.py" 2>/dev/null || true)
    if [ -n "$running_pids" ]; then
        log_error "检测到 run_lstm_knn_prediction.py 进程正在运行 (PIDs: $running_pids)"
        log_error "请先停止现有进程或等待其完成"
        exit 1
    fi
    
    # 创建PID文件
    echo $$ > "$PID_FILE"
    log_info "已创建进程锁文件 (PID: $$)"
}

show_banner() {
    echo ""
    echo "🚀 LSTM-KNN 混合模型批量预测"
    echo "========================================"
    echo "📅 启动时间: $(date '+%Y-%m-%d %H:%M:%S')"
    echo "📁 项目目录: $PROJECT_ROOT"
    echo "📝 日志文件: $LOG_FILE"
    echo "========================================"
    echo ""
}

usage() {
    cat <<EOF
用法: $(basename "$0") [-p period] [-d horizons] [-w workers] [-v]

选项:
  -p period     股票数据周期，默认为 daily
  -d horizons   预测天数列表，逗号分隔，默认为 1,2,3
  -w workers    并行工作线程数，默认根据脚本内部策略自动选择
  -v            启用详细日志
  -h            显示本帮助信息
EOF
}

# ----------------------------
# 参数解析
# ----------------------------

PERIOD="daily"
HORIZONS="1,2,3"
WORKERS=""
VERBOSE_FLAG=""

while getopts ":p:d:w:vh" opt; do
    case $opt in
        p) PERIOD="$OPTARG" ;;
        d) HORIZONS="$OPTARG" ;;
        w) WORKERS="$OPTARG" ;;
        v) VERBOSE_FLAG="--verbose" ;;
        h)
            usage
            exit 0
            ;;
        :)
            log_error "参数 -$OPTARG 需要值"
            usage
            exit 1
            ;;
        \?)
            log_error "未知参数: -$OPTARG"
            usage
            exit 1
            ;;
    esac
done

# 计算默认工作线程数（若未指定）
if [ -z "$WORKERS" ]; then
    if [ -x "$PYTHON_BIN" ]; then
        WORKERS="$("$PYTHON_BIN" - <<'PY'
try:
    import os
    cpu_count = os.cpu_count() or 4
    print(max(1, min(cpu_count, 8)))
except Exception:
    print(4)
PY
)"
    elif command -v python3 >/dev/null 2>&1; then
        WORKERS="$(python3 - <<'PY'
try:
    import os
    cpu_count = os.cpu_count() or 4
    print(max(1, min(cpu_count, 8)))
except Exception:
    print(4)
PY
)"
    else
        WORKERS=4
    fi
fi

if ! [[ "$WORKERS" =~ ^[0-9]+$ ]] || [ "$WORKERS" -le 0 ]; then
    log_error "无效的工作线程数: $WORKERS"
    exit 1
fi

# ----------------------------
# 环境检查
# ----------------------------

show_banner

# 检查是否有正在运行的实例
check_running_instance

if [ ! -x "$PYTHON_BIN" ]; then
    log_error "未找到 Python 可执行文件: $PYTHON_BIN"
    exit 1
fi

if [ ! -f "$BACKEND_DIR/scripts/run_lstm_knn_prediction.py" ]; then
    log_error "缺少后端脚本: backend/scripts/run_lstm_knn_prediction.py"
    exit 1
fi

export PROJECT_ROOT="$PROJECT_ROOT"
export DATABASE_URL="${DATABASE_URL:-postgresql://chenli:011235@127.0.0.1:5432/stock_analysis}"
export ENVIRONMENT="${ENVIRONMENT:-development}"

log_info "环境检查通过，开始执行预测流程"
log_info "参数: period=$PERIOD horizons=$HORIZONS workers=$WORKERS verbose=${VERBOSE_FLAG:+yes}"
log_info "注意: 系统将严格验证股票是否有最新交易日或上一个交易日数据，只有符合条件的股票才参与预测"

START_TS=$(date +%s)

# ----------------------------
# 执行预测
# ----------------------------

log_info "激活虚拟环境: $VENV_DIR"
source "$VENV_DIR/bin/activate"

log_info "启动 LSTM-KNN 批量预测..."
log_info "提示: 强烈买入信号将每识别到10个自动保存一次，降低数据丢失风险"
log_info "提示: 如需中断执行，请按 Ctrl+C，已保存的信号不会丢失"

EXIT_CODE=0
if ! "$PYTHON_BIN" "$BACKEND_DIR/scripts/run_lstm_knn_prediction.py" \
    --period "$PERIOD" \
    --horizons "$HORIZONS" \
    --workers "$WORKERS" \
    $VERBOSE_FLAG \
    --output "$OUTPUT_JSON"
then
    EXIT_CODE=$?
    
    # 检查是否是用户中断（退出码 130 表示 SIGINT/Ctrl+C）
    if [ "$EXIT_CODE" -eq 130 ]; then
        log_warn "检测到用户中断执行（Ctrl+C）"
        log_info "已识别的强烈买入信号已分批保存到数据库，不会丢失"
        log_info "可以通过前端页面或数据库查询查看已保存的信号"
        
        # 尝试解析部分结果（如果有的话）
        if [ -f "$OUTPUT_JSON" ]; then
            log_info "正在解析已保存的结果..."
        else
            log_info "结果文件未生成（可能中断过早）"
        fi
        
        # 用户中断不算错误，但退出码保持 130
        exit 130
    else
        log_error "Python 执行失败，退出码: $EXIT_CODE"
        log_error "详细信息已记录在日志文件: $LOG_FILE"
        # 注意：清理函数会在退出时自动执行
        exit $EXIT_CODE
    fi
fi

log_info "Python 执行完成，解析返回数据..."

if [ ! -f "$OUTPUT_JSON" ]; then
    log_error "未找到结果文件: $OUTPUT_JSON"
    log_error "请检查日志文件以获取详细信息: $LOG_FILE"
    exit 1
fi

SUMMARY=$(
    "$PYTHON_BIN" - "$OUTPUT_JSON" <<'PY'
import json
import sys
from pathlib import Path

path = Path(sys.argv[1])
if not path.exists():
    print(f"结果文件不存在: {path}", file=sys.stderr)
    sys.exit(1)

with path.open("r", encoding="utf-8") as file:
    data = json.load(file)

if not data.get("success", False):
    print(f"预测执行失败: {data.get('error', '未知错误')}", file=sys.stderr)
    sys.exit(1)

batch_time = data.get("batch_time", "")
total = data.get("total_stocks", 0)
completed = data.get("completed", 0)
failures = data.get("failures", 0)
signals = data.get("signals", [])
strong_count = data.get("strong_signals", 0)
duration = data.get("duration_seconds", 0)

lines = []
lines.append("===== 执行统计 =====")
lines.append(f"批次时间: {batch_time}")
lines.append(f"处理股票: {completed}/{total} (失败 {failures})")
lines.append(f"强烈买入信号: {strong_count}")
lines.append(f"任务耗时: {duration} 秒")
lines.append("")
lines.append("说明:")
lines.append("- 只有拥有最新交易日或上一个交易日数据的股票才参与预测")
lines.append("- 优先使用最新交易日数据，如果没有则使用上一个交易日数据")
lines.append("- 当前价格基于最新交易日或上一个交易日数据，确保预测准确性")
lines.append("- 缺少最新交易日和上一个交易日数据的股票已自动跳过")
lines.append("- 强烈买入信号采用分批保存：每识别到10个信号自动保存一次")
if failures > 0:
    lines.append(f"- 失败股票数: {failures} (包括数据不符合条件或预测异常)")

if signals:
    lines.append("")
    lines.append("===== 强烈买入信号（前10） =====")
    for item in signals[:10]:
        change_3d = item.get("change_percent_3d", 0.0) * 100
        change_2d = item.get("change_percent_2d", 0.0) * 100
        change_1d = item.get("change_percent_1d", 0.0) * 100
        lines.append(
            f"{item['stock_code']} {item['stock_name']} | "
            f"1日: {change_1d:.2f}%  2日: {change_2d:.2f}%  3日: {change_3d:.2f}%"
        )
else:
    lines.append("")
    lines.append("本批次未检测到强烈买入信号")

print("\n".join(lines))
PY
)

if [ -z "$SUMMARY" ]; then
    log_error "无法解析预测结果，请检查日志文件"
    exit 1
fi

echo "$SUMMARY"

END_TS=$(date +%s)
TOTAL_DURATION=$((END_TS - START_TS))

echo ""
log_info "预测流程完成，总耗时 ${TOTAL_DURATION} 秒"
log_info "详细日志: $LOG_FILE"
log_info "结果文件: $OUTPUT_JSON"

echo ""
echo "✅ LSTM-KNN 批量预测执行完毕"
echo "========================================"
echo ""
log_info "提示: 强烈买入信号已分批保存到数据库 lstm_knn_yc 表"
log_info "可以通过前端页面或数据库查询查看详细结果"

