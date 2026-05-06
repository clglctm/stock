#!/bin/bash

# 股票分析系统极简启动脚本 v4.1-optimized
# 功能：快速启动核心服务，专注于效率
# 作者：陈立
# 创建时间：2025-01-19
# 更新：2025-11-25 - 优化错误处理、超时设置和日志输出

# 确保 PATH 包含基本命令（必须在最前面，否则后续命令可能找不到）
export PATH="/usr/bin:/bin:/usr/sbin:/sbin:$PATH"

# 脚本配置
# 不使用 set -e，改用更智能的错误处理
set -o pipefail  # 管道命令失败时退出

# 获取脚本目录（兼容 dirname 不存在的情况）
if command -v dirname >/dev/null 2>&1; then
    SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
else
    # 手动获取脚本目录
    SCRIPT_DIR="${BASH_SOURCE[0]%/*}"
    if [ -z "$SCRIPT_DIR" ]; then
        SCRIPT_DIR="."
    fi
    SCRIPT_DIR="$(cd "$SCRIPT_DIR" && pwd)"
fi

PROJECT_ROOT="$SCRIPT_DIR"
export PROJECT_ROOT

# 配置文件路径
CONFIG_FILE="$PROJECT_ROOT/configs/fast_startup_config.json"

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
NC='\033[0m' # No Color

# 全局变量
START_TIME=$(date +%s)
MAX_STARTUP_TIMEOUT=120  # 最大启动超时时间（秒）
LAUNCHER_TIMEOUT=150     # 启动器脚本超时时间（秒）

# 显示启动横幅
show_startup_banner() {
    echo ""
    echo "🚀 股票分析大师系统 v4.0 - 极简启动"
    echo "========================================"
    echo "📅 启动时间: $(date '+%Y-%m-%d %H:%M:%S')"
    echo "📁 项目目录: $PROJECT_ROOT"
    echo "🔧 配置文件: $CONFIG_FILE"
    echo "⚡ 启动模式: 极简快速模式"
    echo "========================================"
    echo ""
}

# 简单日志函数
log() {
    echo -e "${BLUE}[INFO]${NC} $(date '+%H:%M:%S') - $1"
}

log_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

log_error() {
    echo -e "${RED}❌ $1${NC}"
}

log_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

# 快速检查基本要求
quick_check() {
    echo -e "${PURPLE}🔄 快速环境检查...${NC}"
    
    local errors=0
    
    # 检查配置文件
    if [ ! -f "$CONFIG_FILE" ]; then
        log_error "配置文件不存在: $CONFIG_FILE"
        errors=$((errors + 1))
    fi
    
    # 检查项目目录结构
    local required_dirs=("backend" "frontend" "logs")
    for dir in "${required_dirs[@]}"; do
        if [ ! -d "$PROJECT_ROOT/$dir" ]; then
            log_error "必需目录不存在: $PROJECT_ROOT/$dir"
            errors=$((errors + 1))
        fi
    done
    
    # 检查关键文件
    local required_files=("backend/app/main.py" "frontend/package.json")
    for file in "${required_files[@]}"; do
        if [ ! -f "$PROJECT_ROOT/$file" ]; then
            log_error "必需文件不存在: $PROJECT_ROOT/$file"
            errors=$((errors + 1))
        fi
    done
    
    # 检查Python虚拟环境
    if [ ! -d "$PROJECT_ROOT/backend/venv_clean" ]; then
        log_error "Python虚拟环境不存在: $PROJECT_ROOT/backend/venv_clean"
        errors=$((errors + 1))
    elif [ ! -f "$PROJECT_ROOT/backend/venv_clean/bin/python" ]; then
        log_error "Python可执行文件不存在: $PROJECT_ROOT/backend/venv_clean/bin/python"
        errors=$((errors + 1))
    fi
    
    # 检查前端依赖（非致命，仅警告）
    if [ ! -d "$PROJECT_ROOT/frontend/node_modules" ]; then
        log_warning "前端依赖不存在: $PROJECT_ROOT/frontend/node_modules（可能需要运行 npm install）"
    fi
    
    if [ $errors -gt 0 ]; then
        log_error "环境检查失败，发现 $errors 个错误"
        return 1
    fi
    
    log_success "基本环境检查通过"
    return 0
}

