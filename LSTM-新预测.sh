#!/bin/bash
# ==============================================================================
# LSTM 专家系统预测脚本 - 第 2 周训练与集成
# ==============================================================================
#
# 功能:
# 1. 单股预测 - 预测单只股票的未来价格
# 2. 批量预测 - 预测多只股票，输出强烈信号
# 3. 信号筛选 - 筛选出买入/卖出信号
# 4. 模型管理 - 查看、删除模型
#
# 性能目标:
# - 单股预测 < 10 秒
# - 批量 500 股 < 2 小时
# - 方向准确率 ≥ 58%
#
# API 端点:
# - POST /api/v1/lstm-new/train - 训练模型
# - POST /api/v1/lstm-new/predict - 执行预测
# - GET /api/v1/lstm-new/models/{stock_code}/{period} - 获取模型列表
# - GET /api/v1/lstm-new/signals/latest - 获取最新信号
#
# 使用方法:
#   ./LSTM-新预测.sh --help                    # 显示帮助
#   ./LSTM-新预测.sh --stock 000001            # 单股预测
#   ./LSTM-新预测.sh --batch all               # 批量预测所有股票
#   ./LSTM-新预测.sh --signals --limit 20      # 获取最新信号
# ==============================================================================

set -e

# 脚本目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="${SCRIPT_DIR}/backend"
PYTHON="${BACKEND_DIR}/venv/bin/python"

# 颜色定义
CYAN='\033[36m'
MAGENTA='\033[35m'
GREEN='\033[32m'
YELLOW='\033[33m'
RED='\033[31m'
BOLD='\033[1m'
RESET='\033[0m'

# 默认参数
PERIOD="daily"
HORIZONS="1,2,3"
MAX_WORKERS=8
LIMIT=50
OUTPUT=""
VERBOSE=""
API_URL="http://localhost:8000/api/v1/lstm-new"

# 打印帮助信息
show_help() {
    cat << EOF
${BOLD}${MAGENTA}LSTM 专家系统预测脚本 - 第 2 周训练与集成${RESET}

${BOLD}使用方法:${RESET}
  $0 [选项]

${BOLD}模式选项:${RESET}
  --stock CODE          单股预测模式，预测指定股票
  --batch [all]         批量预测模式，all 表示所有股票
  --signals             获取最新预测信号
  --train CODE          训练单个股票模型
  --train-batch LIST    批量训练股票模型
  --models CODE         查看股票模型列表
  --help                显示此帮助信息

${BOLD}预测参数:${RESET}
  --period PERIOD       数据周期 (daily/weekly/monthly)，默认：daily
  --horizons DAYS       预测天数列表，逗号分隔，默认：1,2,3
  --workers NUM         并发工作线程数，默认：8

${BOLD}信号筛选:${RESET}
  --limit NUM           返回信号数量限制，默认：50
  --threshold PCT       信号强度阈值（%），默认：1.0
  --type TYPE           信号类型 (BUY/SELL/STRONG_BUY/STRONG_SELL)

${BOLD}输出选项:${RESET}
  --output FILE         输出结果到 JSON 文件
  --verbose             启用详细日志输出

${BOLD}示例:${RESET}
  # 单股预测
  $0 --stock 000001

  # 批量预测所有股票
  $0 --batch all

  # 批量预测指定股票
  $0 --batch --stocks 000001,000002,600519

  # 获取最新强烈买入信号
  $0 --signals --type STRONG_BUY --limit 20

  # 训练单个股票
  $0 --train 000001

  # 批量训练
  $0 --train-batch 000001,000002,600519

  # 查看模型列表
  $0 --models 000001

${BOLD}性能指标:${RESET}
  - 单股预测：< 10 秒
  - 批量 500 股：< 2 小时
  - 方向准确率：≥ 58%

EOF
}

# 检查服务是否运行
check_service() {
    if ! curl -s "${API_URL}/status?stock_code=000001&period=daily" > /dev/null 2>&1; then
        echo -e "${YELLOW}警告：LSTM 专家服务可能未运行，将使用离线模式${RESET}"
        return 1
    fi
    return 0
}

