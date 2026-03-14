import React, { forwardRef } from 'react';
import { motion, HTMLMotionProps } from 'framer-motion';

// Button变体类型
export type ButtonVariant = 'primary' | 'secondary' | 'ghost' | 'danger' | 'outline' | 'destructive' | 'default';
// Button尺寸类型
export type ButtonSize = 'xs' | 'sm' | 'md' | 'lg' | 'xl';
// Button状态类型
export type ButtonState = 'default' | 'loading' | 'disabled' | 'hover' | 'active';

// Button Props接口
export interface ButtonProps extends Omit<HTMLMotionProps<'button'>, 'size'> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  loading?: boolean;
  leftIcon?: React.ReactNode;
  rightIcon?: React.ReactNode;
  fullWidth?: boolean;
  children: React.ReactNode;
}

// 变体样式映射
const variantStyles = {
  primary: {
    base: 'bg-gradient-to-r from-blue-500 to-blue-600 text-white border-transparent',
    hover: 'hover:from-blue-600 hover:to-blue-700 hover:shadow-lg hover:shadow-blue-500/25',
    focus: 'focus:ring-2 focus:ring-blue-500/50 focus:ring-offset-2',
    disabled: 'disabled:from-gray-300 disabled:to-gray-400 disabled:text-gray-500',
  },
  secondary: {
    base: 'bg-white text-blue-600 border-blue-200',
    hover: 'hover:bg-blue-50 hover:border-blue-300 hover:shadow-md',
    focus: 'focus:ring-2 focus:ring-blue-500/50 focus:ring-offset-2',
    disabled: 'disabled:bg-gray-100 disabled:text-gray-400 disabled:border-gray-200',
  },
  ghost: {
    base: 'bg-transparent text-blue-600 border-transparent',
    hover: 'hover:bg-blue-50 hover:text-blue-700',
    focus: 'focus:ring-2 focus:ring-blue-500/50 focus:ring-offset-2',
    disabled: 'disabled:text-gray-400 disabled:hover:bg-transparent',
  },
  danger: {
    base: 'bg-gradient-to-r from-red-500 to-red-600 text-white border-transparent',
    hover: 'hover:from-red-600 hover:to-red-700 hover:shadow-lg hover:shadow-red-500/25',
    focus: 'focus:ring-2 focus:ring-red-500/50 focus:ring-offset-2',
    disabled: 'disabled:from-gray-300 disabled:to-gray-400 disabled:text-gray-500',
  },
  outline: {
    base: 'bg-transparent text-gray-700 border-gray-300',
    hover: 'hover:bg-gray-50 hover:border-gray-400 hover:text-gray-900',
    focus: 'focus:ring-2 focus:ring-blue-500/50 focus:ring-offset-2',
    disabled: 'disabled:bg-gray-100 disabled:text-gray-400 disabled:border-gray-200',
  },
  destructive: {
    base: 'bg-gradient-to-r from-red-500 to-red-600 text-white border-transparent',
    hover: 'hover:from-red-600 hover:to-red-700 hover:shadow-lg hover:shadow-red-500/25',
    focus: 'focus:ring-2 focus:ring-red-500/50 focus:ring-offset-2',
    disabled: 'disabled:from-gray-300 disabled:to-gray-400 disabled:text-gray-500',
  },
  default: {
    base: 'bg-white text-gray-700 border-gray-300',
    hover: 'hover:bg-gray-50 hover:border-gray-400 hover:text-gray-900',
    focus: 'focus:ring-2 focus:ring-blue-500/50 focus:ring-offset-2',
    disabled: 'disabled:bg-gray-100 disabled:text-gray-400 disabled:border-gray-200',
  },
};

// 尺寸样式映射
const sizeStyles = {
  xs: 'px-2 py-1 text-xs h-6 min-w-[60px]',
  sm: 'px-3 py-1.5 text-sm h-8 min-w-[80px]',
  md: 'px-4 py-2 text-base h-10 min-w-[100px]',
  lg: 'px-6 py-2.5 text-lg h-12 min-w-[120px]',
  xl: 'px-8 py-3 text-xl h-14 min-w-[140px]',
};

// 动画配置
const buttonAnimations = {
  initial: { scale: 1 },
  whileHover: { scale: 1.02 },
  whileTap: { scale: 0.98 },
  transition: {
    type: 'spring' as const,
    stiffness: 400,
    damping: 17,
  },
};

// 加载指示器组件
const LoadingSpinner: React.FC<{ size: ButtonSize }> = ({ size }) => {
  const spinnerSize = {
    xs: 'w-3 h-3',
    sm: 'w-4 h-4',
    md: 'w-4 h-4',
    lg: 'w-5 h-5',
    xl: 'w-6 h-6',
  }[size];

  return (
    <motion.div
      className={`${spinnerSize} border-2 border-current border-t-transparent rounded-full`}
      animate={{ rotate: 360 }}
      transition={{
        duration: 1,
        repeat: Infinity,
        ease: 'linear',
      }}
    />
  );
};

// Button组件
export const Button = forwardRef<HTMLButtonElement, ButtonProps>((
  {
    variant = 'primary',
    size = 'md',
    loading = false,
    disabled = false,
    leftIcon,
    rightIcon,
    fullWidth = false,
    children,
    className = '',
    ...props
  },
  ref,
) => {
  const isDisabled = disabled || loading;
  
  // 构建样式类
  const baseStyles = 'inline-flex items-center justify-center gap-2 font-medium transition-all duration-300 ease-out border rounded-lg focus:outline-none';
  const variantClasses = Object.values(variantStyles[variant]).join(' ');
  const sizeClasses = sizeStyles[size];
  const widthClass = fullWidth ? 'w-full' : '';
  const disabledClass = isDisabled ? 'cursor-not-allowed' : 'cursor-pointer';
  
  const buttonClasses = `
    ${baseStyles}
    ${variantClasses}
    ${sizeClasses}
    ${widthClass}
    ${disabledClass}
    ${className}
  `.replace(/\s+/g, ' ').trim();

  return (
    <motion.button
      ref={ref}
      className={buttonClasses}
      disabled={isDisabled}
      {...(!isDisabled && buttonAnimations)}
      {...props}
    >
      {loading ? (
        <>
          <LoadingSpinner size={size} />
          <span>加载中...</span>
        </>
      ) : (
        <>
          {leftIcon && (
            <span className="flex-shrink-0">
              {leftIcon}
            </span>
          )}
          <span className="flex-1">
            {children}
          </span>
          {rightIcon && (
            <span className="flex-shrink-0">
              {rightIcon}
            </span>
          )}
        </>
      )}
    </motion.button>
  );
});

Button.displayName = 'Button';

export default Button;