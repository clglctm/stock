# 多阶段构建：构建阶段
FROM node:18-alpine as builder

# 设置工作目录
WORKDIR /app

# 复制所有文件
COPY . .

# 安装依赖并构建（使用--legacy-peer-deps解决版本冲突，跳过ESLint检查）
RUN npm install --legacy-peer-deps && CI=false npm run build

# 多阶段构建：运行阶段
FROM nginx:alpine as production

# 安装必要的工具
RUN apk add --no-cache curl

# 使用现有的nginx用户和组（nginx:alpine镜像已包含）
# nginx用户和组已存在于基础镜像中

# 复制构建结果
COPY --from=builder /app/build /usr/share/nginx/html

# 复制nginx配置
COPY nginx.conf /etc/nginx/nginx.conf

# 创建必要的目录和设置权限
RUN mkdir -p /var/cache/nginx /var/log/nginx /var/run /run && \
    chown -R nginx:nginx /var/cache/nginx /var/log/nginx /var/run /run /usr/share/nginx/html && \
    chmod -R 755 /usr/share/nginx/html /run

# 添加健康检查
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD curl -f http://localhost/ || exit 1

# 暴露端口
EXPOSE 80

# 使用非root用户运行
USER nginx

# 启动nginx
CMD ["nginx", "-g", "daemon off;"]