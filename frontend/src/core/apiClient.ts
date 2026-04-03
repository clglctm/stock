/**
 * API客户端
 * ==========
 *
 * 功能特性：
 * - HTTP请求封装
 * - 错误处理
 * - 请求拦截器
 * - 响应拦截器
 *
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import axios, {
  AxiosInstance,
  InternalAxiosRequestConfig,
  AxiosResponse,
  AxiosError,
} from 'axios';

// 创建axios实例
const apiClient: AxiosInstance = axios.create({
  baseURL: 'http://127.0.0.1:8000/api/v1',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// 请求拦截器
apiClient.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    // 添加认证token
    // 安全警告：localStorage 易受 XSS 攻击
    // 生产环境应考虑使用 httpOnly Cookie 或短期有效的 token
    const token = localStorage.getItem('auth_token');
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`;
    }

    // 添加请求时间戳
    if (config.headers) {
      config.headers['X-Request-Time'] = Date.now().toString();
    }

    console.log(
      `[API Request] ${config.method?.toUpperCase()} ${config.url}`,
      config.data
    );
    return config;
  },
  (error: AxiosError) => {
    console.error('[API Request Error]', error);
    return Promise.reject(error);
  }
);

// 响应拦截器
apiClient.interceptors.response.use(
  (response: AxiosResponse) => {
    console.log(
      `[API Response] ${response.status} ${response.config.url}`,
      response.data
    );
    return response;
  },
  (error: AxiosError) => {
    console.error('[API Response Error]', error);

    // 处理不同类型的错误
    if (error.response) {
      // 服务器响应错误
      const status = error.response.status;
      const data = error.response.data as any;

      switch (status) {
        case 401:
          // 未授权，清除token并跳转到登录页
          localStorage.removeItem('auth_token');
          window.location.href = '/login';
          break;
        case 403:
          console.error('访问被拒绝');
          break;
        case 404:
          console.error('请求的资源不存在');
          break;
        case 500:
          console.error('服务器内部错误');
          break;
        default:
          console.error(`请求失败: ${status}`, data?.message || error.message);
      }
    } else if (error.request) {
      // 网络错误
      console.error('网络连接失败，请检查网络设置');
    } else {
      // 其他错误
      console.error('请求配置错误:', error.message);
    }

    return Promise.reject(error);
  }
);

export { apiClient };
export default apiClient;
