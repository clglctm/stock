import React, { forwardRef } from 'react';

export type LabelSize = 'sm' | 'md' | 'lg';
export type LabelVariant = 'default' | 'required' | 'optional';

export interface LabelProps extends React.LabelHTMLAttributes<HTMLLabelElement> {
  size?: LabelSize;
  variant?: LabelVariant;
  children: React.ReactNode;
}

const sizeStyles = {
  sm: 'text-xs',
  md: 'text-sm',
  lg: 'text-base',
};

const variantStyles = {
  default: 'text-gray-700',
  required: 'text-gray-700 after:content-["*"] after:text-red-500 after:ml-1',
  optional: 'text-gray-500 after:content-["(可选)"] after:ml-1',
};

export const Label = forwardRef<HTMLLabelElement, LabelProps>(
  ({ size = 'md', variant = 'default', className = '', children, ...props }, ref) => {
    const sizeClass = sizeStyles[size];
    const variantClass = variantStyles[variant];

    return (
      <label
        ref={ref}
        className={`font-medium ${sizeClass} ${variantClass} ${className}`}
        {...props}
      >
        {children}
      </label>
    );
  }
);

Label.displayName = 'Label';

export default Label;
