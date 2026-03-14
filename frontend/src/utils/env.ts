/**
 * 环境变量工具函数
 * 兼容Vite和Create React App的环境变量访问方式
 */

// 获取环境变量的通用函数
export function getEnvVar(key: string, defaultValue?: string): string {
  // 优先使用Vite的环境变量
  if (typeof import.meta !== 'undefined' && (import.meta as any).env) {
    const viteKey = `VITE_${key}`;
    if ((import.meta as any).env[viteKey]) {
      return (import.meta as any).env[viteKey];
    }
  }
  
  // 回退到React App的环境变量（用于兼容性）
  // 注意：在浏览器环境中，process可能不可用
  try {
    if (typeof process !== 'undefined' && process.env) {
      const reactKey = `REACT_APP_${key}`;
      if (process.env[reactKey]) {
        return process.env[reactKey];
      }
    }
  } catch (error) {
    // 忽略process不可用的错误
  }
  
  // 返回默认值
  return defaultValue || '';
}

// 预定义的环境变量
export const ENV = {
  API_URL: getEnvVar('API_URL', 'http://127.0.0.1:8000'),
  API_VERSION: getEnvVar('API_VERSION', 'v1'),
  TITLE: getEnvVar('TITLE', '股票分析大师系统'),
  VERSION: getEnvVar('VERSION', '2.0.0'),
  ENVIRONMENT: getEnvVar('ENVIRONMENT', 'development'),
} as const;

// 导出常用的环境变量
export default ENV;
