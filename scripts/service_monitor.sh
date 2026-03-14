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
