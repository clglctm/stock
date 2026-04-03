# 生产环境部署指南

**文档版本**: v1.0
**创建日期**: 2026-04-03
**适用版本**: 股票分析系统 v4.0 (重构后)

---

## 📋 目录

1. [系统要求](#系统要求)
2. [部署前检查](#部署前检查)
3. [后端部署](#后端部署)
4. [前端部署](#前端部署)
5. [数据库配置](#数据库配置)
6. [Redis 配置](#redis 配置)
7. [生产环境启动](#生产环境启动)
8. [监控与维护](#监控与维护)
9. [故障排查](#故障排查)

---

## 系统要求

### 硬件要求

| 组件 | 最低配置 | 推荐配置 |
|------|----------|----------|
| CPU | 4 核心 | 8 核心+ |
| 内存 | 8GB | 16GB+ |
| 存储 | 50GB SSD | 100GB+ SSD |
| GPU | 可选 | NVIDIA GTX 1060+ (用于 KNN/LSTM 加速) |

### 软件要求

| 组件 | 版本要求 | 说明 |
|------|----------|------|
| Python | 3.10+ | 推荐 3.11 |
| Node.js | 18+ | 前端构建 |
| PostgreSQL | 15+ | 推荐 17 |
| Redis | 7+ | 可选，用于缓存 |

---

## 部署前检查

### 1. 验证后端应用

```bash
cd backend
source venv/bin/activate
python -c "from app.main import app; print(f'后端正常 - {len(app.routes)} 个路由')"
```

**预期输出**: `后端正常 - 225 个路由`

### 2. 验证前端构建

```bash
cd frontend
npm run build
```

**预期输出**: `✓ built in XXXms`

### 3. 验证数据库连接

```bash
psql -U chenli -d stock_analysis -c "SELECT 1"
```

### 4. 验证 Redis 连接（可选）

```bash
redis-cli ping
```

**预期输出**: `PONG`

---

## 后端部署

### 1. 安装依赖

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### 2. 配置环境变量

创建 `.env` 文件（如不存在）：

```bash
# 数据库配置
DATABASE_URL=postgresql://chenli@localhost:5432/stock_analysis

# Redis 配置（可选）
REDIS_URL=redis://localhost:6379/0

# API 密钥
DEEPSEEK_API_KEY=your_api_key_here

# 应用配置
APP_ENV=production
DEBUG=False
```

### 3. 数据库迁移

```bash
# 检查当前迁移状态
cd backend
psql -U chenli -d stock_analysis < database/migrations/83_update_lstm_knn_window_size_to_250.sql
```

### 4. 启动后端服务

**开发环境**:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**生产环境** (推荐):

```bash
# 使用 gunicorn + uvicorn workers
gunicorn app.main:app \
  -w 4 \
  -k uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000 \
  --timeout 120 \
  --access-logfile logs/access.log \
  --error-logfile logs/error.log
```

**使用 systemd 服务** (Linux):

创建 `/etc/systemd/system/stock-analysis.service`:

```ini
[Unit]
Description=Stock Analysis API
After=network.target postgresql.service redis.service

[Service]
Type=notify
User=chenli
WorkingDirectory=/path/to/backend
Environment="PATH=/path/to/venv/bin"
ExecStart=/path/to/venv/bin/gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

启动服务:

```bash
sudo systemctl enable stock-analysis
sudo systemctl start stock-analysis
sudo systemctl status stock-analysis
```

---

## 前端部署

### 1. 安装依赖

```bash
cd frontend
npm install
```

### 2. 构建生产版本

```bash
npm run build
```

构建产物在 `frontend/build/` 目录。

### 3. 配置 Nginx

创建 `/etc/nginx/sites-available/stock-analysis`:

```nginx
server {
    listen 80;
    server_name your-domain.com;

    # 前端静态文件
    location / {
        root /path/to/frontend/build;
        try_files $uri $uri/ /index.html;
        gzip on;
        gzip_types text/plain text/css application/json application/javascript text/xml application/xml application/xml+rss text/javascript;
    }

    # 后端 API 代理
    location /api/ {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_cache_bypass $http_upgrade;
        proxy_read_timeout 120s;
    }

    # WebSocket 支持
    location /api/v1/ws {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "Upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

启用站点:

```bash
sudo ln -s /etc/nginx/sites-available/stock-analysis /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

---

## 数据库配置

### PostgreSQL 优化配置

编辑 `/etc/postgresql/17/main/postgresql.conf`:

```conf
# 内存配置
shared_buffers = 2GB
effective_cache_size = 6GB
work_mem = 64MB
maintenance_work_mem = 512MB

# 连接配置
max_connections = 200

# WAL 配置
wal_buffers = 64MB
checkpoint_completion_target = 0.9

# 日志配置
log_min_duration_statement = 1000
log_checkpoints = on
log_connections = on
log_disconnections = on
```

重启 PostgreSQL:

```bash
sudo systemctl restart postgresql
```

### 创建数据库用户（如需）

```sql
CREATE USER stock_app WITH PASSWORD 'your_secure_password';
GRANT ALL PRIVILEGES ON DATABASE stock_analysis TO stock_app;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO stock_app;
```

---

## Redis 配置

### 安装 Redis

**Ubuntu/Debian**:

```bash
sudo apt-get install redis-server
sudo systemctl enable redis
sudo systemctl start redis
```

**macOS**:

```bash
brew install redis
brew services start redis
```

### Redis 优化配置

编辑 `/etc/redis/redis.conf`:

```conf
# 内存配置
maxmemory 2gb
maxmemory-policy allkeys-lru

# 持久化
appendonly yes
appendfsync everysec

# 网络
bind 127.0.0.1
port 6379
timeout 300
```

重启 Redis:

```bash
sudo systemctl restart redis
```

---

## 生产环境启动

### 启动顺序

1. **启动数据库**:
   ```bash
   sudo systemctl start postgresql
   ```

2. **启动 Redis** (可选):
   ```bash
   sudo systemctl start redis
   ```

3. **启动后端 API**:
   ```bash
   sudo systemctl start stock-analysis
   ```

4. **启动 Nginx**:
   ```bash
   sudo systemctl start nginx
   ```

### 验证服务

```bash
# 健康检查
curl http://localhost:8000/health

# 前端访问
curl http://localhost/

# API 测试
curl http://localhost/api/v1/knn-new/predict?stock_code=000001
```

---

## 监控与维护

### 日志位置

| 组件 | 日志路径 |
|------|----------|
| 后端 API | `backend/logs/error.log`, `backend/logs/access.log` |
| Nginx | `/var/log/nginx/error.log`, `/var/log/nginx/access.log` |
| PostgreSQL | `/var/log/postgresql/postgresql-17-main.log` |
| Redis | `/var/log/redis/redis-server.log` |

### 监控指标

**后端 API**:
- 响应时间 (P95 < 500ms)
- 错误率 (< 1%)
- 请求量/秒

**数据库**:
- 连接数使用率
- 慢查询数量
- 磁盘使用率

**Redis**:
- 内存使用率
- 命中率 (> 80%)
- 连接数

### 备份策略

**数据库备份** (每日):

```bash
#!/bin/bash
BACKUP_DIR="/backup/postgresql"
DATE=$(date +%Y%m%d_%H%M%S)
pg_dump -U chenli stock_analysis | gzip > $BACKUP_DIR/stock_analysis_$DATE.sql.gz
find $BACKUP_DIR -name "*.sql.gz" -mtime +7 -delete
```

**模型文件备份** (每周):

```bash
rsync -av backend/backend/models/ /backup/models/
```

---

## 故障排查

### 常见问题

**1. 后端无法启动**

```bash
# 检查端口占用
lsof -i :8000

# 检查日志
tail -f backend/logs/error.log

# 验证虚拟环境
source venv/bin/activate
python -c "import fastapi"
```

**2. 数据库连接失败**

```bash
# 检查 PostgreSQL 状态
sudo systemctl status postgresql

# 测试连接
psql -U chenli -d stock_analysis -c "SELECT 1"

# 检查连接数
psql -U chenli -d stock_analysis -c "SELECT count(*) FROM pg_stat_activity"
```

**3. Redis 连接失败**

```bash
# 检查 Redis 状态
sudo systemctl status redis

# 测试连接
redis-cli ping

# 检查配置
redis-cli CONFIG GET maxmemory
```

**4. 前端页面空白**

```bash
# 检查 Nginx 配置
sudo nginx -t

# 检查构建文件
ls -la frontend/build/

# 查看浏览器控制台错误
```

### 性能问题排查

**慢查询分析**:

```sql
SELECT pid, now() - pg_stat_activity.query_start AS duration, query, state
FROM pg_stat_activity
WHERE (now() - pg_stat_activity.query_start) > interval '5 minutes'
ORDER BY duration DESC;
```

**Redis 慢日志**:

```bash
redis-cli slowlog get 10
```

---

## 回滚计划

如需回滚到旧版本:

```bash
# 1. 停止服务
sudo systemctl stop stock-analysis

# 2. 恢复代码
git checkout <previous-commit>

# 3. 恢复依赖
cd backend && pip install -r requirements.txt

# 4. 恢复数据库（如需要）
gunzip < /backup/postgresql/stock_analysis_YYYYMMDD_HHMMSS.sql.gz | psql -U chenli -d stock_analysis

# 5. 重启服务
sudo systemctl start stock-analysis
```

---

## 联系支持

**技术负责人**: [填写联系人]
**邮箱**: [填写邮箱]
**紧急联系电话**: [填写电话]

---

**文档更新日期**: 2026-04-03
**下次审查日期**: 2026-07-03
