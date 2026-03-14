#!/bin/bash

# 股票分析系统AI模型管理模块
# 版本: v4.0
# 功能: AI模型连接测试、配置验证、健康检查

# 引入通用工具函数
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/utils.sh"

# 配置文件路径
CONFIG_FILE="$SCRIPT_DIR/../configs/startup_config.json"
AI_CONFIG_FILE="$SCRIPT_DIR/../configs/ai_models_config.json"

# 初始化AI模型管理日志
init_logging "logs" "ai_models.log"

# 全局变量
DEEPSEEK_API_URL=""
DEEPSEEK_API_KEY=""
DEEPSEEK_MODEL=""
QWEN_API_URL=""
QWEN_API_KEY=""
QWEN_MODEL=""
SELECTED_MODEL=""

# 加载AI模型配置
load_ai_model_config() {
    print_step "加载AI模型配置..."
    
    # 从startup_config.json加载
    DEEPSEEK_API_URL=$(parse_json_config "$CONFIG_FILE" "ai_models.deepseek.api_url")
    DEEPSEEK_API_KEY=$(parse_json_config "$CONFIG_FILE" "ai_models.deepseek.api_key")
    DEEPSEEK_MODEL=$(parse_json_config "$CONFIG_FILE" "ai_models.deepseek.model")
    
    QWEN_API_URL=$(parse_json_config "$CONFIG_FILE" "ai_models.qwen.api_url")
    QWEN_API_KEY=$(parse_json_config "$CONFIG_FILE" "ai_models.qwen.api_key")
    QWEN_MODEL=$(parse_json_config "$CONFIG_FILE" "ai_models.qwen.model")
    
    SELECTED_MODEL=$(parse_json_config "$CONFIG_FILE" "ai_models.deepseek.priority")
    
    print_success "AI模型配置加载成功"
    print_info "DeepSeek API: $DEEPSEEK_API_URL"
    print_info "QWEN API: $QWEN_API_URL"
    print_info "主选模型: DeepSeek (优先级: $SELECTED_MODEL)"
    
    # 设置环境变量
    export DEEPSEEK_API_KEY="$DEEPSEEK_API_KEY"
    export DEEPSEEK_API_URL="$DEEPSEEK_API_URL"
    export DEEPSEEK_MODEL="$DEEPSEEK_MODEL"
    export QWEN_API_KEY="$QWEN_API_KEY"
    export QWEN_API_URL="$QWEN_API_URL"
    export QWEN_MODEL="$QWEN_MODEL"
    export SELECTED_MODEL="deepseek"
}

