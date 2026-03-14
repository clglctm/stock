#!/bin/bash

# 股票分析系统启动脚本通用工具函数
# 版本: v4.0
# 创建时间: 2025-01-15

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
WHITE='\033[1;37m'
NC='\033[0m' # No Color

# 日志级别
LOG_ERROR=1
LOG_WARN=2
LOG_INFO=3
LOG_DEBUG=4

# 默认日志级别
LOG_LEVEL=${LOG_LEVEL:-$LOG_INFO}

# 日志函数
log() {
    local level=$1
    shift
    local message="$@"
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    
    if [ $level -le $LOG_LEVEL ]; then
        case $level in
            $LOG_ERROR)
                echo -e "${RED}[ERROR]${NC} ${timestamp} - $message" | tee -a "$LOG_FILE"
                ;;
            $LOG_WARN)
                echo -e "${YELLOW}[WARN]${NC} ${timestamp} - $message" | tee -a "$LOG_FILE"
                ;;
            $LOG_INFO)
                echo -e "${GREEN}[INFO]${NC} ${timestamp} - $message" | tee -a "$LOG_FILE"
                ;;
            $LOG_DEBUG)
                echo -e "${CYAN}[DEBUG]${NC} ${timestamp} - $message" | tee -a "$LOG_FILE"
                ;;
        esac
    fi
}

# 打印带颜色的消息
print_success() {
    echo -e "${GREEN}✅ $1${NC}"
    log $LOG_INFO "SUCCESS: $1"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
    log $LOG_ERROR "ERROR: $1"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
    log $LOG_WARN "WARNING: $1"
}

print_info() {
    echo -e "${BLUE}ℹ️  $1${NC}"
    log $LOG_INFO "INFO: $1"
}

print_step() {
    echo -e "${PURPLE}🔄 $1${NC}"
    log $LOG_INFO "STEP: $1"
}

# 检查命令是否存在
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# 检查端口是否被占用
port_in_use() {
    local port=$1
    lsof -ti:$port >/dev/null 2>&1
}

# 获取端口占用的进程ID
get_port_pid() {
    local port=$1
    lsof -ti:$port 2>/dev/null
}

# 优雅关闭进程
graceful_kill() {
    local pid=$1
    local timeout=${2:-10}
    
    if [ -z "$pid" ]; then
        return 0
    fi
    
    # 尝试TERM信号
    kill -TERM $pid 2>/dev/null
    sleep 2
    
    # 检查进程是否还在运行
    if kill -0 $pid 2>/dev/null; then
        # 等待进程自然退出
        local count=0
        while [ $count -lt $timeout ]; do
            if ! kill -0 $pid 2>/dev/null; then
                return 0
            fi
            sleep 1
            count=$((count + 1))
        done
        
        # 强制杀死进程
        kill -KILL $pid 2>/dev/null
        sleep 1
        
        if kill -0 $pid 2>/dev/null; then
            return 1
        fi
    fi
    
    return 0
}

# 检查URL是否可访问
check_url() {
    local url=$1
    local timeout=${2:-10}
    
    if command_exists curl; then
        curl -f -s --max-time $timeout "$url" >/dev/null 2>&1
    elif command_exists wget; then
        wget -q --timeout=$timeout --spider "$url" 2>/dev/null
    else
        return 1
    fi
}

# 等待服务启动
wait_for_service() {
    local url=$1
    local timeout=${2:-60}
    local interval=${3:-3}
    local service_name=${4:-"服务"}
    
    print_step "等待${service_name}启动..."
    
    local count=0
    while [ $count -lt $timeout ]; do
        if check_url "$url" 5; then
            print_success "${service_name}启动成功"
            return 0
        fi
        
        sleep $interval
        count=$((count + interval))
        
        if [ $((count % 15)) -eq 0 ]; then
            print_info "仍在等待${service_name}启动... (${count}/${timeout}秒)"
        fi
    done
    
    print_error "${service_name}启动超时"
    return 1
}

# 解析JSON配置文件
parse_json_config() {
    local config_file=$1
    local key=$2
    
    if command_exists python3; then
        python3 -c "
import json
import sys
try:
    with open('$config_file', 'r', encoding='utf-8') as f:
        config = json.load(f)
    keys = '$key'.split('.')
    value = config
    for k in keys:
        value = value[k]
    print(value)
except Exception as e:
    sys.exit(1)
"
    else
        return 1
    fi
}

# 更新JSON配置文件
update_json_config() {
    local config_file=$1
    local key=$2
    local value=$3
    
    if command_exists python3; then
        python3 -c "
import json
import sys
try:
    with open('$config_file', 'r', encoding='utf-8') as f:
        config = json.load(f)
    
    keys = '$key'.split('.')
    current = config
    for k in keys[:-1]:
        if k not in current:
            current[k] = {}
        current = current[k]
    current[keys[-1]] = '$value'
    
    with open('$config_file', 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
    print('success')
except Exception as e:
    sys.exit(1)
"
    else
        return 1
    fi
}

# 获取系统信息
get_system_info() {
    local os_type=$(uname -s)
    local os_version=""
    
    case $os_type in
        Darwin)
            os_version=$(sw_vers -productVersion 2>/dev/null || echo "Unknown")
            ;;
        Linux)
            if [ -f /etc/os-release ]; then
                os_version=$(grep VERSION_ID /etc/os-release | cut -d'"' -f2)
            else
                os_version=$(uname -r)
            fi
            ;;
        *)
            os_version="Unknown"
            ;;
    esac
    
    echo "$os_type:$os_version"
}

