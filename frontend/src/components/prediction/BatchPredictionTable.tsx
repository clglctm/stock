/**
 * 批量预测结果表格组件
 * =======================
 * 
 * 显示Magic_sort批量预测结果的表格
 * 支持排序、筛选和导出功能
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-10-09
 */

import React, { useState, useMemo } from 'react';
import { BatchPredictionResult } from '../../types/knnPrediction';
import { formatPrice, formatPercent, formatConfidence } from '../../utils/helpers';
import ConfidenceDisplay, { getConfidenceColor } from './ConfidenceDisplay';
import './BatchPredictionTable.css';

// 日期格式化函数
const formatDate = (dateStr?: string): string => {
  if (!dateStr) return '--';
  try {
    const date = new Date(dateStr);
    return date.toISOString().split('T')[0]; // YYYY-MM-DD
  } catch {
    return '--';
  }
};

interface BatchPredictionTableProps {
  results: BatchPredictionResult[];
  isLoading: boolean;
  onSort?: (field: string, direction: 'asc' | 'desc') => void;
  onExport?: () => void;
  onRetryFailed?: () => void;
  // 分页相关属性
  currentPage?: number;
  totalPages?: number;
  totalCount?: number;
  pageSize?: number;
  onPageChange?: (page: number) => void;
  // KNN-UI-001: 优化模式
  optimizationEnabled?: boolean;
}

type SortField = 'stock_code' | 'stock_name' | 'current_price' | 'change_percent_1day' | 'change_percent_2day' | 'change_percent_3day' | 'confidence_3day' | 'recommendation';
type SortDirection = 'asc' | 'desc';

