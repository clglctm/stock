import React, { useCallback } from 'react';
import { SortResult } from '../services/sortResultsService';
import SortTableCard from './SortTableCard';

interface SortTablesGridProps {
  magicSort: SortResult[];
  roc: SortResult[];
  roe: SortResult[];
  loading: boolean;
  onStockSelect: (stock: SortResult) => void;
  onStockDoubleClick?: (stock: SortResult) => void;
  onRefresh: () => void;
}

const SortTablesGrid: React.FC<SortTablesGridProps> = ({
  magicSort,
  roc,
  roe,
  loading,
  onStockSelect,
  onStockDoubleClick,
  onRefresh,
}) => {
  // 处理全局刷新
  const handleGlobalRefresh = useCallback(() => {
    onRefresh();
  }, [onRefresh]);

  return (
    <div className="sort-tables-grid">
      {/* 网格头部 */}
      <div className="grid-header">
        <h3 className="grid-title">排序结果详情</h3>
        <div className="global-controls">
          <button 
            className="refresh-button" 
            onClick={handleGlobalRefresh}
            disabled={loading}
          >
            {loading ? '🔄' : '🔄'} 全部刷新
          </button>
        </div>
      </div>

      {/* 表格容器 */}
      <div className="tables-container">
        {/* 神奇排序表格 */}
        <SortTableCard
          title="神奇排序"
          icon="✨"
          description="综合得分排名 (ROC排名 + ROE排名)"
          data={magicSort}
          sortType="magicSort"
          loading={loading}
          onStockSelect={onStockSelect}
          onStockDoubleClick={onStockDoubleClick}
          onRefresh={onRefresh}
        />

        {/* ROC排序表格 */}
        <SortTableCard
          title="ROC排序"
          icon="📈"
          description="有形资本回报率排名"
          data={roc}
          sortType="roc"
          loading={loading}
          onStockSelect={onStockSelect}
          onStockDoubleClick={onStockDoubleClick}
          onRefresh={onRefresh}
        />

        {/* ROE排序表格 */}
        <SortTableCard
          title="ROE排序"
          icon="💰"
          description="企业收益率排名"
          data={roe}
          sortType="roe"
          loading={loading}
          onStockSelect={onStockSelect}
          onStockDoubleClick={onStockDoubleClick}
          onRefresh={onRefresh}
        />
      </div>
    </div>
  );
};

export default SortTablesGrid;