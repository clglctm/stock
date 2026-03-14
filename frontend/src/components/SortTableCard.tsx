import React, { useCallback } from 'react';
import { SortResult, SortType } from '../services/sortResultsService';
import SortTable from './SortTable';

interface SortTableCardProps {
  title: string;
  icon: string;
  description: string;
  data: SortResult[];
  sortType: SortType;
  loading: boolean;
  onStockSelect: (stock: SortResult) => void;
  onStockDoubleClick?: (stock: SortResult) => void;
  onRefresh: () => void;
  searchQuery?: string;
  maxRows?: number;
  showExpandButton?: boolean;
}

const SortTableCard: React.FC<SortTableCardProps> = ({
  title,
  icon,
  description,
  data,
  sortType,
  loading,
  onStockSelect,
  onStockDoubleClick,
  onRefresh,
  searchQuery = '',
  maxRows = 10,
  showExpandButton = true,
}) => {
  // 处理刷新
  const handleRefresh = useCallback(() => {
    onRefresh();
  }, [onRefresh]);

  // 使用原始数据，不再过滤，显示所有数据
  const filteredData = data;
  const displayData = filteredData;

  return (
    <div className="sort-table-card">
      {/* 卡片头部 */}
      <div className="card-header">
        <div className="card-title-section">
          <div className="card-icon">{icon}</div>
          <div className="card-title-info">
            <h4 className="card-title">{title}</h4>
            <p className="card-description">{description}</p>
          </div>
        </div>
        <div className="card-controls">
          <button 
            className="card-refresh-button" 
            onClick={handleRefresh}
            disabled={loading}
            title="刷新数据"
          >
            {loading ? '🔄' : '🔄'}
          </button>
        </div>
      </div>


      {/* 表格内容 */}
      <div className="card-content">
        {loading ? (
          <div className="loading-container">
            <div className="loading-spinner" />
            <div className="loading-text">正在加载{title}数据...</div>
          </div>
        ) : displayData.length === 0 ? (
          <div className="empty-container">
            <div className="empty-icon">📊</div>
            <div className="empty-text">
              {`暂无${title}数据`}
            </div>
            <div className="empty-description">
              {'请先执行"加入神奇排序"操作'}
            </div>
          </div>
        ) : (
          <>
            <SortTable
              data={displayData}
              sortType={sortType}
              onStockSelect={onStockSelect}
              onStockDoubleClick={onStockDoubleClick}
              searchQuery=""
            />
          </>
        )}
      </div>
    </div>
  );
};

export default SortTableCard;
