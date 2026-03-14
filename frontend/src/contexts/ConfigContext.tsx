/**
 * 配置上下文
 * ===========
 * 
 * 提供全局配置状态管理，支持动态配置获取和缓存机制
 */
import React, { createContext, useContext, useState, useEffect, useCallback, ReactNode } from 'react';

// 缓存相关常量
const CACHE_KEY = 'stock_analysis_config_cache';
const CACHE_VERSION = '1.0';
const CONFIG_LOAD_TIMEOUT = 10000; // 10秒超时

// 缓存配置类型
interface CachedConfig {
  data: {
    ai: AIConfig;
    system: SystemConfig;
    data_sources: DataSourceConfig;
  };
  timestamp: string;
  version: string;
}

// 配置类型定义
interface DeepSeekConfig {
  api_key: string;
  api_url: string;
  model: string;
}

interface QwenConfig {
  api_key: string;
  api_url: string;
  model: string;
}

interface AIConfig {
  selected_model: string;
  deepseek: DeepSeekConfig;
  qwen: QwenConfig;
}

interface SystemConfig {
  environment: string;
  debug: boolean;
  log_level: string;
  api_timeout: number;
  cache_ttl: number;
}

interface DataSourceConfig {
  akshare: {
    enabled: boolean;
    timeout: number;
    retry_count: number;
    daily_limit: number;
    is_default: boolean;
  };
  alpha_vantage: {
    enabled: boolean;
    api_key: string;
    endpoint: string;
    timeout: number;
    rate_limit: number;
    retry_count: number;
    daily_limit: number;
    is_default: boolean;
  };
}

interface ConfigState {
  ai: AIConfig;
  system: SystemConfig;
  data_sources: DataSourceConfig;
  loading: boolean;
  error: string | null;
  lastUpdated: string;
}

interface ConfigContextType {
  config: ConfigState;
  updateConfig: (updates: Partial<ConfigState>) => Promise<void>;
  refreshConfig: () => Promise<void>;
  subscribeToChanges: (callback: (config: ConfigState) => void) => () => void;
  updateModel: (model: string) => Promise<void>;
  isLoading: boolean;
  error: string | null;
}

// 默认配置
const defaultConfig: ConfigState = {
  ai: {
    selected_model: 'deepseek',
    deepseek: {
      api_key: '',
      api_url: 'https://api.deepseek.com/v1',
      model: 'deepseek-chat'
    },
    qwen: {
      api_key: '',
      api_url: 'http://36.213.69.43:8000/v1',
      model: 'llm'
    }
  },
  system: {
    environment: 'development',
    debug: false,
    log_level: 'INFO',
    api_timeout: 30,
    cache_ttl: 3600
  },
  data_sources: {
    akshare: {
      enabled: true,
      timeout: 35,
      retry_count: 3,
      daily_limit: 1000,
      is_default: true
    },
    alpha_vantage: {
      enabled: true,
      api_key: 'GICZZNIN0MTUU6D6',
      endpoint: 'https://www.alphavantage.co/query',
      timeout: 30,
      rate_limit: 5,
      retry_count: 3,
      daily_limit: 500,
      is_default: false
    }
  },
  loading: true,
  error: null,
  lastUpdated: new Date().toISOString()
};

// 创建上下文
const ConfigContext = createContext<ConfigContextType | undefined>(undefined);

// 配置缓存函数
const loadConfigFromCache = (): Partial<ConfigState> | null => {
  try {
    const cached = localStorage.getItem(CACHE_KEY);
    if (!cached) return null;
    
    const parsed: CachedConfig = JSON.parse(cached);
    
    // 检查版本兼容性
    if (parsed.version !== CACHE_VERSION) {
      console.warn('缓存配置版本不匹配，清除缓存');
      localStorage.removeItem(CACHE_KEY);
      return null;
    }
    
    console.log('从缓存加载配置成功');
    return {
      ai: parsed.data.ai,
      system: parsed.data.system,
      data_sources: parsed.data.data_sources,
      lastUpdated: parsed.timestamp
    };
  } catch (error) {
    console.error('加载缓存配置失败:', error);
    localStorage.removeItem(CACHE_KEY);
    return null;
  }
};

const saveConfigToCache = (config: ConfigState): void => {
  try {
    const cacheData: CachedConfig = {
      data: {
        ai: config.ai,
        system: config.system,
        data_sources: config.data_sources
      },
      timestamp: new Date().toISOString(),
      version: CACHE_VERSION
    };
    localStorage.setItem(CACHE_KEY, JSON.stringify(cacheData));
    console.log('配置已保存到缓存');
  } catch (error) {
    console.error('保存配置到缓存失败:', error);
  }
};

// 配置提供者组件
interface ConfigProviderProps {
  children: ReactNode;
}

