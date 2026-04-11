#!/bin/bash

# 股票分析系统极简服务启动模块
# 版本: v4.0-fast
# 功能: 快速启动后端和前端服务

# 确保 PATH 包含基本命令
export PATH="/usr/bin:/bin:/usr/sbin:/sbin:$PATH"

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 获取脚本目录（兼容 dirname 不存在的情况）
if command -v dirname >/dev/null 2>&1; then
    SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
else
    SCRIPT_DIR="${BASH_SOURCE[0]%/*}"
    if [ -z "$SCRIPT_DIR" ]; then
        SCRIPT_DIR="."
    fi
    SCRIPT_DIR="$(cd "$SCRIPT_DIR" && pwd)"
fi

# 配置文件路径
CONFIG_FILE="$SCRIPT_DIR/../configs/fast_startup_config.json"

# 全局变量
PROJECT_ROOT="$SCRIPT_DIR/.."
BACKEND_DIR="$PROJECT_ROOT/backend"
FRONTEND_DIR="$PROJECT_ROOT/frontend"
BACKEND_PID=""
FRONTEND_PID=""
BACKEND_PORT=""
FRONTEND_PORT=""

# 从配置文件读取端口配置（优化：一次性读取所有配置）
load_config() {
    if [ -f "$CONFIG_FILE" ]; then
        local config_output=$(python3 -c "
import json
try:
    with open('$CONFIG_FILE', 'r') as f:
        d = json.load(f)
    print(f\"{d['services']['backend']['port']}|{d['services']['frontend']['port']}\")
except:
    print('8000|3000')
" 2>/dev/null || echo "8000|3000")
        BACKEND_PORT=$(echo "$config_output" | cut -d'|' -f1)
        FRONTEND_PORT=$(echo "$config_output" | cut -d'|' -f2)
    else
        BACKEND_PORT="8000"
        FRONTEND_PORT="3000"
    fi
}

# 清理所有启动的进程
cleanup_on_failure() {
    log_warning "启动失败，正在清理已启动的服务..."
    if [ -n "$BACKEND_PID" ]; then
        kill -TERM "$BACKEND_PID" 2>/dev/null || true
        stop_port_service "$BACKEND_PORT" "后端服务"
    fi
    if [ -n "$FRONTEND_PID" ]; then
        kill -TERM "$FRONTEND_PID" 2>/dev/null || true
        stop_port_service "$FRONTEND_PORT" "前端服务"
    fi
}

# 检查Python依赖（优化：静默检查，只在需要时输出）
check_python_dependencies() {
    local venv_python="$BACKEND_DIR/venv_clean/bin/python"
    
    if [ ! -f "$venv_python" ]; then
        log_error "虚拟环境Python可执行文件不存在: $venv_python"
        return 1
    fi
    
    # 定义关键依赖列表（包名:导入名）
    # 格式：pip包名:Python导入名
    local -a dependencies=(
        "APScheduler:apscheduler"
        "stable-baselines3:stable_baselines3"
        "gymnasium:gymnasium"
        "tensorboard:tensorboard"
    )
    
    local missing_deps=()
    
    # 检查每个依赖（优化：并行检查）
    for dep in "${dependencies[@]}"; do
        local package_name="${dep%%:*}"
        local import_name="${dep##*:}"
        
        if ! "$venv_python" -c "import $import_name" 2>/dev/null; then
            missing_deps+=("$package_name")
        fi
    done
    
    # 如果有缺失的依赖，批量安装
    if [ ${#missing_deps[@]} -gt 0 ]; then
        log "正在安装缺失的依赖: ${missing_deps[*]}"
        
        for package in "${missing_deps[@]}"; do
            if ! "$venv_python" -m pip install "$package" --quiet 2>&1; then
                log_error "$package 安装失败"
                return 1
            fi
        done
        
        log_success "所有依赖安装完成"
    fi
}

# 确保LSTM-KNN信号表存在
ensure_lstm_knn_signal_table() {
    log "检查 LSTM-KNN 信号表..."
    python3 - <<'PY'
import os, sys, re
BASE_DIR = os.environ.get('PROJECT_ROOT') or os.getcwd()
sys.path.insert(0, os.path.join(BASE_DIR, 'backend'))

from sqlalchemy import text
from app.core.database import SessionLocal

def split_sql(sql_content: str):
    statements = []
    pattern = r'DO\\s+\\$\\$.*?\\$\\$;'
    matches = list(re.finditer(pattern, sql_content, re.DOTALL))
    if matches:
        last_pos = 0
        for match in matches:
            if match.start() > last_pos:
                part = sql_content[last_pos:match.start()].strip()
                statements.extend([s.strip()+';' for s in part.split(';') if s.strip()])
            statements.append(match.group(0).rstrip(';'))
            last_pos = match.end()
        if last_pos < len(sql_content):
            part = sql_content[last_pos:].strip()
            statements.extend([s.strip()+';' for s in part.split(';') if s.strip()])
    else:
        statements = [s.strip()+';' for s in sql_content.split(';') if s.strip()]
    return statements

session = SessionLocal()
try:
    exists = session.execute(text("SELECT to_regclass('lstm_knn_yc')")).scalar()
    if exists:
        print("EXISTS")
    else:
        path = os.path.join(BASE_DIR, 'backend', 'database', 'migrations', '57_create_lstm_knn_yc_table.sql')
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        statements = split_sql(content)
        for sql in statements:
            stmt = sql.rstrip(';') if sql.endswith(';') and not sql.strip().startswith('DO') else sql
            session.execute(text(stmt))
        session.commit()
        print("CREATED")
finally:
    session.close()
PY
    if [ $? -ne 0 ]; then
        log_error "LSTM-KNN 信号表准备失败"
        return 1
    else
        log_success "LSTM-KNN 信号表已准备就绪"
        return 0
    fi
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

# 检查端口是否被占用
port_in_use() {
    local port=$1
    lsof -ti:$port >/dev/null 2>&1
}

# 获取端口占用的进程ID（处理多个PID的情况）
get_port_pid() {
    local port=$1
    # 获取所有占用端口的PID，只返回第一个（主进程）
    lsof -ti:$port 2>/dev/null | head -n 1
}

# 获取端口占用的所有进程ID
get_port_pids() {
    local port=$1
    lsof -ti:$port 2>/dev/null
}

# 检查端口监听状态（优化：使用多种方法确保准确性）
port_listening() {
    local port=$1
    # 方法1: 使用 lsof 检查端口（最快）
    if lsof -ti:$port >/dev/null 2>&1; then
        return 0
    fi
    # 方法2: 使用 netstat 检查（macOS/Linux通用）
    if command -v netstat >/dev/null 2>&1; then
        if netstat -an 2>/dev/null | grep -q ":$port.*LISTEN"; then
            return 0
        fi
    fi
    # 方法3: 使用 nc 检查连接
    if command -v nc >/dev/null 2>&1 && nc -z 127.0.0.1 $port >/dev/null 2>&1; then
        return 0
    fi
    # 方法4: 使用 /dev/tcp 检查（bash内置）
    if (echo >/dev/tcp/127.0.0.1/$port) 2>/dev/null; then
        return 0
    fi
    # 方法5: 使用 curl 检查HTTP响应
    if command -v curl >/dev/null 2>&1; then
        if curl -s --max-time 1 "http://127.0.0.1:$port" >/dev/null 2>&1; then
            return 0
        fi
    fi
    return 1
}

# 快速停止端口上的服务（优化：处理多个PID的情况）
stop_port_service() {
    local port=$1
    local service_name=$2
    
    if port_in_use $port; then
        local pids=$(get_port_pids $port)
        if [ -n "$pids" ]; then
            # 将多个PID转换为数组
            local pid_array=($pids)
            local pid_count=${#pid_array[@]}
            
            if [ $pid_count -eq 1 ]; then
                log "停止 $service_name (PID: ${pid_array[0]}, 端口: $port)"
            else
                log "停止 $service_name (PID: ${pid_array[*]}, 端口: $port)"
            fi
            
            # 停止所有相关进程
            for pid in "${pid_array[@]}"; do
                kill -TERM $pid 2>/dev/null || true
            done
            
            sleep 2
            
            # 检查并强制终止仍在运行的进程
            for pid in "${pid_array[@]}"; do
                if kill -0 $pid 2>/dev/null; then
                    kill -KILL $pid 2>/dev/null || true
                fi
            done
            
            sleep 1
            log_success "$service_name 已停止"
        fi
    fi
}

# 检查URL是否可访问
check_url() {
    local url=$1
    local timeout=${2:-10}
    curl -s --max-time $timeout "$url" >/dev/null 2>&1
}

# 启动后端服务
start_backend_service() {
    log "启动后端服务..."
    
    cd "$BACKEND_DIR"
    
    # 检查虚拟环境
    if [ ! -d "venv_clean" ]; then
        log_error "Python虚拟环境不存在"
        return 1
    fi
    
    # 激活虚拟环境
    source venv_clean/bin/activate
    
    # 设置环境变量
    export DATABASE_URL="postgresql://chenli:011235@127.0.0.1:5432/stock_analysis"
    export ENVIRONMENT="development"
    export LOG_LEVEL="INFO"
    export FAST_START_MODE="true"
    # 快速启动场景下跳过重量级启动任务（如批量补数），避免健康检查卡住
    export SKIP_STARTUP_TASKS="true"
    
    # 设置PyTorch和OpenMP线程环境变量，避免macOS ARM架构上的多线程崩溃
    export OMP_NUM_THREADS=1
    export MKL_NUM_THREADS=1
    export NUMEXPR_NUM_THREADS=1
    export OPENBLAS_NUM_THREADS=1
    
    if ! ensure_lstm_knn_signal_table; then
        deactivate || true
        return 1
    fi
    
    # 启动后端服务（使用虚拟环境中的Python）
    local venv_python="$BACKEND_DIR/venv_clean/bin/python"
    local backend_log_file="$PROJECT_ROOT/logs/backend.log"
    
    log "执行命令: $venv_python -m uvicorn app.main:app --host 0.0.0.0 --port $BACKEND_PORT"
    
    # 后台启动服务（在虚拟环境中运行，确保路径被正确引用）
    cd "$BACKEND_DIR"
    nohup "$venv_python" -m uvicorn app.main:app --host 0.0.0.0 --port "$BACKEND_PORT" > "$backend_log_file" 2>&1 &
    BACKEND_PID=$!
    
    # 保存PID
    echo "$BACKEND_PID" > "$PROJECT_ROOT/logs/backend.pid"
    
    log_success "后端服务已启动 (PID: $BACKEND_PID, 端口: $BACKEND_PORT)"
    
    # 等待服务启动（优化：更智能的检测策略，包括日志检查）
    log "等待后端服务启动..."
    local start_time=$(date +%s)
    local port_attempts=0
    local health_attempts=0
    local log_attempts=0
    local max_port_attempts=60  # 增加等待时间到60秒
    local max_health_attempts=60  # 增加健康检查等待时间到60秒
    local max_log_attempts=60  # 日志检查等待时间
    local port_ready=false
    local startup_complete=false
    
    # 第一阶段：等待服务启动完成（检查日志）
    log "检查服务启动状态..."
    while [ $log_attempts -lt $max_log_attempts ] && [ "$startup_complete" = false ]; do
        # 检查进程状态
        if ! kill -0 "$BACKEND_PID" 2>/dev/null; then
            log_error "后端进程已退出，启动失败"
            if [ -f "$backend_log_file" ]; then
                log_warning "后端日志片段（最近50行）："
                tail -n 50 "$backend_log_file" | sed 's/^/    /'
            fi
            return 1
        fi
        
        # 检查日志中是否有启动完成标记
        if [ -f "$backend_log_file" ]; then
            if grep -q "Application startup complete\|Uvicorn running\|Started server process" "$backend_log_file" 2>/dev/null; then
                startup_complete=true
                local elapsed_time=$(($(date +%s) - start_time))
                log "检测到服务启动完成标记 (${elapsed_time}秒)"
                break
            fi
        fi
        
        # 每0.5秒检查一次
        sleep 0.5
        log_attempts=$((log_attempts + 1))
        
        # 每5秒输出一次进度
        if [ $((log_attempts % 10)) -eq 0 ]; then
            log "等待服务启动... (${log_attempts}秒)"
        fi
    done
    
    # 第二阶段：等待端口监听（优化：更频繁的检测）
    if [ "$startup_complete" = true ]; then
        log "等待端口监听..."
        while [ $port_attempts -lt $max_port_attempts ] && [ "$port_ready" = false ]; do
            # 检查进程状态
            if ! kill -0 "$BACKEND_PID" 2>/dev/null; then
                log_error "后端进程已退出，启动失败"
                if [ -f "$backend_log_file" ]; then
                    log_warning "后端日志片段（最近50行）："
                    tail -n 50 "$backend_log_file" | sed 's/^/    /'
                fi
                return 1
            fi
            
            # 检查端口
            if port_listening $BACKEND_PORT; then
                port_ready=true
                local elapsed_time=$(($(date +%s) - start_time))
                log "端口 $BACKEND_PORT 已监听 (${elapsed_time}秒)"
                break
            fi
            
            # 每0.5秒检查一次
            sleep 0.5
            port_attempts=$((port_attempts + 1))
            
            # 每5秒输出一次进度
            if [ $((port_attempts % 10)) -eq 0 ]; then
                log "等待端口监听... (${port_attempts}秒)"
            fi
        done
    else
        log_warning "未检测到服务启动完成标记，继续尝试检测端口..."
        # 即使没有检测到启动完成标记，也尝试检测端口
        while [ $port_attempts -lt $max_port_attempts ] && [ "$port_ready" = false ]; do
            if ! kill -0 "$BACKEND_PID" 2>/dev/null; then
                log_error "后端进程已退出，启动失败"
                return 1
            fi
            
            if port_listening $BACKEND_PORT; then
                port_ready=true
                local elapsed_time=$(($(date +%s) - start_time))
                log "端口 $BACKEND_PORT 已监听 (${elapsed_time}秒)"
                break
            fi
            
            sleep 0.5
            port_attempts=$((port_attempts + 1))
        done
    fi
    
    # 第三阶段：等待健康检查通过（优化：更快的检测频率）
    if [ "$port_ready" = true ]; then
        log "等待健康检查通过..."
        
        # 健康接口路径在不同版本可能不同，逐个探测
        local health_urls=(
            "http://127.0.0.1:$BACKEND_PORT/health"
            "http://127.0.0.1:$BACKEND_PORT/api/v1/health/ready"
            "http://127.0.0.1:$BACKEND_PORT/api/v1/health"
        )
        
        # 给服务一点时间完成初始化
        sleep 2
        
        while [ $health_attempts -lt $max_health_attempts ]; do
            # 检查进程状态
            if ! kill -0 "$BACKEND_PID" 2>/dev/null; then
                log_error "后端进程已退出，健康检查失败"
                if [ -f "$backend_log_file" ]; then
                    log_warning "后端日志片段（最近50行）："
                    tail -n 50 "$backend_log_file" | sed 's/^/    /'
                fi
                return 1
            fi
            
            for url in "${health_urls[@]}"; do
                if check_url "$url" 2; then
                    local total_time=$(($(date +%s) - start_time))
                    log_success "后端服务健康检查通过 (总耗时: ${total_time}秒)"
                    return 0
                fi
            done
            
            # 每0.5秒检查一次
            sleep 0.5
            health_attempts=$((health_attempts + 1))
            
            # 每5秒输出一次进度
            if [ $((health_attempts % 10)) -eq 0 ]; then
                log "健康检查中... (${health_attempts}秒)"
            fi
        done
    else
        log_error "后端端口未就绪"
        # 即使端口未就绪，也检查进程状态和日志
        if kill -0 "$BACKEND_PID" 2>/dev/null; then
            log_warning "后端进程仍在运行，但端口未监听"
            if [ -f "$backend_log_file" ]; then
                log_warning "后端日志片段（最近30行）："
                tail -n 30 "$backend_log_file" | sed 's/^/    /'
            fi
        fi
        return 1
    fi
    
    local total_time=$(($(date +%s) - start_time))
    
    log_error "后端服务启动超时 (${total_time}秒)"
    
    # 检查进程状态
    if kill -0 "$BACKEND_PID" 2>/dev/null; then
        log_warning "后端进程仍在运行 (PID: $BACKEND_PID)，但健康检查失败"
        log_warning "可能原因："
        log_warning "  1. 服务初始化时间过长"
        log_warning "  2. 数据库连接问题"
        log_warning "  3. 依赖服务未就绪"
        log_warning "  4. 健康检查接口路径不正确"
        
        # 尝试直接访问根路径
        log "尝试访问根路径..."
        if check_url "http://127.0.0.1:$BACKEND_PORT/" 2; then
            log_warning "根路径可访问，但健康检查失败，服务可能已启动但健康检查接口有问题"
            # 如果根路径可访问，认为服务已启动
            return 0
        fi
    else
        log_warning "后端进程已退出 (PID: $BACKEND_PID)"
        log_warning "可能原因：启动失败或崩溃"
    fi
    
    # 输出最近的后端日志片段帮助诊断
    if [ -f "$backend_log_file" ]; then
        log_warning "后端日志片段（最近100行）："
        # 先尝试显示错误信息
        local error_lines=$(tail -n 100 "$backend_log_file" | grep -E "(ERROR|WARNING|Exception|Traceback|Failed|Error)" | tail -n 20)
        if [ -n "$error_lines" ]; then
            echo "$error_lines" | sed 's/^/    /'
        else
            # 如果没有错误，显示最后30行
            tail -n 30 "$backend_log_file" | sed 's/^/    /'
        fi
    fi
    return 1
}

# 启动前端服务
start_frontend_service() {
    log "启动前端服务..."
    
    cd "$FRONTEND_DIR"
    
    # 检查node_modules
    if [ ! -d "node_modules" ]; then
        log_error "node_modules目录不存在"
        return 1
    fi
    
    # 设置环境变量
    export REACT_APP_API_URL="http://127.0.0.1:8000"
    export NODE_ENV="development"
    
    # 启动前端服务
    local frontend_command="npm start"
    local frontend_log_file="$PROJECT_ROOT/logs/frontend.log"
    
    log "执行命令: $frontend_command"
    
    # 后台启动服务
    nohup $frontend_command > "$frontend_log_file" 2>&1 &
    FRONTEND_PID=$!
    
    # 保存PID
    echo "$FRONTEND_PID" > "$PROJECT_ROOT/logs/frontend.pid"
    
    log_success "前端服务已启动 (PID: $FRONTEND_PID, 端口: $FRONTEND_PORT)"
    
    # 等待服务启动（优化：更智能的检测策略）
    log "等待前端服务启动..."
    local frontend_start_time=$(date +%s)
    local frontend_health_url="http://127.0.0.1:$FRONTEND_PORT"
    local port_attempts=0
    local response_attempts=0
    local max_port_attempts=90  # 前端编译可能需要更长时间
    local max_response_attempts=60
    local port_ready=false
    
    # 第一阶段：等待端口监听（优化：更频繁的检测）
    while [ $port_attempts -lt $max_port_attempts ] && [ "$port_ready" = false ]; do
        # 检查进程状态
        if ! kill -0 "$FRONTEND_PID" 2>/dev/null; then
            log_error "前端进程已退出，启动失败"
            if [ -f "$PROJECT_ROOT/logs/frontend.log" ]; then
                log_warning "前端日志片段（最近50行）："
                tail -n 50 "$PROJECT_ROOT/logs/frontend.log" | sed 's/^/    /'
            fi
            return 1
        fi
        
        # 检查端口
        if port_listening $FRONTEND_PORT; then
            port_ready=true
            local elapsed_time=$(($(date +%s) - frontend_start_time))
            log "前端端口 $FRONTEND_PORT 已监听 (${elapsed_time}秒)"
            break
        fi
        
        # 每0.5秒检查一次
        sleep 0.5
        port_attempts=$((port_attempts + 1))
        
        # 每10秒输出一次进度
        if [ $((port_attempts % 20)) -eq 0 ]; then
            log "等待前端端口监听... (${port_attempts}秒)"
        fi
    done
    
    # 第二阶段：等待服务响应（优化：更快的检测频率）
    if [ "$port_ready" = true ]; then
        log "等待前端服务响应..."
        
        # 给前端服务一点时间完成初始化
        sleep 2
        
        while [ $response_attempts -lt $max_response_attempts ]; do
            # 检查进程状态
            if ! kill -0 "$FRONTEND_PID" 2>/dev/null; then
                log_error "前端进程已退出，响应检查失败"
                if [ -f "$PROJECT_ROOT/logs/frontend.log" ]; then
                    log_warning "前端日志片段（最近50行）："
                    tail -n 50 "$PROJECT_ROOT/logs/frontend.log" | sed 's/^/    /'
                fi
                return 1
            fi
            
            if check_url "$frontend_health_url" 3; then
                local total_time=$(($(date +%s) - frontend_start_time))
                log_success "前端服务健康检查通过 (总耗时: ${total_time}秒)"
                return 0
            fi
            
            # 每0.5秒检查一次
            sleep 0.5
            response_attempts=$((response_attempts + 1))
            
            # 每5秒输出一次进度
            if [ $((response_attempts % 10)) -eq 0 ]; then
                log "等待响应... (${response_attempts}秒)"
            fi
        done
    else
        log_error "前端端口未就绪"
        # 即使端口未就绪，也检查进程状态和日志
        if kill -0 "$FRONTEND_PID" 2>/dev/null; then
            log_warning "前端进程仍在运行，但端口未监听"
            if [ -f "$PROJECT_ROOT/logs/frontend.log" ]; then
                log_warning "前端日志片段（最近30行）："
                tail -n 30 "$PROJECT_ROOT/logs/frontend.log" | sed 's/^/    /'
            fi
        fi
        return 1
    fi
    
    local total_time=$(($(date +%s) - frontend_start_time))
    
    log_error "前端服务启动超时 (${total_time}秒)"
    
    # 检查进程状态
    if kill -0 "$FRONTEND_PID" 2>/dev/null; then
        log_warning "前端进程仍在运行 (PID: $FRONTEND_PID)，但健康检查失败"
        log_warning "可能原因："
        log_warning "  1. 前端编译时间过长"
        log_warning "  2. 端口被其他服务占用"
        log_warning "  3. 依赖模块加载问题"
        log_warning "  4. 前端服务可能仍在编译中"
        
        # 如果端口已监听，认为服务已启动
        if port_listening $FRONTEND_PORT; then
            log_warning "端口已监听，服务可能已启动但响应较慢"
            return 0
        fi
    else
        log_warning "前端进程已退出 (PID: $FRONTEND_PID)"
    fi
    
    # 输出最近的前端日志片段帮助诊断
    if [ -f "$PROJECT_ROOT/logs/frontend.log" ]; then
        log_warning "前端日志片段（最近100行）："
        # 先尝试显示错误信息
        local error_lines=$(tail -n 100 "$PROJECT_ROOT/logs/frontend.log" | grep -E "(error|Error|ERROR|warn|Warn|WARN|fail|Fail|FAIL|compiled|Compiled)" | tail -n 30)
        if [ -n "$error_lines" ]; then
            echo "$error_lines" | sed 's/^/    /'
        else
            # 如果没有错误，显示最后30行
            tail -n 30 "$PROJECT_ROOT/logs/frontend.log" | sed 's/^/    /'
        fi
    fi
    return 1
}

# 自动打开浏览器（优化：减少等待时间）
open_browser() {
    log "自动打开浏览器..."
    
    sleep 2
    
    # 检查操作系统并打开浏览器
    case $(uname -s) in
        "Darwin")
            if command -v open >/dev/null 2>&1; then
                open "http://127.0.0.1:$FRONTEND_PORT"
                log_success "浏览器已打开: http://127.0.0.1:$FRONTEND_PORT"
            else
                log_warning "无法打开浏览器（open命令不可用）"
            fi
            ;;
        "Linux")
            if command -v xdg-open >/dev/null 2>&1; then
                xdg-open "http://127.0.0.1:$FRONTEND_PORT"
                log_success "浏览器已打开: http://127.0.0.1:$FRONTEND_PORT"
            else
                log_warning "无法打开浏览器（xdg-open命令不可用）"
            fi
            ;;
        *)
            log_warning "不支持的操作系统，无法自动打开浏览器"
            ;;
    esac
}

# 主函数
main() {
    echo ""
    echo "🚀 股票分析大师系统 - 极简启动"
    echo "================================"
    echo "📅 启动时间: $(date '+%Y-%m-%d %H:%M:%S')"
    echo "📁 项目目录: $PROJECT_ROOT"
    echo "================================"
    echo ""
    
    # 加载配置
    load_config
    log "后端端口: $BACKEND_PORT, 前端端口: $FRONTEND_PORT"
    
    # 检查Python依赖（优化：先检查依赖，再清理服务）
    if ! check_python_dependencies; then
        log_error "Python依赖检查失败"
        exit 1
    fi
    
    # 快速停止现有服务
    log "清理现有服务..."
    
    # 检查并清理后端端口
    if port_in_use $BACKEND_PORT; then
        local existing_pids=$(get_port_pids $BACKEND_PORT)
        if [ -n "$existing_pids" ]; then
            local pid_array=($existing_pids)
            if [ ${#pid_array[@]} -eq 1 ]; then
                log "检测到端口 $BACKEND_PORT 被占用 (PID: ${pid_array[0]})"
            else
                log "检测到端口 $BACKEND_PORT 被占用 (PID: ${pid_array[*]})"
            fi
        fi
        stop_port_service "$BACKEND_PORT" "后端服务"
        sleep 1
    fi
    
    # 检查并清理前端端口
    if port_in_use $FRONTEND_PORT; then
        local existing_pids=$(get_port_pids $FRONTEND_PORT)
        if [ -n "$existing_pids" ]; then
            local pid_array=($existing_pids)
            if [ ${#pid_array[@]} -eq 1 ]; then
                log "检测到端口 $FRONTEND_PORT 被占用 (PID: ${pid_array[0]})"
            else
                log "检测到端口 $FRONTEND_PORT 被占用 (PID: ${pid_array[*]})"
            fi
        fi
        stop_port_service "$FRONTEND_PORT" "前端服务"
        sleep 1
    fi
    
    # 清理残留的进程（通过进程名匹配）
    local uvicorn_pids=$(pgrep -f "uvicorn app.main:app" 2>/dev/null)
    if [ -n "$uvicorn_pids" ]; then
        log "清理残留的uvicorn进程: $uvicorn_pids"
        echo "$uvicorn_pids" | xargs kill -TERM 2>/dev/null || true
        sleep 1
    fi
    
    # 启动后端服务
    if ! start_backend_service; then
        log_error "后端服务启动失败"
        cleanup_on_failure
        exit 1
    fi
    
    # 启动前端服务
    if ! start_frontend_service; then
        log_error "前端服务启动失败"
        cleanup_on_failure
        exit 1
    fi
    
    # 自动打开浏览器
    open_browser
    
    # 显示完成信息（简化输出，主脚本会显示完整信息）
    log_success "所有服务已成功启动"
}

# 如果直接运行此脚本
if [ "${BASH_SOURCE[0]}" = "${0}" ]; then
    main "$@"
fi
