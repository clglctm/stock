import React, { createContext, useContext, useState, useEffect, useCallback, ReactNode } from 'react';

// 布局模式类型
export type LayoutMode = 'normal' | 'fullscreen' | 'split' | 'minimal';

// 侧边栏状态
export type SidebarState = 'expanded' | 'collapsed' | 'hidden';

// 内容区域状态
export type ContentState = 'default' | 'streaming' | 'rendered' | 'loading';

// 布局配置接口
interface LayoutConfig {
  mode: LayoutMode;
  sidebarState: SidebarState;
  contentState: ContentState;
  sidebarWidth: number;
  contentPadding: number;
  headerHeight: number;
  footerHeight: number;
  enableAnimations: boolean;
  enableAutoResize: boolean;
  enableKeyboardShortcuts: boolean;
  theme: 'light' | 'dark' | 'auto';
}

// 布局上下文接口
interface LayoutContextType {
  config: LayoutConfig;
  updateConfig: (updates: Partial<LayoutConfig>) => void;
  resetConfig: () => void;
  toggleSidebar: () => void;
  toggleFullscreen: () => void;
  setContentState: (state: ContentState) => void;
  setLayoutMode: (mode: LayoutMode) => void;
  isFullscreen: boolean;
  isSidebarVisible: boolean;
  contentAreaHeight: number;
  contentAreaWidth: number;
  windowSize: { width: number; height: number };
}

// 默认布局配置
const defaultConfig: LayoutConfig = {
  mode: 'normal',
  sidebarState: 'expanded',
  contentState: 'default',
  sidebarWidth: 280,
  contentPadding: 40,
  headerHeight: 80,
  footerHeight: 0,
  enableAnimations: true,
  enableAutoResize: true,
  enableKeyboardShortcuts: true,
  theme: 'auto',
};

// 创建布局上下文
const LayoutContext = createContext<LayoutContextType | undefined>(undefined);

// 布局提供者组件
interface LayoutProviderProps {
  children: ReactNode;
  initialConfig?: Partial<LayoutConfig>;
}

