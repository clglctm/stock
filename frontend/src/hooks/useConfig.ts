/**
 * 配置Hook
 * ========
 * 
 * 提供简洁的配置访问接口，支持动态配置获取和更新
 */
import { useCallback, useEffect, useState } from 'react';
import { useConfig as useConfigContext, ConfigState } from '../contexts/ConfigContext';

// 配置缓存服务
class ConfigCacheService {
  private cache: Map<string, { value: any; timestamp: number }> = new Map();
  private defaultTTL = 5 * 60 * 1000; // 5分钟

  set(key: string, value: any, ttlMs: number = this.defaultTTL): void {
    this.cache.set(key, {
      value,
      timestamp: Date.now() + ttlMs
    });
  }

  get(key: string): any | null {
    const cached = this.cache.get(key);
    if (!cached) return null;
    
    if (Date.now() > cached.timestamp) {
      this.cache.delete(key);
      return null;
    }
    
    return cached.value;
  }

  invalidate(key: string): void {
    this.cache.delete(key);
  }

  clear(): void {
    this.cache.clear();
  }

  isValid(key: string): boolean {
    const cached = this.cache.get(key);
    if (!cached) return false;
    return Date.now() <= cached.timestamp;
  }
}

// 全局缓存实例
const configCache = new ConfigCacheService();

// 防抖Hook
export const useDebounce = <T>(value: T, delay: number): T => {
  const [debouncedValue, setDebouncedValue] = useState<T>(value);

  useEffect(() => {
    const handler = setTimeout(() => {
      setDebouncedValue(value);
    }, delay);

    return () => {
      clearTimeout(handler);
    };
  }, [value, delay]);

  return debouncedValue;
};

// 主要配置Hook
export const useConfig = () => {
  const configContext = useConfigContext();
  
  return {
    // 基础配置访问
    selectedModel: configContext.config.ai.selected_model,
    aiConfig: configContext.config.ai,
    systemConfig: configContext.config.system,
    dataSourcesConfig: configContext.config.data_sources,
    
    // 状态信息
    isLoading: configContext.isLoading,
    error: configContext.error,
    lastUpdated: configContext.config.lastUpdated,
    
    // 操作方法
    updateModel: configContext.updateModel,
    updateConfig: configContext.updateConfig,
    refreshConfig: configContext.refreshConfig,
    subscribeToChanges: configContext.subscribeToChanges
  };
};

