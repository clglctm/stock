import React, { forwardRef } from 'react';
import { motion, HTMLMotionProps } from 'framer-motion';

// Card变体类型
export type CardVariant = 'default' | 'glass' | 'elevated' | 'outlined';
// Card尺寸类型
export type CardSize = 'sm' | 'md' | 'lg';
// Card内边距类型
export type CardPadding = 'none' | 'sm' | 'md' | 'lg';

// Card Props接口
export interface CardProps extends Omit<HTMLMotionProps<'div'>, 'size'> {
  variant?: CardVariant;
  size?: CardSize;
  padding?: CardPadding;
  hoverable?: boolean;
  loading?: boolean;
  children: React.ReactNode;
}

// CardHeader Props接口
export interface CardHeaderProps extends HTMLMotionProps<'div'> {
  children: React.ReactNode;
}

// CardBody Props接口
export interface CardBodyProps extends HTMLMotionProps<'div'> {
  children: React.ReactNode;
}

// CardFooter Props接口
export interface CardFooterProps extends HTMLMotionProps<'div'> {
  children: React.ReactNode;
}

// 变体样式映射
const variantStyles = {
  default: {
    base: 'bg-white border border-gray-200 shadow-sm',
    hover: 'hover:shadow-md hover:border-gray-300',
  },
  glass: {
    base: 'bg-white/10 backdrop-blur-md border border-white/20 shadow-lg',
    hover: 'hover:bg-white/20 hover:shadow-xl',
  },
  elevated: {
    base: 'bg-white border border-gray-200 shadow-lg',
    hover: 'hover:shadow-xl hover:border-gray-300',
  },
  outlined: {
    base: 'bg-transparent border-2 border-gray-300',
    hover: 'hover:border-gray-400 hover:bg-gray-50',
  },
};

// 尺寸样式映射
const sizeStyles = {
  sm: 'rounded-md',
  md: 'rounded-lg',
  lg: 'rounded-xl',
};

// 内边距样式映射
const paddingStyles = {
  none: '',
  sm: 'p-3',
  md: 'p-4',
  lg: 'p-6',
};

// 加载骨架屏组件
const LoadingSkeleton: React.FC = () => {
  return (
    <div className="animate-pulse space-y-4">
      <div className="h-4 bg-gray-200 rounded w-3/4" />
      <div className="space-y-2">
        <div className="h-3 bg-gray-200 rounded" />
        <div className="h-3 bg-gray-200 rounded w-5/6" />
      </div>
      <div className="h-8 bg-gray-200 rounded w-1/3" />
    </div>
  );
};

// Card动画配置
const cardAnimations = {
  initial: { opacity: 0, y: 20 },
  animate: { opacity: 1, y: 0 },
  exit: { opacity: 0, y: -20 },
  transition: {
    duration: 0.3,
    ease: 'easeOut' as const,
  },
};

// Card组件
export const Card = forwardRef<HTMLDivElement, CardProps>((
  {
    variant = 'default',
    size = 'md',
    padding = 'md',
    hoverable = false,
    loading = false,
    children,
    className = '',
    ...props
  },
  ref,
) => {
  const variantClasses = Object.values(variantStyles[variant]).join(' ');
  const sizeClasses = sizeStyles[size];
  const paddingClasses = paddingStyles[padding];
  const hoverClasses = hoverable ? 'transition-all duration-300 ease-out cursor-pointer' : '';
  
  const cardClasses = `
    ${variantClasses}
    ${sizeClasses}
    ${paddingClasses}
    ${hoverClasses}
    ${className}
  `.replace(/\s+/g, ' ').trim();

  return (
    <motion.div
      ref={ref}
      className={cardClasses}
      {...(hoverable && cardAnimations)}
      {...props}
    >
      {loading ? <LoadingSkeleton /> : children}
    </motion.div>
  );
});

// CardHeader组件
export const CardHeader = forwardRef<HTMLDivElement, CardHeaderProps>((
  { children, className = '', ...props },
  ref,
) => {
  return (
    <motion.div
      ref={ref}
      className={`border-b border-gray-200 pb-3 mb-3 ${className}`}
      {...props}
    >
      {children}
    </motion.div>
  );
});

// CardBody组件
export const CardBody = forwardRef<HTMLDivElement, CardBodyProps>((
  { children, className = '', ...props },
  ref,
) => {
  return (
    <motion.div
      ref={ref}
      className={`flex-1 ${className}`}
      {...props}
    >
      {children}
    </motion.div>
  );
});

// CardFooter组件
export const CardFooter = forwardRef<HTMLDivElement, CardFooterProps>((
  { children, className = '', ...props },
  ref,
) => {
  return (
    <motion.div
      ref={ref}
      className={`border-t border-gray-200 pt-3 mt-3 ${className}`}
      {...props}
    >
      {children}
    </motion.div>
  );
});

Card.displayName = 'Card';
CardHeader.displayName = 'CardHeader';
CardBody.displayName = 'CardBody';
CardFooter.displayName = 'CardFooter';

export default Card;