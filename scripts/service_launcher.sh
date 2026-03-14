#!/bin/bash

# 股票分析系统服务启动模块
# 版本: v4.0
# 功能: 启动后端和前端服务，执行健康检查

# 引入通用工具函数
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/utils.sh"

# 配置文件路径
CONFIG_FILE="$SCRIPT_DIR/../configs/startup_config.json"

# 初始化服务启动日志
init_logging "logs" "service.log"

# 全局变量
PROJECT_ROOT="$SCRIPT_DIR/.."
BACKEND_DIR="$PROJECT_ROOT/backend"
FRONTEND_DIR="$PROJECT_ROOT/frontend"
BACKEND_PID=""
FRONTEND_PID=""
BACKEND_PORT=""
FRONTEND_PORT=""

# 加载服务配置
load_service_config() {
    print_step "加载服务配置..."
    
    BACKEND_PORT=$(parse_json_config "$CONFIG_FILE" "services.backend.port")
    FRONTEND_PORT=$(parse_json_config "$CONFIG_FILE" "services.frontend.port")
    
    print_success "服务配置加载成功"
    print_info "后端端口: $BACKEND_PORT"
    print_info "前端端口: $FRONTEND_PORT"
}

# 停止现有服务
stop_existing_services() {
    print_step "停止现有服务..."
    
    # 停止后端服务
    if port_in_use $BACKEND_PORT; then
        local backend_pid=$(get_port_pid $BACKEND_PORT)
        if [ -n "$backend_pid" ]; then
            print_info "停止后端服务 (PID: $backend_pid)"
            if graceful_kill $backend_pid 10; then
                print_success "后端服务已停止"
            else
                print_error "后端服务停止失败"
                return 1
            fi
        fi
    else
        print_info "后端服务未运行"
    fi
    
    # 停止前端服务
    if port_in_use $FRONTEND_PORT; then
        local frontend_pid=$(get_port_pid $FRONTEND_PORT)
        if [ -n "$frontend_pid" ]; then
            print_info "停止前端服务 (PID: $frontend_pid)"
            if graceful_kill $frontend_pid 10; then
                print_success "前端服务已停止"
            else
                print_error "前端服务停止失败"
                return 1
            fi
        fi
    else
        print_info "前端服务未运行"
    fi
    
    # 清理残留进程
    print_info "清理残留进程..."
    
    # 清理uvicorn进程
    local uvicorn_pids=$(pgrep -f "uvicorn app.main:app" 2>/dev/null)
    if [ -n "$uvicorn_pids" ]; then
        print_info "清理uvicorn进程: $uvicorn_pids"
        pkill -f "uvicorn app.main:app" 2>/dev/null
        sleep 2
    fi
    
    # 清理npm start进程
    local npm_pids=$(pgrep -f "npm start" 2>/dev/null)
    if [ -n "$npm_pids" ]; then
        print_info "清理npm start进程: $npm_pids"
        pkill -f "npm start" 2>/dev/null
        sleep 2
    fi
    
    print_success "现有服务清理完成"
}

# 启动后端服务
start_backend_service() {
    print_step "启动后端服务..."
    
    cd "$BACKEND_DIR"
    
    # 检查虚拟环境
    local venv_path="$BACKEND_DIR/venv"
    if [ ! -d "$venv_path" ]; then
        print_error "Python虚拟环境不存在: $venv_path"
        return 1
    fi
    
    # 激活虚拟环境
    if [ -f "$venv_path/bin/activate" ]; then
        source "$venv_path/bin/activate"
        print_success "Python虚拟环境已激活"
        
        # 验证激活并设置正确的Python路径
        if [[ "$VIRTUAL_ENV" == "$venv_path" ]]; then
            # 确保使用虚拟环境中的Python
            export PYTHON_PATH="$venv_path/bin/python"
            export PYTHON_EXECUTABLE="$venv_path/bin/python"
            print_success "虚拟环境激活验证成功"
            print_info "Python路径: $PYTHON_EXECUTABLE"
        else
            print_warning "虚拟环境激活验证失败，使用系统Python"
            export PYTHON_PATH="python3"
            export PYTHON_EXECUTABLE="python3"
            print_info "Python路径: $PYTHON_EXECUTABLE"
        fi
    else
        print_error "虚拟环境激活脚本不存在"
        return 1
    fi
    
    # 设置环境变量
    local backend_env_vars=$(parse_json_config "$CONFIG_FILE" "services.backend.environment_vars")
    
    # 解析并设置环境变量
    echo "$backend_env_vars" | python3 -c "
import json
import sys
try:
    env_vars = json.load(sys.stdin)
    for key, value in env_vars.items():
        print(f'export {key}=\"{value}\"')
except:
    pass
" | while read export_line; do
        if [ -n "$export_line" ]; then
            eval "$export_line"
            print_info "设置环境变量: $export_line"
        fi
    done
    
    # 检查FastAPI应用
    print_info "检查FastAPI应用..."
    if $PYTHON_EXECUTABLE -c "from app.main import app" 2>/dev/null; then
        print_success "FastAPI应用导入成功"
    else
        print_error "FastAPI应用导入失败"
        return 1
    fi
    
    # 启动后端服务
    local backend_command="$PYTHON_EXECUTABLE -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"
    local backend_log_file="$PROJECT_ROOT/logs/backend.log"
    local backend_pid_file="$PROJECT_ROOT/logs/backend.pid"
    
    print_info "启动后端服务: $backend_command"
    
    # 后台启动服务
    nohup $backend_command > "$backend_log_file" 2>&1 &
    BACKEND_PID=$!
    
    # 保存PID
    echo "$BACKEND_PID" > "$backend_pid_file"
    
    print_success "后端服务已启动 (PID: $BACKEND_PID)"
    print_info "日志文件: $backend_log_file"
    print_info "PID文件: $backend_pid_file"
    
    return 0
}

