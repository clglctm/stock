import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';

// 主题配置接口
interface ThemeConfig {
  name: string;
  displayName: string;
  colors: {
    primary: string;
    secondary: string;
    accent: string;
    success: string;
    warning: string;
    error: string;
    info: string;
    text: {
      primary: string;
      secondary: string;
      tertiary: string;
      muted: string;
      inverse: string;
      disabled: string;
    };
    background: {
      primary: string;
      secondary: string;
      tertiary: string;
      overlay: string;
    };
    border: {
      primary: string;
      secondary: string;
      accent: string;
    };
  };
  typography: {
    fontFamily: {
      primary: string;
      secondary: string;
      mono: string;
      display: string;
    };
    fontSize: {
      xs: string;
      sm: string;
      base: string;
      lg: string;
      xl: string;
      '2xl': string;
      '3xl': string;
      '4xl': string;
      '5xl': string;
      '6xl': string;
    };
    fontWeight: {
      thin: number;
      light: number;
      normal: number;
      medium: number;
      semibold: number;
      bold: number;
      extrabold: number;
      black: number;
    };
    lineHeight: {
      none: string;
      tight: string;
      snug: string;
      normal: string;
      relaxed: string;
      loose: string;
    };
  };
  spacing: {
    xs: string;
    sm: string;
    md: string;
    lg: string;
    xl: string;
    '2xl': string;
    '3xl': string;
    '4xl': string;
    '5xl': string;
    '6xl': string;
  };
  borderRadius: {
    none: string;
    sm: string;
    base: string;
    md: string;
    lg: string;
    xl: string;
    '2xl': string;
    '3xl': string;
    full: string;
  };
  shadows: {
    xs: string;
    sm: string;
    base: string;
    md: string;
    lg: string;
    xl: string;
    '2xl': string;
    inner: string;
    outline: string;
  };
}

// 主题上下文接口
interface ThemeContextType {
  currentTheme: string;
  themeConfig: ThemeConfig;
  availableThemes: string[];
  setTheme: (themeName: string) => void;
  toggleTheme: () => void;
  isDarkMode: boolean;
  isSystemTheme: boolean;
  setSystemTheme: (enabled: boolean) => void;
}

