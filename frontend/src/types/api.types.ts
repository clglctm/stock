/**
 * 统一 API 响应类型定义
 *
 * 此文件定义了系统中所有 API 响应的统一接口。
 * 所有服务和组件应使用此文件中定义的类型。
 */

/**
 * 标准 API 响应接口
 * 包含成功状态、数据、错误信息和可选的元数据
 */
export interface ApiResponse<T = any> {
  success: boolean;
  data?: T;
  error?:
    | string
    | {
        code: string;
        message: string;
        details?: any;
        suggestions?: string[];
      };
  meta?: {
    timestamp: string;
    execution_time: string;
    cache_hit: boolean;
    data_source: string;
  };
}

/**
 * 简化版 API 响应接口（用于向后兼容）
 * 仅包含基本字段
 */
export interface SimpleApiResponse<T = any> {
  success: boolean;
  data?: T;
  error?: string;
  message?: string;
  code?: number;
  timestamp?: string;
}

/**
 * 错误信息接口
 */
export interface ApiError {
  code: string;
  message: string;
  details?: Record<string, any>;
}

/**
 * 分页响应接口
 */
export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  pageSize: number;
  hasNext: boolean;
  hasPrev: boolean;
}

/**
 * 批量操作结果接口
 */
export interface BatchOperationResult<T = any> {
  success: boolean;
  total: number;
  completed: number;
  failed: number;
  results?: T[];
  errors?: Array<{
    index: number;
    error: string;
  }>;
}
