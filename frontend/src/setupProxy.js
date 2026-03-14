/**
 * Create React App 代理配置
 * 将API请求代理到后端服务器
 */

const { createProxyMiddleware } = require('http-proxy-middleware');

module.exports = function(app) {
  // 代理所有/api请求到后端，保留/api前缀
  app.use(
    '/api',
    createProxyMiddleware({
      target: 'http://127.0.0.1:8000',
      changeOrigin: true,
      pathRewrite: {
        // 不重写路径，保持/api前缀
      },
      logLevel: 'debug',
      onProxyReq: (proxyReq, req, res) => {
        console.log(`[Proxy] ${req.method} ${req.url} -> http://127.0.0.1:8000${req.url}`);
      },
      onProxyRes: (proxyRes, req, res) => {
        console.log(`[Proxy] ${req.url} <- ${proxyRes.statusCode}`);
      },
      onError: (err, req, res) => {
        console.error('[Proxy Error]', err);
      }
    })
  );
  
  // 代理WebSocket请求
  app.use(
    '/ws',
    createProxyMiddleware({
      target: 'http://127.0.0.1:8000',
      changeOrigin: true,
      ws: true,
      logLevel: 'debug'
    })
  );
};

