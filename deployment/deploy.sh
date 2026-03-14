#!/bin/bash

# 股票分析系统部署脚本
# 支持开发环境和生产环境部署

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 日志函数
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查依赖
check_dependencies() {
    log_info "检查部署依赖..."
    
    # 检查Docker
    if ! command -v docker &> /dev/null; then
        log_error "Docker未安装，请先安装Docker"
        exit 1
    fi
    
    # 检查Docker Compose
    if ! command -v docker-compose &> /dev/null; then
        log_error "Docker Compose未安装，请先安装Docker Compose"
        exit 1
    fi
    
    # 检查环境变量文件
    if [ ! -f .env ]; then
        log_warning ".env文件不存在，将使用默认配置"
        create_env_file
    fi
    
    log_success "依赖检查完成"
}

# 创建环境变量文件
create_env_file() {
    log_info "创建环境变量文件..."
    
    cat > .env << EOF
# 数据库配置
POSTGRES_USER=stock_user
POSTGRES_PASSWORD=stock_password_$(date +%s)
POSTGRES_DB=stock_analysis

# Redis配置
REDIS_PASSWORD=redis_password_$(date +%s)

# 安全配置
SECRET_KEY=secret_key_$(date +%s)_$(openssl rand -hex 16)

# 数据源配置
ALPHA_VANTAGE_API_KEY=your_alpha_vantage_api_key_here

# 监控配置
GRAFANA_PASSWORD=admin_$(date +%s)

# 部署配置
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=INFO
EOF
    
    log_success "环境变量文件已创建"
}

# 构建镜像
build_images() {
    local environment=$1
    
    log_info "构建Docker镜像 (环境: $environment)..."
    
    if [ "$environment" = "production" ]; then
        # 生产环境构建
        docker-compose -f docker-compose.prod.yml build --no-cache
        
        # 构建前端
        log_info "构建前端镜像..."
        docker build -f Dockerfile.frontend.prod -t stock-analysis-frontend:latest ..
        
        # 构建后端
        log_info "构建后端镜像..."
        docker build -f Dockerfile.backend.prod -t stock-analysis-backend:latest ..
    else
        # 开发环境构建
        docker-compose build --no-cache
    fi
    
    log_success "镜像构建完成"
}

# 启动服务
start_services() {
    local environment=$1
    
    log_info "启动服务 (环境: $environment)..."
    
    if [ "$environment" = "production" ]; then
        # 生产环境启动
        docker-compose -f docker-compose.prod.yml up -d
        
        # 等待服务启动
        log_info "等待服务启动..."
        sleep 30
        
        # 检查服务状态
        check_services_health
    else
        # 开发环境启动
        docker-compose up -d
        
        # 等待服务启动
        log_info "等待服务启动..."
        sleep 15
    fi
    
    log_success "服务启动完成"
}

# 检查服务健康状态
check_services_health() {
    log_info "检查服务健康状态..."
    
    # 检查后端API
    local max_attempts=30
    local attempt=1
    
    while [ $attempt -le $max_attempts ]; do
        if curl -f http://localhost:8000/api/v1/health > /dev/null 2>&1; then
            log_success "后端API服务正常"
            break
        else
            log_info "等待后端API服务启动... (尝试 $attempt/$max_attempts)"
            sleep 10
            ((attempt++))
        fi
    done
    
    if [ $attempt -gt $max_attempts ]; then
        log_error "后端API服务启动失败"
        return 1
    fi
    
    # 检查前端服务
    attempt=1
    while [ $attempt -le $max_attempts ]; do
        if curl -f http://localhost:3000 > /dev/null 2>&1; then
            log_success "前端服务正常"
            break
        else
            log_info "等待前端服务启动... (尝试 $attempt/$max_attempts)"
            sleep 10
            ((attempt++))
        fi
    done
    
    if [ $attempt -gt $max_attempts ]; then
        log_error "前端服务启动失败"
        return 1
    fi
    
    # 检查数据库
    attempt=1
    while [ $attempt -le $max_attempts ]; do
        if docker exec stock_analysis_postgres_prod pg_isready -U stock_user -d stock_analysis > /dev/null 2>&1; then
            log_success "数据库服务正常"
            break
        else
            log_info "等待数据库服务启动... (尝试 $attempt/$max_attempts)"
            sleep 10
            ((attempt++))
        fi
    done
    
    if [ $attempt -gt $max_attempts ]; then
        log_error "数据库服务启动失败"
        return 1
    fi
}

