#!/bin/bash

# 股票分析系统环境检测模块
# 版本: v4.0
# 功能: 全面检测系统运行环境，自动安装缺失组件

# 引入通用工具函数
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/utils.sh"

# 配置文件路径
CONFIG_FILE="$SCRIPT_DIR/../configs/startup_config.json"
AI_CONFIG_FILE="$SCRIPT_DIR/../configs/ai_models_config.json"

# 初始化环境检测日志
init_logging "logs" "environment.log"

# 全局变量
SYSTEM_INFO=""
OS_TYPE=""
OS_VERSION=""
MISSING_COMPONENTS=()
INSTALLATION_REQUIRED=false

# 检测系统信息
detect_system_info() {
    print_step "检测系统信息..."
    
    # 获取系统信息
    SYSTEM_INFO=$(get_system_info)
    OS_TYPE=$(echo $SYSTEM_INFO | cut -d':' -f1)
    OS_VERSION=$(echo $SYSTEM_INFO | cut -d':' -f2)
    
    print_success "操作系统: $OS_TYPE $OS_VERSION"
    log $LOG_INFO "系统信息: $SYSTEM_INFO"
    
    # 检查是否支持的操作系统
    local supported_os=$(parse_json_config "$CONFIG_FILE" "system_requirements.operating_systems")
    if [[ ! "$supported_os" =~ "$OS_TYPE" ]]; then
        print_warning "当前操作系统可能不被完全支持: $OS_TYPE"
        print_info "支持的操作系统: $supported_os"
    fi
}

# 检查Python环境
check_python_environment() {
    print_step "检测Python环境..."
    
    local python_version_required=$(parse_json_config "$CONFIG_FILE" "system_requirements.python.min_version")
    local python_version_recommended=$(parse_json_config "$CONFIG_FILE" "system_requirements.python.recommended_version")
    
    if command_exists python3; then
        local python_version=$(python3 --version 2>&1 | grep -o '[0-9]\+\.[0-9]\+\.[0-9]\+')
        print_success "Python版本: $python_version"
        
        # 检查版本是否满足要求
        if version_compare "$python_version" "$python_version_required" ">="; then
            print_success "Python版本满足要求"
        else
            print_warning "Python版本过低，需要 $python_version_required 或更高版本"
            MISSING_COMPONENTS+=("python")
            INSTALLATION_REQUIRED=true
        fi
    else
        print_error "Python3未安装"
        MISSING_COMPONENTS+=("python")
        INSTALLATION_REQUIRED=true
    fi
    
    # 检查pip
    if command_exists pip3; then
        print_success "pip3已安装"
    else
        print_warning "pip3未安装"
        MISSING_COMPONENTS+=("pip")
        INSTALLATION_REQUIRED=true
    fi
    
    # 检查venv模块
    if python3 -c "import venv" 2>/dev/null; then
        print_success "venv模块可用"
    else
        print_warning "venv模块不可用"
        MISSING_COMPONENTS+=("venv")
        INSTALLATION_REQUIRED=true
    fi
}

# 检查Node.js环境
check_nodejs_environment() {
    print_step "检测Node.js环境..."
    
    local node_version_required=$(parse_json_config "$CONFIG_FILE" "system_requirements.node.min_version")
    
    if command_exists node; then
        local node_version=$(node --version | sed 's/v//')
        print_success "Node.js版本: $node_version"
        
        # 检查版本是否满足要求
        if version_compare "$node_version" "$node_version_required" ">="; then
            print_success "Node.js版本满足要求"
        else
            print_warning "Node.js版本过低，需要 $node_version_required 或更高版本"
            MISSING_COMPONENTS+=("nodejs")
            INSTALLATION_REQUIRED=true
        fi
    else
        print_error "Node.js未安装"
        MISSING_COMPONENTS+=("nodejs")
        INSTALLATION_REQUIRED=true
    fi
    
    # 检查npm
    if command_exists npm; then
        local npm_version=$(npm --version)
        print_success "npm版本: $npm_version"
    else
        print_warning "npm未安装"
        MISSING_COMPONENTS+=("npm")
        INSTALLATION_REQUIRED=true
    fi
}

