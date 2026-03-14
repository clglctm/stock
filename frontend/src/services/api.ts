import axios, { AxiosInstance, AxiosError, AxiosResponse, AxiosRequestConfig } from 'axios';
import type { ApiResponse } from '../types/api.types';

// API响应接口已移至 types/api.types.ts，此处仅重新导出以便兼容
export type { ApiResponse, SimpleApiResponse, PaginatedResponse, BatchOperationResult } from '../types/api.types';

// API错误类
export { ApiError };

// API错误类
class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
    public details?: any,
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

// HTTP客户端配置
const createHttpClient = (): AxiosInstance => {
  const client = axios.create({
    baseURL: 'http://127.0.0.1:8000/api/v1',
    timeout: 30000,
    headers: {
      'Content-Type': 'application/json',
    },
  });

  // 请求拦截器
  client.interceptors.request.use(
    (config: any) => {
      // 添加请求时间戳
      config.metadata = { startTime: new Date() };
      
      // 日志记录
      
      return config;
    },
    (error: AxiosError) => {
      console.error('❌ Request Error:', error);
      return Promise.reject(error);
    },
  );

  // 响应拦截器
  client.interceptors.response.use(
    (response: AxiosResponse) => {
      // 计算响应时间
      const endTime = new Date();
      const duration = endTime.getTime() - (response.config as any).metadata?.startTime?.getTime();
      
      
      return response;
    },
    (error: AxiosError) => {
      // 统一错误处理
      const apiError = handleApiError(error);
      console.error('❌ API Error:', apiError);
      
      return Promise.reject(apiError);
    },
  );

  return client;
};

// API错误处理
const handleApiError = (error: AxiosError): ApiError => {
  if (error.response) {
    // 服务器响应错误
    const { status, data } = error.response;
    const errorData = data as any;
    
    return new ApiError(
      status,
      errorData?.error?.code || 'SERVER_ERROR',
      errorData?.error?.message || `服务器错误 (${status})`,
      errorData?.error?.details,
    );
  } else if (error.request) {
    // 网络错误
    return new ApiError(
      0,
      'NETWORK_ERROR',
      '网络连接失败，请检查网络状态',
      { originalError: error.message },
    );
  } else {
    // 请求配置错误
    return new ApiError(
      0,
      'REQUEST_ERROR',
      '请求配置错误',
      { originalError: error.message },
    );
  }
};

// 重试机制
const withRetry = async <T>(
  operation: () => Promise<T>,
  maxRetries: number = 3,
  delay: number = 1000,
): Promise<T> => {
  for (let attempt = 1; attempt <= maxRetries; attempt++) {
    try {
      return await operation();
    } catch (error) {
      if (attempt === maxRetries) {
        throw error;
      }
      
      // 指数退避重试
      const retryDelay = delay * Math.pow(2, attempt - 1);
      
      await new Promise(resolve => setTimeout(resolve, retryDelay));
    }
  }
  
  throw new Error('Max retries exceeded');
};

// 创建HTTP客户端实例
export const httpClient = createHttpClient();

// 导出工具函数
export { withRetry };

// 默认导出（修复esbuild问题）
export default {
  httpClient,
  withRetry,
  ApiError,
};

// 扩展Axios配置接口以支持metadata
declare module 'axios' {
  interface AxiosRequestConfig {
    metadata?: {
      startTime: Date;
    };
  }
}