# 启动前端服务
start_frontend_service() {
    print_step "启动前端服务..."
    
    cd "$FRONTEND_DIR"
    
    # 检查node_modules
    if [ ! -d "node_modules" ]; then
        print_error "node_modules目录不存在"
        return 1
    fi
    
    # 设置环境变量
    local frontend_env_vars=$(parse_json_config "$CONFIG_FILE" "services.frontend.environment_vars")
    
    # 解析并设置环境变量
    echo "$frontend_env_vars" | python3 -c "
import json
import sys
try:
    env_vars = json.load(sys.stdin)
    for key, value in env_vars.items():
        print(f'export {key}=\"{value}\"')
except:
    pass
" | while read export_line; do
        if [ -n "$export_line" ]; then
            eval "$export_line"
            print_info "设置环境变量: $export_line"
        fi
    done
    
    # 检查package.json
    if [ ! -f "package.json" ]; then
        print_error "package.json文件不存在"
        return 1
    fi
    
    # 启动前端服务
    local frontend_command=$(parse_json_config "$CONFIG_FILE" "services.frontend.start_command")
    local frontend_log_file="$PROJECT_ROOT/logs/frontend.log"
    local frontend_pid_file="$PROJECT_ROOT/logs/frontend.pid"
    
    print_info "启动前端服务: $frontend_command"
    
    # 后台启动服务
    nohup $frontend_command > "$frontend_log_file" 2>&1 &
    FRONTEND_PID=$!
    
    # 保存PID
    echo "$FRONTEND_PID" > "$frontend_pid_file"
    
    print_success "前端服务已启动 (PID: $FRONTEND_PID)"
    print_info "日志文件: $frontend_log_file"
    print_info "PID文件: $frontend_pid_file"
    
    return 0
}

# 执行健康检查
perform_health_checks() {
    print_step "执行健康检查..."
    
    # 等待服务启动
    print_info "等待服务启动..."
    sleep 5
    
    # 检查后端健康状态
    local backend_health_url="http://127.0.0.1:$BACKEND_PORT/health"
    local backend_startup_timeout=$(parse_json_config "$CONFIG_FILE" "services.backend.startup_timeout")
    
    print_info "检查后端健康状态..."
    if wait_for_service "$backend_health_url" $backend_startup_timeout 3 "后端服务"; then
        print_success "后端服务健康检查通过"
        
        # 获取详细健康信息
        local health_response=$(curl -s "$backend_health_url" 2>/dev/null)
        if [ -n "$health_response" ]; then
            local system_status=$(echo "$health_response" | python3 -c "
import json, sys
try:
    data = json.load(sys.stdin)
    print(data.get('status', 'unknown'))
except:
    print('unknown')
")
            print_info "系统状态: $system_status"
        fi
    else
        print_error "后端服务健康检查失败"
        return 1
    fi
    
    # 检查前端健康状态
    local frontend_health_url="http://127.0.0.1:$FRONTEND_PORT"
    local frontend_startup_timeout=$(parse_json_config "$CONFIG_FILE" "services.frontend.startup_timeout")
    
    print_info "检查前端健康状态..."
    if wait_for_service "$frontend_health_url" $frontend_startup_timeout 3 "前端服务"; then
        print_success "前端服务健康检查通过"
    else
        print_error "前端服务健康检查失败"
        return 1
    fi
    
    return 0
}

# 监控服务状态
monitor_services() {
    print_step "启动服务监控..."
    
    # 创建监控脚本
    local monitor_script="$PROJECT_ROOT/scripts/service_monitor.sh"
    
    cat > "$monitor_script" << 'EOF'
#!/bin/bash

# 服务监控脚本
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_PID_FILE="$PROJECT_ROOT/logs/backend.pid"
FRONTEND_PID_FILE="$PROJECT_ROOT/logs/frontend.pid"

while true; do
    # 检查后端服务
    if [ -f "$BACKEND_PID_FILE" ]; then
        local backend_pid=$(cat "$BACKEND_PID_FILE")
        if ! kill -0 "$backend_pid" 2>/dev/null; then
            echo "$(date): 后端服务进程已停止" >> "$PROJECT_ROOT/logs/monitor.log"
        fi
    fi
    
    # 检查前端服务
    if [ -f "$FRONTEND_PID_FILE" ]; then
        local frontend_pid=$(cat "$FRONTEND_PID_FILE")
        if ! kill -0 "$frontend_pid" 2>/dev/null; then
            echo "$(date): 前端服务进程已停止" >> "$PROJECT_ROOT/logs/monitor.log"
        fi
    fi
    
    sleep 30
done
EOF
    
    chmod +x "$monitor_script"
    
    # 后台启动监控
    nohup "$monitor_script" > "$PROJECT_ROOT/logs/monitor.log" 2>&1 &
    
    print_success "服务监控已启动"
}

# 自动打开浏览器
open_browser() {
    print_step "自动打开浏览器..."
    
    local browser_url=$(parse_json_config "$CONFIG_FILE" "browser.url")
    local browser_delay=$(parse_json_config "$CONFIG_FILE" "browser.delay")
    local auto_open=$(parse_json_config "$CONFIG_FILE" "browser.auto_open")
    
    if [ "$auto_open" = "true" ]; then
        print_info "等待 $browser_delay 秒后打开浏览器..."
        sleep $browser_delay
        
        # 检查操作系统并打开浏览器
        case $(uname -s) in
            "Darwin")
                if command_exists open; then
                    open "$browser_url"
                    print_success "浏览器已打开: $browser_url"
                else
                    print_warning "无法打开浏览器（open命令不可用）"
                fi
                ;;
            "Linux")
                if command_exists xdg-open; then
                    xdg-open "$browser_url"
                    print_success "浏览器已打开: $browser_url"
                else
                    print_warning "无法打开浏览器（xdg-open命令不可用）"
                fi
                ;;
            *)
                print_warning "不支持的操作系统，无法自动打开浏览器"
                ;;
        esac
    else
        print_info "自动打开浏览器已禁用"
    fi
}

