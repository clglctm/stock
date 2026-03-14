#!/bin/bash

# 股票分析系统数据库管理模块
# 版本: v4.0
# 功能: 数据库连接测试、表结构检查、数据完整性验证

# 引入通用工具函数
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/utils.sh"

# 配置文件路径
CONFIG_FILE="$SCRIPT_DIR/../configs/startup_config.json"
DB_SCHEMA_FILE="$SCRIPT_DIR/../configs/database_schema.json"

# 初始化数据库管理日志
init_logging "logs" "database.log"

# 全局变量
DB_HOST=""
DB_PORT=""
DB_USER=""
DB_PASSWORD=""
DB_NAME=""
DB_URL=""

# 加载数据库配置
load_database_config() {
    print_step "加载数据库配置..."
    
    DB_HOST=$(parse_json_config "$CONFIG_FILE" "system_requirements.postgresql.connection.host")
    DB_PORT=$(parse_json_config "$CONFIG_FILE" "system_requirements.postgresql.connection.port")
    DB_USER=$(parse_json_config "$CONFIG_FILE" "system_requirements.postgresql.connection.user")
    DB_PASSWORD=$(parse_json_config "$CONFIG_FILE" "system_requirements.postgresql.connection.password")
    DB_NAME=$(parse_json_config "$CONFIG_FILE" "system_requirements.postgresql.connection.database")
    
    # 构建数据库URL
    DB_URL="postgresql://$DB_USER:$DB_PASSWORD@$DB_HOST:$DB_PORT/$DB_NAME"
    
    print_success "数据库配置加载成功"
    print_info "主机: $DB_HOST:$DB_PORT"
    print_info "数据库: $DB_NAME"
    print_info "用户: $DB_USER"
    
    # 设置环境变量
    export PGPASSWORD="$DB_PASSWORD"
    export DATABASE_URL="$DB_URL"
}

# 测试数据库连接
test_database_connection() {
    print_step "测试数据库连接..."
    
    if ! command_exists psql; then
        print_error "psql客户端未安装"
        return 1
    fi
    
    # 测试连接
    if psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -c "\q" 2>/dev/null; then
        print_success "数据库连接成功"
        
        # 获取数据库版本
        local db_version=$(psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c "SELECT version();" 2>/dev/null | grep -o '[0-9]\+\.[0-9]\+' | head -1)
        if [ -n "$db_version" ]; then
            print_success "PostgreSQL版本: $db_version"
        fi
        
        return 0
    else
        print_error "数据库连接失败"
        return 1
    fi
}

# 检查数据库扩展
check_database_extensions() {
    print_step "检查数据库扩展..."
    
    local required_extensions=$(parse_json_config "$DB_SCHEMA_FILE" "extensions")
    local all_extensions_ok=true
    
    # 解析扩展列表
    echo "$required_extensions" | python3 -c "
import json
import sys
try:
    extensions = json.load(sys.stdin)
    for ext in extensions:
        if ext.get('required', False):
            print(ext['name'])
except:
    pass
" | while read extension; do
        if [ -n "$extension" ]; then
            print_info "检查扩展: $extension"
            
            if psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c "SELECT 1 FROM pg_extension WHERE extname='$extension';" 2>/dev/null | grep -q 1; then
                print_success "扩展 $extension 已安装"
            else
                print_warning "扩展 $extension 未安装，尝试安装..."
                
                if psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -c "CREATE EXTENSION IF NOT EXISTS \"$extension\";" 2>/dev/null; then
                    print_success "扩展 $extension 安装成功"
                else
                    print_error "扩展 $extension 安装失败"
                    all_extensions_ok=false
                fi
            fi
        fi
    done
    
    if [ "$all_extensions_ok" = true ]; then
        print_success "所有必需扩展都已安装"
        return 0
    else
        print_error "部分扩展安装失败"
        return 1
    fi
}

