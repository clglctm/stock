import React, { forwardRef } from 'react';
import { motion } from 'framer-motion';
import { Check } from 'lucide-react';

// Checkbox尺寸类型
export type CheckboxSize = 'sm' | 'md' | 'lg';

// Checkbox Props接口
export interface CheckboxProps {
  size?: CheckboxSize;
  label?: string;
  description?: string;
  error?: string;
  indeterminate?: boolean;
  checked?: boolean;
  disabled?: boolean;
  onChange?: (checked: boolean) => void;
  className?: string;
  id?: string;
}

// 尺寸样式映射
const sizeStyles = {
  sm: {
    checkbox: 'w-4 h-4',
    icon: 'w-3 h-3',
    label: 'text-sm',
    description: 'text-xs',
  },
  md: {
    checkbox: 'w-5 h-5',
    icon: 'w-4 h-4',
    label: 'text-base',
    description: 'text-sm',
  },
  lg: {
    checkbox: 'w-6 h-6',
    icon: 'w-5 h-5',
    label: 'text-lg',
    description: 'text-base',
  },
};

// Checkbox组件
export const Checkbox = forwardRef<HTMLInputElement, CheckboxProps>((
  {
    size = 'md',
    label,
    description,
    error,
    indeterminate = false,
    checked = false,
    disabled = false,
    onChange,
    className = '',
    id,
  },
  ref,
) => {
  const sizeClasses = sizeStyles[size];
  const checkboxId = id || `checkbox-${Math.random().toString(36).substr(2, 9)}`;
  
  // 构建样式类
  const baseStyles = 'relative inline-flex items-center justify-center border-2 rounded transition-all duration-200 focus:outline-none focus:ring-2 focus:ring-blue-500/50 focus:ring-offset-2';
  const stateStyles = checked || indeterminate
    ? 'bg-blue-500 border-blue-500 text-white'
    : 'bg-white border-gray-300 hover:border-gray-400';
  const disabledStyles = disabled
    ? 'opacity-50 cursor-not-allowed'
    : 'cursor-pointer';
  
  const checkboxClasses = `
    ${baseStyles}
    ${sizeClasses.checkbox}
    ${stateStyles}
    ${disabledStyles}
    ${className}
  `.replace(/\s+/g, ' ').trim();

  const handleChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    if (onChange) {
      onChange(event.target.checked);
    }
  };

  return (
    <div className="flex items-start space-x-3">
      <div className="relative">
        <input
          ref={ref}
          type="checkbox"
          id={checkboxId}
          checked={checked}
          disabled={disabled}
          onChange={handleChange}
          className="sr-only"
        />
        
        <motion.label
          htmlFor={checkboxId}
          className={checkboxClasses}
          whileHover={!disabled ? { scale: 1.05 } : {}}
          whileTap={!disabled ? { scale: 0.95 } : {}}
          transition={{ duration: 0.1 }}
        >
          {(checked || indeterminate) && (
            <motion.div
              initial={{ scale: 0, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0, opacity: 0 }}
              transition={{ duration: 0.15 }}
            >
              <Check className={sizeClasses.icon} />
            </motion.div>
          )}
        </motion.label>
      </div>
      
      {(label || description || error) && (
        <div className="flex-1 min-w-0">
          {label && (
            <label
              htmlFor={checkboxId}
              className={`${sizeClasses.label} font-medium text-gray-900 cursor-pointer`}
            >
              {label}
            </label>
          )}
          
          {description && (
            <p className={`${sizeClasses.description} text-gray-600 mt-1`}>
              {description}
            </p>
          )}
          
          {error && (
            <p className={`${sizeClasses.description} text-red-600 mt-1`}>
              {error}
            </p>
          )}
        </div>
      )}
    </div>
  );
});

Checkbox.displayName = 'Checkbox';

export default Checkbox;