# 检查文件是否存在且可读
check_file_readable() {
    local file_path=$1
    [ -f "$file_path" ] && [ -r "$file_path" ]
}

# 检查目录是否存在且可写
check_dir_writable() {
    local dir_path=$1
    [ -d "$dir_path" ] && [ -w "$dir_path" ]
}

# 创建目录（如果不存在）
ensure_dir() {
    local dir_path=$1
    if [ ! -d "$dir_path" ]; then
        mkdir -p "$dir_path"
        if [ $? -eq 0 ]; then
            print_success "创建目录: $dir_path"
        else
            print_error "无法创建目录: $dir_path"
            return 1
        fi
    fi
}

# 备份文件
backup_file() {
    local file_path=$1
    local backup_path="${file_path}.backup.$(date +%Y%m%d_%H%M%S)"
    
    if [ -f "$file_path" ]; then
        cp "$file_path" "$backup_path"
        if [ $? -eq 0 ]; then
            print_info "备份文件: $file_path -> $backup_path"
            return 0
        else
            print_error "备份失败: $file_path"
            return 1
        fi
    fi
    return 0
}

# 验证配置文件格式
validate_json_file() {
    local file_path=$1
    
    if command_exists python3; then
        python3 -c "
import json
import sys
try:
    with open('$file_path', 'r', encoding='utf-8') as f:
        json.load(f)
    print('valid')
except json.JSONDecodeError as e:
    print(f'JSON格式错误: {e}')
    sys.exit(1)
except Exception as e:
    print(f'文件读取错误: {e}')
    sys.exit(1)
"
    else
        print_warning "无法验证JSON文件格式（缺少python3）"
        return 0
    fi
}

# 设置环境变量
set_env_var() {
    local var_name=$1
    local var_value=$2
    local export_flag=${3:-true}
    
    if [ "$export_flag" = true ]; then
        export "$var_name"="$var_value"
    else
        eval "$var_name"="$var_value"
    fi
    
    log $LOG_DEBUG "设置环境变量: $var_name=$var_value"
}

# 获取环境变量（带默认值）
get_env_var() {
    local var_name=$1
    local default_value=${2:-""}
    
    eval "echo \${$var_name:-$default_value}"
}

# 执行命令并记录日志
execute_command() {
    local command="$@"
    local log_prefix="EXEC"
    
    log $LOG_DEBUG "$log_prefix: $command"
    
    eval "$command"
    local exit_code=$?
    
    if [ $exit_code -eq 0 ]; then
        log $LOG_DEBUG "$log_prefix: 命令执行成功"
    else
        log $LOG_ERROR "$log_prefix: 命令执行失败 (退出码: $exit_code)"
    fi
    
    return $exit_code
}

# 检查进程是否运行
is_process_running() {
    local process_pattern=$1
    pgrep -f "$process_pattern" >/dev/null 2>&1
}

# 获取进程信息
get_process_info() {
    local process_pattern=$1
    pgrep -f "$process_pattern" | head -1
}

# 清理临时文件
cleanup_temp_files() {
    local temp_dir=${1:-"/tmp"}
    local pattern=${2:-"stock_analysis_*"}
    
    find "$temp_dir" -name "$pattern" -type f -mtime +1 -delete 2>/dev/null
    log $LOG_DEBUG "清理临时文件: $temp_dir/$pattern"
}

# 显示进度条
show_progress() {
    local current=$1
    local total=$2
    local description=${3:-"进度"}
    
    local percent=$((current * 100 / total))
    local filled=$((percent / 2))
    local empty=$((50 - filled))
    
    printf "\r${CYAN}${description}: ["
    printf "%*s" $filled | tr ' ' '='
    printf "%*s" $empty | tr ' ' ' '
    printf "] %d%% (%d/%d)${NC}" $percent $current $total
}

# 完成进度条
complete_progress() {
    printf "\n"
}

# 初始化日志系统
init_logging() {
    local log_dir=${1:-"logs"}
    local log_file=${2:-"startup.log"}
    
    ensure_dir "$log_dir"
    
    export LOG_FILE="$log_dir/$log_file"
    
    # 清空日志文件
    > "$LOG_FILE"
    
    log $LOG_INFO "日志系统初始化完成: $LOG_FILE"
}

# 显示帮助信息
show_help() {
    echo "股票分析系统启动脚本工具函数"
    echo ""
    echo "用法: source utils.sh"
    echo ""
    echo "主要函数:"
    echo "  log <level> <message>     - 记录日志"
    echo "  print_success <message>   - 打印成功消息"
    echo "  print_error <message>     - 打印错误消息"
    echo "  print_warning <message>   - 打印警告消息"
    echo "  print_info <message>      - 打印信息消息"
    echo "  print_step <message>      - 打印步骤消息"
    echo "  command_exists <cmd>      - 检查命令是否存在"
    echo "  port_in_use <port>        - 检查端口是否被占用"
    echo "  check_url <url>           - 检查URL是否可访问"
    echo "  wait_for_service <url>    - 等待服务启动"
    echo "  parse_json_config <file> <key> - 解析JSON配置"
    echo "  update_json_config <file> <key> <value> - 更新JSON配置"
    echo ""
    echo "日志级别:"
    echo "  LOG_ERROR = 1"
    echo "  LOG_WARN = 2"
    echo "  LOG_INFO = 3"
    echo "  LOG_DEBUG = 4"
}

# 如果直接运行此脚本，显示帮助
if [ "${BASH_SOURCE[0]}" = "${0}" ]; then
    show_help
fi