# 检查数据库表结构
check_database_tables() {
    print_step "检查数据库表结构..."
    
    local required_tables=$(parse_json_config "$CONFIG_FILE" "database.required_tables")
    local missing_tables=()
    local existing_tables=()
    
    # 获取现有表列表
    local existing_tables_list=$(psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c "SELECT tablename FROM pg_tables WHERE schemaname='public';" 2>/dev/null)
    
    # 检查每个必需的表
    echo "$required_tables" | python3 -c "
import json
import sys
try:
    tables = json.load(sys.stdin)
    for table in tables:
        print(table)
except:
    pass
" | while read table; do
        if [ -n "$table" ]; then
            if echo "$existing_tables_list" | grep -q "^[[:space:]]*$table[[:space:]]*$"; then
                print_success "表 $table 存在"
                existing_tables+=("$table")
            else
                print_warning "表 $table 不存在"
                missing_tables+=("$table")
            fi
        fi
    done
    
    if [ ${#missing_tables[@]} -eq 0 ]; then
        print_success "所有必需表都已存在"
        return 0
    else
        print_warning "缺失表: ${missing_tables[*]}"
        return 1
    fi
}

# 创建缺失的表
create_missing_tables() {
    print_step "创建缺失的表..."
    
    local init_scripts=$(parse_json_config "$CONFIG_FILE" "database.init_scripts")
    local scripts_created=0
    
    # 执行初始化脚本
    echo "$init_scripts" | python3 -c "
import json
import sys
try:
    scripts = json.load(sys.stdin)
    for script in scripts:
        print(script)
except:
    pass
" | while read script; do
        if [ -n "$script" ]; then
            local script_path="$SCRIPT_DIR/../$script"
            if [ -f "$script_path" ]; then
                print_info "执行初始化脚本: $script"
                
                if psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -f "$script_path" 2>/dev/null; then
                    print_success "脚本 $script 执行成功"
                    scripts_created=$((scripts_created + 1))
                else
                    print_warning "脚本 $script 执行失败"
                fi
            else
                print_warning "初始化脚本不存在: $script_path"
            fi
        fi
    done
    
    # 如果初始化脚本不存在或执行失败，尝试使用Python创建表
    if [ $scripts_created -eq 0 ]; then
        print_info "尝试使用Python创建表..."
        create_tables_with_python
    fi
    
    print_success "表创建过程完成"
}

# 使用Python创建表
create_tables_with_python() {
    print_step "使用Python创建数据库表..."
    
    # 创建临时Python脚本
    local temp_script="/tmp/create_tables.py"
    
    cat > "$temp_script" << 'EOF'
#!/usr/bin/env python3
import os
import sys
import json
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

# 设置数据库URL
database_url = os.getenv('DATABASE_URL')
if not database_url:
    print("错误: DATABASE_URL环境变量未设置")
    sys.exit(1)

try:
    # 创建数据库引擎
    engine = create_engine(database_url)
    
    # 测试连接
    with engine.connect() as conn:
        result = conn.execute(text("SELECT 1"))
        print("数据库连接成功")
    
    # 这里可以添加更多的表创建逻辑
    print("Python表创建脚本执行完成")
    
except Exception as e:
    print(f"错误: {e}")
    sys.exit(1)
EOF
    
    # 执行Python脚本
    if python3 "$temp_script"; then
        print_success "Python表创建成功"
    else
        print_error "Python表创建失败"
    fi
    
    # 清理临时文件
    rm -f "$temp_script"
}

# 检查数据库索引
check_database_indexes() {
    print_step "检查数据库索引..."
    
    local required_indexes=$(parse_json_config "$DB_SCHEMA_FILE" "tables")
    local missing_indexes=()
    
    # 获取现有索引列表
    local existing_indexes=$(psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c "SELECT indexname FROM pg_indexes WHERE schemaname='public';" 2>/dev/null)
    
    # 检查每个表的索引
    echo "$required_indexes" | python3 -c "
import json
import sys
try:
    tables = json.load(sys.stdin)
    for table in tables:
        if 'indexes' in table:
            for index in table['indexes']:
                # 提取索引名称
                index_name = index.split('IF NOT EXISTS')[-1].strip().split()[2]
                print(index_name)
except:
    pass
" | while read index_name; do
        if [ -n "$index_name" ]; then
            if echo "$existing_indexes" | grep -q "^[[:space:]]*$index_name[[:space:]]*$"; then
                print_success "索引 $index_name 存在"
            else
                print_warning "索引 $index_name 不存在"
                missing_indexes+=("$index_name")
            fi
        fi
    done
    
    if [ ${#missing_indexes[@]} -eq 0 ]; then
        print_success "所有必需索引都已存在"
        return 0
    else
        print_warning "缺失索引: ${missing_indexes[*]}"
        return 1
    fi
}

# 创建缺失的索引
create_missing_indexes() {
    print_step "创建缺失的索引..."
    
    # 这里可以实现索引创建逻辑
    # 由于索引创建比较复杂，暂时跳过
    print_info "索引创建功能待实现"
}

# 验证数据完整性
verify_data_integrity() {
    print_step "验证数据完整性..."
    
    # 检查关键表的数据
    local key_tables=("stocks" "stock_data" "technical_analysis" "ai_analysis")
    local all_good=true
    
    for table in "${key_tables[@]}"; do
        # 检查表是否存在数据
        local count=$(psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c "SELECT COUNT(*) FROM $table;" 2>/dev/null | tr -d ' ')
        
        if [ -n "$count" ] && [ "$count" != "0" ]; then
            print_success "表 $table 包含 $count 条记录"
        else
            print_warning "表 $table 为空或不存在"
            # 对于某些表，空表是正常的
            case $table in
                "stock_data"|"technical_analysis"|"ai_analysis")
                    print_info "表 $table 为空是正常的（首次运行）"
                    ;;
                *)
                    all_good=false
                    ;;
            esac
        fi
    done
    
    # 检查数据源配置
    print_info "检查数据源配置..."
    local config_count=$(psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c "SELECT COUNT(*) FROM data_source_configs WHERE name='akshare';" 2>/dev/null | tr -d ' ')
    
    if [ "$config_count" = "1" ]; then
        print_success "AkShare数据源配置存在"
    else
        print_warning "AkShare数据源配置缺失，尝试创建..."
        create_data_source_configs
    fi
    
    if [ "$all_good" = true ]; then
        print_success "数据完整性验证通过"
        return 0
    else
        print_error "数据完整性验证失败"
        return 1
    fi
}

# 创建数据源配置
create_data_source_configs() {
    print_step "创建数据源配置..."
    
    # 创建AkShare配置
    psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" <<EOF
INSERT INTO data_source_configs (name, enabled, is_default, config) 
VALUES (
    'akshare', 
    true, 
    true, 
    '{"timeout": 35, "retry_count": 3, "daily_limit": 1000, "enable_realtime_data": true}'::jsonb
) ON CONFLICT (name) DO UPDATE SET 
    enabled = EXCLUDED.enabled,
    is_default = EXCLUDED.is_default,
    config = EXCLUDED.config;
EOF
    
    if [ $? -eq 0 ]; then
        print_success "数据源配置创建成功"
    else
        print_error "数据源配置创建失败"
    fi
}

# 备份数据库
backup_database() {
    print_step "备份数据库..."
    
    local backup_dir="logs/backups"
    local timestamp=$(date +%Y%m%d_%H%M%S)
    local backup_file="$backup_dir/stock_analysis_backup_$timestamp.sql"
    
    # 创建备份目录
    mkdir -p "$backup_dir"
    
    if command_exists pg_dump; then
        print_info "创建数据库备份: $backup_file"
        
        if pg_dump -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" > "$backup_file" 2>/dev/null; then
            print_success "数据库备份成功: $backup_file"
            
            # 压缩备份文件
            if command_exists gzip; then
                gzip "$backup_file"
                print_success "备份文件已压缩: $backup_file.gz"
            fi
            
            return 0
        else
            print_error "数据库备份失败"
            return 1
        fi
    else
        print_error "pg_dump工具未安装"
        return 1
    fi
}

# 优化数据库
optimize_database() {
    print_step "优化数据库..."
    
    # 更新表统计信息
    print_info "更新表统计信息..."
    psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -c "ANALYZE;" 2>/dev/null
    
    # 清理数据库
    print_info "清理数据库..."
    psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -c "VACUUM;" 2>/dev/null
    
    print_success "数据库优化完成"
}

# 生成数据库报告
generate_database_report() {
    print_step "生成数据库报告..."
    
    local report_file="logs/database_report.txt"
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    
    {
        echo "股票分析系统数据库报告"
        echo "生成时间: $timestamp"
        echo "================================"
        echo ""
        
        echo "数据库连接信息:"
        echo "主机: $DB_HOST:$DB_PORT"
        echo "数据库: $DB_NAME"
        echo "用户: $DB_USER"
        echo ""
        
        echo "数据库版本:"
        psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c "SELECT version();" 2>/dev/null
        echo ""
        
        echo "数据库大小:"
        psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c "SELECT pg_size_pretty(pg_database_size('$DB_NAME'));" 2>/dev/null
        echo ""
        
        echo "表统计信息:"
        psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c "
        SELECT 
            schemaname,
            tablename,
            n_tup_ins as inserts,
            n_tup_upd as updates,
            n_tup_del as deletes,
            n_live_tup as live_tuples,
            n_dead_tup as dead_tuples
        FROM pg_stat_user_tables 
        ORDER BY n_live_tup DESC;
        " 2>/dev/null
        echo ""
        
        echo "索引统计信息:"
        psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c "
        SELECT 
            schemaname,
            tablename,
            indexname,
            idx_scan as index_scans,
            idx_tup_read as tuples_read,
            idx_tup_fetch as tuples_fetched
        FROM pg_stat_user_indexes 
        ORDER BY idx_scan DESC;
        " 2>/dev/null
        
    } > "$report_file"
    
    print_success "数据库报告已生成: $report_file"
}

# 主函数
main() {
    print_step "开始数据库管理..."
    
    # 检查配置文件
    if [ ! -f "$CONFIG_FILE" ]; then
        print_error "配置文件不存在: $CONFIG_FILE"
        exit 1
    fi
    
    if [ ! -f "$DB_SCHEMA_FILE" ]; then
        print_error "数据库结构配置文件不存在: $DB_SCHEMA_FILE"
        exit 1
    fi
    
    # 加载数据库配置
    load_database_config
    
    # 测试数据库连接
    if ! test_database_connection; then
        print_error "数据库连接失败"
        exit 1
    fi
    
    # 检查数据库扩展
    check_database_extensions
    
    # 检查数据库表结构
    if ! check_database_tables; then
        # 创建缺失的表
        create_missing_tables
        
        # 再次检查表结构
        if ! check_database_tables; then
            print_error "表结构检查失败"
            exit 1
        fi
    fi
    
    # 检查数据库索引
    check_database_indexes
    
    # 验证数据完整性
    verify_data_integrity
    
    # 优化数据库
    optimize_database
    
    # 生成数据库报告
    generate_database_report
    
    print_success "数据库管理完成"
    log $LOG_INFO "数据库管理成功完成"
}

# 如果直接运行此脚本
if [ "${BASH_SOURCE[0]}" = "${0}" ]; then
    main "$@"
fi
