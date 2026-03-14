/**
 * 神奇排序展示组件 - 智能股票排序结果展示核心组件
 * ================================================
 * 
 * 核心功能：
 * 1. 展示神奇排序系统的完整结果
 * 2. 支持ROC、ROE、神奇得分三种排序方式
 * 3. 提供排序结果的实时更新和刷新
 * 4. 集成批量更新功能面板
 * 5. 提供排序数据的详细展示和分析
 * 
 * 技术特性：
 * - 多排序模式：支持ROC、ROE、神奇得分排序
 * - 实时更新：支持排序结果的实时刷新
 * - 批量操作：集成批量更新功能
 * - 数据可视化：丰富的排序结果展示
 * - 响应式设计：适配不同设备屏幕
 * 
 * 展示内容：
 * - ROC排序结果：变化率排序展示
 * - ROE排序结果：净资产收益率排序
 * - 神奇得分排序：综合评分排序
 * - 排序统计信息：排序数据统计
 * - 批量更新进度：更新操作进度
 * 
 * 作者: 股票分析大师团队
 * 版本: v3.0
 * 创建时间: 2025-01-14
 * 最后更新: 2025-01-14
 */

import React, { useState, useEffect, useCallback } from 'react';
import { motion } from 'framer-motion';
import { magicSortService, RankingResult } from '../services/magicSortService';
import SortingBatchUpdatePanel from './magicSort/SortingBatchUpdatePanel';
import { financialService } from '../services/financialService';

interface MagicSortDisplayProps {
  onBackToMain?: () => void;
  refreshTrigger?: number;
}

type SortType = 'magic_sort' | 'roc' | 'roe';

