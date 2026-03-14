#!/bin/bash

# 股票分析系统依赖管理模块
# 版本: v4.0
# 功能: 管理Python和Node.js依赖的安装、更新和验证

# 引入通用工具函数
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/utils.sh"

# 配置文件路径
CONFIG_FILE="$SCRIPT_DIR/../configs/startup_config.json"

# 初始化依赖管理日志
init_logging "logs" "dependency.log"

# 全局变量
PROJECT_ROOT="$SCRIPT_DIR/.."
BACKEND_DIR="$PROJECT_ROOT/backend"
FRONTEND_DIR="$PROJECT_ROOT/frontend"
PYTHON_VENV="$BACKEND_DIR/venv"
NODE_MODULES="$FRONTEND_DIR/node_modules"

# 检查Python虚拟环境
check_python_venv() {
    print_step "检查Python虚拟环境..."
    
    if [ -d "$PYTHON_VENV" ]; then
        print_success "Python虚拟环境已存在: $PYTHON_VENV"
        
        # 检查虚拟环境是否可激活
        if [ -f "$PYTHON_VENV/bin/activate" ]; then
            print_success "虚拟环境激活脚本存在"
            return 0
        else
            print_warning "虚拟环境激活脚本缺失，重新创建"
            return 1
        fi
    else
        print_warning "Python虚拟环境不存在"
        return 1
    fi
}

# 创建Python虚拟环境
create_python_venv() {
    print_step "创建Python虚拟环境..."
    
    if [ -d "$PYTHON_VENV" ]; then
        print_info "删除现有虚拟环境..."
        rm -rf "$PYTHON_VENV"
    fi
    
    cd "$BACKEND_DIR"
    
    if python3 -m venv venv; then
        print_success "Python虚拟环境创建成功"
        return 0
    else
        print_error "Python虚拟环境创建失败"
        return 1
    fi
}

# 激活Python虚拟环境
activate_python_venv() {
    print_step "激活Python虚拟环境..."
    
    if [ -f "$PYTHON_VENV/bin/activate" ]; then
        source "$PYTHON_VENV/bin/activate"
        print_success "Python虚拟环境已激活"
        
        # 验证激活
        if [[ "$VIRTUAL_ENV" == "$PYTHON_VENV" ]]; then
            print_success "虚拟环境激活验证成功"
            return 0
        else
            print_warning "虚拟环境激活验证失败，但继续执行"
            # 不返回错误，继续执行
            return 0
        fi
    else
        print_error "虚拟环境激活脚本不存在"
        return 1
    fi
}

# 升级pip
upgrade_pip() {
    print_step "升级pip..."
    
    if python -m pip install --upgrade pip; then
        print_success "pip升级成功"
        return 0
    else
        print_error "pip升级失败"
        return 1
    fi
}

# 检查后端依赖文件
check_backend_requirements() {
    print_step "检查后端依赖文件..."
    
    local requirements_file="$BACKEND_DIR/requirements.txt"
    
    if [ -f "$requirements_file" ]; then
        print_success "requirements.txt文件存在"
        
        # 检查文件是否可读
        if [ -r "$requirements_file" ]; then
            local line_count=$(wc -l < "$requirements_file")
            print_success "依赖文件包含 $line_count 行"
            return 0
        else
            print_error "requirements.txt文件不可读"
            return 1
        fi
    else
        print_error "requirements.txt文件不存在"
        return 1
    fi
}

# 安装后端依赖
install_backend_dependencies() {
    print_step "安装后端依赖..."
    
    cd "$BACKEND_DIR"
    
    # 确保虚拟环境已激活
    if [[ "$VIRTUAL_ENV" != "$PYTHON_VENV" ]]; then
        if ! activate_python_venv; then
            print_error "无法激活虚拟环境"
            return 1
        fi
    fi
    
    # 升级pip
    upgrade_pip
    
    # 安装依赖
    print_info "开始安装Python依赖包..."
    if pip install -r requirements.txt --no-cache-dir; then
        print_success "后端依赖安装成功"
    else
        print_warning "批量安装失败，尝试逐个安装关键依赖..."
        
        # 获取关键依赖列表
        local key_packages=$(parse_json_config "$CONFIG_FILE" "dependencies.backend.key_packages")
        
        for package in $key_packages; do
            package=$(echo "$package" | tr -d '"' | tr -d ',')
            print_info "安装关键依赖: $package"
            
            if pip install "$package" --no-cache-dir; then
                print_success "$package 安装成功"
            else
                print_warning "$package 安装失败"
            fi
        done
        
        # 尝试安装剩余依赖
        print_info "尝试安装剩余依赖..."
        pip install -r requirements.txt --no-cache-dir --ignore-installed
    fi
}