# 单股预测（在线 API 模式）
predict_single_api() {
    local stock_code="$1"

    echo -e "${BOLD}${CYAN}============================================================${RESET}"
    echo -e "${BOLD}${CYAN}LSTM 单股预测：${stock_code}${RESET}"
    echo -e "${BOLD}${CYAN}============================================================${RESET}"

    local response
    response=$(curl -s -X POST "${API_URL}/predict?stock_code=${stock_code}&period=${PERIOD}&horizons=${HORIZONS}" \
        -H "Content-Type: application/json")

    echo "${response}" | python3 -c "
import sys, json
data = json.load(sys.stdin)
if data.get('success'):
    print(f\"股票：{data.get('stock_code')} {data.get('stock_name')}\")
    print(f\"当前价格：{data.get('current_price')}\")
    print()
    print('预测结果:')
    for pred in data.get('predictions', []):
        print(f\"  {pred['horizon']}天：{pred['predicted_price']} ({pred['change_percent']:+.2f}%)\")
    print()
    print(f\"信号：{data.get('signal')} (置信度：{data.get('confidence'):.0%})\")
else:
    print(f\"预测失败：{data.get('detail', '未知错误')}\")
"
}

# 批量预测（离线 Python 模式）
predict_batch() {
    local all_stocks="$1"
    local stocks_list="$2"

    echo -e "${BOLD}${MAGENTA}============================================================${RESET}"
    echo -e "${BOLD}${MAGENTA}LSTM 批量预测${RESET}"
    echo -e "${BOLD}${MAGENTA}============================================================${RESET}"

    local batch_args="--period ${PERIOD} --horizons ${HORIZONS} --workers ${MAX_WORKERS}"

    if [ -n "${VERBOSE}" ]; then
        batch_args="${batch_args} ${VERBOSE}"
    fi

    echo -e "${CYAN}执行批量预测...${RESET}"

    if [ -n "${OUTPUT}" ]; then
        "${PYTHON}" "${BACKEND_DIR}/scripts/run_lstm_knn_prediction.py" ${batch_args} --output "${OUTPUT}"
        echo -e "${GREEN}结果已保存到：${OUTPUT}${RESET}"
    else
        "${PYTHON}" "${BACKEND_DIR}/scripts/run_lstm_knn_prediction.py" ${batch_args}
    fi
}

# 获取最新信号
get_signals() {
    local signal_type="${1:-}"

    echo -e "${BOLD}${CYAN}============================================================${RESET}"
    echo -e "${BOLD}${CYAN}LSTM 最新预测信号${RESET}"
    echo -e "${BOLD}${CYAN}============================================================${RESET}"

    local url="${API_URL}/signals/latest?limit=${LIMIT}"
    if [ -n "${signal_type}" ]; then
        url="${url}&type=${signal_type}"
    fi

    local response
    response=$(curl -s "${url}")

    echo "${response}" | python3 -c "
import sys, json
data = json.load(sys.stdin)
if data.get('success'):
    print(f\"批次时间：{data.get('batch_time')}\")
    print(f\"信号数量：{data.get('total')}\")
    print()

    signals = data.get('signals', [])
    if signals:
        print(f'{'股票代码':<10} {'股票名称':<15} {'信号':<12} {'1 天%':>8} {'2 天%':>8} {'3 天%':>8} {'当前价':>10} {'预测价':>10}')
        print('-' * 95)
        for s in signals[:20]:
            print(f\"{s['stock_code']:<10} {s['stock_name']:<15} {s.get('signal', 'N/A'):<12} {s['change_percent_1d']:>8.2f} {s['change_percent_2d']:>8.2f} {s['change_percent_3d']:>8.2f} {s['current_price']:>10.2f} {s['prediction_1d_price']:>10.2f}\")
    else:
        print('暂无信号')
else:
    print(f\"获取信号失败：{data.get('detail', '未知错误')}\")
"
}

# 训练单个股票
train_single() {
    local stock_code="$1"

    echo -e "${BOLD}${GREEN}============================================================${RESET}"
    echo -e "${BOLD}${GREEN}LSTM 模型训练：${stock_code}${RESET}"
    echo -e "${BOLD}${GREEN}============================================================${RESET}"

    local response
    response=$(curl -s -X POST "${API_URL}/train?stock_code=${stock_code}&period=${PERIOD}&horizons=${HORIZONS}" \
        -H "Content-Type: application/json")

    echo "${response}" | python3 -c "
import sys, json
data = json.load(sys.stdin)
if data.get('success'):
    print(f\"训练成功！\")
    print(f\"股票：{data.get('stock_code')}\")
    print(f\"耗时：{data.get('training_time_seconds')}秒\")
    metrics = data.get('metrics', {})
    print(f\"RMSE: {metrics.get('rmse', 'N/A')}\")
    print(f\"方向准确率：{metrics.get('direction_accuracy', 'N/A'):.2%}\")
    print(f\"模型版本：{data.get('model_version')}\")
else:
    print(f\"训练失败：{data.get('detail', '未知错误')}\")
"
}

# 查看模型列表
list_models() {
    local stock_code="$1"

    echo -e "${BOLD}${CYAN}============================================================${RESET}"
    echo -e "${BOLD}${CYAN}LSTM 模型列表：${stock_code}${RESET}"
    echo -e "${BOLD}${CYAN}============================================================${RESET}"

    local response
    response=$(curl -s "${API_URL}/models/${stock_code}/${PERIOD}")

    echo "${response}" | python3 -c "
import sys, json
data = json.load(sys.stdin)
if data.get('success'):
    print(f\"股票：{data.get('stock_code')}\")
    print(f\"周期：{data.get('period')}\")
    print(f\"模型数量：{data.get('total')}\")
    print()

    models = data.get('models', [])
    if models:
        print(f'{'版本':<25} {'状态':<12} {'RMSE':>10} {'准确率':>10} {'创建时间':>22}')
        print('-' * 85)
        for m in models:
            rmse = f\"{m.get('rmse', 'N/A')}\" if m.get('rmse') else 'N/A'
            acc = f\"{m.get('direction_accuracy', 0):.2%}\" if m.get('direction_accuracy') else 'N/A'
            print(f\"{m['version']:<25} {m['status']:<12} {rmse:>10} {acc:>10} {m.get('created_at', 'N/A'):<22}\")
    else:
        print('暂无模型')
else:
    print(f\"获取模型列表失败：{data.get('detail', '未知错误')}\")
"
}

# 解析命令行参数
STOCK_CODE=""
BATCH_MODE=""
ALL_STOCKS=""
SIGNALS_MODE=""
STOCKS_LIST=""
TRAIN_STOCK=""
TRAIN_BATCH=""
MODELS_STOCK=""
SIGNAL_TYPE=""
THRESHOLD=""

while [[ $# -gt 0 ]]; do
    case $1 in
        --help)
            show_help
            exit 0
            ;;
        --stock)
            STOCK_CODE="$2"
            shift 2
            ;;
        --batch)
            BATCH_MODE="true"
            if [[ "$2" != "--"* ]] && [[ -n "$2" ]]; then
                ALL_STOCKS="$2"
                shift
            else
                ALL_STOCKS="all"
            fi
            shift
            ;;
        --signals)
            SIGNALS_MODE="true"
            shift
            ;;
        --train)
            TRAIN_STOCK="$2"
            shift 2
            ;;
        --train-batch)
            TRAIN_BATCH="$2"
            shift 2
            ;;
        --models)
            MODELS_STOCK="$2"
            shift 2
            ;;
        --period)
            PERIOD="$2"
            shift 2
            ;;
        --horizons)
            HORIZONS="$2"
            shift 2
            ;;
        --workers)
            MAX_WORKERS="$2"
            shift 2
            ;;
        --stocks)
            STOCKS_LIST="$2"
            shift 2
            ;;
        --limit)
            LIMIT="$2"
            shift 2
            ;;
        --threshold)
            THRESHOLD="$2"
            shift 2
            ;;
        --type)
            SIGNAL_TYPE="$2"
            shift 2
            ;;
        --output)
            OUTPUT="$2"
            shift 2
            ;;
        --verbose)
            VERBOSE="--verbose"
            shift
            ;;
        *)
            echo -e "${RED}未知参数：$1${RESET}"
            echo "使用 --help 查看帮助"
            exit 1
            ;;
    esac
done

# 检查 Python 环境
if [ ! -f "${PYTHON}" ]; then
    echo -e "${RED}错误：Python 虚拟环境不存在${RESET}"
    echo "请确保已在 backend 目录下运行：python -m venv venv && pip install -r requirements.txt"
    exit 1
fi

# 执行模式
if [ -n "${TRAIN_STOCK}" ]; then
    # 训练模式
    if check_service; then
        train_single "${TRAIN_STOCK}"
    else
        echo -e "${RED}服务未运行，请使用离线训练脚本：python backend/scripts/train_lstm.py --stock ${TRAIN_STOCK}${RESET}"
        exit 1
    fi

elif [ -n "${TRAIN_BATCH}" ]; then
    # 批量训练模式
    echo -e "${BOLD}${GREEN}批量训练：${TRAIN_BATCH}${RESET}"
    "${PYTHON}" "${BACKEND_DIR}/scripts/train_lstm.py" --batch --stocks "${TRAIN_BATCH}"

elif [ -n "${MODELS_STOCK}" ]; then
    # 模型列表模式
    if check_service; then
        list_models "${MODELS_STOCK}"
    else
        echo -e "${RED}服务未运行${RESET}"
        exit 1
    fi

elif [ -n "${STOCK_CODE}" ]; then
    # 单股预测模式
    if check_service; then
        predict_single_api "${STOCK_CODE}"
    else
        echo -e "${YELLOW}服务未运行，使用离线预测模式${RESET}"
        "${PYTHON}" "${BACKEND_DIR}/scripts/train_lstm.py" --stock "${STOCK_CODE}"
    fi

elif [ -n "${BATCH_MODE}" ]; then
    # 批量预测模式
    predict_batch "${ALL_STOCKS}" "${STOCKS_LIST}"

elif [ -n "${SIGNALS_MODE}" ]; then
    # 信号获取模式
    if check_service; then
        get_signals "${SIGNAL_TYPE}"
    else
        echo -e "${RED}服务未运行${RESET}"
        exit 1
    fi

else
    echo -e "${RED}请指定运行模式${RESET}"
    echo ""
    show_help
    exit 1
fi

echo ""
echo -e "${GREEN}✅ 执行完成${RESET}"