# 检查PostgreSQL环境
check_postgresql_environment() {
    print_step "检测PostgreSQL环境..."
    
    local pg_version_required=$(parse_json_config "$CONFIG_FILE" "system_requirements.postgresql.version")
    local pg_host=$(parse_json_config "$CONFIG_FILE" "system_requirements.postgresql.connection.host")
    local pg_port=$(parse_json_config "$CONFIG_FILE" "system_requirements.postgresql.connection.port")
    local pg_user=$(parse_json_config "$CONFIG_FILE" "system_requirements.postgresql.connection.user")
    local pg_password=$(parse_json_config "$CONFIG_FILE" "system_requirements.postgresql.connection.password")
    local pg_database=$(parse_json_config "$CONFIG_FILE" "system_requirements.postgresql.connection.database")
    
    # 检查PostgreSQL服务是否运行
    if port_in_use $pg_port; then
        print_success "PostgreSQL服务正在运行 (端口 $pg_port)"
        
        # 尝试连接数据库
        if command_exists psql; then
            # 设置密码环境变量
            export PGPASSWORD="$pg_password"
            
            if psql -h "$pg_host" -p "$pg_port" -U "$pg_user" -d "$pg_database" -c "\q" 2>/dev/null; then
                print_success "PostgreSQL连接成功"
                
                # 检查PostgreSQL版本
                local pg_version=$(psql -h "$pg_host" -p "$pg_port" -U "$pg_user" -d "$pg_database" -t -c "SELECT version();" 2>/dev/null | grep -o '[0-9]\+\.[0-9]\+' | head -1)
                if [ -n "$pg_version" ]; then
                    print_success "PostgreSQL版本: $pg_version"
                    
                    if version_compare "$pg_version" "$pg_version_required" ">="; then
                        print_success "PostgreSQL版本满足要求"
                    else
                        print_warning "PostgreSQL版本过低，需要 $pg_version_required 或更高版本"
                        MISSING_COMPONENTS+=("postgresql")
                        INSTALLATION_REQUIRED=true
                    fi
                fi
            else
                print_error "PostgreSQL连接失败"
                MISSING_COMPONENTS+=("postgresql_connection")
                INSTALLATION_REQUIRED=true
            fi
        else
            print_warning "psql客户端未安装"
            MISSING_COMPONENTS+=("psql")
            INSTALLATION_REQUIRED=true
        fi
    else
        print_error "PostgreSQL服务未运行 (端口 $pg_port)"
        MISSING_COMPONENTS+=("postgresql")
        INSTALLATION_REQUIRED=true
    fi
}

# 检查系统工具
check_system_tools() {
    print_step "检测系统工具..."
    
    local required_tools=$(parse_json_config "$CONFIG_FILE" "system_requirements.system_tools.required")
    local optional_tools=$(parse_json_config "$CONFIG_FILE" "system_requirements.system_tools.optional")
    
    # 检查必需工具
    echo "$required_tools" | python3 -c "
import json
import sys
try:
    tools = json.load(sys.stdin)
    for tool in tools:
        print(tool)
except:
    pass
" | while read tool; do
        if [ -n "$tool" ]; then
            if command_exists "$tool"; then
                print_success "$tool 已安装"
            else
                print_warning "$tool 未安装"
                MISSING_COMPONENTS+=("$tool")
                INSTALLATION_REQUIRED=true
            fi
        fi
    done
    
    # 检查可选工具
    echo "$optional_tools" | python3 -c "
import json
import sys
try:
    tools = json.load(sys.stdin)
    for tool in tools:
        print(tool)
except:
    pass
" | while read tool; do
        if [ -n "$tool" ]; then
            if command_exists "$tool"; then
                print_success "$tool 已安装 (可选)"
            else
                print_info "$tool 未安装 (可选)"
            fi
        fi
    done
}

# 检查网络连接
check_network_connectivity() {
    print_step "检测网络连接..."
    
    local test_urls=(
        "https://api.deepseek.com"
        "http://188.188.110.4:6002"
        "https://pypi.org"
        "https://registry.npmjs.org"
    )
    
    for url in "${test_urls[@]}"; do
        if check_url "$url" 10; then
            print_success "网络连接正常: $url"
        else
            print_warning "网络连接失败: $url"
            MISSING_COMPONENTS+=("network_$url")
        fi
    done
}

