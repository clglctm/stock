#!/usr/bin/env bash

set -euo pipefail

# Fixed DB connection string (embedded as required)
DB_URL="postgresql://chenli:011235@127.0.0.1:5432/stock_analysis"

# Date calculation functions
compute_full_range_start() {
  echo "2022-01-01"
}

compute_year_start() {
  python3 - <<'PY'
from datetime import date
today = date.today()
print(f"{today.year}-01-01")
PY
}

compute_recent_7days_start() {
  python3 - <<'PY'
from datetime import date, timedelta
print((date.today() - timedelta(days=6)).isoformat())
PY
}

compute_window_end() {
  python3 - <<'PY'
from datetime import date
print(date.today().isoformat())
PY
}

# Optional: limit number of stocks for quick verification (export LIMIT_STOCKS=20 to use)
LIMIT_STOCKS="${LIMIT_STOCKS:-}"

# Prefer project venv if available
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

PYTHON_BIN="python3"
if [ -x "$SCRIPT_DIR/backend/venv_clean/bin/python" ]; then
  PYTHON_BIN="$SCRIPT_DIR/backend/venv_clean/bin/python"
elif [ -x "$SCRIPT_DIR/venv_clean/bin/python" ]; then
  PYTHON_BIN="$SCRIPT_DIR/venv_clean/bin/python"
fi

# Safely extend PYTHONPATH even if it was previously unset (set -u safe)
export PYTHONPATH="$SCRIPT_DIR/backend${PYTHONPATH:+:$PYTHONPATH}"

# Pass DB URL to Python explicitly
export DB_URL_OVERRIDE="$DB_URL"

# User menu for date range selection
show_date_range_menu() {
    echo ""
    echo "=========================================="
    echo "请选择下载时间范围："
    echo "1) 全量下载（2022-01-01 到今天）"
    echo "2) 本年下载（今年1月1日到今天）"
    echo "3) 最近7天"
    echo "=========================================="
}

get_user_date_range() {
    local max_attempts=3
    local attempt=0
    
    while [ $attempt -lt $max_attempts ]; do
        show_date_range_menu
        read -p "请输入选项 [1-3]: " choice
        
        case "$choice" in
            1)
                START_DATE="$(compute_full_range_start)"
                END_DATE="$(compute_window_end)"
                echo "已选择：全量下载（${START_DATE} 至 ${END_DATE}）"
                return 0
                ;;
            2)
                START_DATE="$(compute_year_start)"
                END_DATE="$(compute_window_end)"
                echo "已选择：本年下载（${START_DATE} 至 ${END_DATE}）"
                return 0
                ;;
            3)
                START_DATE="$(compute_recent_7days_start)"
                END_DATE="$(compute_window_end)"
                echo "已选择：最近7天（${START_DATE} 至 ${END_DATE}）"
                return 0
                ;;
            *)
                attempt=$((attempt + 1))
                if [ $attempt -lt $max_attempts ]; then
                    echo "无效选项，请重新输入（剩余尝试次数: $((max_attempts - attempt))）"
                else
                    echo "错误：输入无效次数过多，退出"
                    return 1
                fi
                ;;
        esac
    done
    
    return 1
}

# Get user date range selection
if ! get_user_date_range; then
    echo "获取用户选择失败，退出"
    exit 1
fi

echo ""
echo "=========================================="
echo "开始数据下载"
echo "日期范围: ${START_DATE} 至 ${END_DATE}"
echo "=========================================="

# Pass date range to Python
export WINDOW_START="${START_DATE}"
export WINDOW_END="${END_DATE}"

# Execute download using optimized parallel script
set +e
echo "[优化版] 使用并行下载脚本（5线程）..."
"$PYTHON_BIN" "$SCRIPT_DIR/backend/scripts/optimized_data_download.py"
DOWNLOAD_EXIT_CODE=$?
    set -e
    
    echo ""
    if [ $DOWNLOAD_EXIT_CODE -eq 0 ]; then
        echo "=========================================="
        echo "数据下载完成"
        echo "=========================================="
        # 创建下载完成标记文件
        MARKER_FILE="$(cd "$(dirname "$0")" && pwd)/.download_complete"
        echo "$(date '+%Y-%m-%d %H:%M:%S')" > "$MARKER_FILE"
        echo "数据下载标记文件已创建: $MARKER_FILE"
    else
        echo "=========================================="
        echo "数据下载遇到错误（退出码: ${DOWNLOAD_EXIT_CODE}）"
        echo "=========================================="
    fi

    exit $DOWNLOAD_EXIT_CODE