// 预定义主题配置
const themes: Record<string, ThemeConfig> = {
  light: {
    name: 'light',
    displayName: '浅色主题',
    colors: {
      primary: 'var(--color-primary)',
      secondary: 'var(--color-secondary)',
      accent: 'var(--color-accent)',
      success: 'var(--color-success)',
      warning: 'var(--color-warning)',
      error: 'var(--color-error)',
      info: 'var(--color-info)',
      text: {
        primary: 'var(--text-primary)',
        secondary: 'var(--text-secondary)',
        tertiary: 'var(--text-tertiary)',
        muted: 'var(--text-muted)',
        inverse: 'var(--text-inverse)',
        disabled: 'var(--text-disabled)',
      },
      background: {
        primary: 'var(--bg-primary)',
        secondary: 'var(--bg-secondary)',
        tertiary: 'var(--bg-tertiary)',
        overlay: 'var(--bg-overlay)',
      },
      border: {
        primary: 'var(--color-primary)',
        secondary: 'var(--text-muted)',
        accent: 'var(--color-accent)',
      },
    },
    typography: {
      fontFamily: {
        primary: 'var(--font-family-primary)',
        secondary: 'var(--font-family-secondary)',
        mono: 'var(--font-family-mono)',
        display: 'var(--font-family-display)',
      },
      fontSize: {
        xs: 'var(--font-size-xs)',
        sm: 'var(--font-size-sm)',
        base: 'var(--font-size-base)',
        lg: 'var(--font-size-lg)',
        xl: 'var(--font-size-xl)',
        '2xl': 'var(--font-size-2xl)',
        '3xl': 'var(--font-size-3xl)',
        '4xl': 'var(--font-size-4xl)',
        '5xl': 'var(--font-size-5xl)',
        '6xl': 'var(--font-size-6xl)',
      },
      fontWeight: {
        thin: 100,
        light: 300,
        normal: 400,
        medium: 500,
        semibold: 600,
        bold: 700,
        extrabold: 800,
        black: 900,
      },
      lineHeight: {
        none: 'var(--line-height-none)',
        tight: 'var(--line-height-tight)',
        snug: 'var(--line-height-snug)',
        normal: 'var(--line-height-normal)',
        relaxed: 'var(--line-height-relaxed)',
        loose: 'var(--line-height-loose)',
      },
    },
    spacing: {
      xs: 'var(--spacing-1)',
      sm: 'var(--spacing-2)',
      md: 'var(--spacing-4)',
      lg: 'var(--spacing-6)',
      xl: 'var(--spacing-8)',
      '2xl': 'var(--spacing-12)',
      '3xl': 'var(--spacing-16)',
      '4xl': 'var(--spacing-20)',
      '5xl': 'var(--spacing-24)',
      '6xl': 'var(--spacing-32)',
    },
    borderRadius: {
      none: 'var(--radius-none)',
      sm: 'var(--radius-sm)',
      base: 'var(--radius-base)',
      md: 'var(--radius-md)',
      lg: 'var(--radius-lg)',
      xl: 'var(--radius-xl)',
      '2xl': 'var(--radius-2xl)',
      '3xl': 'var(--radius-3xl)',
      full: 'var(--radius-full)',
    },
    shadows: {
      xs: 'var(--shadow-xs)',
      sm: 'var(--shadow-sm)',
      base: 'var(--shadow-base)',
      md: 'var(--shadow-md)',
      lg: 'var(--shadow-lg)',
      xl: 'var(--shadow-xl)',
      '2xl': 'var(--shadow-2xl)',
      inner: 'var(--shadow-inner)',
      outline: 'var(--shadow-outline)',
    },
  },
  dark: {
    name: 'dark',
    displayName: '深色主题',
    colors: {
      primary: 'var(--color-primary)',
      secondary: 'var(--color-secondary)',
      accent: 'var(--color-accent)',
      success: 'var(--color-success)',
      warning: 'var(--color-warning)',
      error: 'var(--color-error)',
      info: 'var(--color-info)',
      text: {
        primary: 'var(--text-primary)',
        secondary: 'var(--text-secondary)',
        tertiary: 'var(--text-tertiary)',
        muted: 'var(--text-muted)',
        inverse: 'var(--text-inverse)',
        disabled: 'var(--text-disabled)',
      },
      background: {
        primary: 'var(--bg-primary)',
        secondary: 'var(--bg-secondary)',
        tertiary: 'var(--bg-tertiary)',
        overlay: 'var(--bg-overlay)',
      },
      border: {
        primary: 'var(--color-primary)',
        secondary: 'var(--text-muted)',
        accent: 'var(--color-accent)',
      },
    },
    typography: {
      fontFamily: {
        primary: 'var(--font-family-primary)',
        secondary: 'var(--font-family-secondary)',
        mono: 'var(--font-family-mono)',
        display: 'var(--font-family-display)',
      },
      fontSize: {
        xs: 'var(--font-size-xs)',
        sm: 'var(--font-size-sm)',
        base: 'var(--font-size-base)',
        lg: 'var(--font-size-lg)',
        xl: 'var(--font-size-xl)',
        '2xl': 'var(--font-size-2xl)',
        '3xl': 'var(--font-size-3xl)',
        '4xl': 'var(--font-size-4xl)',
        '5xl': 'var(--font-size-5xl)',
        '6xl': 'var(--font-size-6xl)',
      },
      fontWeight: {
        thin: 100,
        light: 300,
        normal: 400,
        medium: 500,
        semibold: 600,
        bold: 700,
        extrabold: 800,
        black: 900,
      },
      lineHeight: {
        none: 'var(--line-height-none)',
        tight: 'var(--line-height-tight)',
        snug: 'var(--line-height-snug)',
        normal: 'var(--line-height-normal)',
        relaxed: 'var(--line-height-relaxed)',
        loose: 'var(--line-height-loose)',
      },
    },
    spacing: {
      xs: 'var(--spacing-1)',
      sm: 'var(--spacing-2)',
      md: 'var(--spacing-4)',
      lg: 'var(--spacing-6)',
      xl: 'var(--spacing-8)',
      '2xl': 'var(--spacing-12)',
      '3xl': 'var(--spacing-16)',
      '4xl': 'var(--spacing-20)',
      '5xl': 'var(--spacing-24)',
      '6xl': 'var(--spacing-32)',
    },
    borderRadius: {
      none: 'var(--radius-none)',
      sm: 'var(--radius-sm)',
      base: 'var(--radius-base)',
      md: 'var(--radius-md)',
      lg: 'var(--radius-lg)',
      xl: 'var(--radius-xl)',
      '2xl': 'var(--radius-2xl)',
      '3xl': 'var(--radius-3xl)',
      full: 'var(--radius-full)',
    },
    shadows: {
      xs: 'var(--shadow-xs)',
      sm: 'var(--shadow-sm)',
      base: 'var(--shadow-base)',
      md: 'var(--shadow-md)',
      lg: 'var(--shadow-lg)',
      xl: 'var(--shadow-xl)',
      '2xl': 'var(--shadow-2xl)',
      inner: 'var(--shadow-inner)',
      outline: 'var(--shadow-outline)',
    },
  },
  financial: {
    name: 'financial',
    displayName: '金融报告主题',
    colors: {
      primary: 'var(--color-primary)',
      secondary: 'var(--color-secondary)',
      accent: 'var(--color-accent)',
      success: '#22c55e',
      warning: '#f59e0b',
      error: '#ef4444',
      info: 'var(--color-info)',
      text: {
        primary: 'var(--text-primary)',
        secondary: 'var(--text-secondary)',
        tertiary: 'var(--text-tertiary)',
        muted: 'var(--text-muted)',
        inverse: 'var(--text-inverse)',
        disabled: 'var(--text-disabled)',
      },
      background: {
        primary: 'var(--bg-primary)',
        secondary: 'var(--bg-secondary)',
        tertiary: 'var(--bg-tertiary)',
        overlay: 'var(--bg-overlay)',
      },
      border: {
        primary: 'var(--color-primary)',
        secondary: 'var(--text-muted)',
        accent: 'var(--color-accent)',
      },
    },
    typography: {
      fontFamily: {
        primary: 'var(--font-family-primary)',
        secondary: 'var(--font-family-secondary)',
        mono: 'var(--font-family-mono)',
        display: 'var(--font-family-display)',
      },
      fontSize: {
        xs: 'var(--font-size-xs)',
        sm: 'var(--font-size-sm)',
        base: 'var(--font-size-base)',
        lg: 'var(--font-size-lg)',
        xl: 'var(--font-size-xl)',
        '2xl': 'var(--font-size-2xl)',
        '3xl': 'var(--font-size-3xl)',
        '4xl': 'var(--font-size-4xl)',
        '5xl': 'var(--font-size-5xl)',
        '6xl': 'var(--font-size-6xl)',
      },
      fontWeight: {
        thin: 100,
        light: 300,
        normal: 400,
        medium: 500,
        semibold: 600,
        bold: 700,
        extrabold: 800,
        black: 900,
      },
      lineHeight: {
        none: 'var(--line-height-none)',
        tight: 'var(--line-height-tight)',
        snug: 'var(--line-height-snug)',
        normal: 'var(--line-height-normal)',
        relaxed: 'var(--line-height-relaxed)',
        loose: 'var(--line-height-loose)',
      },
    },
    spacing: {
      xs: 'var(--spacing-1)',
      sm: 'var(--spacing-2)',
      md: 'var(--spacing-4)',
      lg: 'var(--spacing-6)',
      xl: 'var(--spacing-8)',
      '2xl': 'var(--spacing-12)',
      '3xl': 'var(--spacing-16)',
      '4xl': 'var(--spacing-20)',
      '5xl': 'var(--spacing-24)',
      '6xl': 'var(--spacing-32)',
    },
    borderRadius: {
      none: 'var(--radius-none)',
      sm: 'var(--radius-sm)',
      base: 'var(--radius-base)',
      md: 'var(--radius-md)',
      lg: 'var(--radius-lg)',
      xl: 'var(--radius-xl)',
      '2xl': 'var(--radius-2xl)',
      '3xl': 'var(--radius-3xl)',
      full: 'var(--radius-full)',
    },
    shadows: {
      xs: 'var(--shadow-xs)',
      sm: 'var(--shadow-sm)',
      base: 'var(--shadow-base)',
      md: 'var(--shadow-md)',
      lg: 'var(--shadow-lg)',
      xl: 'var(--shadow-xl)',
      '2xl': 'var(--shadow-2xl)',
      inner: 'var(--shadow-inner)',
      outline: 'var(--shadow-outline)',
    },
  },
};

