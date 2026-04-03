#!/usr/bin/env bash
# 股票分析 CLI 工具快捷脚本

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# 激活虚拟环境
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# 运行 CLI 工具
python cli/main.py "$@"