// AI模型配置Hook
export const useAIConfig = () => {
  const { aiConfig, selectedModel, updateModel, updateConfig, isLoading, error } = useConfig();
  
  const updateDeepSeekConfig = useCallback(async (config: Partial<typeof aiConfig.deepseek>) => {
    await updateConfig({
      ai: {
        ...aiConfig,
        deepseek: {
          ...aiConfig.deepseek,
          ...config
        }
      }
    });
  }, [aiConfig, updateConfig]);
  
  const updateQwenConfig = useCallback(async (config: Partial<typeof aiConfig.qwen>) => {
    await updateConfig({
      ai: {
        ...aiConfig,
        qwen: {
          ...aiConfig.qwen,
          ...config
        }
      }
    });
  }, [aiConfig, updateConfig]);
  
  const testModelConnection = useCallback(async (model: string) => {
    try {
      // 使用AI分析API测试模型连接
      const response = await fetch('http://127.0.0.1:8000/api/v1/analysis/test-models', {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      
      const data = await response.json();
      
      if (data.success && data.results) {
        const modelResult = data.results[model];
        if (modelResult) {
          return {
            success: modelResult.success,
            message: modelResult.message || (modelResult.success ? '连接成功' : '连接失败'),
            details: modelResult
          };
        }
      }
      
      return { 
        success: false, 
        message: '无法获取模型测试结果' 
      };
    } catch (error) {
      console.error(`测试${model}连接失败:`, error);
      return { 
        success: false, 
        message: error instanceof Error ? error.message : '连接测试失败' 
      };
    }
  }, []);
  
  return {
    aiConfig,
    selectedModel,
    deepseek: aiConfig.deepseek,
    qwen: aiConfig.qwen,
    updateModel,
    updateConfig,
    updateDeepSeekConfig,
    updateQwenConfig,
    testModelConnection,
    isLoading,
    error
  };
};

// 系统配置Hook
export const useSystemConfig = () => {
  const { systemConfig, updateConfig, isLoading, error } = useConfig();
  
  const updateSystemConfig = useCallback(async (config: Partial<typeof systemConfig>) => {
    await updateConfig({ system: { ...systemConfig, ...config } });
  }, [systemConfig, updateConfig]);
  
  return {
    environment: systemConfig.environment,
    debug: systemConfig.debug,
    logLevel: systemConfig.log_level,
    apiTimeout: systemConfig.api_timeout,
    cacheTTL: systemConfig.cache_ttl,
    updateSystemConfig,
    isLoading,
    error
  };
};

// 数据源配置Hook
export const useDataSourceConfig = () => {
  const { dataSourcesConfig, updateConfig, isLoading, error } = useConfig();
  
  const updateDataSourceConfig = useCallback(async (config: Partial<typeof dataSourcesConfig>) => {
    await updateConfig({ data_sources: { ...dataSourcesConfig, ...config } });
  }, [dataSourcesConfig, updateConfig]);
  
  const toggleDataSource = useCallback(async (sourceName: keyof typeof dataSourcesConfig, enabled: boolean) => {
    const updatedConfig = {
      ...dataSourcesConfig,
      [sourceName]: {
        ...dataSourcesConfig[sourceName],
        enabled
      }
    };
    await updateConfig({ data_sources: updatedConfig });
  }, [dataSourcesConfig, updateConfig]);
  
  const isDataSourceEnabled = useCallback((sourceName: keyof typeof dataSourcesConfig) => {
    return dataSourcesConfig[sourceName]?.enabled || false;
  }, [dataSourcesConfig]);
  
  return {
    akshare: dataSourcesConfig.akshare,
    alphaVantage: dataSourcesConfig.alpha_vantage,
    updateDataSourceConfig,
    toggleDataSource,
    isDataSourceEnabled,
    isLoading,
    error
  };
};

// 配置变更监听Hook
export const useConfigChangeListener = (callback: (config: ConfigState) => void, deps: any[] = []) => {
  const { subscribeToChanges } = useConfig();
  
  useEffect(() => {
    const unsubscribe = subscribeToChanges(callback);
    return unsubscribe;
  }, deps);
};

// 配置缓存Hook
export const useConfigCache = () => {
  const setCachedValue = useCallback((key: string, value: any, ttlMs?: number) => {
    configCache.set(key, value, ttlMs);
  }, []);
  
  const getCachedValue = useCallback((key: string) => {
    return configCache.get(key);
  }, []);
  
  const invalidateCache = useCallback((key: string) => {
    configCache.invalidate(key);
  }, []);
  
  const clearCache = useCallback(() => {
    configCache.clear();
  }, []);
  
  const isCacheValid = useCallback((key: string) => {
    return configCache.isValid(key);
  }, []);
  
  return {
    setCachedValue,
    getCachedValue,
    invalidateCache,
    clearCache,
    isCacheValid
  };
};

// 配置验证Hook
export const useConfigValidation = () => {
  const [validationResults, setValidationResults] = useState<any[]>([]);
  const [isValidating, setIsValidating] = useState(false);
  
  const validateConfig = useCallback(async () => {
    setIsValidating(true);
    try {
      const response = await fetch('http://127.0.0.1:8000/api/v1/config/validate');
      const data = await response.json();
      setValidationResults(data.validation_results || []);
      return data.overall_status === 'success';
    } catch (error) {
      console.error('配置验证失败:', error);
      setValidationResults([{
        component: 'system',
        status: 'error',
        message: '配置验证失败'
      }]);
      return false;
    } finally {
      setIsValidating(false);
    }
  }, []);
  
  const validateConfigChanges = useCallback(async (configChanges: any) => {
    setIsValidating(true);
    try {
      const response = await fetch('http://127.0.0.1:8000/api/v1/config/validate-changes', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(configChanges),
      });
      const data = await response.json();
      setValidationResults(data.validation_results || []);
      return data.overall_valid;
    } catch (error) {
      console.error('配置变更验证失败:', error);
      setValidationResults([{
        config_type: 'system',
        valid: false,
        errors: ['配置变更验证失败']
      }]);
      return false;
    } finally {
      setIsValidating(false);
    }
  }, []);
  
  return {
    validationResults,
    isValidating,
    validateConfig,
    validateConfigChanges
  };
};

// 导出类型
export type { ConfigState } from '../contexts/ConfigContext';