# 生成服务状态报告
generate_service_report() {
    print_step "生成服务状态报告..."
    
    local report_file="logs/service_report.txt"
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    
    {
        echo "股票分析系统服务状态报告"
        echo "生成时间: $timestamp"
        echo "================================"
        echo ""
        
        echo "服务进程信息:"
        echo "后端服务PID: $BACKEND_PID"
        echo "前端服务PID: $FRONTEND_PID"
        echo ""
        
        echo "端口状态:"
        if port_in_use $BACKEND_PORT; then
            echo "后端端口 $BACKEND_PORT: ✅ 已占用"
        else
            echo "后端端口 $BACKEND_PORT: ❌ 未占用"
        fi
        
        if port_in_use $FRONTEND_PORT; then
            echo "前端端口 $FRONTEND_PORT: ✅ 已占用"
        else
            echo "前端端口 $FRONTEND_PORT: ❌ 未占用"
        fi
        echo ""
        
        echo "健康检查结果:"
        local backend_health_url="http://127.0.0.1:$BACKEND_PORT/health"
        if check_url "$backend_health_url" 5; then
            echo "后端健康检查: ✅ 通过"
        else
            echo "后端健康检查: ❌ 失败"
        fi
        
        local frontend_health_url="http://127.0.0.1:$FRONTEND_PORT"
        if check_url "$frontend_health_url" 5; then
            echo "前端健康检查: ✅ 通过"
        else
            echo "前端健康检查: ❌ 失败"
        fi
        echo ""
        
        echo "访问地址:"
        echo "前端应用: http://127.0.0.1:$FRONTEND_PORT"
        echo "后端API: http://127.0.0.1:$BACKEND_PORT"
        echo "API文档: http://127.0.0.1:$BACKEND_PORT/docs"
        echo "健康检查: http://127.0.0.1:$BACKEND_PORT/health"
        
    } > "$report_file"
    
    print_success "服务状态报告已生成: $report_file"
}

# 主函数
main() {
    print_step "开始服务启动..."
    
    # 检查配置文件
    if [ ! -f "$CONFIG_FILE" ]; then
        print_error "配置文件不存在: $CONFIG_FILE"
        exit 1
    fi
    
    # 检查项目目录结构
    if [ ! -d "$BACKEND_DIR" ] || [ ! -d "$FRONTEND_DIR" ]; then
        print_error "项目目录结构不完整"
        print_info "后端目录: $BACKEND_DIR"
        print_info "前端目录: $FRONTEND_DIR"
        exit 1
    fi
    
    # 加载服务配置
    load_service_config
    
    # 停止现有服务
    if ! stop_existing_services; then
        print_error "停止现有服务失败"
        exit 1
    fi
    
    # 启动后端服务
    if ! start_backend_service; then
        print_error "后端服务启动失败"
        exit 1
    fi
    
    # 启动前端服务
    if ! start_frontend_service; then
        print_error "前端服务启动失败"
        exit 1
    fi
    
    # 执行健康检查
    if ! perform_health_checks; then
        print_error "健康检查失败"
        exit 1
    fi
    
    # 启动服务监控
    monitor_services
    
    # 自动打开浏览器
    open_browser
    
    # 生成服务状态报告
    generate_service_report
    
    print_success "服务启动完成"
    log $LOG_INFO "服务启动成功完成"
}

# 如果直接运行此脚本
if [ "${BASH_SOURCE[0]}" = "${0}" ]; then
    main "$@"
fi