const BatchPredictionTable: React.FC<BatchPredictionTableProps> = ({
  results,
  isLoading,
  onRetryFailed,
  currentPage = 1,
  totalPages = 1,
  totalCount = 0,
  pageSize = 50,
  onPageChange,
  optimizationEnabled = false
}) => {
  const [sortField, setSortField] = useState<SortField>('confidence_3day');
  const [sortDirection, setSortDirection] = useState<SortDirection>('asc');

  // 处理排序
  const handleSort = (field: SortField) => {
    if (sortField === field) {
      setSortDirection(sortDirection === 'asc' ? 'desc' : 'asc');
    } else {
      setSortField(field);
      setSortDirection('asc');
    }
  };

  // 过滤和排序数据（移除筛选，只保留排序）
  const processedResults = useMemo(() => {
    let filtered = [...results];

    // 应用排序
    filtered.sort((a, b) => {
      // 失败的项目排到最后
      if (a.status === 'failed' && b.status === 'success') return 1;
      if (a.status === 'success' && b.status === 'failed') return -1;
      
      let aVal: any = a[sortField];
      let bVal: any = b[sortField];

      if (typeof aVal === 'string') {
        return sortDirection === 'asc' 
          ? aVal.localeCompare(bVal) 
          : bVal.localeCompare(aVal);
      } else {
        return sortDirection === 'asc' 
          ? aVal - bVal 
          : bVal - aVal;
      }
    });

    return filtered;
  }, [results, sortField, sortDirection]);

  // 获取排序图标
  const getSortIcon = (field: SortField) => {
    if (sortField !== field) return '⇅';
    return sortDirection === 'asc' ? '↑' : '↓';
  };

  if (isLoading && results.length === 0) {
    return (
      <div className="batch-table-loading">
        <div className="loading-spinner" />
        <p>正在加载数据...</p>
      </div>
    );
  }

  if (results.length === 0) {
    return (
      <div className="batch-table-empty">
        <p>暂无预测结果</p>
        <p className="empty-hint">点击&quot;批量预测Magic排序股票&quot;按钮开始预测</p>
      </div>
    );
  }

  return (
    <div className="batch-prediction-table-container">
      {/* 分页组件 */}
      {totalCount > pageSize && (
        <div className="pagination-container">
          <div className="pagination-info">
            显示第 {(currentPage - 1) * pageSize + 1} - {Math.min(currentPage * pageSize, totalCount)} 条，
            共 {totalCount} 条记录
          </div>
          <div className="pagination-controls">
            <button
              className="pagination-btn"
              onClick={() => onPageChange?.(currentPage - 1)}
              disabled={currentPage <= 1}
            >
              上一页
            </button>
            
            {/* 页码按钮 */}
            {Array.from({ length: Math.min(5, totalPages) }, (_, i) => {
              let pageNum;
              if (totalPages <= 5) {
                pageNum = i + 1;
              } else if (currentPage <= 3) {
                pageNum = i + 1;
              } else if (currentPage >= totalPages - 2) {
                pageNum = totalPages - 4 + i;
              } else {
                pageNum = currentPage - 2 + i;
              }
              
              return (
                <button
                  key={pageNum}
                  className={`pagination-btn ${currentPage === pageNum ? 'active' : ''}`}
                  onClick={() => onPageChange?.(pageNum)}
                >
                  {pageNum}
                </button>
              );
            })}
            
            <button
              className="pagination-btn"
              onClick={() => onPageChange?.(currentPage + 1)}
              disabled={currentPage >= totalPages}
            >
              下一页
            </button>
          </div>
        </div>
      )}

      {/* 表格滚动区域 */}
      <div className="table-scroll-container">
        <div className="table-wrapper">
        <table className="batch-prediction-table">
          <thead>
            <tr>
              <th onClick={() => handleSort('stock_code')} className="sortable">
                股票代码 {getSortIcon('stock_code')}
              </th>
              <th onClick={() => handleSort('stock_name')} className="sortable">
                股票名称 {getSortIcon('stock_name')}
              </th>
              <th onClick={() => handleSort('current_price')} className="sortable">
                当前价格 {getSortIcon('current_price')}
              </th>
              <th className="sortable">
                当前日期
              </th>
              <th onClick={() => handleSort('change_percent_1day')} className="sortable">
                1天后 {getSortIcon('change_percent_1day')}
              </th>
              <th onClick={() => handleSort('change_percent_2day')} className="sortable">
                2天后 {getSortIcon('change_percent_2day')}
              </th>
              <th onClick={() => handleSort('change_percent_3day')} className="sortable">
                3天后 {getSortIcon('change_percent_3day')}
              </th>
              <th onClick={() => handleSort('recommendation')} className="sortable">
                操作建议 {getSortIcon('recommendation')}
              </th>
              <th onClick={() => handleSort('confidence_3day')} className="sortable">
                置信度 {getSortIcon('confidence_3day')}
              </th>
              {optimizationEnabled && (
                <th className="sortable">
                  K 值
                </th>
              )}
            </tr>
          </thead>
          <tbody>
            {processedResults.map((result, index) => (
              <tr key={result.stock_code} className={result.status === 'failed' ? 'row-failed' : ''}>
                <td className="cell-code">{result.stock_code}</td>
                <td className="cell-name">{result.stock_name}</td>
                <td className="cell-price">{formatPrice(result.current_price)}</td>
                <td className="cell-date">{formatDate(result.current_trade_date)}</td>
                
                {result.status === 'success' ? (
                  <>
                    <td className="cell-prediction">
                      <div className="prediction-value">{formatPrice(result.prediction_1day)}</div>
                      <div className={`prediction-change ${result.change_percent_1day >= 0 ? 'positive' : 'negative'}`}>
                        {formatPercent(result.change_percent_1day)}
                      </div>
                    </td>
                    <td className="cell-prediction">
                      <div className="prediction-value">{formatPrice(result.prediction_2day)}</div>
                      <div className={`prediction-change ${result.change_percent_2day >= 0 ? 'positive' : 'negative'}`}>
                        {formatPercent(result.change_percent_2day)}
                      </div>
                    </td>
                    <td className="cell-prediction">
                      <div className="prediction-value">{formatPrice(result.prediction_3day)}</div>
                      <div className={`prediction-change ${result.change_percent_3day >= 0 ? 'positive' : 'negative'}`}>
                        {formatPercent(result.change_percent_3day)}
                      </div>
                    </td>
                    <td className="cell-recommendation">
                      <span 
                        className="recommendation-badge"
                        style={{ 
                          backgroundColor: result.recommendation_color,
                          color: 'white'
                        }}
                      >
                        {result.recommendation}
                      </span>
                    </td>
                    <td className="cell-confidence">
                      <ConfidenceDisplay
                        value={result.confidence_3day}
                        mode="bar"
                        size="small"
                        showLabel={true}
                        showColorLevel={false}
                        width={100}
                      />
                    </td>
                    {optimizationEnabled && (
                      <td className="cell-k-value">
                        <span className="k-value-badge">
                          K={result.selected_k || '--'}
                        </span>
                      </td>
                    )}
                  </>
                ) : (
                  <>
                    <td colSpan={5} className="cell-error">
                      <span className="error-icon">⚠️</span>
                      {result.error_message || '预测失败'}
                    </td>
                  </>
                )}
              </tr>
            ))}
          </tbody>
        </table>
        </div>
      </div>
    </div>
  );
};

export default BatchPredictionTable;

