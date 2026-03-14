import React, { useState, useEffect } from 'react';
import { useLedgerHook } from '../hooks/useLedger';
import DataTable from './DataTable';

interface LedgerDisplayProps {
  type: 'magicSort' | 'roc' | 'roe';
  className?: string;
}

const LedgerDisplay: React.FC<LedgerDisplayProps> = ({ type, className = '' }) => {
  const {
    data,
    loading,
    error,
    hasData,
    magicSortData,
    rocData,
    roeData,
    magicSortStats,
    rocStats,
    roeStats,
    fetchLedgerData,
    exportLedgerData,
  } = useLedgerHook();

  const [currentPage, setCurrentPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [searchQuery, setSearchQuery] = useState('');

  // 获取当前类型的数据
  const getCurrentData = () => {
    switch (type) {
      case 'magicSort': return magicSortData;
      case 'roc': return rocData;
      case 'roe': return roeData;
      default: return [];
    }
  };

  // 获取当前类型的统计信息
  const getCurrentStats = () => {
    switch (type) {
      case 'magicSort': return magicSortStats;
      case 'roc': return rocStats;
      case 'roe': return roeStats;
      default: return null;
    }
  };

  // 获取当前类型的元数据
  const getCurrentMeta = () => {
    if (!data) return null;
    return data[type].meta;
  };

  // 获取列配置
  const getColumns = () => {
    const baseColumns = [
      {
        key: 'sequence_number',
        label: '序号',
        render: (value: number) => (
          <span className="sequence-number">{value}</span>
        ),
      },
      {
        key: 'stock_code',
        label: '股票代码',
        render: (value: string) => (
          <span className="stock-code">{value}</span>
        ),
      },
      {
        key: 'stock_name',
        label: '股票名称',
        render: (value: string) => (
          <span className="stock-name">{value}</span>
        ),
      },
    ];

    const valueColumn = {
      key: 'value',
      label: type === 'magicSort' ? '神奇得分' : type === 'roc' ? 'ROC值' : 'ROE值',
      render: (value: number) => (
        <span className={`value-cell ${value > 0 ? 'value-positive' : 'value-negative'}`}>
          {type === 'magicSort' ? value : `${value.toFixed(2)}%`}
        </span>
      ),
    };

    return [...baseColumns, valueColumn];
  };

  // 获取类型标题
  const getTypeTitle = () => {
    switch (type) {
      case 'magicSort': return '神奇得分排序';
      case 'roc': return 'ROC排序';
      case 'roe': return 'ROE排序';
      default: return '台账数据';
    }
  };

  // 获取类型描述
  const getTypeDescription = () => {
    switch (type) {
      case 'magicSort': return '';
      case 'roc': return '有形资本回报率排序';
      case 'roe': return '企业收益率排序';
      default: return '多维度数据分析';
    }
  };

  // 加载数据
  useEffect(() => {
    if (!hasData) {
      fetchLedgerData({ page: currentPage, limit: pageSize });
    }
  }, [hasData, currentPage, pageSize, fetchLedgerData]);

  // 处理分页
  const handlePageChange = (page: number) => {
    setCurrentPage(page);
    fetchLedgerData({ page, limit: pageSize });
  };

  // 处理页面大小变化
  const handlePageSizeChange = (size: number) => {
    setPageSize(size);
    setCurrentPage(1);
    fetchLedgerData({ page: 1, limit: size });
  };

  // 处理搜索
  const handleSearch = (query: string) => {
    setSearchQuery(query);
    setCurrentPage(1);
    fetchLedgerData({ page: 1, limit: pageSize, search: query });
  };

  // 处理导出
  const handleExport = () => {
    exportLedgerData(type);
  };

  const currentData = getCurrentData();
  const currentStats = getCurrentStats();
  const currentMeta = getCurrentMeta();

  return (
    <div className={`ledger-display ${className}`}>
      <div className="ledger-header">
        <div className="ledger-title">
          <h3>{getTypeTitle()}</h3>
          <p>{getTypeDescription()}</p>
        </div>
        <div className="ledger-actions">
          <button className="btn btn-secondary" onClick={handleExport}>
            📥 导出数据
          </button>
        </div>
      </div>

      {currentStats && (
        <div className="ledger-statistics">
          <div className="stats-grid">
            <div className="stat-card">
              <div className="stat-title">总股票数</div>
              <div className="stat-value">{currentStats.totalStocks}</div>
            </div>
            <div className="stat-card">
              <div className="stat-title">平均值</div>
              <div className="stat-value">
                {type === 'magicSort' ? currentStats.averageValue : `${currentStats.averageValue.toFixed(2)}%`}
              </div>
            </div>
            <div className="stat-card">
              <div className="stat-title">最高值</div>
              <div className="stat-value">
                {type === 'magicSort' ? currentStats.maxValue : `${currentStats.maxValue.toFixed(2)}%`}
              </div>
            </div>
            <div className="stat-card">
              <div className="stat-title">最低值</div>
              <div className="stat-value">
                {type === 'magicSort' ? currentStats.minValue : `${currentStats.minValue.toFixed(2)}%`}
              </div>
            </div>
          </div>
        </div>
      )}

      <div className="ledger-controls">
        <div className="search-box">
          <input
            type="text"
            placeholder="搜索股票代码或名称..."
            value={searchQuery}
            onChange={(e) => handleSearch(e.target.value)}
            className="input"
          />
        </div>
        <div className="page-controls">
          <select
            value={pageSize}
            onChange={(e) => handlePageSizeChange(Number(e.target.value))}
            className="input"
          >
            <option value={10}>10条/页</option>
            <option value={20}>20条/页</option>
            <option value={50}>50条/页</option>
            <option value={100}>100条/页</option>
          </select>
        </div>
      </div>

      <DataTable
        data={currentData}
        columns={getColumns()}
        loading={loading}
        emptyMessage="暂无台账数据"
      />

      {currentMeta && (
        <div className="ledger-pagination">
          <div className="pagination-info">
            共 {currentMeta.total} 条记录，第 {currentMeta.page} / {currentMeta.total_pages} 页
          </div>
          <div className="pagination-controls">
            <button
              className="btn btn-secondary"
              onClick={() => handlePageChange(currentMeta.page - 1)}
              disabled={!currentMeta.has_prev}
            >
              上一页
            </button>
            <button
              className="btn btn-secondary"
              onClick={() => handlePageChange(currentMeta.page + 1)}
              disabled={!currentMeta.has_next}
            >
              下一页
            </button>
          </div>
        </div>
      )}
    </div>
  );
};

export default LedgerDisplay;