# 初始化数据库
init_database() {
    log_info "初始化数据库..."
    
    # 等待数据库完全启动
    sleep 10
    
    # 运行数据库迁移
    docker exec stock_analysis_backend_prod python -c "
from app.database.init import init_database
from app.core.database import get_database_url
import asyncio

async def main():
    await init_database()
    print('数据库初始化完成')

asyncio.run(main())
"
    
    log_success "数据库初始化完成"
}

# 运行测试
run_tests() {
    local environment=$1
    
    log_info "运行系统测试..."
    
    if [ "$environment" = "production" ]; then
        # 生产环境测试
        docker exec stock_analysis_backend_prod python -m pytest tests/ -v --tb=short
    else
        # 开发环境测试
        docker-compose exec backend python -m pytest tests/ -v --tb=short
    fi
    
    log_success "测试完成"
}

# 显示服务信息
show_services_info() {
    local environment=$1
    
    log_info "服务信息:"
    echo ""
    echo "=== 应用服务 ==="
    echo "前端地址: http://localhost:3000"
    echo "后端API: http://localhost:8000"
    echo "API文档: http://localhost:8000/docs"
    echo ""
    
    if [ "$environment" = "production" ]; then
        echo "=== 监控服务 ==="
        echo "Prometheus: http://localhost:9090"
        echo "Grafana: http://localhost:3001 (admin/admin_$(date +%s))"
        echo ""
        
        echo "=== 数据库服务 ==="
        echo "PostgreSQL: localhost:5432"
        echo "Redis: localhost:6379"
        echo ""
    fi
    
    echo "=== 管理命令 ==="
    echo "查看日志: docker-compose logs -f"
    echo "停止服务: docker-compose down"
    echo "重启服务: docker-compose restart"
    echo ""
}

# 清理资源
cleanup() {
    log_info "清理资源..."
    
    # 停止并删除容器
    docker-compose down -v
    
    # 删除未使用的镜像
    docker image prune -f
    
    log_success "清理完成"
}

# 主函数
main() {
    local environment=${1:-development}
    local action=${2:-deploy}
    
    case $action in
        "deploy")
            log_info "开始部署股票分析系统 (环境: $environment)"
            check_dependencies
            build_images $environment
            start_services $environment
            
            if [ "$environment" = "production" ]; then
                init_database
            fi
            
            show_services_info $environment
            log_success "部署完成！"
            ;;
        "test")
            log_info "运行系统测试 (环境: $environment)"
            run_tests $environment
            ;;
        "cleanup")
            log_info "清理系统资源"
            cleanup
            ;;
        "status")
            log_info "检查服务状态"
            check_services_health
            ;;
        *)
            echo "用法: $0 {development|production} {deploy|test|cleanup|status}"
            echo ""
            echo "环境:"
            echo "  development  - 开发环境"
            echo "  production   - 生产环境"
            echo ""
            echo "操作:"
            echo "  deploy       - 部署服务 (默认)"
            echo "  test         - 运行测试"
            echo "  cleanup      - 清理资源"
            echo "  status       - 检查状态"
            echo ""
            echo "示例:"
            echo "  $0 production deploy    # 部署生产环境"
            echo "  $0 development test     # 运行开发环境测试"
            echo "  $0 production cleanup   # 清理生产环境"
            exit 1
            ;;
    esac
}

# 脚本入口
main "$@"
