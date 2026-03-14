/**
 * 周期选择器组件
 * ==============
 * 
 * 功能特性：
 * - 多周期切换（日K、周K、月K、季K、年K）
 * - 周期图标和描述
 * - 快捷键支持
 * - 响应式设计
 * 
 * 作者: 股票分析大师团队
 * 版本: v3.0
 * 创建时间: 2025-01-14
 */

import React, { useState, useEffect, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import './PeriodSelector.css';

// 数据类型定义
export interface PeriodOption {
  value: string;
  label: string;
  shortLabel: string;
  description: string;
  icon: string;
  shortcut?: string;
  enabled: boolean;
}

export interface PeriodSelectorProps {
  periods: PeriodOption[];
  selectedPeriod: string;
  onPeriodChange: (period: string) => void;
  className?: string;
  variant?: 'default' | 'compact' | 'minimal';
  showDescriptions?: boolean;
  showShortcuts?: boolean;
  disabled?: boolean;
}

// 默认周期选项
const DEFAULT_PERIODS: PeriodOption[] = [
  {
    value: 'daily',
    label: '日K线',
    shortLabel: '日K',
    description: '每日开盘、最高、最低、收盘价格',
    icon: '📅',
    shortcut: '1',
    enabled: true
  },
  {
    value: 'weekly',
    label: '周K线',
    shortLabel: '周K',
    description: '每周开盘、最高、最低、收盘价格',
    icon: '📊',
    shortcut: '2',
    enabled: true
  },
  {
    value: 'monthly',
    label: '月K线',
    shortLabel: '月K',
    description: '每月开盘、最高、最低、收盘价格',
    icon: '🗓️',
    shortcut: '3',
    enabled: true
  },
  {
    value: 'quarterly',
    label: '季K线',
    shortLabel: '季K',
    description: '每季度开盘、最高、最低、收盘价格',
    icon: '📈',
    shortcut: '4',
    enabled: true
  },
  {
    value: 'yearly',
    label: '年K线',
    shortLabel: '年K',
    description: '每年开盘、最高、最低、收盘价格',
    icon: '📉',
    shortcut: '5',
    enabled: true
  }
];

const PeriodSelector: React.FC<PeriodSelectorProps> = ({
  periods = DEFAULT_PERIODS,
  selectedPeriod,
  onPeriodChange,
  className = '',
  variant = 'default',
  showDescriptions = true,
  showShortcuts = true,
  disabled = false
}) => {
  const [hoveredPeriod, setHoveredPeriod] = useState<string | null>(null);
  const [isExpanded, setIsExpanded] = useState(false);

  // 获取当前选中的周期信息
  const selectedPeriodInfo = periods.find(p => p.value === selectedPeriod);

  // 处理周期切换
  const handlePeriodChange = useCallback((period: string) => {
    if (disabled) return;
    
    const periodInfo = periods.find(p => p.value === period);
    if (periodInfo && periodInfo.enabled) {
      onPeriodChange(period);
      setIsExpanded(false);
    }
  }, [disabled, periods, onPeriodChange]);

  // 处理键盘快捷键
  useEffect(() => {
    const handleKeyPress = (event: KeyboardEvent) => {
      if (disabled) return;
      
      const period = periods.find(p => p.shortcut === event.key);
      if (period && period.enabled) {
        event.preventDefault();
        handlePeriodChange(period.value);
      }
    };

    document.addEventListener('keydown', handleKeyPress);
    return () => document.removeEventListener('keydown', handleKeyPress);
  }, [disabled, periods, handlePeriodChange]);

  // 处理点击外部关闭
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      const target = event.target as HTMLElement;
      if (!target.closest('.period-selector')) {
        setIsExpanded(false);
      }
    };

    if (isExpanded) {
      document.addEventListener('mousedown', handleClickOutside);
      return () => document.removeEventListener('mousedown', handleClickOutside);
    }
  }, [isExpanded]);

  // 渲染周期选项
  const renderPeriodOption = (period: PeriodOption) => {
    const isSelected = period.value === selectedPeriod;
    const isHovered = hoveredPeriod === period.value;

    return (
      <motion.div
        key={period.value}
        className={`period-option ${isSelected ? 'selected' : ''} ${!period.enabled ? 'disabled' : ''}`}
        onClick={() => handlePeriodChange(period.value)}
        onMouseEnter={() => setHoveredPeriod(period.value)}
        onMouseLeave={() => setHoveredPeriod(null)}
        whileHover={period.enabled ? { scale: 1.02 } : {}}
        whileTap={period.enabled ? { scale: 0.98 } : {}}
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.2 }}
      >
        <div className="period-icon">{period.icon}</div>
        <div className="period-content">
          <div className="period-label">
            <span className="period-name">{period.label}</span>
            {showShortcuts && period.shortcut && (
              <span className="period-shortcut">({period.shortcut})</span>
            )}
          </div>
          {showDescriptions && (
            <div className="period-description">{period.description}</div>
          )}
        </div>
        {isSelected && (
          <motion.div
            className="period-check"
            initial={{ scale: 0 }}
            animate={{ scale: 1 }}
            transition={{ duration: 0.2 }}
          >
            ✓
          </motion.div>
        )}
      </motion.div>
    );
  };

  // 渲染紧凑模式
  const renderCompactMode = () => (
    <div className="period-selector compact">
      <div className="period-buttons">
        {periods.map(period => (
          <button
            key={period.value}
            className={`period-button ${selectedPeriod === period.value ? 'active' : ''} ${!period.enabled ? 'disabled' : ''}`}
            onClick={() => handlePeriodChange(period.value)}
            disabled={!period.enabled || disabled}
            title={period.description}
          >
            <span className="period-icon-small">{period.icon}</span>
            <span className="period-label-small">{period.shortLabel}</span>
          </button>
        ))}
      </div>
    </div>
  );

  // 渲染最小模式
  const renderMinimalMode = () => (
    <div className="period-selector minimal">
      <select
        value={selectedPeriod}
        onChange={(e) => handlePeriodChange(e.target.value)}
        disabled={disabled}
        className="period-select"
      >
        {periods.map(period => (
          <option key={period.value} value={period.value} disabled={!period.enabled}>
            {period.label}
          </option>
        ))}
      </select>
    </div>
  );

  // 根据变体渲染不同模式
  if (variant === 'compact') {
    return renderCompactMode();
  }

  if (variant === 'minimal') {
    return renderMinimalMode();
  }

  // 默认模式
  return (
    <div className={`period-selector ${className} ${disabled ? 'disabled' : ''}`}>
      {/* 当前选中周期显示 */}
      <div
        className="period-trigger"
        onClick={() => !disabled && setIsExpanded(!isExpanded)}
      >
        <div className="current-period">
          <span className="current-period-icon">{selectedPeriodInfo?.icon}</span>
          <div className="current-period-info">
            <span className="current-period-label">{selectedPeriodInfo?.label}</span>
            {showDescriptions && (
              <span className="current-period-desc">{selectedPeriodInfo?.description}</span>
            )}
          </div>
        </div>
        <motion.div
          className="expand-icon"
          animate={{ rotate: isExpanded ? 180 : 0 }}
          transition={{ duration: 0.2 }}
        >
          ▼
        </motion.div>
      </div>

      {/* 周期选项列表 */}
      <AnimatePresence>
        {isExpanded && (
          <motion.div
            className="period-options"
            initial={{ opacity: 0, y: -10, scale: 0.95 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -10, scale: 0.95 }}
            transition={{ duration: 0.2 }}
          >
            {periods.map(renderPeriodOption)}
          </motion.div>
        )}
      </AnimatePresence>

      {/* 快捷键提示 */}
      {showShortcuts && (
        <div className="shortcut-hint">
          <span className="hint-text">快捷键: 1-5 切换周期</span>
        </div>
      )}
    </div>
  );
};

export default PeriodSelector;
