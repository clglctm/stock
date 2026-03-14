import React, { forwardRef } from 'react';
import { motion, HTMLMotionProps } from 'framer-motion';
import { AlertCircle, CheckCircle, Info, AlertTriangle, X } from 'lucide-react';

// Alert变体类型
export type AlertVariant = 'info' | 'success' | 'warning' | 'error' | 'destructive';
// Alert尺寸类型
export type AlertSize = 'sm' | 'md' | 'lg';

// Alert Props接口
export interface AlertProps extends Omit<HTMLMotionProps<'div'>, 'size'> {
  variant?: AlertVariant;
  size?: AlertSize;
  title?: string;
  description?: string;
  showIcon?: boolean;
  dismissible?: boolean;
  onDismiss?: () => void;
  children?: React.ReactNode;
}

// 变体样式映射
const variantStyles = {
  info: {
    container: 'bg-blue-50 border-blue-200 text-blue-800',
    icon: 'text-blue-500',
    title: 'text-blue-900',
    description: 'text-blue-700',
  },
  success: {
    container: 'bg-green-50 border-green-200 text-green-800',
    icon: 'text-green-500',
    title: 'text-green-900',
    description: 'text-green-700',
  },
  warning: {
    container: 'bg-yellow-50 border-yellow-200 text-yellow-800',
    icon: 'text-yellow-500',
    title: 'text-yellow-900',
    description: 'text-yellow-700',
  },
  error: {
    container: 'bg-red-50 border-red-200 text-red-800',
    icon: 'text-red-500',
    title: 'text-red-900',
    description: 'text-red-700',
  },
  destructive: {
    container: 'bg-red-50 border-red-200 text-red-800',
    icon: 'text-red-500',
    title: 'text-red-900',
    description: 'text-red-700',
  },
};

// 尺寸样式映射
const sizeStyles = {
  sm: {
    container: 'p-3 text-sm',
    icon: 'w-4 h-4',
    title: 'text-sm font-medium',
    description: 'text-sm',
  },
  md: {
    container: 'p-4 text-base',
    icon: 'w-5 h-5',
    title: 'text-base font-medium',
    description: 'text-sm',
  },
  lg: {
    container: 'p-5 text-lg',
    icon: 'w-6 h-6',
    title: 'text-lg font-medium',
    description: 'text-base',
  },
};

// 图标映射
const iconMap = {
  info: Info,
  success: CheckCircle,
  warning: AlertTriangle,
  error: AlertCircle,
  destructive: AlertCircle,
};

// Alert组件
export const Alert = forwardRef<HTMLDivElement, AlertProps>((
  {
    variant = 'info',
    size = 'md',
    title,
    description,
    showIcon = true,
    dismissible = false,
    onDismiss,
    children,
    className = '',
    ...props
  },
  ref,
) => {
  const IconComponent = iconMap[variant];
  const variantClasses = variantStyles[variant];
  const sizeClasses = sizeStyles[size];
  
  // 构建样式类
  const baseStyles = 'border rounded-lg flex items-start gap-3';
  const containerClasses = `
    ${baseStyles}
    ${variantClasses.container}
    ${sizeClasses.container}
    ${className}
  `.replace(/\s+/g, ' ').trim();

  return (
    <motion.div
      ref={ref}
      className={containerClasses}
      initial={{ opacity: 0, y: -10 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -10 }}
      transition={{ duration: 0.2 }}
      {...props}
    >
      {showIcon && (
        <div className="flex-shrink-0 mt-0.5">
          <IconComponent className={`${sizeClasses.icon} ${variantClasses.icon}`} />
        </div>
      )}
      
      <div className="flex-1 min-w-0">
        {title && (
          <div className={`${sizeClasses.title} ${variantClasses.title} mb-1`}>
            {title}
          </div>
        )}
        
        {description && (
          <div className={`${sizeClasses.description} ${variantClasses.description}`}>
            {description}
          </div>
        )}
        
        {children && (
          <div className={`${sizeClasses.description} ${variantClasses.description}`}>
            {children}
          </div>
        )}
      </div>
      
      {dismissible && onDismiss && (
        <button
          onClick={onDismiss}
          className={`flex-shrink-0 ${variantClasses.icon} hover:opacity-70 transition-opacity`}
          aria-label="关闭提示"
        >
          <X className={sizeClasses.icon} />
        </button>
      )}
    </motion.div>
  );
});

Alert.displayName = 'Alert';

export default Alert;
