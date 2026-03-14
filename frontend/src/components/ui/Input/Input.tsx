import React, { forwardRef, useState, useId } from 'react';
import { motion, AnimatePresence } from 'framer-motion';

// Input类型
export type InputType = 'text' | 'search' | 'number' | 'password' | 'email' | 'tel';
// Input状态
export type InputState = 'default' | 'focus' | 'error' | 'success' | 'disabled';
// Input尺寸
export type InputSize = 'sm' | 'md' | 'lg';

// Input Props接口
export interface InputProps extends Omit<React.InputHTMLAttributes<HTMLInputElement>, 'size'> {
  label?: string;
  helperText?: string;
  errorMessage?: string;
  successMessage?: string;
  leftIcon?: React.ReactNode;
  rightIcon?: React.ReactNode;
  size?: InputSize;
  state?: InputState;
  loading?: boolean;
  clearable?: boolean;
  onClear?: () => void;
}

// 尺寸样式
const sizeStyles = {
  sm: {
    input: 'h-8 px-3 text-sm',
    label: 'text-sm',
    helper: 'text-xs',
    icon: 'w-4 h-4',
  },
  md: {
    input: 'h-10 px-4 text-base',
    label: 'text-sm',
    helper: 'text-sm',
    icon: 'w-5 h-5',
  },
  lg: {
    input: 'h-12 px-5 text-lg',
    label: 'text-base',
    helper: 'text-base',
    icon: 'w-6 h-6',
  },
};

// 状态样式
const stateStyles = {
  default: {
    input: 'border-gray-300 focus:border-blue-500 focus:ring-blue-500',
    label: 'text-gray-700',
    helper: 'text-gray-500',
  },
  focus: {
    input: 'border-blue-500 ring-2 ring-blue-500/20',
    label: 'text-blue-600',
    helper: 'text-blue-600',
  },
  error: {
    input: 'border-red-500 focus:border-red-500 focus:ring-red-500',
    label: 'text-red-600',
    helper: 'text-red-600',
  },
  success: {
    input: 'border-green-500 focus:border-green-500 focus:ring-green-500',
    label: 'text-green-600',
    helper: 'text-green-600',
  },
  disabled: {
    input: 'bg-gray-100 border-gray-300 text-gray-500 cursor-not-allowed',
    label: 'text-gray-400',
    helper: 'text-gray-400',
  },
};

// 清除按钮组件
const ClearButton: React.FC<{ onClear: () => void; size: InputSize }> = ({ onClear, size }) => {
  const iconSize = sizeStyles[size].icon;
  
  return (
    <motion.button
      type="button"
      onClick={onClear}
      className="text-gray-400 hover:text-gray-600 transition-colors duration-200"
      whileHover={{ scale: 1.1 }}
      whileTap={{ scale: 0.9 }}
    >
      <svg className={iconSize} fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
      </svg>
    </motion.button>
  );
};

// 加载指示器
const LoadingSpinner: React.FC<{ size: InputSize }> = ({ size }) => {
  const iconSize = sizeStyles[size].icon;
  
  return (
    <motion.div
      className={`${iconSize} border-2 border-gray-300 border-t-blue-500 rounded-full`}
      animate={{ rotate: 360 }}
      transition={{ duration: 1, repeat: Infinity, ease: 'linear' }}
    />
  );
};

// Input组件
export const Input = forwardRef<HTMLInputElement, InputProps>((
  {
    label,
    helperText,
    errorMessage,
    successMessage,
    leftIcon,
    rightIcon,
    size = 'md',
    state = 'default',
    loading = false,
    clearable = false,
    onClear,
    disabled = false,
    className = '',
    id,
    ...props
  },
  ref,
) => {
  const [isFocused, setIsFocused] = useState(false);
  const [showClearButton, setShowClearButton] = useState(false);
  const inputId = useId();
  const finalId = id || inputId;
  
  const sizeStyle = sizeStyles[size];
  const currentState = disabled ? 'disabled' : (errorMessage ? 'error' : (successMessage ? 'success' : (isFocused ? 'focus' : state)));
  const stateStyle = stateStyles[currentState];
  
  const handleFocus = (e: React.FocusEvent<HTMLInputElement>) => {
    setIsFocused(true);
    props.onFocus?.(e);
  };
  
  const handleBlur = (e: React.FocusEvent<HTMLInputElement>) => {
    setIsFocused(false);
    props.onBlur?.(e);
  };
  
  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setShowClearButton(e.target.value.length > 0);
    props.onChange?.(e);
  };
  
  const handleClear = () => {
    setShowClearButton(false);
    onClear?.();
  };
  
  const inputClasses = `
    w-full border rounded-lg transition-all duration-200 focus:outline-none
    ${sizeStyle.input}
    ${stateStyle.input}
    ${leftIcon ? 'pl-10' : ''}
    ${(rightIcon || loading || (clearable && showClearButton)) ? 'pr-10' : ''}
    ${className}
  `.replace(/\s+/g, ' ').trim();

  return (
    <div className="w-full">
      {label && (
        <label htmlFor={finalId} className={`block font-medium mb-1 ${sizeStyle.label} ${stateStyle.label}`}>
          {label}
        </label>
      )}
      
      <div className="relative">
        {leftIcon && (
          <div className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400">
            <div className={sizeStyle.icon}>
              {leftIcon}
            </div>
          </div>
        )}
        
        <input
          ref={ref}
          id={finalId}
          className={inputClasses}
          disabled={disabled || loading}
          onFocus={handleFocus}
          onBlur={handleBlur}
          onChange={handleChange}
          {...props}
        />
        
        {(rightIcon || loading || (clearable && showClearButton)) && (
          <div className="absolute right-3 top-1/2 transform -translate-y-1/2 flex items-center gap-2">
            {loading && <LoadingSpinner size={size} />}
            {clearable && showClearButton && !loading && (
              <ClearButton onClear={handleClear} size={size} />
            )}
            {rightIcon && !loading && (
              <div className={sizeStyle.icon}>
                {rightIcon}
              </div>
            )}
          </div>
        )}
      </div>
      
      <AnimatePresence>
        {(errorMessage || successMessage || helperText) && (
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            transition={{ duration: 0.2 }}
            className={`mt-1 ${sizeStyle.helper}`}
          >
            {errorMessage && (
              <span className="text-red-600">{errorMessage}</span>
            )}
            {successMessage && !errorMessage && (
              <span className="text-green-600">{successMessage}</span>
            )}
            {helperText && !errorMessage && !successMessage && (
              <span className="text-gray-500">{helperText}</span>
            )}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
});

Input.displayName = 'Input';

export default Input;