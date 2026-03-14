import React, { forwardRef } from 'react';

export type TableVariant = 'default' | 'striped' | 'bordered';
export type TableSize = 'sm' | 'md' | 'lg';

export interface TableProps extends React.TableHTMLAttributes<HTMLTableElement> {
  variant?: TableVariant;
  size?: TableSize;
  children: React.ReactNode;
}

export interface TableHeaderProps extends React.HTMLAttributes<HTMLTableSectionElement> {
  children: React.ReactNode;
}

export interface TableBodyProps extends React.HTMLAttributes<HTMLTableSectionElement> {
  children: React.ReactNode;
}

export interface TableRowProps extends React.HTMLAttributes<HTMLTableRowElement> {
  children: React.ReactNode;
}

export interface TableHeadProps extends React.ThHTMLAttributes<HTMLTableHeaderCellElement> {
  children: React.ReactNode;
}

export interface TableCellProps extends React.TdHTMLAttributes<HTMLTableDataCellElement> {
  children: React.ReactNode;
}

const variantStyles = {
  default: 'bg-white',
  striped: 'bg-white [&_tbody_tr:nth-child(odd)]:bg-gray-50',
  bordered: 'bg-white border border-gray-200',
};

const sizeStyles = {
  sm: {
    table: 'text-sm',
    cell: 'px-3 py-2',
  },
  md: {
    table: 'text-sm',
    cell: 'px-4 py-3',
  },
  lg: {
    table: 'text-base',
    cell: 'px-6 py-4',
  },
};

export const Table = forwardRef<HTMLTableElement, TableProps>(
  ({ variant = 'default', size = 'md', className = '', children, ...props }, ref) => {
    const variantClass = variantStyles[variant];
    const sizeClass = sizeStyles[size].table;

    return (
      <div className="overflow-x-auto">
        <table
          ref={ref}
          className={`
            min-w-full divide-y divide-gray-200
            ${variantClass}
            ${sizeClass}
            ${className}
          `}
          {...props}
        >
          {children}
        </table>
      </div>
    );
  }
);

export const TableHeader = forwardRef<HTMLTableSectionElement, TableHeaderProps>(
  ({ className = '', children, ...props }, ref) => {
    return (
      <thead
        ref={ref}
        className={`bg-gray-50 ${className}`}
        {...props}
      >
        {children}
      </thead>
    );
  }
);

export const TableBody = forwardRef<HTMLTableSectionElement, TableBodyProps>(
  ({ className = '', children, ...props }, ref) => {
    return (
      <tbody
        ref={ref}
        className={`bg-white divide-y divide-gray-200 ${className}`}
        {...props}
      >
        {children}
      </tbody>
    );
  }
);

export const TableRow = forwardRef<HTMLTableRowElement, TableRowProps>(
  ({ className = '', children, ...props }, ref) => {
    return (
      <tr
        ref={ref}
        className={`hover:bg-gray-50 ${className}`}
        {...props}
      >
        {children}
      </tr>
    );
  }
);

export const TableHead = forwardRef<HTMLTableHeaderCellElement, TableHeadProps>(
  ({ className = '', children, ...props }, ref) => {
    return (
      <th
        ref={ref}
        className={`
          px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider
          ${className}
        `}
        {...props}
      >
        {children}
      </th>
    );
  }
);

export const TableCell = forwardRef<HTMLTableDataCellElement, TableCellProps>(
  ({ className = '', children, ...props }, ref) => {
    return (
      <td
        ref={ref}
        className={`
          px-4 py-3 whitespace-nowrap text-sm text-gray-900
          ${className}
        `}
        {...props}
      >
        {children}
      </td>
    );
  }
);

// 设置displayName
Table.displayName = 'Table';
TableHeader.displayName = 'TableHeader';
TableBody.displayName = 'TableBody';
TableRow.displayName = 'TableRow';
TableHead.displayName = 'TableHead';
TableCell.displayName = 'TableCell';

export default Table;
