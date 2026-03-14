import React, { forwardRef } from 'react';

export type SeparatorOrientation = 'horizontal' | 'vertical';
export type SeparatorVariant = 'default' | 'dashed' | 'dotted';

export interface SeparatorProps extends React.HTMLAttributes<HTMLDivElement> {
  orientation?: SeparatorOrientation;
  variant?: SeparatorVariant;
  className?: string;
}

const orientationStyles = {
  horizontal: 'w-full h-px',
  vertical: 'h-full w-px',
};

const variantStyles = {
  default: 'bg-gray-200',
  dashed: 'bg-transparent border-t border-dashed border-gray-300',
  dotted: 'bg-transparent border-t border-dotted border-gray-300',
};

export const Separator = forwardRef<HTMLDivElement, SeparatorProps>(
  ({
    orientation = 'horizontal',
    variant = 'default',
    className = '',
    ...props
  }, ref) => {
    const orientationClass = orientationStyles[orientation];
    const variantClass = variantStyles[variant];

    return (
      <div
        ref={ref}
        className={`
          ${orientationClass}
          ${variantClass}
          ${className}
        `}
        {...props}
      />
    );
  }
);

Separator.displayName = 'Separator';

export default Separator;