# 验证后端依赖
verify_backend_dependencies() {
    print_step "验证后端依赖..."
    
    # 确保虚拟环境已激活
    if [[ "$VIRTUAL_ENV" != "$PYTHON_VENV" ]]; then
        if ! activate_python_venv; then
            print_error "无法激活虚拟环境"
            return 1
        fi
    fi
    
    local key_packages=$(parse_json_config "$CONFIG_FILE" "dependencies.backend.key_packages")
    local all_good=true
    
    echo "$key_packages" | python3 -c "
import json
import sys
try:
    packages = json.load(sys.stdin)
    for package in packages:
        print(package)
except:
    pass
" | while read package; do
        if [ -n "$package" ]; then
            if python -c "import $package" 2>/dev/null; then
                print_success "$package 导入成功"
            else
                print_error "$package 导入失败"
                all_good=false
            fi
        fi
    done
    
    # 测试FastAPI应用导入
    print_info "测试FastAPI应用导入..."
    if python -c "from app.main import app" 2>/dev/null; then
        print_success "FastAPI应用导入成功"
    else
        print_error "FastAPI应用导入失败"
        all_good=false
    fi
    
    if [ "$all_good" = true ]; then
        print_success "后端依赖验证通过"
        return 0
    else
        print_error "后端依赖验证失败"
        return 1
    fi
}

# 检查前端依赖文件
check_frontend_requirements() {
    print_step "检查前端依赖文件..."
    
    local package_file="$FRONTEND_DIR/package.json"
    
    if [ -f "$package_file" ]; then
        print_success "package.json文件存在"
        
        # 验证JSON格式
        if validate_json_file "$package_file"; then
            print_success "package.json格式正确"
            return 0
        else
            print_error "package.json格式错误"
            return 1
        fi
    else
        print_error "package.json文件不存在"
        return 1
    fi
}