export const ConfigProvider: React.FC<ConfigProviderProps> = ({ children }) => {
  const [config, setConfig] = useState<ConfigState>(defaultConfig);
  const [changeListeners, setChangeListeners] = useState<Set<(config: ConfigState) => void>>(new Set());

  // 加载配置（带超时控制）
  const loadConfig = useCallback(async () => {
    try {
      setConfig(prev => ({ ...prev, loading: true, error: null }));
      
      // 创建 AbortController 用于超时控制
      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), CONFIG_LOAD_TIMEOUT);
      
      try {
        const response = await fetch('http://127.0.0.1:8000/api/v1/config', {
          signal: controller.signal
        });
        
        clearTimeout(timeoutId);
        
        if (!response.ok) {
          throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        // 后端返回的是ConfigResponse格式：{database, ai, system}
        const newConfig: ConfigState = {
          ai: data.ai,
          system: data.system,
          data_sources: {
            akshare: {
              enabled: true,
              timeout: 35,
              retry_count: 3,
              daily_limit: 1000,
              is_default: true
            },
            alpha_vantage: {
              enabled: false,
              api_key: '',
              endpoint: 'https://www.alphavantage.co/query',
              timeout: 30,
              rate_limit: 5,
              retry_count: 3,
              daily_limit: 500,
              is_default: false
            }
          },
          loading: false,
          error: null,
          lastUpdated: new Date().toISOString()
        };
        
        setConfig(newConfig);
        
        // 保存到缓存
        saveConfigToCache(newConfig);
        
        console.log('配置加载成功');
      } catch (fetchError) {
        clearTimeout(timeoutId);
        
        // 优化错误处理：区分超时和其他错误
        if (fetchError instanceof Error && fetchError.name === 'AbortError') {
          // 超时错误：使用warning级别，不影响用户体验
          console.warn('配置加载超时，将使用缓存配置');
          // 不抛出错误，静默失败
          setConfig(prev => ({
            ...prev,
            loading: false
          }));
          return;
        }
        // 其他错误：正常记录
        console.error('配置加载失败:', fetchError);
        // 不抛出错误，静默失败，使用缓存或默认配置
        setConfig(prev => ({
          ...prev,
          loading: false
        }));
        return;
      }
    } catch (error) {
      // 外层错误处理：优化日志级别
      console.warn('加载配置失败（将使用缓存）:', error);
      // 不设置错误状态，静默失败
      setConfig(prev => ({
        ...prev,
        loading: false
      }));
    }
  }, []);

  // 更新配置
  const updateConfig = useCallback(async (updates: Partial<ConfigState>) => {
    try {
      setConfig(prev => ({ ...prev, loading: true, error: null }));
      
      const response = await fetch('http://127.0.0.1:8000/api/v1/config', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(updates),
      });
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      
      const data = await response.json();
      if (data.success) {
        // 重新加载配置以确保同步
        await loadConfig();
        console.log('配置更新成功并已同步');
      } else {
        throw new Error(data.message || '更新配置失败');
      }
    } catch (error) {
      console.error('更新配置失败:', error);
      setConfig(prev => ({
        ...prev,
        loading: false,
        error: error instanceof Error ? error.message : '更新配置失败'
      }));
    }
  }, [loadConfig]);

  // 更新AI模型
  const updateModel = useCallback(async (model: string) => {
    await updateConfig({
      ai: {
        ...config.ai,
        selected_model: model
      }
    });
  }, [config.ai, updateConfig]);

  // 刷新配置
  const refreshConfig = useCallback(async () => {
    await loadConfig();
  }, [loadConfig]);

  // 订阅配置变更
  const subscribeToChanges = useCallback((callback: (config: ConfigState) => void) => {
    setChangeListeners(prev => new Set(prev).add(callback));
    
    return () => {
      setChangeListeners(prev => {
        const newSet = new Set(prev);
        newSet.delete(callback);
        return newSet;
      });
    };
  }, []);

  // 通知监听者
  const notifyListeners = useCallback((newConfig: ConfigState) => {
    changeListeners.forEach(callback => {
      try {
        callback(newConfig);
      } catch (error) {
        console.error('配置变更监听器执行失败:', error);
      }
    });
  }, [changeListeners]);

  // 非阻塞初始化配置
  useEffect(() => {
    const initialize = () => {
      console.log('🚀 ConfigProvider 初始化开始');
      
      // 1. 尝试从缓存加载配置
      const cachedConfig = loadConfigFromCache();
      
      if (cachedConfig) {
        // 如果有缓存，立即使用缓存配置并标记为非加载状态
        setConfig(prev => ({
          ...prev,
          ...cachedConfig,
          loading: false
        }));
        console.log('✅ 使用缓存配置快速启动');
      } else {
        // 没有缓存，使用默认配置并标记为非加载状态
        setConfig(prev => ({
          ...prev,
          loading: false
        }));
        console.log('✅ 使用默认配置启动');
      }
      
      // 2. 在后台异步加载最新配置（不阻塞UI）
      setTimeout(() => {
        loadConfig().catch(error => {
          // 优化：使用warning而非error，因为这是预期的静默失败
          console.warn('后台加载配置失败（不影响应用运行）:', error);
          // 静默失败，不影响应用运行
        });
      }, 0);
    };

    initialize();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // 通知监听者配置变更
  useEffect(() => {
    notifyListeners(config);
  }, [config, notifyListeners]);

  const contextValue: ConfigContextType = {
    config,
    updateConfig,
    refreshConfig,
    subscribeToChanges,
    updateModel,
    isLoading: config.loading,
    error: config.error
  };

  return (
    <ConfigContext.Provider value={contextValue}>
      {children}
    </ConfigContext.Provider>
  );
};

// 使用配置的Hook
export const useConfig = (): ConfigContextType => {
  const context = useContext(ConfigContext);
  if (context === undefined) {
    throw new Error('useConfig must be used within a ConfigProvider');
  }
  return context;
};

// 导出类型
export type { ConfigState, ConfigContextType, AIConfig, SystemConfig, DataSourceConfig };