# 版本比较函数
version_compare() {
    local version1=$1
    local operator=$2
    local version2=$3
    
    if [ "$operator" = ">=" ]; then
        # 简单的版本比较（不使用packaging模块）
        local v1_parts=(${version1//./ })
        local v2_parts=(${version2//./ })
        
        # 确保至少有3个部分
        for i in {0..2}; do
            local v1_part=${v1_parts[$i]:-0}
            local v2_part=${v2_parts[$i]:-0}
            
            if [ $v1_part -gt $v2_part ]; then
                return 0
            elif [ $v1_part -lt $v2_part ]; then
                return 1
            fi
        done
        return 0
    fi
}

# 自动安装缺失组件
install_missing_components() {
    if [ ${#MISSING_COMPONENTS[@]} -eq 0 ]; then
        print_success "所有必需组件都已安装"
        return 0
    fi
    
    print_step "开始安装缺失组件..."
    
    for component in "${MISSING_COMPONENTS[@]}"; do
        case $component in
            "python")
                install_python
                ;;
            "nodejs")
                install_nodejs
                ;;
            "postgresql")
                install_postgresql
                ;;
            "pip"|"venv")
                install_python_tools
                ;;
            "npm")
                install_npm
                ;;
            "curl"|"wget"|"git"|"lsof"|"ps")
                install_system_tools "$component"
                ;;
            "psql")
                install_postgresql_client
                ;;
            *)
                print_warning "未知组件: $component"
                ;;
        esac
    done
}

# 安装Python
install_python() {
    print_step "安装Python..."
    
    case $OS_TYPE in
        "Darwin")
            if command_exists brew; then
                print_info "使用Homebrew安装Python..."
                brew install python@3.11
            else
                print_error "需要先安装Homebrew"
                return 1
            fi
            ;;
        "Linux")
            print_info "使用apt安装Python..."
            sudo apt-get update
            sudo apt-get install -y python3.11 python3.11-venv python3.11-pip
            ;;
        *)
            print_error "不支持的操作系统: $OS_TYPE"
            return 1
            ;;
    esac
    
    if [ $? -eq 0 ]; then
        print_success "Python安装成功"
    else
        print_error "Python安装失败"
        return 1
    fi
}

# 安装Node.js
install_nodejs() {
    print_step "安装Node.js..."
    
    case $OS_TYPE in
        "Darwin")
            if command_exists brew; then
                print_info "使用Homebrew安装Node.js..."
                brew install node@18
            else
                print_error "需要先安装Homebrew"
                return 1
            fi
            ;;
        "Linux")
            print_info "使用NodeSource安装Node.js..."
            curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
            sudo apt-get install -y nodejs
            ;;
        *)
            print_error "不支持的操作系统: $OS_TYPE"
            return 1
            ;;
    esac
    
    if [ $? -eq 0 ]; then
        print_success "Node.js安装成功"
    else
        print_error "Node.js安装失败"
        return 1
    fi
}

# 安装PostgreSQL
install_postgresql() {
    print_step "安装PostgreSQL..."
    
    case $OS_TYPE in
        "Darwin")
            if command_exists brew; then
                print_info "使用Homebrew安装PostgreSQL..."
                brew install postgresql@17
                brew services start postgresql@17
                
                # 创建数据库和用户
                create_postgresql_setup
            else
                print_error "需要先安装Homebrew"
                return 1
            fi
            ;;
        "Linux")
            print_info "使用apt安装PostgreSQL..."
            sudo apt-get update
            sudo apt-get install -y postgresql-17 postgresql-contrib-17
            sudo systemctl start postgresql
            sudo systemctl enable postgresql
            
            # 创建数据库和用户
            create_postgresql_setup
            ;;
        *)
            print_error "不支持的操作系统: $OS_TYPE"
            return 1
            ;;
    esac
    
    if [ $? -eq 0 ]; then
        print_success "PostgreSQL安装成功"
    else
        print_error "PostgreSQL安装失败"
        return 1
    fi
}

