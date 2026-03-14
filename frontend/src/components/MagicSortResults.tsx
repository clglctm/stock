/**
 * 神奇排序结果展示组件
 * ====================
 * 
 * 展示神奇排序系统的结果，包括：
 * 1. ROC排序结果
 * 2. ROE排序结果  
 * 3. 神奇得分排序结果
 * 
 * 作者: 股票分析大师团队
 * 版本: v3.0
 * 创建时间: 2025-01-14
 */

import React, { useState, useEffect } from 'react';
import { magicSortService, RankingResult } from '../services/magicSortService';
import StockDetailModal from './StockDetailModal';
import { financialService } from '../services/financialService';

interface MagicSortResultsProps {
  onClose: () => void;
}

type SortType = 'magic_sort' | 'roc' | 'roe';

const MagicSortResults: React.FC<MagicSortResultsProps> = ({ onClose }) => {
  const [activeTab, setActiveTab] = useState<SortType>('magic_sort');
  const [rankings, setRankings] = useState<RankingResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [currentPage, setCurrentPage] = useState(1);
  const [pageSize] = useState(20);
  
  // 股票详情弹窗状态
  const [isDetailModalOpen, setIsDetailModalOpen] = useState(false);
  const [selectedStockData, setSelectedStockData] = useState<any>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  
  // 加入神奇排序的状态
  const [addStockCode, setAddStockCode] = useState('');
  const [isAdding, setIsAdding] = useState(false);
  const [addMessage, setAddMessage] = useState<{type: 'success' | 'error', text: string} | null>(null);

  // 加载排序结果
  const loadRankings = async (sortType: SortType, page: number = 1, search?: string) => {
    setLoading(true);
    setError(null);
    
    try {
      const result = await magicSortService.getRankings(sortType, page, pageSize, search);
      if (result.success) {
        setRankings(result);
      } else {
        setError(result.detail || '获取排序结果失败');
      }
    } catch (err) {
      setError('网络错误，请稍后重试');
    } finally {
      setLoading(false);
    }
  };


  // 切换标签页
  const handleTabChange = (tab: SortType) => {
    setActiveTab(tab);
    setCurrentPage(1);
    setSearchTerm('');
    loadRankings(tab, 1);
  };

  // 搜索
  const handleSearch = () => {
    setCurrentPage(1);
    loadRankings(activeTab, 1, searchTerm);
  };

  // 分页
  const handlePageChange = (page: number) => {
    setCurrentPage(page);
    loadRankings(activeTab, page, searchTerm);
  };

  // 处理股票行双击事件
  const handleStockRowDoubleClick = async (stock: any) => {
    const stockCode = stock.stock_code;
    const stockName = stock.stock_name;
    console.log('双击事件被触发:', stockCode, stockName);
    
    try {
      console.log('开始获取财务数据:', stockCode);
      setDetailLoading(true);
      setIsDetailModalOpen(true);
      
      const result = await financialService.getStockFinancialDetails(stockCode);
      console.log('财务数据获取结果:', result);
      
      if (result.success && result.data) {
        console.log('设置财务数据:', result.data);
        setSelectedStockData(result.data);
      } else {
        // 如果获取失败，显示基本信息
        setSelectedStockData({
          stock_code: stockCode,
          stock_name: stockName,
          indicators: {},
          data_source: 'unknown',
          updated_at: new Date().toISOString()
        });
        alert(result.error || '获取财务数据失败');
      }
    } catch (error) {
      console.error('获取股票详情失败:', error);
      alert('获取股票详情失败，请稍后重试');
    } finally {
      setDetailLoading(false);
    }
  };

  // 关闭详情弹窗
  const handleCloseDetailModal = () => {
    setIsDetailModalOpen(false);
    setSelectedStockData(null);
  };

  // 刷新排序
  const handleRefreshRankings = async () => {
    setLoading(true);
    try {
      const result = await magicSortService.refreshRankings();
      if (result.success) {
        // 刷新成功后重新加载数据
        await loadRankings(activeTab, currentPage, searchTerm);
        alert('排序刷新成功！');
      } else {
        alert(`刷新失败: ${result.detail}`);
      }
    } catch (err) {
      alert('刷新失败，请稍后重试');
    } finally {
      setLoading(false);
    }
  };

  // 处理加入神奇排序
  const handleAddStock = async () => {
    if (!addStockCode.trim()) {
      setAddMessage({ type: 'error', text: '请输入股票代码' });
      return;
    }

    setIsAdding(true);
    setAddMessage(null);

    try {
      console.log('开始添加股票到神奇排序:', addStockCode);
      const result = await magicSortService.addStockWithRefresh(addStockCode.trim(), true);
      
      if (result.success && result.data) {
        setAddMessage({ 
          type: 'success', 
          text: `${result.data.stock_name}(${result.data.stock_code}) 已成功加入神奇排序！最终排名: ${result.data.final_rank}` 
        });
        
        // 清空输入框
        setAddStockCode('');
        
        // 刷新当前表格数据
        await loadRankings(activeTab, currentPage, searchTerm);
      } else {
        setAddMessage({ 
          type: 'error', 
          text: result.error || '添加失败，请稍后重试' 
        });
      }
    } catch (error) {
      console.error('添加股票失败:', error);
      setAddMessage({ 
        type: 'error', 
        text: '网络错误，请稍后重试' 
      });
    } finally {
      setIsAdding(false);
      
      // 3秒后自动清除消息
      setTimeout(() => setAddMessage(null), 3000);
    }
  };

  // 处理输入框回车事件
  const handleAddStockKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter') {
      e.preventDefault();
      handleAddStock();
    }
  };

  // 初始化加载
  useEffect(() => {
    loadRankings(activeTab);
  }, []);

  // 获取表格标题
  const getTableTitle = (sortType: SortType) => {
    switch (sortType) {
      case 'roc': return 'ROC排序（有形资本回报率）';
      case 'roe': return 'ROE排序（企业收益率）';
      case 'magic_sort': return '神奇得分排序';
      default: return '排序结果';
    }
  };

  // 获取数值列标题
  const getValueColumnTitle = (sortType: SortType) => {
    switch (sortType) {
      case 'roc': return 'ROC值';
      case 'roe': return 'ROE值';
      case 'magic_sort': return '神奇得分';
      default: return '数值';
    }
  };

  // 格式化数值
  const formatValue = (value: number | undefined, sortType: SortType) => {
    if (value === undefined) return '-';
    
    switch (sortType) {
      case 'roc':
      case 'roe':
        return `${(value * 100).toFixed(2)}%`;
      case 'magic_sort':
        return value.toString();
      default:
        return value.toString();
    }
  };

  return (
    <div className="magic-sort-results">
      <div className="results-header">
        <h2>✨ 神奇排序结果</h2>
        <button className="close-button" onClick={onClose}>×</button>
      </div>


      {/* 操作栏 */}
      <div className="actions-bar">
        {/* 加入神奇排序输入框 */}
        <div className="add-stock-box">
          <input
            type="text"
            placeholder="输入股票代码加入神奇排序..."
            value={addStockCode}
            onChange={(e) => setAddStockCode(e.target.value)}
            onKeyDown={handleAddStockKeyDown}
            disabled={isAdding}
            style={{
              padding: '8px 12px',
              borderRadius: '4px',
              border: '1px solid rgba(255, 255, 255, 0.2)',
              backgroundColor: 'rgba(255, 255, 255, 0.05)',
              color: '#fff',
              minWidth: '200px'
            }}
          />
          <button 
            onClick={handleAddStock}
            disabled={isAdding}
            style={{
              padding: '8px 16px',
              marginLeft: '8px',
              backgroundColor: isAdding ? '#666' : '#4CAF50',
              cursor: isAdding ? 'not-allowed' : 'pointer'
            }}
          >
            {isAdding ? '⏳ 处理中...' : '➕ 加入'}
          </button>
        </div>

        {/* 搜索框 */}
        <div className="search-box">
          <input
            type="text"
            placeholder="搜索股票代码或名称..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
          />
          <button onClick={handleSearch}>🔍</button>
        </div>
        
        <button 
          className="refresh-button" 
          onClick={handleRefreshRankings}
          disabled={loading}
        >
          🔄 刷新排序
        </button>
      </div>

      {/* 消息提示 */}
      {addMessage && (
        <div 
          className={`message-banner ${addMessage.type}`}
          style={{
            padding: '12px 20px',
            margin: '10px 0',
            borderRadius: '4px',
            backgroundColor: addMessage.type === 'success' ? 'rgba(76, 175, 80, 0.2)' : 'rgba(244, 67, 54, 0.2)',
            border: `1px solid ${addMessage.type === 'success' ? '#4CAF50' : '#f44336'}`,
            color: addMessage.type === 'success' ? '#4CAF50' : '#f44336',
            fontWeight: 'bold'
          }}
        >
          {addMessage.type === 'success' ? '✅ ' : '❌ '}
          {addMessage.text}
        </div>
      )}

      {/* 标签页 */}
      <div className="tabs">
        <button 
          className={`tab ${activeTab === 'magic_sort' ? 'active' : ''}`}
          onClick={() => handleTabChange('magic_sort')}
        >
          🏆 神奇得分排序
        </button>
        <button 
          className={`tab ${activeTab === 'roc' ? 'active' : ''}`}
          onClick={() => handleTabChange('roc')}
        >
          📈 ROC排序
        </button>
        <button 
          className={`tab ${activeTab === 'roe' ? 'active' : ''}`}
          onClick={() => handleTabChange('roe')}
        >
          💰 ROE排序
        </button>
      </div>

      {/* 结果表格 */}
      <div className="results-table-container">
        {loading ? (
          <div className="loading">加载中...</div>
        ) : error ? (
          <div className="error">❌ {error}</div>
        ) : rankings?.success ? (
          <>
            <h3>{getTableTitle(activeTab)}</h3>
            <table className="results-table">
              <thead>
                <tr>
                  <th>排名</th>
                  <th>股票代码</th>
                  <th>股票名称</th>
                  <th>{getValueColumnTitle(activeTab)}</th>
                  <th>更新时间</th>
                </tr>
              </thead>
              <tbody>
                {rankings.data?.data.map((item, index) => (
                  <tr 
                    key={item.stock_code}
                    onDoubleClick={() => handleStockRowDoubleClick(item)}
                    style={{ 
                      cursor: 'pointer',
                      transition: 'background-color 0.2s ease',
                      userSelect: 'none'
                    }}
                    onMouseEnter={(e) => {
                      e.currentTarget.style.backgroundColor = 'rgba(255, 255, 255, 0.05)';
                    }}
                    onMouseLeave={(e) => {
                      e.currentTarget.style.backgroundColor = 'transparent';
                    }}
                  >
                    <td className="rank-cell">
                      <span className={`rank-badge rank-${item.sequence_number}`}>
                        {item.sequence_number}
                      </span>
                    </td>
                    <td className="code-cell">{item.stock_code}</td>
                    <td className="name-cell">{item.stock_name}</td>
                    <td className="value-cell">
                      {formatValue(
                        activeTab === 'roc' ? item.roc_value : 
                        activeTab === 'roe' ? item.roe_value : 
                        item.magic_score, 
                        activeTab
                      )}
                    </td>
                    <td className="time-cell">
                      {new Date(item.updated_at).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>

            {/* 分页 */}
            {rankings.data?.statistics && (
              <div className="pagination">
                <button 
                  disabled={!rankings.data.statistics.has_prev}
                  onClick={() => handlePageChange(currentPage - 1)}
                >
                  上一页
                </button>
                <span className="page-info">
                  第 {currentPage} 页，共 {rankings.data.statistics.total_pages} 页
                  （总计 {rankings.data.statistics.total} 条记录）
                </span>
                <button 
                  disabled={!rankings.data.statistics.has_next}
                  onClick={() => handlePageChange(currentPage + 1)}
                >
                  下一页
                </button>
              </div>
            )}
          </>
        ) : (
          <div className="no-data">暂无数据</div>
        )}
      </div>

      {/* 股票详情弹窗 */}
      <StockDetailModal
        isOpen={isDetailModalOpen}
        onClose={handleCloseDetailModal}
        stockData={selectedStockData}
        loading={detailLoading}
      />
    </div>
  );
};

export default MagicSortResults;