# 增强网络连接检测
test_network_connectivity() {
    print_step "测试网络连接..."
    
    local test_urls=("https://api.deepseek.com" "http://188.188.110.4:6002")
    local connectivity_status=()
    
    for url in "${test_urls[@]}"; do
        print_info "测试连接: $url"
        
        # 使用多种方法测试连接
        local test_result=false
        
        # 方法1: curl测试
        if command_exists curl; then
            if curl -f -s --max-time 10 --connect-timeout 5 "$url" >/dev/null 2>&1; then
                test_result=true
            fi
        fi
        
        # 方法2: ping测试（仅对IP地址）
        if [[ "$url" =~ ^http://[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+ ]]; then
            local ip=$(echo "$url" | sed 's|http://||' | sed 's|:.*||')
            if ping -c 1 -W 5000 "$ip" >/dev/null 2>&1; then
                test_result=true
            fi
        fi
        
        if [ "$test_result" = true ]; then
            print_success "$url 连接正常"
            connectivity_status+=("$url:OK")
        else
            print_warning "$url 连接失败"
            connectivity_status+=("$url:FAIL")
        fi
    done
    
    # 生成连接报告
    local report_file="logs/network_connectivity_report.txt"
    {
        echo "网络连接测试报告"
        echo "测试时间: $(date '+%Y-%m-%d %H:%M:%S')"
        echo "================================"
        for status in "${connectivity_status[@]}"; do
            echo "$status"
        done
    } > "$report_file"
    
    print_success "网络连接测试完成"
}

# 测试DeepSeek模型连接
test_deepseek_connection() {
    print_step "测试DeepSeek模型连接..."
    
    # 检查API密钥
    if [ -z "$DEEPSEEK_API_KEY" ] || [ "$DEEPSEEK_API_KEY" = "empty" ]; then
        print_error "DeepSeek API密钥未配置"
        return 1
    fi
    
    # 检查API URL
    if [ -z "$DEEPSEEK_API_URL" ]; then
        print_error "DeepSeek API URL未配置"
        return 1
    fi
    
    # 测试网络连接
    if ! check_url "$DEEPSEEK_API_URL" 15; then
        print_error "DeepSeek API URL不可访问: $DEEPSEEK_API_URL"
        print_info "建议检查网络连接或API服务状态"
        return 1
    fi
    
    print_success "DeepSeek API URL可访问"
    
    # 测试API调用（使用更短的超时时间）
    print_info "测试DeepSeek API调用..."
    
    local test_response=$(curl -s -X POST "$DEEPSEEK_API_URL/chat/completions" \
        -H "Content-Type: application/json" \
        -H "Authorization: Bearer $DEEPSEEK_API_KEY" \
        -d '{
            "model": "'$DEEPSEEK_MODEL'",
            "messages": [{"role": "user", "content": "test"}],
            "max_tokens": 10,
            "temperature": 0.1
        }' \
        --max-time 20 \
        --connect-timeout 10)
    
    if [ $? -eq 0 ] && [ -n "$test_response" ]; then
        # 检查响应是否包含错误
        if echo "$test_response" | grep -q '"error"'; then
            local error_msg=$(echo "$test_response" | python3 -c "
import json, sys
try:
    data = json.load(sys.stdin)
    print(data.get('error', {}).get('message', 'Unknown error'))
except:
    print('JSON解析错误')
")
            print_error "DeepSeek API调用失败: $error_msg"
            return 1
        else
            print_success "DeepSeek API调用成功"
            return 0
        fi
    else
        print_error "DeepSeek API调用超时或失败"
        return 1
    fi
}

# 测试QWEN模型连接
test_qwen_connection() {
    print_step "测试QWEN模型连接..."
    
    # 检查API URL
    if [ -z "$QWEN_API_URL" ]; then
        print_error "QWEN API URL未配置"
        return 1
    fi
    
    # 测试网络连接
    if ! check_url "$QWEN_API_URL" 15; then
        print_error "QWEN API URL不可访问: $QWEN_API_URL"
        print_info "建议检查QWEN服务是否正在运行"
        return 1
    fi
    
    print_success "QWEN API URL可访问"
    
    # QWEN本地部署可能不需要API密钥
    local test_response=$(curl -s -X POST "$QWEN_API_URL/chat/completions" \
        -H "Content-Type: application/json" \
        -H "Authorization: Bearer $QWEN_API_KEY" \
        -d '{
            "model": "'$QWEN_MODEL'",
            "messages": [{"role": "user", "content": "test"}],
            "max_tokens": 10,
            "temperature": 0.1
        }' \
        --max-time 20 \
        --connect-timeout 10)
    
    if [ $? -eq 0 ] && [ -n "$test_response" ]; then
        if echo "$test_response" | grep -q '"error"'; then
            local error_msg=$(echo "$test_response" | python3 -c "
import json, sys
try:
    data = json.load(sys.stdin)
    print(data.get('error', {}).get('message', 'Unknown error'))
except:
    print('JSON解析错误')
")
            print_error "QWEN API调用失败: $error_msg"
            return 1
        else
            print_success "QWEN API调用成功"
            return 0
        fi
    else
        print_error "QWEN API调用超时或失败"
        return 1
    fi
}

# 验证API密钥
validate_api_keys() {
    print_step "验证API密钥..."
    
    local all_valid=true
    
    # 验证DeepSeek API密钥
    if [ -n "$DEEPSEEK_API_KEY" ] && [ "$DEEPSEEK_API_KEY" != "empty" ]; then
        if [[ "$DEEPSEEK_API_KEY" =~ ^sk-[a-zA-Z0-9]{32,}$ ]]; then
            print_success "DeepSeek API密钥格式正确"
        else
            print_error "DeepSeek API密钥格式错误"
            all_valid=false
        fi
    else
        print_warning "DeepSeek API密钥未配置"
        all_valid=false
    fi
    
    # 验证QWEN API密钥
    if [ -n "$QWEN_API_KEY" ] && [ "$QWEN_API_KEY" != "empty" ]; then
        print_success "QWEN API密钥已配置"
    else
        print_warning "QWEN API密钥未配置"
        # QWEN密钥为空是正常的，因为使用的是本地部署
    fi
    
    if [ "$all_valid" = true ]; then
        print_success "API密钥验证通过"
        return 0
    else
        print_error "API密钥验证失败"
        return 1
    fi
}

# 配置模型优先级
configure_model_priority() {
    print_step "配置模型优先级..."
    
    # 测试两个模型的可用性
    local deepseek_available=false
    local qwen_available=false
    
    if test_deepseek_connection; then
        deepseek_available=true
    fi
    
    if test_qwen_connection; then
        qwen_available=true
    fi
    
    # 根据可用性配置优先级
    if [ "$deepseek_available" = true ] && [ "$qwen_available" = true ]; then
        print_success "两个模型都可用，使用DeepSeek作为主模型"
        SELECTED_MODEL="deepseek"
        export SELECTED_MODEL="deepseek"
    elif [ "$deepseek_available" = true ]; then
        print_success "DeepSeek可用，使用DeepSeek作为主模型"
        SELECTED_MODEL="deepseek"
        export SELECTED_MODEL="deepseek"
    elif [ "$qwen_available" = true ]; then
        print_warning "DeepSeek不可用，使用QWEN作为主模型"
        SELECTED_MODEL="qwen"
        export SELECTED_MODEL="qwen"
    else
        print_error "所有AI模型都不可用"
        return 1
    fi
    
    print_info "当前主模型: $SELECTED_MODEL"
    return 0
}

# 测试模型响应质量
test_model_responses() {
    print_step "测试模型响应质量..."
    
    local test_prompt="请简单分析一下股票投资的风险"
    local expected_keywords=("风险" "投资" "股票")
    
    # 测试主模型
    print_info "测试主模型响应质量: $SELECTED_MODEL"
    
    local test_response=""
    if [ "$SELECTED_MODEL" = "deepseek" ]; then
        test_response=$(curl -s -X POST "$DEEPSEEK_API_URL/chat/completions" \
            -H "Content-Type: application/json" \
            -H "Authorization: Bearer $DEEPSEEK_API_KEY" \
            -d '{
                "model": "'$DEEPSEEK_MODEL'",
                "messages": [{"role": "user", "content": "'$test_prompt'"}],
                "max_tokens": 200,
                "temperature": 0.7
            }' \
            --max-time 30)
    else
        test_response=$(curl -s -X POST "$QWEN_API_URL/chat/completions" \
            -H "Content-Type: application/json" \
            -H "Authorization: Bearer $QWEN_API_KEY" \
            -d '{
                "model": "'$QWEN_MODEL'",
                "messages": [{"role": "user", "content": "'$test_prompt'"}],
                "max_tokens": 200,
                "temperature": 0.7
            }' \
            --max-time 30)
    fi
    
    if [ -n "$test_response" ] && ! echo "$test_response" | grep -q '"error"'; then
        local response_content=$(echo "$test_response" | python3 -c "
import json, sys
try:
    data = json.load(sys.stdin)
    content = data.get('choices', [{}])[0].get('message', {}).get('content', '')
    print(content)
except:
    print('响应解析错误')
")
        
        print_success "模型响应测试成功"
        print_info "响应内容: ${response_content:0:200}..."
        
        # 检查关键词
        local keyword_found=0
        for keyword in "${expected_keywords[@]}"; do
            if echo "$response_content" | grep -q "$keyword"; then
                keyword_found=$((keyword_found + 1))
            fi
        done
        
        if [ $keyword_found -ge 2 ]; then
            print_success "响应质量良好，包含相关关键词"
        else
            print_warning "响应质量一般，关键词匹配较少"
        fi
        
        return 0
    else
        print_error "模型响应测试失败"
        return 1
    fi
}

# 更新AI配置文件
update_ai_config_file() {
    print_step "更新AI配置文件..."
    
    local backend_config_file="$SCRIPT_DIR/../backend/config.json"
    
    if [ -f "$backend_config_file" ]; then
        print_info "更新后端配置文件: $backend_config_file"
        
        # 备份原文件
        backup_file "$backend_config_file"
        
        # 更新配置
        if command_exists python3; then
            python3 -c "
import json
import sys

config_file = '$backend_config_file'

try:
    # 读取现有配置
    with open(config_file, 'r', encoding='utf-8') as f:
        config = json.load(f)
    
    # 更新AI模型配置
    config['DEEPSEEK_API_KEY'] = '$DEEPSEEK_API_KEY'
    config['DEEPSEEK_API_URL'] = '$DEEPSEEK_API_URL'
    config['DEEPSEEK_MODEL'] = '$DEEPSEEK_MODEL'
    config['QWEN_API_KEY'] = '$QWEN_API_KEY'
    config['QWEN_API_URL'] = '$QWEN_API_URL'
    config['QWEN_MODEL'] = '$QWEN_MODEL'
    config['SELECTED_MODEL'] = '$SELECTED_MODEL'
    
    # 写入配置
    with open(config_file, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
    
    print('配置文件更新成功')
    
except Exception as e:
    print(f'配置文件更新失败: {e}')
    sys.exit(1)
"
            
            if [ $? -eq 0 ]; then
                print_success "后端配置文件更新成功"
            else
                print_error "后端配置文件更新失败"
                return 1
            fi
        else
            print_error "Python3不可用，无法更新配置文件"
            return 1
        fi
    else
        print_warning "后端配置文件不存在: $backend_config_file"
    fi
}

# 生成AI模型报告
generate_ai_model_report() {
    print_step "生成AI模型报告..."
    
    local report_file="logs/ai_models_report.txt"
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    
    {
        echo "股票分析系统AI模型报告"
        echo "生成时间: $timestamp"
        echo "================================"
        echo ""
        
        echo "模型配置信息:"
        echo "主选模型: $SELECTED_MODEL"
        echo "DeepSeek API: $DEEPSEEK_API_URL"
        echo "DeepSeek模型: $DEEPSEEK_MODEL"
        echo "QWEN API: $QWEN_API_URL"
        echo "QWEN模型: $QWEN_MODEL"
        echo ""
        
        echo "连接状态:"
        if test_deepseek_connection >/dev/null 2>&1; then
            echo "DeepSeek: ✅ 可用"
        else
            echo "DeepSeek: ❌ 不可用"
        fi
        
        if test_qwen_connection >/dev/null 2>&1; then
            echo "QWEN: ✅ 可用"
        else
            echo "QWEN: ❌ 不可用"
        fi
        echo ""
        
        echo "API密钥状态:"
        if [ -n "$DEEPSEEK_API_KEY" ] && [ "$DEEPSEEK_API_KEY" != "empty" ]; then
            echo "DeepSeek: ✅ 已配置"
        else
            echo "DeepSeek: ❌ 未配置"
        fi
        
        if [ -n "$QWEN_API_KEY" ] && [ "$QWEN_API_KEY" != "empty" ]; then
            echo "QWEN: ✅ 已配置"
        else
            echo "QWEN: ⚠️  未配置（本地部署）"
        fi
        
    } > "$report_file"
    
    print_success "AI模型报告已生成: $report_file"
}

# 主函数
main() {
    print_step "开始AI模型管理..."
    
    # 检查配置文件
    if [ ! -f "$CONFIG_FILE" ]; then
        print_error "配置文件不存在: $CONFIG_FILE"
        exit 1
    fi
    
    if [ ! -f "$AI_CONFIG_FILE" ]; then
        print_error "AI配置文件不存在: $AI_CONFIG_FILE"
        exit 1
    fi
    
    # 加载AI模型配置
    load_ai_model_config
    
    # 测试网络连接
    test_network_connectivity
    
    # 验证API密钥
    validate_api_keys
    
    # 配置模型优先级
    if ! configure_model_priority; then
        print_error "模型配置失败"
        exit 1
    fi
    
    # 测试模型响应质量
    test_model_responses
    
    # 更新AI配置文件
    update_ai_config_file
    
    # 生成AI模型报告
    generate_ai_model_report
    
    print_success "AI模型管理完成"
    log $LOG_INFO "AI模型管理成功完成"
}

# 如果直接运行此脚本
if [ "${BASH_SOURCE[0]}" = "${0}" ]; then
    main "$@"
fi
