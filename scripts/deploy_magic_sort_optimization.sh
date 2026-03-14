#!/bin/bash
# 部署Magic_sort性能优化
# 创建时间: 2025-01-14

echo "开始部署Magic_sort性能优化..."

# 1. 应用数据库迁移
echo "应用数据库索引优化迁移..."
psql -h localhost -U postgres -d stock_analysis -f backend/database/migrations/14_optimize_magic_sort_indexes.sql

if [ $? -eq 0 ]; then
    echo "✅ 数据库索引优化迁移成功"
else
    echo "❌ 数据库索引优化迁移失败"
    exit 1
fi

# 2. 重启后端服务
echo "重启后端服务..."
cd backend
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

# 等待后端服务启动
sleep 5

# 3. 测试API性能
echo "测试API性能..."
curl -s -w "响应时间: %{time_total}s\n" "http://localhost:8000/api/v1/magic-sort/rankings?sort_type=magic_sort&page=1&limit=50" > /dev/null

if [ $? -eq 0 ]; then
    echo "✅ API测试成功"
else
    echo "❌ API测试失败"
fi

# 4. 重启前端服务
echo "重启前端服务..."
cd ../frontend
npm start &
FRONTEND_PID=$!

echo "✅ Magic_sort性能优化部署完成"
echo "后端服务PID: $BACKEND_PID"
echo "前端服务PID: $FRONTEND_PID"
echo ""
echo "监控命令:"
echo "  查看后端日志: tail -f backend/logs/server.log"
echo "  查看API性能: curl -w '%{time_total}s\n' 'http://localhost:8000/api/v1/magic-sort/rankings?sort_type=magic_sort&page=1&limit=50'"
echo "  停止服务: kill $BACKEND_PID $FRONTEND_PID"
