import React, { forwardRef } from 'react';
import { motion } from 'framer-motion';

export type ProgressVariant = 'default' | 'success' | 'warning' | 'error';
export type ProgressSize = 'sm' | 'md' | 'lg';

export interface ProgressProps extends React.HTMLAttributes<HTMLDivElement> {
  value?: number;
  max?: number;
  variant?: ProgressVariant;
  size?: ProgressSize;
  showValue?: boolean;
  animated?: boolean;
}

const variantStyles = {
  default: 'bg-blue-600',
  success: 'bg-green-600',
  warning: 'bg-yellow-600',
  error: 'bg-red-600',
};

const sizeStyles = {
  sm: 'h-1',
  md: 'h-2',
  lg: 'h-3',
};

export const Progress = forwardRef<HTMLDivElement, ProgressProps>(
  ({
    value = 0,
    max = 100,
    variant = 'default',
    size = 'md',
    showValue = false,
    animated = true,
    className = '',
    ...props
  }, ref) => {
    const percentage = Math.min(Math.max((value / max) * 100, 0), 100);
    const variantClass = variantStyles[variant];
    const sizeClass = sizeStyles[size];

    return (
      <div className={`w-full ${className}`} {...props}>
        <div
          ref={ref}
          className={`
            w-full bg-gray-200 rounded-full overflow-hidden
            ${sizeClass}
          `}
        >
          <motion.div
            className={`
              h-full rounded-full transition-all duration-300 ease-out
              ${variantClass}
            `}
            initial={{ width: 0 }}
            animate={{ width: `${percentage}%` }}
            transition={{
              duration: animated ? 0.5 : 0,
              ease: 'easeOut',
            }}
          />
        </div>
        {showValue && (
          <div className="mt-1 text-sm text-gray-600 text-right">
            {Math.round(percentage)}%
          </div>
        )}
      </div>
    );
  }
);

Progress.displayName = 'Progress';

export default Progress;
