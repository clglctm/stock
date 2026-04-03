import React, { useState, useCallback, useMemo, useEffect } from 'react';
import DOMPurify from 'dompurify';
import { SortResult, SortType } from '../services/sortResultsService';

interface SortTableProps {
  data: SortResult[];
  sortType: SortType;
  onStockSelect: (stock: SortResult) => void;
  onStockDoubleClick?: (stock: SortResult) => void;
  searchQuery?: string;
}

type SortField =
  | 'sequence_number'
  | 'stock_code'
  | 'stock_name'
  | 'value'
  | 'roc_value'
  | 'roe_value'
  | 'magic_score';
type SortDirection = 'asc' | 'desc';
type AlignType = 'left' | 'center' | 'right';

const SortTable: React.FC<SortTableProps> = ({
  data,
  sortType,
  onStockSelect,
  onStockDoubleClick,
  searchQuery = '',
}) => {
  const [sortField, setSortField] = useState<SortField>('sequence_number');
  const [sortDirection, setSortDirection] = useState<SortDirection>('asc');
  const [selectedStock, setSelectedStock] = useState<string | null>(null);
  const [isMobile, setIsMobile] = useState(false);

  // 检测屏幕尺寸
  useEffect(() => {
    const checkScreenSize = () => {
      setIsMobile(window.innerWidth < 768);
    };

    checkScreenSize();
  }, []);

  // 监听窗口大小变化
  useEffect(() => {
    const handleResize = () => {
      setIsMobile(window.innerWidth < 768);
    };

    window.addEventListener('resize', handleResize);
    handleResize(); // 初始化

    return () => {
      window.removeEventListener('resize', handleResize);
    };
  }, []);

  // 处理排序
  const handleSort = useCallback(
    (field: SortField) => {
      if (sortField === field) {
        setSortDirection(sortDirection === 'asc' ? 'desc' : 'asc');
      } else {
        setSortField(field);
        setSortDirection('asc');
      }
    },
    [sortField, sortDirection]
  );

  // 处理股票选择
  const handleStockClick = useCallback(
    (stock: SortResult) => {
      setSelectedStock(stock.stock_code);
      onStockSelect(stock);
    },
    [onStockSelect]
  );

  // 处理股票双击
  const handleStockDoubleClick = useCallback(
    (stock: SortResult) => {
      if (onStockDoubleClick) {
        onStockDoubleClick(stock);
      }
    },
    [onStockDoubleClick]
  );

  // 排序数据
  const sortedData = useMemo(() => {
    return [...data].sort((a, b) => {
      let aValue: any;
      let bValue: any;

      switch (sortField) {
        case 'sequence_number':
          aValue = a.sequence_number || 0;
          bValue = b.sequence_number || 0;
          break;
        case 'stock_code':
          aValue = a.stock_code || '';
          bValue = b.stock_code || '';
          break;
        case 'stock_name':
          aValue = a.stock_name || '';
          bValue = b.stock_name || '';
          break;
        case 'value':
          aValue = a.value || 0;
          bValue = b.value || 0;
          break;
        case 'roc_value':
          aValue = a.roc_value || 0;
          bValue = b.roc_value || 0;
          break;
        case 'roe_value':
          aValue = a.roe_value || 0;
          bValue = b.roe_value || 0;
          break;
        case 'magic_score':
          aValue = a.magic_score || 0;
          bValue = b.magic_score || 0;
          break;
        default:
          return 0;
      }

      if (typeof aValue === 'string' && typeof bValue === 'string') {
        return sortDirection === 'asc'
          ? aValue.localeCompare(bValue)
          : bValue.localeCompare(aValue);
      }

      if (sortDirection === 'asc') {
        return aValue - bValue;
      } else {
        return bValue - aValue;
      }
    });
  }, [data, sortField, sortDirection]);

  // 获取列配置
  const getColumns = () => {
    const baseColumns = [
      {
        key: 'sequence_number' as SortField,
        label: '排名',
        width: '45px',
        align: 'center' as AlignType,
        sortable: true,
      },
      {
        key: 'stock_code' as SortField,
        label: '股票代码',
        width: '70px',
        align: 'left' as AlignType,
        sortable: true,
      },
      {
        key: 'stock_name' as SortField,
        label: '股票名称',
        width: '120px',
        align: 'left' as AlignType,
        sortable: true,
      },
    ];

    // 根据排序类型添加不同的值列
    switch (sortType) {
      case 'magicSort':
        baseColumns.push({
          key: 'magic_score' as SortField,
          label: '神奇得分',
          width: '70px',
          align: 'right' as AlignType,
          sortable: true,
        });
        break;
      case 'roc':
        baseColumns.push({
          key: 'roc_value' as SortField,
          label: 'ROC值 (%)',
          width: '70px',
          align: 'right' as AlignType,
          sortable: true,
        });
        break;
      case 'roe':
        baseColumns.push({
          key: 'roe_value' as SortField,
          label: 'ROE值 (%)',
          width: '70px',
          align: 'right' as AlignType,
          sortable: true,
        });
        break;
    }

    return baseColumns;
  };

  const columns = getColumns();

  // 格式化值显示
  const formatValue = (value: any, field: SortField) => {
    if (value === null || value === undefined) return '-';

    switch (field) {
      case 'roc_value':
      case 'roe_value':
        return `${Number(value).toFixed(2)}%`;
      case 'magic_score':
        return Number(value).toFixed(0);
      case 'value':
        return Number(value).toFixed(2);
      default:
        return value;
    }
  };

  // 智能文本截断
  const truncateText = (text: string, maxLength: number = 8) => {
    if (!text || text.length <= maxLength) return text;
    return text.substring(0, maxLength) + '...';
  };

  // 显示完整文本，不进行截断
  const displayFullText = (text: string) => {
    return text || '';
  };

  // 移动端记录卡片组件
  const MobileRecordCard: React.FC<{ item: SortResult; index: number }> = ({
    item,
    index,
  }) => {
    const getValueLabel = () => {
      switch (sortType) {
        case 'magicSort':
          return '神奇得分';
        case 'roc':
          return 'ROC值';
        case 'roe':
          return 'ROE值';
        default:
          return '数值';
      }
    };

    const getValue = () => {
      switch (sortType) {
        case 'magicSort':
          return item.magic_score;
        case 'roc':
          return item.roc_value;
        case 'roe':
          return item.roe_value;
        default:
          return item.value;
      }
    };

    const formatMobileValue = (value: any) => {
      if (value === null || value === undefined) return '-';
      if (sortType === 'roc' || sortType === 'roe') {
        return `${Number(value).toFixed(2)}%`;
      }
      return Number(value).toFixed(0);
    };

    return (
      <div
        className={`mobile-record-card ${selectedStock === item.stock_code ? 'selected' : ''}`}
        onClick={() => handleStockClick(item)}
      >
        <div className='mobile-record-header'>
          <div className='mobile-rank'>
            #{item.sequence_number || index + 1}
          </div>
          <div className='mobile-stock-info'>
            <div className='mobile-stock-code'>{item.stock_code}</div>
            <div className='mobile-stock-name'>{item.stock_name}</div>
          </div>
        </div>
        <div className='mobile-record-value'>
          <span className='mobile-value-label'>{getValueLabel()}:</span>
          <span className='mobile-value'>{formatMobileValue(getValue())}</span>
        </div>
      </div>
    );
  };

  // 高亮搜索关键词（先净化文本以防止XSS）
  const highlightSearch = (text: string, query: string) => {
    if (!query.trim()) return text;

    // 先净化文本，防止XSS攻击
    const sanitizedText = DOMPurify.sanitize(text, {
      ALLOWED_TAGS: [], // 高亮前不允许任何标签
      ALLOWED_ATTR: [],
      ALLOW_DATA_ATTR: false,
    });

    const regex = new RegExp(`(${query})`, 'gi');
    const highlighted = sanitizedText.replace(regex, '<mark>$1</mark>');

    // 高亮后再次净化，只允许 mark 标签
    return DOMPurify.sanitize(highlighted, {
      ALLOWED_TAGS: ['mark'],
      ALLOWED_ATTR: [],
      ALLOW_DATA_ATTR: false,
    });
  };

  // 移动端布局
  if (isMobile) {
    return (
      <div className='mobile-table-container'>
        <div className='mobile-table-header'>
          <h4 className='mobile-table-title'>
            {sortType === 'magicSort'
              ? '神奇排序'
              : sortType === 'roc'
                ? 'ROC排序'
                : 'ROE排序'}
          </h4>
        </div>
        <div className='mobile-records-list'>
          {sortedData.map((item, index) => (
            <MobileRecordCard
              key={`${item.stock_code}-${index}`}
              item={item}
              index={index}
            />
          ))}
        </div>
      </div>
    );
  }

  // 桌面端布局
  return (
    <div className='sort-table-container'>
      <table className='sort-table'>
        <thead className='table-header'>
          <tr>
            {columns.map(column => (
              <th
                key={column.key}
                style={{ width: column.width, textAlign: column.align }}
                className={column.sortable ? 'sortable' : ''}
                onClick={() => column.sortable && handleSort(column.key)}
              >
                <div className='th-content'>
                  <span>{column.label}</span>
                  {column.sortable && (
                    <span className='sort-indicator'>
                      {sortField === column.key
                        ? sortDirection === 'asc'
                          ? '↑'
                          : '↓'
                        : '↕'}
                    </span>
                  )}
                </div>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {sortedData.map((item, index) => (
            <tr
              key={`${item.stock_code}-${index}`}
              className={`table-row ${selectedStock === item.stock_code ? 'selected' : ''}`}
              onClick={() => handleStockClick(item)}
              onDoubleClick={() => handleStockDoubleClick(item)}
              style={{
                cursor: 'pointer',
                transition: 'background-color 0.2s ease',
                userSelect: 'none',
              }}
              onMouseEnter={e => {
                e.currentTarget.style.backgroundColor =
                  'rgba(255, 255, 255, 0.05)';
              }}
              onMouseLeave={e => {
                e.currentTarget.style.backgroundColor = 'transparent';
              }}
            >
              {columns.map(column => {
                const cellValue = item[column.key];
                let displayValue;
                if (column.key === 'stock_name') {
                  displayValue = truncateText(String(cellValue || ''), 6);
                } else if (column.key === 'stock_code') {
                  displayValue = displayFullText(String(cellValue || ''));
                } else {
                  displayValue = formatValue(cellValue, column.key);
                }

                return (
                  <td
                    key={column.key}
                    className={`table-cell ${column.key === 'stock_code' ? 'stock-code-cell' : ''} ${column.key === 'stock_name' ? 'stock-name-cell' : ''} ${column.key.includes('value') || column.key === 'magic_score' ? 'value-cell' : ''} ${column.key === 'sequence_number' ? 'rank-cell' : ''}`}
                    style={{ width: column.width, textAlign: column.align }}
                    title={
                      column.key === 'stock_name'
                        ? String(cellValue || '')
                        : undefined
                    }
                  >
                    {column.key === 'stock_name' && searchQuery ? (
                      <span
                        dangerouslySetInnerHTML={{
                          __html: highlightSearch(
                            truncateText(String(item.stock_name || ''), 6),
                            searchQuery
                          ),
                        }}
                        title={String(item.stock_name || '')}
                      />
                    ) : column.key === 'stock_code' && searchQuery ? (
                      <span
                        dangerouslySetInnerHTML={{
                          __html: highlightSearch(
                            displayFullText(String(item.stock_code || '')),
                            searchQuery
                          ),
                        }}
                      />
                    ) : (
                      displayValue
                    )}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};

export default SortTable;
