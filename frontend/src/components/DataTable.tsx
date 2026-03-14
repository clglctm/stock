import React from 'react';

interface Column {
  key: string;
  label: string;
  render?: (value: any, row: any) => React.ReactNode;
}

interface DataTableProps {
  data: any[];
  columns: Column[];
  loading?: boolean;
  emptyMessage?: string;
}

const DataTable: React.FC<DataTableProps> = ({ 
  data, 
  columns, 
  loading = false, 
  emptyMessage = '暂无数据',
}) => {
  if (loading) {
    return (
      <div className="data-table-loading">
        <div className="spinner" />
        <p>正在加载数据...</p>
      </div>
    );
  }

  if (!data || data.length === 0) {
    return (
      <div className="data-table-empty">
        <div className="empty-icon">📊</div>
        <div className="empty-text">{emptyMessage}</div>
      </div>
    );
  }

  return (
    <div className="data-table-container">
      <table className="data-table">
        <thead>
          <tr>
            {columns.map((column) => (
              <th key={column.key}>
                {column.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {data.map((row, index) => (
            <tr key={index} className="data-row">
              {columns.map((column) => (
                <td key={column.key}>
                  {column.render 
                    ? column.render(row[column.key], row)
                    : row[column.key]
                  }
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      
      <div className="table-footer">
        <div className="table-info">
          共 {data.length} 条记录
        </div>
      </div>
    </div>
  );
};

export default DataTable;
