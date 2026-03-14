import React, { forwardRef, useState, useRef, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { ChevronDown, Check } from 'lucide-react';

// Select选项类型
export interface SelectOption {
  value: string;
  label: string;
  disabled?: boolean;
}

// Select尺寸类型
export type SelectSize = 'sm' | 'md' | 'lg';

// Select Props接口
export interface SelectProps {
  size?: SelectSize;
  value?: string;
  options: SelectOption[];
  placeholder?: string;
  label?: string;
  description?: string;
  error?: string;
  disabled?: boolean;
  onChange?: (value: string) => void;
  className?: string;
}

// 尺寸样式映射
const sizeStyles = {
  sm: {
    trigger: 'px-3 py-2 text-sm h-8',
    option: 'px-3 py-2 text-sm',
    label: 'text-sm',
    description: 'text-xs',
  },
  md: {
    trigger: 'px-4 py-2 text-base h-10',
    option: 'px-4 py-2 text-base',
    label: 'text-base',
    description: 'text-sm',
  },
  lg: {
    trigger: 'px-5 py-3 text-lg h-12',
    option: 'px-5 py-3 text-lg',
    label: 'text-lg',
    description: 'text-base',
  },
};

// Select组件
export const Select = forwardRef<HTMLDivElement, SelectProps>((
  {
    size = 'md',
    value,
    options = [],
    placeholder = '请选择...',
    label,
    description,
    error,
    disabled = false,
    onChange,
    className = '',
  },
  ref,
) => {
  const [isOpen, setIsOpen] = useState(false);
  const [selectedOption, setSelectedOption] = useState<SelectOption | null>(null);
  const selectRef = useRef<HTMLDivElement>(null);
  
  const sizeClasses = sizeStyles[size];
  
  // 根据value找到对应的选项
  useEffect(() => {
    const option = options.find(opt => opt.value === value);
    setSelectedOption(option || null);
  }, [value, options]);
  
  // 点击外部关闭下拉框
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (selectRef.current && !selectRef.current.contains(event.target as Node)) {
        setIsOpen(false);
      }
    };
    
    if (isOpen) {
      document.addEventListener('mousedown', handleClickOutside);
    }
    
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, [isOpen]);
  
  const handleOptionClick = (option: SelectOption) => {
    if (option.disabled) return;
    
    setSelectedOption(option);
    setIsOpen(false);
    
    if (onChange) {
      onChange(option.value);
    }
  };
  
  const handleKeyDown = (event: React.KeyboardEvent) => {
    if (disabled) return;
    
    switch (event.key) {
      case 'Enter':
      case ' ':
        event.preventDefault();
        setIsOpen(!isOpen);
        break;
      case 'Escape':
        setIsOpen(false);
        break;
      case 'ArrowDown':
        event.preventDefault();
        if (!isOpen) {
          setIsOpen(true);
        }
        break;
      case 'ArrowUp':
        event.preventDefault();
        if (!isOpen) {
          setIsOpen(true);
        }
        break;
    }
  };
  
  // 构建样式类
  const baseStyles = 'relative w-full border rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500/50 focus:ring-offset-2 transition-all duration-200';
  const stateStyles = error
    ? 'border-red-300 bg-red-50'
    : 'border-gray-300 bg-white hover:border-gray-400';
  const disabledStyles = disabled
    ? 'opacity-50 cursor-not-allowed bg-gray-100'
    : 'cursor-pointer';
  
  const triggerClasses = `
    ${baseStyles}
    ${sizeClasses.trigger}
    ${stateStyles}
    ${disabledStyles}
    flex items-center justify-between
  `.replace(/\s+/g, ' ').trim();

  return (
    <div ref={ref} className={`relative ${className}`}>
      {label && (
        <label className={`${sizeClasses.label} font-medium text-gray-900 block mb-2`}>
          {label}
        </label>
      )}
      
      <div ref={selectRef} className="relative">
        <motion.div
          className={triggerClasses}
          onClick={() => !disabled && setIsOpen(!isOpen)}
          onKeyDown={handleKeyDown}
          tabIndex={disabled ? -1 : 0}
          role="combobox"
          aria-expanded={isOpen}
          aria-haspopup="listbox"
          whileHover={!disabled ? { scale: 1.01 } : {}}
          whileTap={!disabled ? { scale: 0.99 } : {}}
          transition={{ duration: 0.1 }}
        >
          <span className="flex-1 text-left truncate">
            {selectedOption ? selectedOption.label : placeholder}
          </span>
          
          <motion.div
            animate={{ rotate: isOpen ? 180 : 0 }}
            transition={{ duration: 0.2 }}
          >
            <ChevronDown className="w-4 h-4 text-gray-500 flex-shrink-0" />
          </motion.div>
        </motion.div>
        
        <AnimatePresence>
          {isOpen && (
            <motion.div
              initial={{ opacity: 0, y: -10, scale: 0.95 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, y: -10, scale: 0.95 }}
              transition={{ duration: 0.15 }}
              className="absolute z-50 w-full mt-1 bg-white border border-gray-200 rounded-lg shadow-lg max-h-60 overflow-y-auto"
              role="listbox"
            >
              {options.map((option) => (
                <motion.div
                  key={option.value}
                  className={`
                    ${sizeClasses.option}
                    flex items-center justify-between
                    ${option.disabled 
                      ? 'opacity-50 cursor-not-allowed' 
                      : 'cursor-pointer hover:bg-gray-50'
                    }
                    ${selectedOption?.value === option.value ? 'bg-blue-50 text-blue-600' : 'text-gray-900'}
                  `}
                  onClick={() => handleOptionClick(option)}
                  whileHover={!option.disabled ? { backgroundColor: '#f9fafb' } : {}}
                  transition={{ duration: 0.1 }}
                >
                  <span className="flex-1 truncate">{option.label}</span>
                  {selectedOption?.value === option.value && (
                    <Check className="w-4 h-4 text-blue-600 flex-shrink-0" />
                  )}
                </motion.div>
              ))}
            </motion.div>
          )}
        </AnimatePresence>
      </div>
      
      {description && !error && (
        <p className={`${sizeClasses.description} text-gray-600 mt-2`}>
          {description}
        </p>
      )}
      
      {error && (
        <p className={`${sizeClasses.description} text-red-600 mt-2`}>
          {error}
        </p>
      )}
    </div>
  );
});

Select.displayName = 'Select';

export default Select;