const MagicSortDisplay: React.FC<MagicSortDisplayProps> = ({ onBackToMain, refreshTrigger }) => {
  
  // 批量更新面板显示状态
  const [showBatchUpdatePanel, setShowBatchUpdatePanel] = useState(true);
  const [activeTab, setActiveTab] = useState<SortType>('magic_sort');
  const [rankings, setRankings] = useState<RankingResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [currentPage, setCurrentPage] = useState(1);
  const [pageSize] = useState(20);
  const [stockInput, setStockInput] = useState('');
  const [addingStock, setAddingStock] = useState(false);
  const [successMessage, setSuccessMessage] = useState('');
  
  // 股票详情弹窗状态
  const [isFinancialDataVisible, setIsFinancialDataVisible] = useState(false);
  const [selectedStockData, setSelectedStockData] = useState<any>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  
  // 防抖处理
  const [lastClickTime, setLastClickTime] = useState(0);
  const DEBOUNCE_DELAY = 300; // 300ms防抖

  // 格式化财务数值
  const formatFinancialValue = (value: number): string => {
    if (value === null || value === undefined || value === 0) return 'N/A';
    
    const absValue = Math.abs(value);
    
    if (absValue >= 100000000) {
      const displayValue = value / 100000000;
      return `${displayValue.toFixed(2)}亿元`;
    } else if (absValue >= 10000000) {
      const displayValue = value / 10000000;
      return `${displayValue.toFixed(2)}千万元`;
    } else if (absValue >= 10000) {
      const displayValue = value / 10000;
      return `${displayValue.toFixed(2)}万元`;
    } else {
      return `${value.toFixed(2)}元`;
    }
  };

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

  // 刷新排序
  const handleRefreshRankings = async () => {
    try {
      const result = await magicSortService.refreshRankings();
      if (result.success) {
        await loadRankings(activeTab, currentPage, searchTerm);
      } else {
        setError(result.detail || '刷新排序失败');
      }
    } catch (err) {
      setError('刷新排序失败');
    }
  };

  // 处理股票行双击事件（带防抖）
  const handleStockRowDoubleClick = async (stock: any) => {
    const stockCode = stock.stock_code;
    const stockName = stock.stock_name;
    const now = Date.now();
    
    // 防抖处理
    if (now - lastClickTime < DEBOUNCE_DELAY) {
      return;
    }
    setLastClickTime(now);
    
    try {
      setDetailLoading(true);
      setIsFinancialDataVisible(true);
      
      const result = await financialService.getStockFinancialDetails(stockCode);
      
      if (result.success && result.data) {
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

  // 关闭财务数据展示区域
  const handleCloseFinancialData = () => {
    setIsFinancialDataVisible(false);
    setSelectedStockData(null);
  };

  // 添加股票到神奇排序
  const handleAddStock = async () => {
    if (!stockInput.trim()) {
      setError('请输入股票代码或股票名称');
      return;
    }

    setAddingStock(true);
    setError(null);
    setSuccessMessage('');

    try {
      const result = await magicSortService.addStockToMagicSort(stockInput.trim());
      if (result.success) {
        // 添加成功，清空输入框并刷新当前页面数据
        setStockInput('');
        await loadRankings(activeTab, currentPage, searchTerm);
        
        // 显示成功提示
        const stockName = result.data?.stock_name || stockInput.trim();
        const finalRank = result.data?.final_rank || '未知';
        setSuccessMessage(`✅ 股票 ${stockName} 已成功加入神奇排序系统，排名第 ${finalRank} 位`);
        
        // 3秒后清除成功提示
        setTimeout(() => {
          setSuccessMessage('');
        }, 3000);
        
        console.log('股票添加成功:', result.data);
      } else {
        setError(result.detail || '添加股票失败');
      }
    } catch (err) {
      setError('添加股票失败，请稍后重试');
      console.error('添加股票失败:', err);
    } finally {
      setAddingStock(false);
    }
  };

  // 处理排序更新完成
  const handleSortingUpdateComplete = async (result: any) => {
    console.log('排序批量更新完成:', result);
    
    // 格式化详细的统计信息
    const overallSummary = `排序更新完成！总计处理 ${result.overallStats.successCount + result.overallStats.errorCount} 个股票，成功 ${result.overallStats.successCount} 个，失败 ${result.overallStats.errorCount} 个`;
    
    // 格式化阶段统计信息
    const stageSummary = Object.entries(result.stageResults).map(([stageKey, stage]: [string, any]) => {
      const stageLabel = stageKey === 'rocCalculation' ? 'ROC重新计算' :
                        stageKey === 'roeCalculation' ? 'ROE重新计算' :
                        '神奇排序更新';
      const statusIcon = stage.status === 'completed' ? '✅' : '❌';
      return `${statusIcon} ${stageLabel}: 成功 ${stage.successCount}个, 失败 ${stage.errorCount}个`;
    }).join('\n');
    
    // 移除自动刷新，让用户主动选择是否刷新
    // 更新完成后的处理：仅显示提示，不自动刷新数据
    setSuccessMessage(`${overallSummary}\n\n分阶段统计:\n${stageSummary}\n\n数据更新完成！如需查看最新数据，请点击页面右上角的刷新按钮。`);
    
    // 增加提示持续时间
    setTimeout(() => {
      setSuccessMessage('');
    }, 15000);
  };

  // 处理批量更新错误
  const handleBatchUpdateError = (error: string) => {
    console.error('批量更新错误:', error);
    setError(`批量更新失败: ${error}`);
  };


  // 初始化加载和响应刷新触发器
  useEffect(() => {
    loadRankings(activeTab);
  }, [activeTab, refreshTrigger]);

  // 获取表格标题
  const getTableTitle = (sortType: SortType) => {
    switch (sortType) {
      case 'roc': return 'ROC排序（有形资本回报率）';
      case 'roe': return 'ROE排序（净资产收益率）';
      case 'magic_sort': return '神奇得分排序';
      default: return '排序结果';
    }
  };

  // 格式化数值
  const formatValue = (value: any, type: string) => {
    if (value === null || value === undefined) return 'N/A';
    
    switch (type) {
      case 'percentage':
        return `${(value * 100).toFixed(2)}%`;
      case 'score':
        return value.toString();
      case 'rank':
        return `#${value}`;
      default:
        return value.toString();
    }
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5 }}
      className="magic-sort-display"
    >
      {/* 页面标题 */}
      <div className="financial-data-header" style={{ 
        display: 'flex', 
        justifyContent: 'space-between', 
        alignItems: 'center',
        flexWrap: 'wrap',
        gap: '16px'
      }}>
        <h1>✨ 神奇排序结果</h1>
        
        {/* 股票输入区域 - 靠右对齐 */}
        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end', gap: '8px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <label style={{ 
              color: 'white', 
              fontSize: '14px', 
              fontWeight: '500',
              whiteSpace: 'nowrap'
            }}>
              输入要加入神奇排序的股票：
            </label>
            <input
              type="text"
              placeholder="股票代码或名称，按回车键加入"
              value={stockInput}
              onChange={(e) => setStockInput(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleAddStock()}
              disabled={addingStock}
              style={{
                width: '200px',
                padding: '8px 12px',
                border: '1px solid rgba(255, 255, 255, 0.2)',
                borderRadius: '6px',
                background: addingStock ? 'rgba(255, 255, 255, 0.05)' : 'rgba(255, 255, 255, 0.1)',
                color: 'white',
                fontSize: '14px'
              }}
            />
          </div>
        </div>
      </div>

      {/* 神奇排序结果 */}
      <div className="financial-block results-block">
        <div className="financial-block-header" style={{ 
          display: 'flex', 
          alignItems: 'center', 
          gap: '16px', 
          flexWrap: 'wrap',
          justifyContent: 'space-between'
        }}>
          {/* 左侧：图标和排序按钮 */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <div className="financial-block-icon">📊</div>
            {[
              { key: 'magic_sort', label: '神奇排序', icon: '✨' },
              { key: 'roc', label: 'ROC排序', icon: '📈' },
              { key: 'roe', label: 'ROE排序', icon: '💰' }
            ].map(tab => (
              <button
                key={tab.key}
                onClick={() => handleTabChange(tab.key as SortType)}
                style={{
                  padding: '8px 16px',
                  background: activeTab === tab.key ? 'var(--color-primary)' : 'rgba(255, 255, 255, 0.1)',
                  border: '1px solid rgba(255, 255, 255, 0.2)',
                  borderRadius: '6px',
                  color: 'white',
                  cursor: 'pointer',
                  fontSize: '14px',
                  fontWeight: '500',
                  transition: 'all 0.3s ease'
                }}
              >
                {tab.icon} {tab.label}
              </button>
            ))}
          </div>
          
          {/* 右侧：搜索框和刷新按钮 */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            {/* 搜索框 */}
            <input
              type="text"
              placeholder="搜索股票代码或名称..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
              style={{
                width: '200px',
                padding: '8px 12px',
                border: '1px solid rgba(255, 255, 255, 0.2)',
                borderRadius: '6px',
                background: 'rgba(255, 255, 255, 0.1)',
                color: 'white',
                fontSize: '14px'
              }}
            />
            
            {/* 刷新按钮 */}
            <button 
              onClick={handleRefreshRankings}
              disabled={loading}
              style={{
                padding: '8px 16px',
                background: loading ? 'rgba(255, 255, 255, 0.2)' : 'var(--color-success)',
                border: 'none',
                borderRadius: '6px',
                color: 'white',
                cursor: loading ? 'not-allowed' : 'pointer',
                fontSize: '14px',
                fontWeight: '500'
              }}
            >
              🔄 刷新排序
            </button>
          </div>
        </div>
        
        {/* 成功提示 */}
        {successMessage && (
          <div style={{ 
            textAlign: 'center', 
            padding: '16px', 
            color: 'var(--color-success)',
            background: 'rgba(82, 196, 26, 0.1)',
            borderRadius: '8px',
            border: '1px solid rgba(82, 196, 26, 0.3)',
            marginBottom: '16px',
            fontSize: '14px',
            fontWeight: '500'
          }}>
            {successMessage}
          </div>
        )}
        
        {error ? (
          <div style={{ 
            textAlign: 'center', 
            padding: '40px', 
            color: 'var(--color-danger)',
            background: 'rgba(255, 77, 79, 0.1)',
            borderRadius: '8px',
            border: '1px solid rgba(255, 77, 79, 0.3)'
          }}>
            <div style={{ fontSize: '24px', marginBottom: '12px' }}>⚠️</div>
            <div style={{ fontSize: '16px', fontWeight: '500' }}>加载失败</div>
            <div style={{ fontSize: '14px', marginTop: '8px' }}>{error}</div>
          </div>
        ) : loading ? (
          <div style={{ 
            textAlign: 'center', 
            padding: '40px', 
            color: 'var(--color-text-secondary)'
          }}>
            <div style={{ fontSize: '24px', marginBottom: '12px' }}>🔄</div>
            <div style={{ fontSize: '16px', fontWeight: '500' }}>加载中...</div>
          </div>
        ) : (() => {
          console.log('检查 rankings 状态:', { 
            rankings, 
            success: rankings?.success, 
            hasData: rankings?.data?.data,
            dataLength: rankings?.data?.data?.length 
          }); // 调试信息
          return rankings?.success && rankings.data?.data;
        })() ? (
          <div className="results-table-container">
            <table className="results-table">
              <thead>
                <tr>
                  <th>排名</th>
                  <th>股票代码</th>
                  <th>股票名称</th>
                  {activeTab === 'magic_sort' && <th>神奇得分</th>}
                  {activeTab === 'roc' && <th>ROC值</th>}
                  {activeTab === 'roe' && <th>ROE值</th>}
                  <th>更新时间</th>
                </tr>
              </thead>
              <tbody>
                {(rankings?.data?.data ?? []).map((item, index) => (
                  <tr 
                    key={`${item.stock_code}-${index}`}
                    onDoubleClick={(e) => {
                      e.preventDefault();
                      e.stopPropagation();
                      console.log('表格行双击事件触发:', item.stock_code, item.stock_name);
                      handleStockRowDoubleClick(item);
                    }}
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
                    {activeTab === 'magic_sort' && (
                      <td className="value-cell">{formatValue(item.magic_score, 'score')}</td>
                    )}
                    {activeTab === 'roc' && (
                      <td className="value-cell">{formatValue(item.roc_value, 'percentage')}</td>
                    )}
                    {activeTab === 'roe' && (
                      <td className="value-cell">{formatValue(item.roe_value, 'percentage')}</td>
                    )}
                    <td className="time-cell">{new Date(item.updated_at).toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div style={{ 
            textAlign: 'center', 
            padding: '40px', 
            color: 'var(--color-text-secondary)'
          }}>
            <div style={{ fontSize: '24px', marginBottom: '12px' }}>📊</div>
            <div style={{ fontSize: '16px', fontWeight: '500' }}>暂无排序数据</div>
            <div style={{ fontSize: '14px', marginTop: '8px' }}>请先执行&ldquo;加入神奇排序&rdquo;操作</div>
          </div>
        )}

        {/* 分页 */}
        {rankings?.success && rankings.data?.statistics && (
          <div style={{ 
            display: 'flex', 
            justifyContent: 'center', 
            alignItems: 'center', 
            gap: '12px',
            marginTop: '20px',
            padding: '16px',
            background: 'rgba(255, 255, 255, 0.05)',
            borderRadius: '8px'
          }}>
            <button
              onClick={() => handlePageChange(currentPage - 1)}
              disabled={!rankings?.data?.statistics?.has_prev}
              style={{
                padding: '8px 16px',
                background: rankings?.data?.statistics?.has_prev ? 'var(--color-primary)' : 'rgba(255, 255, 255, 0.1)',
                border: 'none',
                borderRadius: '6px',
                color: 'white',
                cursor: rankings?.data?.statistics?.has_prev ? 'pointer' : 'not-allowed',
                fontSize: '14px'
              }}
            >
              上一页
            </button>
            <span style={{ color: 'white', fontSize: '14px' }}>
              第 {rankings?.data?.statistics?.page || 1} 页，共 {rankings?.data?.statistics?.total_pages || 1} 页
            </span>
            <button
              onClick={() => handlePageChange(currentPage + 1)}
              disabled={!rankings?.data?.statistics?.has_next}
              style={{
                padding: '8px 16px',
                background: rankings?.data?.statistics?.has_next ? 'var(--color-primary)' : 'rgba(255, 255, 255, 0.1)',
                border: 'none',
                borderRadius: '6px',
                color: 'white',
                cursor: rankings?.data?.statistics?.has_next ? 'pointer' : 'not-allowed',
                fontSize: '14px'
              }}
            >
              下一页
            </button>
          </div>
        )}
      </div>

      {/* 排序专用批量更新面板 */}
      {showBatchUpdatePanel && (
        <SortingBatchUpdatePanel
          onSortingUpdateComplete={handleSortingUpdateComplete}
          onSortingUpdateError={handleBatchUpdateError}
          className="sorting-batch-update-section"
        />
      )}

      {/* 旧的股票详情展示区已删除 */}


      {/* 财务数据展示区域 */}
      {isFinancialDataVisible && (
        <div className="mt-8 rounded-lg shadow-lg border magic-sort-financial-data">
          <div className="flex items-center justify-center p-4 magic-sort-financial-header">
            <button
              onClick={handleCloseFinancialData}
              className="transition-colors p-2 rounded mr-3 flex-shrink-0 magic-sort-close-btn"
              title="关闭财务数据"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={3} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
            <h3 className="text-lg font-semibold magic-sort-financial-title">
              财务数据详情 - {selectedStockData?.stock_name} ({selectedStockData?.stock_code})
            </h3>
          </div>
          
          <div className="p-6 magic-sort-financial-content">
            {detailLoading ? (
              <div className="flex items-center justify-center py-12">
                <div className="text-center">
                  <div className="animate-spin rounded-full h-8 w-8 border-b-2 mx-auto mb-4 magic-sort-loading-spinner" />
                  <p className="magic-sort-loading-text">
                    正在加载财务数据...
                  </p>
                </div>
              </div>
            ) : selectedStockData ? (
              <div className="w-full">
                <table className="w-full border-collapse border-2 shadow-lg magic-sort-financial-table">
                  <tbody>
                    {(() => {
                      const indicators = selectedStockData.indicators || {};
                      const fieldLabels: { [key: string]: string } = {
                        net_profit: '净利润',
                        revenue: '营业收入',
                        operating_cash_flow: '经营现金流',
                        fixed_assets: '固定资产',
                        accounts_receivable: '应收账款',
                        other_receivables: '其他应收款',
                        prepaid_expenses: '预付账款',
                        inventory: '存货',
                        current_liabilities: '流动负债',
                        short_term_debt: '短期借债',
                        non_current_liabilities: '一年内到期的非流动负债',
                        notes_payable: '应付票据',
                        long_term_debt: '长期借款',
                        bonds_payable: '应付债券',
                        cash_and_equivalents: '货币资金',
                        trading_securities: '交易性金融资产'
                      };
                      
                      // 过滤掉不需要显示的指标
                      const excludedFields = ['net_assets', 'operating_cost', 'goodwill'];
                      const filteredEntries = Object.entries(indicators).filter(([key]) => 
                        fieldLabels[key] && !excludedFields.includes(key)
                      );
                      
                      const rows = [];
                      
                      // 每行显示4个指标
                      for (let i = 0; i < filteredEntries.length; i += 4) {
                        const rowEntries = filteredEntries.slice(i, i + 4);
                        rows.push(rowEntries);
                      }
                      
                      return rows.map((rowEntries, rowIndex) => (
                        <tr 
                          key={rowIndex} 
                          className="last:border-b-0"
                          style={{
                            borderBottom: '2px solid #4b5563 !important', // border-gray-600
                          }}
                        >
                          {rowEntries.map(([key, value]) => {
                            const label = fieldLabels[key] || key;
                            const formattedValue = value ? formatFinancialValue(value as number) : 'N/A';
                            
                            return (
                              <td 
                                key={key} 
                                className="w-1/4 px-4 py-3 last:border-r-0 transition-colors" 
                                style={{ 
                                  width: '25%',
                                  backgroundColor: '#1f2937 !important', // bg-gray-800
                                  borderRight: '2px solid #4b5563 !important', // border-gray-600
                                }}
                                onMouseEnter={(e) => {
                                  e.currentTarget.style.backgroundColor = '#374151 !important'; // hover:bg-gray-700
                                }}
                                onMouseLeave={(e) => {
                                  e.currentTarget.style.backgroundColor = '#1f2937 !important'; // bg-gray-800
                                }}
                              >
                                <div className="flex items-center justify-between">
                                  <span 
                                    className="font-medium flex-1" 
                                    style={{ 
                                      fontSize: '16px',
                                      color: '#e5e7eb !important', // text-gray-200
                                    }}
                                  >
                                    {label}:
                                  </span>
                                  <span 
                                    className="font-bold ml-2" 
                                    style={{ 
                                      fontSize: '18px',
                                      color: '#93c5fd !important', // text-blue-300
                                    }}
                                  >
                                    {formattedValue}
                                  </span>
                                </div>
                              </td>
                            );
                          })}
                          {/* 如果这一行不足4个，用空单元格填充 */}
                          {rowEntries.length < 4 && Array.from({ length: 4 - rowEntries.length }).map((_, index) => (
                            <td 
                              key={`empty-${index}`} 
                              className="w-1/4 px-4 py-3 last:border-r-0" 
                              style={{ 
                                width: '25%',
                                backgroundColor: '#1f2937 !important', // bg-gray-800
                                borderRight: '2px solid #4b5563 !important', // border-gray-600
                              }}
                            >
                              <div className="flex items-center justify-between">
                                <span 
                                  className="font-medium flex-1" 
                                  style={{ 
                                    fontSize: '16px',
                                    color: '#6b7280 !important', // text-gray-500
                                  }}
                                >
                                  -
                                </span>
                                <span 
                                  className="font-bold ml-2" 
                                  style={{ 
                                    fontSize: '18px',
                                    color: '#6b7280 !important', // text-gray-500
                                  }}
                                >
                                  -
                                </span>
                              </div>
                            </td>
                          ))}
                        </tr>
                      ));
                    })()}
                  </tbody>
                </table>
              </div>
            ) : (
              <div 
                className="text-center py-12"
                style={{
                  color: '#d1d5db !important', // text-gray-300
                }}
              >
                <p>暂无财务数据</p>
              </div>
            )}
          </div>
        </div>
      )}
    </motion.div>
  );
};

export default MagicSortDisplay;
