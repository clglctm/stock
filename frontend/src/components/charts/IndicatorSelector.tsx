/**
 * 技术指标选择器组件
 * ==================
 * 
 * 功能特性：
 * - 技术指标分类展示
 * - 指标参数配置
 * - 指标启用/禁用切换
 * - 指标预览和说明
 * 
 * 作者: 股票分析大师团队
 * 版本: v3.0
 * 创建时间: 2025-01-14
 */

import React, { useState, useEffect, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import './IndicatorSelector.css';

// 数据类型定义
export interface IndicatorConfig {
  name: string;
  displayName: string;
  category: string;
  description: string;
  parameters: IndicatorParameter[];
  enabled: boolean;
  color: string;
  defaultEnabled?: boolean;
}

export interface IndicatorParameter {
  name: string;
  displayName: string;
  type: 'number' | 'select' | 'color';
  value: any;
  min?: number;
  max?: number;
  step?: number;
  options?: { value: any; label: string }[];
  description?: string;
}

export interface IndicatorSelectorProps {
  indicators: IndicatorConfig[];
  selectedIndicators: string[];
  onIndicatorToggle: (indicatorName: string, enabled: boolean) => void;
  onParameterChange: (indicatorName: string, parameterName: string, value: any) => void;
  onColorChange: (indicatorName: string, color: string) => void;
  className?: string;
  compact?: boolean;
  showDescriptions?: boolean;
}

// 默认技术指标配置
const DEFAULT_INDICATORS: IndicatorConfig[] = [
  // 趋势指标
  {
    name: 'MA',
    displayName: '移动平均线',
    category: '趋势指标',
    description: '移动平均线是最基本的技术指标，用于平滑价格波动，显示价格趋势',
    color: '#FF9800',
    enabled: false,
    defaultEnabled: true,
    parameters: [
      {
        name: 'periods',
        displayName: '周期',
        type: 'select',
        value: [5, 10, 20, 30, 60],
        options: [
          { value: [5, 10, 20], label: '短期 (5,10,20)' },
          { value: [5, 10, 20, 30], label: '中期 (5,10,20,30)' },
          { value: [5, 10, 20, 30, 60], label: '长期 (5,10,20,30,60)' },
          { value: [10, 20, 30], label: '自定义 (10,20,30)' }
        ],
        description: '选择要显示的移动平均线周期'
      }
    ]
  },
  {
    name: 'EMA',
    displayName: '指数移动平均线',
    category: '趋势指标',
    description: '指数移动平均线对近期价格给予更高权重，反应更敏感',
    color: '#9C27B0',
    enabled: false,
    parameters: [
      {
        name: 'periods',
        displayName: '周期',
        type: 'select',
        value: [12, 26],
        options: [
          { value: [12, 26], label: '标准 (12,26)' },
          { value: [5, 10], label: '短期 (5,10)' },
          { value: [20, 50], label: '长期 (20,50)' }
        ]
      }
    ]
  },
  
  // 动量指标
  {
    name: 'RSI',
    displayName: '相对强弱指数',
    category: '动量指标',
    description: 'RSI用于衡量价格变动的速度和变化，判断超买超卖状态',
    color: '#2196F3',
    enabled: false,
    parameters: [
      {
        name: 'period',
        displayName: '周期',
        type: 'number',
        value: 14,
        min: 5,
        max: 50,
        step: 1,
        description: 'RSI计算周期，默认14天'
      }
    ]
  },
  {
    name: 'MACD',
    displayName: 'MACD指标',
    category: '动量指标',
    description: 'MACD是趋势跟踪动量指标，显示两个移动平均线之间的关系',
    color: '#4CAF50',
    enabled: false,
    parameters: [
      {
        name: 'fast',
        displayName: '快线周期',
        type: 'number',
        value: 12,
        min: 5,
        max: 30,
        step: 1
      },
      {
        name: 'slow',
        displayName: '慢线周期',
        type: 'number',
        value: 26,
        min: 15,
        max: 50,
        step: 1
      },
      {
        name: 'signal',
        displayName: '信号线周期',
        type: 'number',
        value: 9,
        min: 5,
        max: 20,
        step: 1
      }
    ]
  },
  {
    name: 'KDJ',
    displayName: 'KDJ随机指标',
    category: '动量指标',
    description: 'KDJ是随机指标，用于判断价格在特定时期内的相对位置',
    color: '#FF5722',
    enabled: false,
    parameters: [
      {
        name: 'period',
        displayName: '周期',
        type: 'number',
        value: 9,
        min: 5,
        max: 30,
        step: 1
      },
      {
        name: 'k_period',
        displayName: 'K值周期',
        type: 'number',
        value: 3,
        min: 2,
        max: 10,
        step: 1
      },
      {
        name: 'd_period',
        displayName: 'D值周期',
        type: 'number',
        value: 3,
        min: 2,
        max: 10,
        step: 1
      }
    ]
  },
  
  // 波动性指标
  {
    name: 'BOLL',
    displayName: '布林带',
    category: '波动性指标',
    description: '布林带由三条线组成，用于衡量价格波动性和识别超买超卖',
    color: '#795548',
    enabled: false,
    parameters: [
      {
        name: 'period',
        displayName: '周期',
        type: 'number',
        value: 20,
        min: 10,
        max: 50,
        step: 1
      },
      {
        name: 'std_dev',
        displayName: '标准差倍数',
        type: 'number',
        value: 2,
        min: 1,
        max: 3,
        step: 0.1
      }
    ]
  },
  {
    name: 'CCI',
    displayName: '顺势指标',
    category: '波动性指标',
    description: 'CCI用于识别周期性趋势的变化，判断价格是否偏离正常范围',
    color: '#607D8B',
    enabled: false,
    parameters: [
      {
        name: 'period',
        displayName: '周期',
        type: 'number',
        value: 14,
        min: 5,
        max: 30,
        step: 1
      }
    ]
  },
  
  // 成交量指标
  {
    name: 'OBV',
    displayName: '能量潮指标',
    category: '成交量指标',
    description: 'OBV通过成交量变化来预测价格变动，反映资金流向',
    color: '#3F51B5',
    enabled: false,
    parameters: [
      {
        name: 'period',
        displayName: '周期',
        type: 'number',
        value: 20,
        min: 10,
        max: 50,
        step: 1
      }
    ]
  },
  {
    name: 'VRSI',
    displayName: '成交量RSI',
    category: '成交量指标',
    description: '成交量RSI用于衡量成交量的相对强弱，判断成交量变化趋势',
    color: '#E91E63',
    enabled: false,
    parameters: [
      {
        name: 'period',
        displayName: '周期',
        type: 'number',
        value: 14,
        min: 5,
        max: 30,
        step: 1
      }
    ]
  }
];

const IndicatorSelector: React.FC<IndicatorSelectorProps> = ({
  indicators = DEFAULT_INDICATORS,
  selectedIndicators = [],
  onIndicatorToggle,
  onParameterChange,
  onColorChange,
  className = '',
  compact = false,
  showDescriptions = true
}) => {
  const [expandedCategories, setExpandedCategories] = useState<Set<string>>(new Set(['趋势指标']));
  const [expandedIndicators, setExpandedIndicators] = useState<Set<string>>(new Set());
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedCategory, setSelectedCategory] = useState<string>('全部');

  // 获取所有分类
  const categories = ['全部', ...Array.from(new Set(indicators.map(ind => ind.category)))];

  // 过滤指标
  const filteredIndicators = indicators.filter(indicator => {
    const matchesSearch = indicator.displayName.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         indicator.description.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesCategory = selectedCategory === '全部' || indicator.category === selectedCategory;
    return matchesSearch && matchesCategory;
  });

  // 按分类分组
  const groupedIndicators = filteredIndicators.reduce((acc, indicator) => {
    if (!acc[indicator.category]) {
      acc[indicator.category] = [];
    }
    acc[indicator.category].push(indicator);
    return acc;
  }, {} as Record<string, IndicatorConfig[]>);

  // 切换分类展开状态
  const toggleCategory = useCallback((category: string) => {
    setExpandedCategories(prev => {
      const newSet = new Set(prev);
      if (newSet.has(category)) {
        newSet.delete(category);
      } else {
        newSet.add(category);
      }
      return newSet;
    });
  }, []);

  // 切换指标展开状态
  const toggleIndicator = useCallback((indicatorName: string) => {
    setExpandedIndicators(prev => {
      const newSet = new Set(prev);
      if (newSet.has(indicatorName)) {
        newSet.delete(indicatorName);
      } else {
        newSet.add(indicatorName);
      }
      return newSet;
    });
  }, []);

  // 处理指标切换
  const handleIndicatorToggle = useCallback((indicatorName: string, enabled: boolean) => {
    onIndicatorToggle(indicatorName, enabled);
  }, [onIndicatorToggle]);

  // 处理参数变化
  const handleParameterChange = useCallback((indicatorName: string, parameterName: string, value: any) => {
    onParameterChange(indicatorName, parameterName, value);
  }, [onParameterChange]);

  // 处理颜色变化
  const handleColorChange = useCallback((indicatorName: string, color: string) => {
    onColorChange(indicatorName, color);
  }, [onColorChange]);

  // 渲染参数输入
  const renderParameterInput = (indicator: IndicatorConfig, parameter: IndicatorParameter) => {
    switch (parameter.type) {
      case 'number':
        return (
          <input
            type="number"
            value={parameter.value}
            min={parameter.min}
            max={parameter.max}
            step={parameter.step}
            onChange={(e) => handleParameterChange(indicator.name, parameter.name, Number(e.target.value))}
            className="parameter-input"
          />
        );
      
      case 'select':
        return (
          <select
            value={JSON.stringify(parameter.value)}
            onChange={(e) => handleParameterChange(indicator.name, parameter.name, JSON.parse(e.target.value))}
            className="parameter-select"
          >
            {parameter.options?.map(option => (
              <option key={JSON.stringify(option.value)} value={JSON.stringify(option.value)}>
                {option.label}
              </option>
            ))}
          </select>
        );
      
      case 'color':
        return (
          <input
            type="color"
            value={parameter.value}
            onChange={(e) => handleColorChange(indicator.name, e.target.value)}
            className="parameter-color"
          />
        );
      
      default:
        return null;
    }
  };

  // 渲染指标项
  const renderIndicatorItem = (indicator: IndicatorConfig) => {
    const isSelected = selectedIndicators.includes(indicator.name);
    const isExpanded = expandedIndicators.has(indicator.name);

    return (
      <motion.div
        key={indicator.name}
        className={`indicator-item ${isSelected ? 'selected' : ''}`}
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.2 }}
      >
        <div className="indicator-header">
          <div className="indicator-info">
            <div className="indicator-toggle">
              <input
                type="checkbox"
                checked={isSelected}
                onChange={(e) => handleIndicatorToggle(indicator.name, e.target.checked)}
                className="indicator-checkbox"
              />
              <span className="indicator-color" style={{ backgroundColor: indicator.color }} />
            </div>
            <div className="indicator-details">
              <h4 className="indicator-name">{indicator.displayName}</h4>
              {showDescriptions && (
                <p className="indicator-description">{indicator.description}</p>
              )}
            </div>
          </div>
          <button
            className="expand-button"
            onClick={() => toggleIndicator(indicator.name)}
            aria-label={isExpanded ? '收起' : '展开'}
          >
            <motion.div
              animate={{ rotate: isExpanded ? 180 : 0 }}
              transition={{ duration: 0.2 }}
            >
              ▼
            </motion.div>
          </button>
        </div>

        <AnimatePresence>
          {isExpanded && (
            <motion.div
              className="indicator-parameters"
              initial={{ height: 0, opacity: 0 }}
              animate={{ height: 'auto', opacity: 1 }}
              exit={{ height: 0, opacity: 0 }}
              transition={{ duration: 0.3 }}
            >
              <div className="parameters-content">
                {indicator.parameters.map(parameter => (
                  <div key={parameter.name} className="parameter-item">
                    <label className="parameter-label">
                      {parameter.displayName}
                      {parameter.description && (
                        <span className="parameter-description">({parameter.description})</span>
                      )}
                    </label>
                    {renderParameterInput(indicator, parameter)}
                  </div>
                ))}
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </motion.div>
    );
  };

  return (
    <div className={`indicator-selector ${className} ${compact ? 'compact' : ''}`}>
      {/* 搜索和分类筛选 */}
      <div className="selector-header">
        <div className="search-section">
          <input
            type="text"
            placeholder="搜索技术指标..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="search-input"
          />
        </div>
        
        <div className="category-filter">
          <select
            value={selectedCategory}
            onChange={(e) => setSelectedCategory(e.target.value)}
            className="category-select"
          >
            {categories.map(category => (
              <option key={category} value={category}>{category}</option>
            ))}
          </select>
        </div>
      </div>

      {/* 指标列表 */}
      <div className="indicators-list">
        {Object.entries(groupedIndicators).map(([category, categoryIndicators]) => (
          <div key={category} className="category-group">
            <div className="category-header">
              <button
                className="category-toggle"
                onClick={() => toggleCategory(category)}
              >
                <motion.div
                  animate={{ rotate: expandedCategories.has(category) ? 90 : 0 }}
                  transition={{ duration: 0.2 }}
                >
                  ▶
                </motion.div>
                <span className="category-name">{category}</span>
                <span className="category-count">({categoryIndicators.length})</span>
              </button>
            </div>

            <AnimatePresence>
              {expandedCategories.has(category) && (
                <motion.div
                  className="category-content"
                  initial={{ height: 0, opacity: 0 }}
                  animate={{ height: 'auto', opacity: 1 }}
                  exit={{ height: 0, opacity: 0 }}
                  transition={{ duration: 0.3 }}
                >
                  {categoryIndicators.map(renderIndicatorItem)}
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        ))}
      </div>

      {/* 统计信息 */}
      <div className="selector-footer">
        <div className="stats-info">
          <span className="stats-text">
            已选择: {selectedIndicators.length} / {indicators.length} 个指标
          </span>
        </div>
      </div>
    </div>
  );
};

export default IndicatorSelector;
