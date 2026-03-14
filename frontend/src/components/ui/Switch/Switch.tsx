import React, { forwardRef } from 'react';
import { motion } from 'framer-motion';

export type SwitchSize = 'sm' | 'md' | 'lg';
export type SwitchVariant = 'default' | 'success' | 'warning' | 'error';

export interface SwitchProps extends Omit<React.InputHTMLAttributes<HTMLInputElement>, 'size'> {
  size?: SwitchSize;
  variant?: SwitchVariant;
  label?: string;
  description?: string;
  disabled?: boolean;
  checked?: boolean;
  onCheckedChange?: (checked: boolean) => void;
}

const sizeStyles = {
  sm: {
    container: 'w-8 h-4',
    thumb: 'w-3 h-3',
    translate: 'translate-x-4',
  },
  md: {
    container: 'w-11 h-6',
    thumb: 'w-5 h-5',
    translate: 'translate-x-5',
  },
  lg: {
    container: 'w-14 h-7',
    thumb: 'w-6 h-6',
    translate: 'translate-x-7',
  },
};

const variantStyles = {
  default: {
    checked: 'bg-blue-600',
    unchecked: 'bg-gray-200',
    thumb: 'bg-white',
  },
  success: {
    checked: 'bg-green-600',
    unchecked: 'bg-gray-200',
    thumb: 'bg-white',
  },
  warning: {
    checked: 'bg-yellow-600',
    unchecked: 'bg-gray-200',
    thumb: 'bg-white',
  },
  error: {
    checked: 'bg-red-600',
    unchecked: 'bg-gray-200',
    thumb: 'bg-white',
  },
};

export const Switch = forwardRef<HTMLInputElement, SwitchProps>(
  ({
    size = 'md',
    variant = 'default',
    label,
    description,
    disabled = false,
    checked = false,
    onCheckedChange,
    className = '',
    id,
    ...props
  }, ref) => {
    const sizeClass = sizeStyles[size];
    const variantClass = variantStyles[variant];

    const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
      onCheckedChange?.(e.target.checked);
    };

    const switchId = id || `switch-${Math.random().toString(36).substr(2, 9)}`;

    return (
      <div className={`flex items-center space-x-3 ${className}`}>
        <div className="relative">
          <input
            ref={ref}
            type="checkbox"
            id={switchId}
            checked={checked}
            onChange={handleChange}
            disabled={disabled}
            className="sr-only"
            {...props}
          />
          <label
            htmlFor={switchId}
            className={`
              ${sizeClass.container}
              ${checked ? variantClass.checked : variantClass.unchecked}
              ${disabled ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer'}
              relative inline-flex rounded-full transition-colors duration-200 ease-in-out
            `}
          >
            <motion.span
              className={`
                ${sizeClass.thumb}
                ${variantClass.thumb}
                absolute top-0.5 left-0.5 rounded-full shadow-sm transition-transform duration-200 ease-in-out
              `}
              animate={{
                x: checked ? 0 : 0,
                scale: checked ? 1 : 0.8,
              }}
              transition={{
                type: 'spring',
                stiffness: 500,
                damping: 30,
              }}
            />
          </label>
        </div>
        {(label || description) && (
          <div className="flex flex-col">
            {label && (
              <label
                htmlFor={switchId}
                className={`text-sm font-medium ${
                  disabled ? 'text-gray-400' : 'text-gray-700'
                }`}
              >
                {label}
              </label>
            )}
            {description && (
              <span
                className={`text-xs ${
                  disabled ? 'text-gray-400' : 'text-gray-500'
                }`}
              >
                {description}
              </span>
            )}
          </div>
        )}
      </div>
    );
  }
);

Switch.displayName = 'Switch';

export default Switch;