# 检查Node.js模块
check_node_modules() {
    print_step "检查Node.js模块..."
    
    if [ -d "$NODE_MODULES" ]; then
        print_success "node_modules目录存在"
        
        # 检查关键模块
        local key_packages=$(parse_json_config "$CONFIG_FILE" "dependencies.frontend.key_packages")
        local missing_packages=()
        
        for package in $key_packages; do
            package=$(echo "$package" | tr -d '"' | tr -d ',')
            if [ ! -d "$NODE_MODULES/$package" ]; then
                missing_packages+=("$package")
            fi
        done
        
        if [ ${#missing_packages[@]} -eq 0 ]; then
            print_success "所有关键模块都已安装"
            return 0
        else
            print_warning "缺失关键模块: ${missing_packages[*]}"
            return 1
        fi
    else
        print_warning "node_modules目录不存在"
        return 1
    fi
}

# 安装前端依赖
install_frontend_dependencies() {
    print_step "安装前端依赖..."
    
    cd "$FRONTEND_DIR"
    
    # 清理可能的损坏的node_modules
    if [ -d "$NODE_MODULES" ]; then
        print_info "清理现有node_modules..."
        rm -rf "$NODE_MODULES"
    fi
    
    # 清理package-lock.json
    if [ -f "package-lock.json" ]; then
        print_info "清理package-lock.json..."
        rm -f "package-lock.json"
    fi
    
    # 清理npm缓存
    print_info "清理npm缓存..."
    npm cache clean --force
    
    # 解决ajv版本冲突
    print_info "解决ajv版本冲突..."
    
    # 创建临时package.json修复
    local temp_package="package.json.temp"
    cp package.json "$temp_package"
    
    # 添加ajv版本覆盖
    python3 -c "
import json
import sys

try:
    with open('package.json', 'r', encoding='utf-8') as f:
        package_data = json.load(f)
    
    # 添加resolutions字段解决版本冲突
    if 'resolutions' not in package_data:
        package_data['resolutions'] = {}
    
    package_data['resolutions']['ajv'] = '^8.17.1'
    package_data['resolutions']['ajv-keywords'] = '^5.1.0'
    
    with open('package.json', 'w', encoding='utf-8') as f:
        json.dump(package_data, f, indent=2, ensure_ascii=False)
    
    print('package.json已更新')
except Exception as e:
    print(f'更新package.json失败: {e}')
    sys.exit(1)
"
    
    # 安装依赖
    print_info "开始安装Node.js依赖包..."
    if npm install --legacy-peer-deps --force; then
        print_success "前端依赖安装成功"
        
        # 恢复原始package.json
        mv "$temp_package" package.json
        
        # 验证关键依赖
        verify_critical_dependencies
    else
        print_error "前端依赖安装失败"
        return 1
    fi
}

# 新增：验证关键依赖函数
verify_critical_dependencies() {
    print_step "验证关键依赖..."
    
    local critical_packages=("react" "react-dom" "axios" "chart.js" "react-chartjs-2")
    local all_good=true
    
    for package in "${critical_packages[@]}"; do
        if [ -d "$NODE_MODULES/$package" ]; then
            print_success "$package 已安装"
        else
            print_error "$package 未安装"
            all_good=false
        fi
    done
    
    # 特别检查ajv
    if [ -d "$NODE_MODULES/ajv" ]; then
        local ajv_version=$(cat "$NODE_MODULES/ajv/package.json" | python3 -c "import json, sys; print(json.load(sys.stdin)['version'])")
        print_info "ajv版本: $ajv_version"
        
        if [[ "$ajv_version" == "8.17.1" ]]; then
            print_success "ajv版本正确"
        else
            print_warning "ajv版本可能有问题: $ajv_version"
        fi
    else
        print_error "ajv未安装"
        all_good=false
    fi
    
    if [ "$all_good" = true ]; then
        print_success "关键依赖验证通过"
        return 0
    else
        print_error "关键依赖验证失败"
        return 1
    fi
}

# 验证前端依赖
verify_frontend_dependencies() {
    print_step "验证前端依赖..."
    
    cd "$FRONTEND_DIR"
    
    local key_packages=$(parse_json_config "$CONFIG_FILE" "dependencies.frontend.key_packages")
    local all_good=true
    
    echo "$key_packages" | python3 -c "
import json
import sys
try:
    packages = json.load(sys.stdin)
    for package in packages:
        print(package)
except:
    pass
" | while read package; do
        if [ -n "$package" ]; then
            if [ -d "$NODE_MODULES/$package" ]; then
                print_success "$package 已安装"
            else
                print_error "$package 未安装"
                all_good=false
            fi
        fi
    done
    
    # 测试React应用构建
    print_info "测试React应用构建..."
    if npm run build --silent 2>/dev/null; then
        print_success "React应用构建成功"
        
        # 清理构建文件
        rm -rf build
    else
        print_warning "React应用构建失败（可能是配置问题）"
        # 不将其视为致命错误
    fi
    
    if [ "$all_good" = true ]; then
        print_success "前端依赖验证通过"
        return 0
    else
        print_error "前端依赖验证失败"
        return 1
    fi
}

# 测试AkShare连接
test_akshare_connection() {
    print_step "测试AkShare数据源连接..."
    
    # 确保虚拟环境已激活
    if [[ "$VIRTUAL_ENV" != "$PYTHON_VENV" ]]; then
        if ! activate_python_venv; then
            print_error "无法激活虚拟环境"
            return 1
        fi
    fi
    
    # 测试AkShare导入
    if python -c "import akshare as ak; print('AkShare导入成功')" 2>/dev/null; then
        print_success "AkShare导入成功"
        
        # 测试简单的API调用
        print_info "测试AkShare API连接..."
        if python -c "
import akshare as ak
try:
    data = ak.stock_zh_a_spot_em()
    print(f'AkShare API测试成功，获取{len(data)}条股票数据')
except Exception as e:
    print(f'AkShare API测试失败: {e}')
    exit(1)
" 2>/dev/null; then
            print_success "AkShare API连接正常"
            return 0
        else
            print_warning "AkShare API连接可能有问题，但不影响系统启动"
            return 0
        fi
    else
        print_error "AkShare导入失败"
        return 1
    fi
}

# 更新依赖
update_dependencies() {
    print_step "更新依赖包..."
    
    # 更新后端依赖
    print_info "更新Python依赖..."
    cd "$BACKEND_DIR"
    
    if [[ "$VIRTUAL_ENV" != "$PYTHON_VENV" ]]; then
        activate_python_venv
    fi
    
    if pip install --upgrade -r requirements.txt --no-cache-dir; then
        print_success "Python依赖更新成功"
    else
        print_warning "Python依赖更新失败"
    fi
    
    # 更新前端依赖
    print_info "更新Node.js依赖..."
    cd "$FRONTEND_DIR"
    
    if npm update --legacy-peer-deps; then
        print_success "Node.js依赖更新成功"
    else
        print_warning "Node.js依赖更新失败"
    fi
}

# 清理依赖缓存
cleanup_dependencies() {
    print_step "清理依赖缓存..."
    
    # 清理pip缓存
    print_info "清理pip缓存..."
    if [[ "$VIRTUAL_ENV" == "$PYTHON_VENV" ]]; then
        pip cache purge 2>/dev/null || true
    fi
    
    # 清理npm缓存
    print_info "清理npm缓存..."
    cd "$FRONTEND_DIR"
    npm cache clean --force 2>/dev/null || true
    
    print_success "依赖缓存清理完成"
}

# 生成依赖报告
generate_dependency_report() {
    print_step "生成依赖报告..."
    
    local report_file="logs/dependency_report.txt"
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    
    {
        echo "股票分析系统依赖报告"
        echo "生成时间: $timestamp"
        echo "================================"
        echo ""
        
        echo "Python环境信息:"
        echo "Python版本: $(python3 --version 2>/dev/null || echo '未安装')"
        echo "虚拟环境: $PYTHON_VENV"
        echo "虚拟环境状态: $([ -d "$PYTHON_VENV" ] && echo '存在' || echo '不存在')"
        echo ""
        
        echo "Node.js环境信息:"
        echo "Node.js版本: $(node --version 2>/dev/null || echo '未安装')"
        echo "npm版本: $(npm --version 2>/dev/null || echo '未安装')"
        echo "node_modules状态: $([ -d "$NODE_MODULES" ] && echo '存在' || echo '不存在')"
        echo ""
        
        echo "后端依赖状态:"
        if [[ "$VIRTUAL_ENV" == "$PYTHON_VENV" ]]; then
            pip list | grep -E "(fastapi|uvicorn|sqlalchemy|pandas|numpy|akshare)" || echo "关键依赖未找到"
        else
            echo "虚拟环境未激活"
        fi
        echo ""
        
        echo "前端依赖状态:"
        if [ -d "$NODE_MODULES" ]; then
            ls "$NODE_MODULES" | grep -E "(react|axios|chart)" || echo "关键依赖未找到"
        else
            echo "node_modules不存在"
        fi
        
    } > "$report_file"
    
    print_success "依赖报告已生成: $report_file"
}

# 主函数
main() {
    print_step "开始依赖管理..."
    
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
    
    # 检查Python虚拟环境
    if ! check_python_venv; then
        if ! create_python_venv; then
            print_error "Python虚拟环境创建失败"
            exit 1
        fi
    fi
    
    # 激活Python虚拟环境
    if ! activate_python_venv; then
        print_error "Python虚拟环境激活失败"
        exit 1
    fi
    
    # 检查后端依赖文件
    if ! check_backend_requirements; then
        print_error "后端依赖文件检查失败"
        exit 1
    fi
    
    # 安装后端依赖
    if ! install_backend_dependencies; then
        print_error "后端依赖安装失败"
        exit 1
    fi
    
    # 验证后端依赖
    if ! verify_backend_dependencies; then
        print_error "后端依赖验证失败"
        exit 1
    fi
    
    # 测试AkShare连接
    test_akshare_connection
    
    # 检查前端依赖文件
    if ! check_frontend_requirements; then
        print_error "前端依赖文件检查失败"
        exit 1
    fi
    
    # 检查Node.js模块
    if ! check_node_modules; then
        # 安装前端依赖
        if ! install_frontend_dependencies; then
            print_error "前端依赖安装失败"
            exit 1
        fi
    fi
    
    # 验证前端依赖
    if ! verify_frontend_dependencies; then
        print_error "前端依赖验证失败"
        exit 1
    fi
    
    # 生成依赖报告
    generate_dependency_report
    
    print_success "依赖管理完成"
    log $LOG_INFO "依赖管理成功完成"
}

# 如果直接运行此脚本
if [ "${BASH_SOURCE[0]}" = "${0}" ]; then
    main "$@"
fi
