import React, { createContext, useContext, useState, ReactNode } from 'react';
import { motion } from 'framer-motion';

// Tabs相关类型定义
export type TabsVariant = 'default' | 'pills' | 'underline';
export type TabsSize = 'sm' | 'md' | 'lg';

export interface TabsProps {
  value?: string;
  defaultValue?: string;
  onValueChange?: (value: string) => void;
  variant?: TabsVariant;
  size?: TabsSize;
  className?: string;
  children: ReactNode;
}

export interface TabsListProps {
  className?: string;
  children: ReactNode;
}

export interface TabsTriggerProps {
  value: string;
  className?: string;
  children: ReactNode;
}

export interface TabsContentProps {
  value: string;
  className?: string;
  children: ReactNode;
}

// Tabs上下文
interface TabsContextType {
  value: string;
  onValueChange: (value: string) => void;
  variant: TabsVariant;
  size: TabsSize;
}

const TabsContext = createContext<TabsContextType | undefined>(undefined);

const useTabsContext = () => {
  const context = useContext(TabsContext);
  if (!context) {
    throw new Error('Tabs components must be used within a Tabs component');
  }
  return context;
};

// 变体样式映射
const variantStyles = {
  default: {
    list: 'bg-gray-100 rounded-lg p-1',
    trigger: 'px-3 py-2 text-sm font-medium rounded-md transition-colors',
    triggerActive: 'bg-white text-gray-900 shadow-sm',
    triggerInactive: 'text-gray-600 hover:text-gray-900 hover:bg-gray-50',
  },
  pills: {
    list: 'bg-gray-100 rounded-full p-1',
    trigger: 'px-4 py-2 text-sm font-medium rounded-full transition-colors',
    triggerActive: 'bg-white text-gray-900 shadow-sm',
    triggerInactive: 'text-gray-600 hover:text-gray-900 hover:bg-gray-50',
  },
  underline: {
    list: 'border-b border-gray-200',
    trigger: 'px-4 py-2 text-sm font-medium border-b-2 transition-colors',
    triggerActive: 'border-blue-500 text-blue-600',
    triggerInactive: 'border-transparent text-gray-600 hover:text-gray-900 hover:border-gray-300',
  },
};

// 尺寸样式映射
const sizeStyles = {
  sm: {
    trigger: 'px-2 py-1 text-xs',
    content: 'text-sm',
  },
  md: {
    trigger: 'px-3 py-2 text-sm',
    content: 'text-base',
  },
  lg: {
    trigger: 'px-4 py-3 text-base',
    content: 'text-lg',
  },
};

// Tabs主组件
export const Tabs: React.FC<TabsProps> = ({
  value,
  defaultValue,
  onValueChange,
  variant = 'default',
  size = 'md',
  className = '',
  children,
}) => {
  const [internalValue, setInternalValue] = useState(defaultValue || '');
  const currentValue = value !== undefined ? value : internalValue;

  const handleValueChange = (newValue: string) => {
    if (value === undefined) {
      setInternalValue(newValue);
    }
    onValueChange?.(newValue);
  };

  return (
    <TabsContext.Provider
      value={{
        value: currentValue,
        onValueChange: handleValueChange,
        variant,
        size,
      }}
    >
      <div className={className}>
        {children}
      </div>
    </TabsContext.Provider>
  );
};

// TabsList组件
export const TabsList: React.FC<TabsListProps> = ({
  className = '',
  children,
}) => {
  const { variant } = useTabsContext();
  const variantClass = variantStyles[variant].list;

  return (
    <div className={`flex ${variantClass} ${className}`}>
      {children}
    </div>
  );
};

// TabsTrigger组件
export const TabsTrigger: React.FC<TabsTriggerProps> = ({
  value,
  className = '',
  children,
}) => {
  const { value: currentValue, onValueChange, variant, size } = useTabsContext();
  const isActive = currentValue === value;

  const variantClass = isActive
    ? variantStyles[variant].triggerActive
    : variantStyles[variant].triggerInactive;

  const sizeClass = sizeStyles[size].trigger;
  const baseClass = variantStyles[variant].trigger;

  return (
    <button
      type="button"
      className={`${baseClass} ${sizeClass} ${variantClass} ${className}`}
      onClick={() => onValueChange(value)}
    >
      {children}
    </button>
  );
};

// TabsContent组件
export const TabsContent: React.FC<TabsContentProps> = ({
  value,
  className = '',
  children,
}) => {
  const { value: currentValue, size } = useTabsContext();
  const isActive = currentValue === value;

  if (!isActive) return null;

  const sizeClass = sizeStyles[size].content;

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -10 }}
      transition={{ duration: 0.2 }}
      className={`${sizeClass} ${className}`}
    >
      {children}
    </motion.div>
  );
};

// 设置displayName
Tabs.displayName = 'Tabs';
TabsList.displayName = 'TabsList';
TabsTrigger.displayName = 'TabsTrigger';
TabsContent.displayName = 'TabsContent';