# 检查 TuShare Token
check_tushare_token() {
    echo -e "${PURPLE}🔄 数据源配置检查...${NC}"

    local token_source=""
    local token_value="${TUSHARE_TOKEN:-}"

    if [ -n "$token_value" ]; then
        token_source="环境变量"
    else
        token_value=$(python3 - <<'PY'
import json, os
cfg_path = os.path.join(os.environ.get('PROJECT_ROOT', ''), 'backend', 'config.json')
try:
    with open(cfg_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    print(data.get('TUSHARE_TOKEN', ''))
except Exception:
    print('')
PY
        )
        if [ -n "$token_value" ]; then
            token_source="backend/config.json"
        fi
    fi

    if [ -z "$token_value" ]; then
        log_warning "TuShare Token 未配置，将无法获取完整财务数据。请设置环境变量 TUSHARE_TOKEN 或编辑 backend/config.json"
    else
        log "检测到 TuShare Token 来源: $token_source"
    fi
}

# 快速检查数据库
quick_db_check() {
    echo -e "${PURPLE}🔄 快速数据库检查...${NC}"
    
    # 检查PostgreSQL是否运行（使用多种方法）
    local db_running=false
    
    # 方法1: 检查端口
    if lsof -ti:5432 >/dev/null 2>&1; then
        db_running=true
    # 方法2: 检查进程
    elif pgrep -x postgres >/dev/null 2>&1 || pgrep -f postgresql >/dev/null 2>&1; then
        db_running=true
    # 方法3: 尝试连接（需要psql命令）
    elif command -v psql >/dev/null 2>&1; then
        if psql -h 127.0.0.1 -p 5432 -U postgres -c '\q' >/dev/null 2>&1; then
            db_running=true
        fi
    fi
    
    if [ "$db_running" = false ]; then
        log_error "PostgreSQL服务未运行 (端口 5432)"
        log_warning "请启动PostgreSQL服务: brew services start postgresql@17 或 pg_ctl -D /usr/local/var/postgres start"
        exit 1
    fi
    
    log_success "数据库服务检查通过"
}

# 执行快速启动
execute_fast_startup() {
    echo -e "${PURPLE}🔄 执行快速启动...${NC}"
    
    local launcher_script="$PROJECT_ROOT/scripts/fast_launcher.sh"
    
    if [ ! -f "$launcher_script" ]; then
        log_error "启动器脚本不存在: $launcher_script"
        exit 1
    fi
    
    if [ ! -x "$launcher_script" ]; then
        log_error "启动器脚本不可执行: $launcher_script"
        exit 1
    fi
    
    log "运行启动器脚本..."
    
    # 设置超时并运行启动器（优化：增加超时时间以适应优化后的启动流程）
    if command -v timeout >/dev/null 2>&1; then
        timeout_cmd="timeout"
    elif command -v gtimeout >/dev/null 2>&1; then
        timeout_cmd="gtimeout"
    else
        timeout_cmd=""
    fi
    
    if [ -n "$timeout_cmd" ]; then
        if $timeout_cmd 240 "$launcher_script"; then
            log_success "快速启动完成"
        else
            local exit_code=$?
            if [ $exit_code -eq 124 ]; then
                log_error "启动超时 (240秒)"
                log_warning "如果服务正在启动但需要更长时间，请检查日志: tail -f logs/backend.log logs/frontend.log"
            else
                log_error "启动失败 (退出码: $exit_code)"
                log_warning "请查看详细日志: tail -f logs/backend.log logs/frontend.log"
            fi
            exit $exit_code
        fi
    else
        # 没有timeout命令，直接运行
        if "$launcher_script"; then
            log_success "快速启动完成"
        else
            local exit_code=$?
            log_error "启动失败 (退出码: $exit_code)"
            log_warning "请查看详细日志: tail -f logs/backend.log logs/frontend.log"
            exit $exit_code
        fi
    fi
}

# 显示启动完成信息
show_completion_info() {
    local end_time=$(date +%s)
    local duration=$((end_time - START_TIME))
    
    echo ""
    echo "🎉 股票分析大师系统启动完成！"
    echo "========================================"
    echo "📅 完成时间: $(date '+%Y-%m-%d %H:%M:%S')"
    echo "⏱️  总启动时间: ${duration}秒"
    echo ""
    
    # 从配置文件读取端口
    local backend_port=$(python3 -c "import json; f=open('$CONFIG_FILE'); d=json.load(f); print(d['services']['backend']['port'])" 2>/dev/null || echo "8000")
    local frontend_port=$(python3 -c "import json; f=open('$CONFIG_FILE'); d=json.load(f); print(d['services']['frontend']['port'])" 2>/dev/null || echo "3000")
    
    echo "🌐 服务地址:"
    echo "   📊 前端应用: http://127.0.0.1:$frontend_port"
    echo "   🔧 后端API: http://127.0.0.1:$backend_port"
    echo "   📚 API文档: http://127.0.0.1:$backend_port/docs"
    echo "   🏥 健康检查: http://127.0.0.1:$backend_port/health"
    echo ""
    
    echo "🔧 管理命令:"
    echo "   查看后端日志: tail -f logs/backend.log"
    echo "   查看前端日志: tail -f logs/frontend.log"
    echo "   停止所有服务: pkill -f 'uvicorn app.main:app' && pkill -f 'npm start'"
    echo "   重启系统: ./start.sh"
    echo ""
    
    echo "⚡ 极简启动模式特点:"
    echo "   - 跳过环境检测和依赖安装"
    echo "   - 快速启动核心服务"
    echo "   - 最小化启动时间"
    echo "   - 适合日常开发使用"
    echo ""
    echo "📡 数据提示:"
    echo "   - AkShare 数据将由后台任务自动补齐，首次拉取可查看 logs/backend.log"
    echo "   - 如需立即完整初始化，可切换至完整版启动脚本 ./start.sh --help"
    echo ""
    
    echo "========================================"
    echo "🚀 系统已准备就绪，开始您的股票分析之旅！"
    echo ""
}

# 错误处理
handle_error() {
    local exit_code=$?
    local line_number=$1
    
    echo ""
    echo "❌ 启动过程中发生错误"
    echo "========================================"
    echo "📅 错误时间: $(date '+%Y-%m-%d %H:%M:%S')"
    echo "🔍 错误位置: 第 $line_number 行"
    echo "📊 退出代码: $exit_code"
    echo ""
    
    echo "🔧 故障排除建议:"
    echo "   1. 检查Python虚拟环境: ls -la backend/venv_clean"
    echo "   2. 检查前端依赖: ls -la frontend/node_modules"
    echo "   3. 检查PostgreSQL服务: brew services list | grep postgresql 或 pg_ctl status"
    echo "   4. 检查端口占用: lsof -i :8000 和 lsof -i :3000"
    echo "   5. 查看详细日志: tail -f logs/backend.log logs/frontend.log"
    echo "   6. 检查配置文件: cat configs/fast_startup_config.json"
    echo ""
    
    echo "🆘 获取帮助:"
    echo "   - 确保所有依赖已安装"
    echo "   - 确保PostgreSQL服务正在运行"
    echo "   - 确保端口8000和3000未被占用"
    echo ""
    
    exit $exit_code
}

# 设置错误处理
trap 'handle_error $LINENO' ERR

# 信号处理
handle_signal() {
    local signal=$1
    echo ""
    echo "🛑 接收到信号 $signal，正在安全关闭..."
    
    # 停止服务
    log "停止服务..."
    pkill -f "uvicorn app.main:app" 2>/dev/null || true
    pkill -f "npm start" 2>/dev/null || true
    
    # 等待服务停止
    sleep 2
    
    echo "✅ 系统已安全关闭"
    exit 0
}

# 设置信号处理
trap 'handle_signal SIGINT' SIGINT
trap 'handle_signal SIGTERM' SIGTERM

# 主函数
main() {
    # 显示启动横幅
    show_startup_banner
    
    # 快速检查基本要求
    quick_check

    # 检查数据源必要配置
    check_tushare_token

    # 快速检查数据库
    quick_db_check
    
    # 执行快速启动
    execute_fast_startup
    
    # 显示启动完成信息
    show_completion_info
}

# 显示帮助信息
show_help() {
    echo "股票分析大师系统极简启动脚本 v4.0-fast"
    echo ""
    echo "用法:"
    echo "  ./start.sh          # 快速启动系统"
    echo "  ./start.sh --help   # 显示帮助信息"
    echo ""
    echo "特点:"
    echo "  ⚡ 极简启动，专注效率"
    echo "  🚀 跳过环境检测和依赖安装"
    echo "  ⏱️  启动时间 < 3分钟"
    echo "  🎯 适合日常开发使用"
    echo ""
    echo "前提条件:"
    echo "  ✅ Python虚拟环境已创建"
    echo "  ✅ 前端依赖已安装"
    echo "  ✅ PostgreSQL服务正在运行"
    echo "  ✅ 端口8000和3000可用"
    echo ""
    echo "服务地址:"
    echo "  📊 前端应用: http://127.0.0.1:3000"
    echo "  🔧 后端API: http://127.0.0.1:8000"
    echo "  📚 API文档: http://127.0.0.1:8000/docs"
    echo ""
    echo "管理命令:"
    echo "  tail -f logs/backend.log  # 查看后端日志"
    echo "  tail -f logs/frontend.log # 查看前端日志"
    echo "  ./start.sh           # 重启系统"
    echo ""
}

# 命令行参数处理
case "${1:-}" in
    "--help"|"-h"|"help")
        show_help
        exit 0
        ;;
    "")
        main "$@"
        ;;
    *)
        echo "未知参数: $1"
        echo "使用 --help 查看帮助信息"
        exit 1
        ;;
esac