# 创建PostgreSQL设置
create_postgresql_setup() {
    print_step "配置PostgreSQL数据库和用户..."
    
    local pg_user="chenli"
    local pg_password="011235"
    local pg_database="stock_analysis"
    
    # 创建用户和数据库
    sudo -u postgres psql <<EOF
CREATE USER $pg_user WITH PASSWORD '$pg_password';
CREATE DATABASE $pg_database OWNER $pg_user;
GRANT ALL PRIVILEGES ON DATABASE $pg_database TO $pg_user;
\q
EOF
    
    if [ $? -eq 0 ]; then
        print_success "PostgreSQL用户和数据库创建成功"
    else
        print_warning "PostgreSQL用户和数据库可能已存在"
    fi
}

# 安装Python工具
install_python_tools() {
    print_step "安装Python工具..."
    
    case $OS_TYPE in
        "Darwin"|"Linux")
            if command_exists python3; then
                python3 -m ensurepip --upgrade
                print_success "Python工具安装成功"
            else
                print_error "Python3未安装"
                return 1
            fi
            ;;
        *)
            print_error "不支持的操作系统: $OS_TYPE"
            return 1
            ;;
    esac
}

# 安装npm
install_npm() {
    print_step "安装npm..."
    
    if command_exists node; then
        # npm通常随Node.js一起安装
        print_success "npm已可用"
    else
        print_error "需要先安装Node.js"
        return 1
    fi
}

# 安装PostgreSQL客户端
install_postgresql_client() {
    print_step "安装PostgreSQL客户端..."
    
    case $OS_TYPE in
        "Darwin")
            if command_exists brew; then
                brew install postgresql@17
            fi
            ;;
        "Linux")
            sudo apt-get install -y postgresql-client-17
            ;;
        *)
            print_error "不支持的操作系统: $OS_TYPE"
            return 1
            ;;
    esac
}

# 安装系统工具
install_system_tools() {
    local tool=$1
    
    print_step "安装系统工具: $tool"
    
    case $OS_TYPE in
        "Darwin")
            if command_exists brew; then
                case $tool in
                    "curl"|"wget"|"git")
                        # 这些工具通常已预装
                        print_success "$tool 已可用"
                        ;;
                    "lsof"|"ps")
                        # 这些工具通常已预装
                        print_success "$tool 已可用"
                        ;;
                    *)
                        brew install "$tool"
                        ;;
                esac
            fi
            ;;
        "Linux")
            sudo apt-get update
            case $tool in
                "curl"|"wget"|"git"|"lsof"|"ps")
                    sudo apt-get install -y "$tool"
                    ;;
                *)
                    sudo apt-get install -y "$tool"
                    ;;
            esac
            ;;
        *)
            print_error "不支持的操作系统: $OS_TYPE"
            return 1
            ;;
    esac
}

# 验证环境
verify_environment() {
    print_step "验证环境配置..."
    
    local all_good=true
    
    # 重新检查关键组件
    if ! command_exists python3; then
        print_error "Python3仍然不可用"
        all_good=false
    fi
    
    if ! command_exists node; then
        print_error "Node.js仍然不可用"
        all_good=false
    fi
    
    if ! port_in_use 5432; then
        print_error "PostgreSQL服务仍然不可用"
        all_good=false
    fi
    
    if [ "$all_good" = true ]; then
        print_success "环境验证通过"
        return 0
    else
        print_error "环境验证失败"
        return 1
    fi
}

# 主函数
main() {
    print_step "开始环境检测..."
    
    # 检查配置文件
    if [ ! -f "$CONFIG_FILE" ]; then
        print_error "配置文件不存在: $CONFIG_FILE"
        exit 1
    fi
    
    # 验证JSON配置文件
    if ! validate_json_file "$CONFIG_FILE"; then
        print_error "配置文件格式错误: $CONFIG_FILE"
        exit 1
    fi
    
    # 执行环境检测
    detect_system_info
    check_python_environment
    check_nodejs_environment
    check_postgresql_environment
    check_system_tools
    check_network_connectivity
    
    # 如果需要安装组件
    if [ "$INSTALLATION_REQUIRED" = true ]; then
        print_info "发现缺失组件，开始自动安装..."
        install_missing_components
        
        # 验证安装结果
        if ! verify_environment; then
            print_error "环境配置失败"
            exit 1
        fi
    fi
    
    print_success "环境检测完成"
    log $LOG_INFO "环境检测成功完成"
}

# 如果直接运行此脚本
if [ "${BASH_SOURCE[0]}" = "${0}" ]; then
    main "$@"
fi