export const LayoutProvider: React.FC<LayoutProviderProps> = ({ 
  children, 
  initialConfig = {},
}) => {
  const [config, setConfig] = useState<LayoutConfig>({
    ...defaultConfig,
    ...initialConfig,
  });

  const [windowSize, setWindowSize] = useState({
    width: typeof window !== 'undefined' ? window.innerWidth : 1920,
    height: typeof window !== 'undefined' ? window.innerHeight : 1080,
  });

  // 更新配置
  const updateConfig = useCallback((updates: Partial<LayoutConfig>) => {
    setConfig(prev => ({ ...prev, ...updates }));
  }, []);

  // 重置配置
  const resetConfig = useCallback(() => {
    setConfig({ ...defaultConfig, ...initialConfig });
  }, [initialConfig]);

  // 切换侧边栏
  const toggleSidebar = useCallback(() => {
    setConfig(prev => ({
      ...prev,
      sidebarState: prev.sidebarState === 'expanded' ? 'collapsed' : 'expanded',
    }));
  }, []);

  // 切换全屏模式
  const toggleFullscreen = useCallback(() => {
    setConfig(prev => ({
      ...prev,
      mode: prev.mode === 'fullscreen' ? 'normal' : 'fullscreen',
      sidebarState: prev.mode === 'fullscreen' ? 'expanded' : 'hidden',
    }));
  }, []);

  // 设置内容状态
  const setContentState = useCallback((state: ContentState) => {
    setConfig(prev => ({
      ...prev,
      contentState: state,
      // 根据内容状态自动调整布局
      mode: state === 'streaming' ? 'fullscreen' : prev.mode,
    }));
  }, []);

  // 设置布局模式
  const setLayoutMode = useCallback((mode: LayoutMode) => {
    setConfig(prev => ({
      ...prev,
      mode,
      sidebarState: mode === 'fullscreen' ? 'hidden' : 
                   mode === 'minimal' ? 'collapsed' : 'expanded',
    }));
  }, []);

  // 计算布局尺寸
  const calculateLayoutDimensions = useCallback(() => {
    const { mode, sidebarState, sidebarWidth, contentPadding, headerHeight, footerHeight } = config;
    
    let contentAreaWidth = windowSize.width;
    let contentAreaHeight = windowSize.height - headerHeight - footerHeight;

    // 根据侧边栏状态调整宽度
    if (sidebarState === 'expanded') {
      contentAreaWidth -= sidebarWidth;
    } else if (sidebarState === 'collapsed') {
      contentAreaWidth -= 60; // 最小侧边栏宽度
    }

    // 根据模式调整尺寸
    switch (mode) {
      case 'fullscreen':
        contentAreaWidth = windowSize.width;
        contentAreaHeight = windowSize.height;
        break;
      case 'split':
        contentAreaWidth = Math.floor(contentAreaWidth / 2);
        break;
      case 'minimal':
        contentAreaWidth = windowSize.width - 60;
        break;
    }

    // 减去内边距
    contentAreaWidth -= contentPadding * 2;
    contentAreaHeight -= contentPadding * 2;

    return {
      contentAreaWidth: Math.max(contentAreaWidth, 300),
      contentAreaHeight: Math.max(contentAreaHeight, 200),
    };
  }, [config, windowSize]);

  // 监听窗口大小变化
  useEffect(() => {
    const handleResize = () => {
      setWindowSize({
        width: window.innerWidth,
        height: window.innerHeight,
      });
    };

    if (config.enableAutoResize) {
      window.addEventListener('resize', handleResize);
      return () => window.removeEventListener('resize', handleResize);
    }
    
    return undefined;
  }, [config.enableAutoResize]);

  // 键盘快捷键
  useEffect(() => {
    if (!config.enableKeyboardShortcuts) return;

    const handleKeyDown = (event: KeyboardEvent) => {
      // Ctrl/Cmd + B: 切换侧边栏
      if ((event.ctrlKey || event.metaKey) && event.key === 'b') {
        event.preventDefault();
        toggleSidebar();
      }
      
      // F11: 切换全屏
      if (event.key === 'F11') {
        event.preventDefault();
        toggleFullscreen();
      }
      
      // Escape: 退出全屏
      if (event.key === 'Escape' && config.mode === 'fullscreen') {
        setLayoutMode('normal');
      }
    };

    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [config.enableKeyboardShortcuts, config.mode, toggleSidebar, toggleFullscreen, setLayoutMode]);

  // 计算布局尺寸
  const { contentAreaWidth, contentAreaHeight } = calculateLayoutDimensions();

  // 计算状态
  const isFullscreen = config.mode === 'fullscreen';
  const isSidebarVisible = config.sidebarState !== 'hidden';

  const contextValue: LayoutContextType = {
    config,
    updateConfig,
    resetConfig,
    toggleSidebar,
    toggleFullscreen,
    setContentState,
    setLayoutMode,
    isFullscreen,
    isSidebarVisible,
    contentAreaHeight,
    contentAreaWidth,
    windowSize,
  };

  return (
    <LayoutContext.Provider value={contextValue}>
      {children}
    </LayoutContext.Provider>
  );
};

// 使用布局上下文的Hook
export const useLayout = (): LayoutContextType => {
  const context = useContext(LayoutContext);
  if (context === undefined) {
    throw new Error('useLayout must be used within a LayoutProvider');
  }
  return context;
};

// 布局Hook - 简化版本
export const useLayoutMode = () => {
  const { config, setLayoutMode } = useLayout();
  return {
    mode: config.mode,
    setMode: setLayoutMode,
    isFullscreen: config.mode === 'fullscreen',
    isNormal: config.mode === 'normal',
    isSplit: config.mode === 'split',
    isMinimal: config.mode === 'minimal',
  };
};

// 侧边栏Hook
export const useSidebar = () => {
  const { config, toggleSidebar } = useLayout();
  return {
    state: config.sidebarState,
    isExpanded: config.sidebarState === 'expanded',
    isCollapsed: config.sidebarState === 'collapsed',
    isHidden: config.sidebarState === 'hidden',
    toggle: toggleSidebar,
    width: config.sidebarWidth,
  };
};

// 内容区域Hook
export const useContentArea = () => {
  const { config, setContentState, contentAreaWidth, contentAreaHeight } = useLayout();
  return {
    state: config.contentState,
    setState: setContentState,
    width: contentAreaWidth,
    height: contentAreaHeight,
    isStreaming: config.contentState === 'streaming',
    isRendered: config.contentState === 'rendered',
    isLoading: config.contentState === 'loading',
    isDefault: config.contentState === 'default',
  };
};

// 主题Hook - 已移除，请使用 ThemeContext 中的 useTheme
// 注意：LayoutContext 中的主题功能已迁移到 ThemeContext
// 请从 '../contexts/ThemeContext' 导入 useTheme


// 动画Hook
export const useAnimations = () => {
  const { config, updateConfig } = useLayout();
  
  const toggleAnimations = useCallback(() => {
    updateConfig({ enableAnimations: !config.enableAnimations });
  }, [config.enableAnimations, updateConfig]);

  return {
    enabled: config.enableAnimations,
    toggle: toggleAnimations,
  };
};

// 桌面端Hook
export const useDesktop = () => {
  const { windowSize, config } = useLayout();
  
  const isLargeScreen = windowSize.width >= 1440;
  const isWideScreen = windowSize.width >= 1920;
  
  return {
    windowSize,
    isLargeScreen,
    isWideScreen,
    autoResize: config.enableAutoResize,
  };
};

export default LayoutContext;