// 创建主题上下文
const ThemeContext = createContext<ThemeContextType | undefined>(undefined);

// 主题提供者组件属性
interface ThemeProviderProps {
  children: ReactNode;
  defaultTheme?: string;
  storageKey?: string;
  enableSystemTheme?: boolean;
}

// 主题提供者组件
export const ThemeProvider: React.FC<ThemeProviderProps> = ({
  children,
  defaultTheme = 'light',
  storageKey = 'theme-preference',
  enableSystemTheme = true,
}) => {
  const [currentTheme, setCurrentTheme] = useState<string>(defaultTheme);
  const [isSystemTheme, setIsSystemTheme] = useState<boolean>(false);

  // 获取系统主题偏好
  const getSystemTheme = (): string => {
    if (typeof window !== 'undefined' && window.matchMedia) {
      return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
    }
    return 'light';
  };

  // 从本地存储加载主题设置
  useEffect(() => {
    try {
      const stored = localStorage.getItem(storageKey);
      const systemThemeEnabled = localStorage.getItem(`${storageKey}-system`) === 'true';
      
      if (systemThemeEnabled && enableSystemTheme) {
        setIsSystemTheme(true);
        const systemTheme = getSystemTheme();
        setCurrentTheme(systemTheme);
        applyTheme(systemTheme);
      } else if (stored && themes[stored]) {
        setCurrentTheme(stored);
        applyTheme(stored);
      } else {
        applyTheme(defaultTheme);
      }
    } catch (error) {
      applyTheme(defaultTheme);
    }
  }, [defaultTheme, storageKey, enableSystemTheme]);

  // 监听系统主题变化
  useEffect(() => {
    if (!isSystemTheme || !enableSystemTheme) return;

    const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)');
    const handleChange = (e: MediaQueryListEvent) => {
      const newTheme = e.matches ? 'dark' : 'light';
      setCurrentTheme(newTheme);
      applyTheme(newTheme);
    };

    mediaQuery.addEventListener('change', handleChange);
    return () => mediaQuery.removeEventListener('change', handleChange);
  }, [isSystemTheme, enableSystemTheme]);

  // 应用主题到DOM
  const applyTheme = (themeName: string) => {
    try {
      const root = document.documentElement;
      root.setAttribute('data-theme', themeName);
      
      // 更新meta标签
      const metaTheme = document.querySelector('meta[name="theme-color"]');
      if (metaTheme) {
        const themeConfig = themes[themeName];
        if (themeConfig) {
          metaTheme.setAttribute('content', themeConfig.colors.background.primary);
        }
      }
    } catch (error) {
    }
  };

  // 设置主题
  const setTheme = (themeName: string) => {
    if (!themes[themeName]) {
      return;
    }

    try {
      setCurrentTheme(themeName);
      setIsSystemTheme(false);
      applyTheme(themeName);
      localStorage.setItem(storageKey, themeName);
      localStorage.setItem(`${storageKey}-system`, 'false');
    } catch (error) {
    }
  };

  // 切换主题
  const toggleTheme = () => {
    const newTheme = currentTheme === 'light' ? 'dark' : 'light';
    setTheme(newTheme);
  };

  // 设置系统主题
  const setSystemTheme = (enabled: boolean) => {
    try {
      setIsSystemTheme(enabled);
      localStorage.setItem(`${storageKey}-system`, enabled.toString());
      
      if (enabled) {
        const systemTheme = getSystemTheme();
        setCurrentTheme(systemTheme);
        applyTheme(systemTheme);
      }
    } catch (error) {
    }
  };

  // 判断是否为深色模式
  const isDarkMode = currentTheme === 'dark' || (isSystemTheme && getSystemTheme() === 'dark');

  // 确保themeConfig不为undefined
  const getThemeConfig = (themeName: string): ThemeConfig => {
    const config = themes[themeName] || themes[defaultTheme] || themes.light;
    if (!config) {
      throw new Error(`Theme configuration not found for: ${themeName}`);
    }
    return config;
  };

  const contextValue: ThemeContextType = {
    currentTheme,
    themeConfig: getThemeConfig(currentTheme),
    availableThemes: Object.keys(themes),
    setTheme,
    toggleTheme,
    isDarkMode,
    isSystemTheme,
    setSystemTheme,
  };

  return (
    <ThemeContext.Provider value={contextValue}>
      {children}
    </ThemeContext.Provider>
  );
};

// 使用主题的Hook
export const useTheme = (): ThemeContextType => {
  const context = useContext(ThemeContext);
  if (context === undefined) {
    throw new Error('useTheme must be used within a ThemeProvider');
  }
  return context;
};

// 导出主题配置类型
export type { ThemeConfig, ThemeContextType };

// 导出默认主题配置
export { themes };