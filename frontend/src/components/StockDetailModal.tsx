/**
 * 股票详情弹窗组件
 * ==================
 * 
 * 展示股票的19个核心财务指标
 * 支持分组显示和智能单位转换
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import React, { useEffect } from 'react';
import ReactDOM from 'react-dom';
import { motion, AnimatePresence } from 'framer-motion';

interface StockDetailModalProps {
  isOpen: boolean;
  onClose: () => void;
  stockData: {
    stock_code: string;
    stock_name: string;
    indicators: {
      [key: string]: number | null;
    };
    data_source: string;
    updated_at: string;
  } | null;
  loading: boolean;
}

// 19个核心指标字段映射配置
const CORE_INDICATORS_MAPPING = {
  // 基础财务数据 (7个指标)
  net_profit: { label: '净利润', category: '基础财务', unit: 'yuan', priority: 1 },
  net_assets: { label: '净资产', category: '基础财务', unit: 'yuan', priority: 2 },
  revenue: { label: '营业收入', category: '基础财务', unit: 'yuan', priority: 3 },
  operating_cost: { label: '营业成本', category: '基础财务', unit: 'yuan', priority: 4 },
  operating_cash_flow: { label: '经营现金流', category: '基础财务', unit: 'yuan', priority: 5 },
  goodwill: { label: '商誉', category: '基础财务', unit: 'yuan', priority: 6 },
  fixed_assets: { label: '固定资产', category: '基础财务', unit: 'yuan', priority: 7 },
  
  // 流动资产 (4个指标)
  accounts_receivable: { label: '应收账款', category: '流动资产', unit: 'yuan', priority: 8 },
  other_receivables: { label: '其他应收款', category: '流动资产', unit: 'yuan', priority: 9 },
  prepaid_expenses: { label: '预付账款', category: '流动资产', unit: 'yuan', priority: 10 },
  inventory: { label: '存货', category: '流动资产', unit: 'yuan', priority: 11 },
  
  // 流动负债 (3个指标)
  current_liabilities: { label: '流动负债', category: '流动负债', unit: 'yuan', priority: 12 },
  short_term_debt: { label: '短期借债', category: '流动负债', unit: 'yuan', priority: 13 },
  non_current_liabilities: { label: '一年内到期的非流动负债', category: '流动负债', unit: 'yuan', priority: 14 },
  
  // 长期负债 (3个指标)
  notes_payable: { label: '应付票据', category: '长期负债', unit: 'yuan', priority: 15 },
  long_term_debt: { label: '长期借款', category: '长期负债', unit: 'yuan', priority: 16 },
  bonds_payable: { label: '应付债券', category: '长期负债', unit: 'yuan', priority: 17 },
  
  // 现金资产 (2个指标)
  cash_and_equivalents: { label: '货币资金', category: '现金资产', unit: 'yuan', priority: 18 },
  trading_securities: { label: '交易性金融资产', category: '现金资产', unit: 'yuan', priority: 19 }
};

// 保持向后兼容
const FIELD_MAPPING = CORE_INDICATORS_MAPPING;

// 智能单位转换函数
const formatFinancialValue = (value: number | null, unit: string): string => {
  if (value === null || value === undefined || value === 0) return 'N/A';
  
  if (unit === 'yuan') {
    const absValue = Math.abs(value);
    
    // 智能选择最合适的单位显示
    if (absValue >= 100000000) {
      // 大于等于1亿，显示为亿元
      const displayValue = value / 100000000;
      return `${displayValue.toFixed(2)}亿元`;
    } else if (absValue >= 10000000) {
      // 大于等于1千万，显示为千万元
      const displayValue = value / 10000000;
      return `${displayValue.toFixed(2)}千万元`;
    } else if (absValue >= 10000) {
      // 大于等于1万，显示为万元
      const displayValue = value / 10000;
      return `${displayValue.toFixed(2)}万元`;
    } else {
      // 小于1万，显示为元
      return `${value.toFixed(2)}元`;
    }
  }
  
  return value.toString();
};

// 分组数据
const groupIndicatorsByCategory = (indicators: { [key: string]: number | null }) => {
  const groups: { [category: string]: Array<{ key: string; label: string; value: number | null; unit: string }> } = {};
  
  // 确保只处理我们定义的19个核心指标
  Object.entries(indicators).forEach(([key, value]) => {
    const mapping = CORE_INDICATORS_MAPPING[key as keyof typeof CORE_INDICATORS_MAPPING];
    
    if (mapping) {
      if (!groups[mapping.category]) {
        groups[mapping.category] = [];
      }
      groups[mapping.category].push({
        key,
        label: mapping.label,
        value,
        unit: mapping.unit
      });
    }
  });
  
  return groups;
};

const StockDetailModal: React.FC<StockDetailModalProps> = ({
  isOpen,
  onClose,
  stockData,
  loading
}) => {
  // ESC键关闭功能和防止背景滚动
  useEffect(() => {
    const handleEscKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape' && isOpen) {
        onClose();
      }
    };

    if (isOpen) {
      document.addEventListener('keydown', handleEscKey);
      // 防止背景滚动
      document.body.style.overflow = 'hidden';
    }

    return () => {
      document.removeEventListener('keydown', handleEscKey);
      document.body.style.overflow = 'unset';
    };
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const groupedIndicators = stockData ? groupIndicatorsByCategory(stockData.indicators) : {};

  const modalContent = (
    <div
      className="fixed inset-0 z-[9999] flex items-center justify-center p-4"
      style={{ 
        background: 'rgba(0, 0, 0, 0.5)',
        backdropFilter: 'blur(4px)',
        zIndex: 9999
      }}
      onClick={onClose}
    >
          <div
            className="bg-white rounded-lg shadow-2xl w-[80vw] max-w-6xl max-h-[80vh] overflow-hidden border border-gray-200"
            onClick={(e) => e.stopPropagation()}
            style={{
              position: 'relative',
              zIndex: 10000
            }}
          >
            {/* 头部 */}
            <div className="flex items-center justify-between p-6 border-b border-gray-200 bg-gray-50">
              <div>
                <h2 className="text-xl font-bold text-gray-900">
                  {loading ? '加载中...' : `${stockData?.stock_name} (${stockData?.stock_code})`}
                </h2>
                <p className="text-sm text-gray-600 mt-1">
                  {stockData && `数据来源: ${stockData.data_source} | 更新时间: ${new Date(stockData.updated_at).toLocaleString()}`}
                </p>
              </div>
              <button
                onClick={onClose}
                className="text-gray-400 hover:text-gray-600 text-3xl font-bold p-2 hover:bg-gray-100 rounded-full transition-colors"
                title="关闭"
              >
                ×
              </button>
            </div>

            {/* 内容区域 */}
            <div className="p-6 overflow-y-auto max-h-[calc(80vh-120px)] bg-white">
              {loading ? (
                <div className="flex items-center justify-center py-20">
                  <div className="text-center">
                    <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500 mx-auto mb-4" />
                    <p className="text-gray-600">正在加载财务数据...</p>
                  </div>
                </div>
              ) : stockData ? (
                <div className="space-y-6">
                  {Object.entries(groupedIndicators).map(([category, indicators]) => (
                    <div key={category} className="bg-gradient-to-r from-gray-50 to-gray-100 rounded-xl p-6 border border-gray-200 shadow-sm">
                      <h3 className="text-lg font-bold text-gray-900 mb-6 border-b-2 border-blue-200 pb-3 flex items-center">
                        <span className="w-2 h-2 bg-blue-500 rounded-full mr-3" />
                        {category}
                        <span className="ml-2 text-sm font-normal text-gray-600">
                          ({indicators.length}个指标)
                        </span>
                      </h3>
                      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
                        {indicators.map(({ key, label, value, unit }) => (
                          <div key={key} className="bg-white rounded-lg p-4 border border-gray-200 shadow-sm hover:shadow-lg transition-all duration-200 hover:border-blue-300">
                            <div className="flex justify-between items-start mb-3">
                              <span className="text-sm font-semibold text-gray-800 leading-tight">
                                {label}
                              </span>
                            </div>
                            <div className="text-xl font-bold text-gray-900 mb-1">
                              {formatFinancialValue(value, unit)}
                            </div>
                            <div className="text-xs text-gray-500">
                              单位: {unit === 'yuan' ? '元' : unit}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="text-center py-20">
                  <div className="text-gray-600 text-lg">暂无财务数据</div>
                </div>
              )}
            </div>

            {/* 底部 */}
            <div className="px-6 py-4 border-t border-gray-200 bg-gray-50">
              <div className="flex justify-between items-center text-sm text-gray-600">
                <span>双击表格行查看详细财务数据</span>
                <span>共 {stockData ? Object.keys(stockData.indicators || {}).length : 0} 个核心指标</span>
              </div>
            </div>
          </div>
        </div>
  );

  return ReactDOM.createPortal(modalContent, document.body);
};

export default StockDetailModal;
