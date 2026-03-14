/**
 * 智能时间范围选择器组件
 * ========================
 * 
 * 提供智能时间范围选择功能，包括：
 * 1. 数据源时间范围显示
 * 2. 时间范围建议
 * 3. 智能调整提示
 * 4. 用户友好的交互界面
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import React, { useState, useEffect, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import timeRangeValidationService, { TimeRangeValidationResult, TimeRangeSuggestion as ValidationSuggestion } from '../services/timeRangeValidationService';
import './TimeRangeSelector.css';

// 类型定义
export interface DateRange {
  startDate: string;
  endDate: string;
}

export interface DataSourceTimeRange {
  stock_code: string;
  data_source: string;
  earliest_date: string;
  latest_date: string;
  total_records: number;
  last_updated: string;
}

export interface TimeRangeSuggestion {
  name: string;
  start_date: string;
  end_date: string;
  description: string;
}

export interface TimeRangeAdjustment {
  user_start_date: string;
  user_end_date: string;
  adjusted_start_date: string;
  adjusted_end_date: string;
  adjustment_reason: string;
  is_adjusted: boolean;
}

export interface TimeRangeSelectorProps {
  /** 当前时间范围 */
  value: DateRange;
  /** 时间范围变化回调 */
  onRangeChange: (range: DateRange) => void;
  /** 数据源信息 */
  dataSourceInfo?: DataSourceTimeRange;
  /** 时间范围建议 */
  suggestions?: TimeRangeSuggestion[];
  /** 是否显示数据源信息 */
  showDataSourceInfo?: boolean;
  /** 是否显示建议 */
  showSuggestions?: boolean;
  /** 调整信息 */
  adjustmentInfo?: TimeRangeAdjustment;
  /** 是否禁用 */
  disabled?: boolean;
  /** 自定义样式类名 */
  className?: string;
}

const TimeRangeSelector: React.FC<TimeRangeSelectorProps> = ({
  value,
  onRangeChange,
  dataSourceInfo,
  suggestions = [],
  showDataSourceInfo = true,
  showSuggestions = true,
  adjustmentInfo,
  disabled = false,
  className = ''
}) => {
  // 状态管理
  const [isExpanded, setIsExpanded] = useState(false);
  const [localRange, setLocalRange] = useState<DateRange>(value);
  const [isValid, setIsValid] = useState(true);
  const [validationMessage, setValidationMessage] = useState('');
  
  // 新增：时间验证相关状态
  const [validationResult, setValidationResult] = useState<TimeRangeValidationResult | null>(null);
  const [isValidating, setIsValidating] = useState(false);
  const [validationSuggestions, setValidationSuggestions] = useState<ValidationSuggestion[]>([]);
  const [showValidationSuggestions, setShowValidationSuggestions] = useState(false);

  // 新增：使用时间验证服务进行验证
  const validateDateRange = useCallback(async (range: DateRange) => {
    setIsValidating(true);
    try {
      const validation = await timeRangeValidationService.validateTimeRange(range, {
        maxDays: 365 * 5, // 最大5年
        allowFutureDates: false, // 不允许未来日期
        requireDataSourceCheck: true // 需要数据源检查
      });
      
      setValidationResult(validation);
      setIsValid(validation.isValid);
      setValidationMessage(validation.message);
      
      if (validation.suggestions) {
        setValidationSuggestions(validation.suggestions);
      }
      
      // 如果验证失败但有调整建议，自动应用调整
      if (!validation.isValid && validation.adjustedRange) {
        console.log('时间范围验证失败，自动应用调整:', validation.adjustedRange);
        setLocalRange(validation.adjustedRange);
        onRangeChange(validation.adjustedRange);
        setShowValidationSuggestions(true);
      }
      
      return validation.isValid;
    } catch (error) {
      console.error('时间范围验证失败:', error);
      const errorMessage = `验证失败: ${error instanceof Error ? error.message : '未知错误'}`;
      setValidationResult({
        isValid: false,
        message: errorMessage,
        suggestions: []
      });
      setIsValid(false);
      setValidationMessage(errorMessage);
      return false;
    } finally {
      setIsValidating(false);
    }
  }, [onRangeChange]);

  // 处理时间范围变化
  const handleRangeChange = useCallback(async (newRange: DateRange) => {
    setLocalRange(newRange);
    await validateDateRange(newRange);
    onRangeChange(newRange);
  }, [validateDateRange, onRangeChange]);

  // 应用建议
  const applySuggestion = useCallback((suggestion: TimeRangeSuggestion) => {
    const newRange: DateRange = {
      startDate: suggestion.start_date,
      endDate: suggestion.end_date
    };
    handleRangeChange(newRange);
    setIsExpanded(false);
  }, [handleRangeChange]);

  // 新增：应用验证建议
  const applyValidationSuggestion = useCallback((suggestion: ValidationSuggestion) => {
    const newRange: DateRange = {
      startDate: suggestion.startDate,
      endDate: suggestion.endDate
    };
    handleRangeChange(newRange);
    setShowValidationSuggestions(false);
  }, [handleRangeChange]);

  // 重置为数据源全部范围
  const resetToFullRange = useCallback(() => {
    if (dataSourceInfo) {
      const newRange: DateRange = {
        startDate: dataSourceInfo.earliest_date,
        endDate: dataSourceInfo.latest_date
      };
      handleRangeChange(newRange);
    }
  }, [dataSourceInfo, handleRangeChange]);

  // 同步外部值变化
  useEffect(() => {
    setLocalRange(value);
    validateDateRange(value);
  }, [value, validateDateRange]);

  return (
    <div className={`time-range-selector ${className}`}>
      {/* 主要时间范围选择器 */}
      <div className="time-range-main">
        <div className="date-inputs">
          <div className="date-input-group">
            <label className="date-label">开始日期</label>
            <input
              type="date"
              value={localRange.startDate}
              onChange={(e) => handleRangeChange({ ...localRange, startDate: e.target.value })}
              className={`date-input ${!isValid ? 'error' : ''}`}
              disabled={disabled || isValidating}
            />
          </div>
          
          <div className="date-separator">至</div>
          
          <div className="date-input-group">
            <label className="date-label">结束日期</label>
            <input
              type="date"
              value={localRange.endDate}
              onChange={(e) => handleRangeChange({ ...localRange, endDate: e.target.value })}
              className={`date-input ${!isValid ? 'error' : ''}`}
              disabled={disabled || isValidating}
            />
          </div>
          
          {/* 新增：验证状态指示器 */}
          {isValidating && (
            <div className="validation-indicator">
              <div className="spinner" />
            </div>
          )}
          {validationResult && !isValidating && (
            <div className={`validation-status ${validationResult.isValid ? 'valid' : 'invalid'}`}>
              {validationResult.isValid ? '✓' : '✗'}
            </div>
          )}
        </div>

        {/* 展开/收起按钮 */}
        <button
          type="button"
          className="expand-button"
          onClick={() => setIsExpanded(!isExpanded)}
          disabled={disabled}
        >
          <span className="expand-icon">{isExpanded ? '▲' : '▼'}</span>
          {isExpanded ? '收起' : '更多选项'}
        </button>
      </div>

      {/* 验证消息 */}
      {!isValid && (
        <motion.div
          initial={{ opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: 'auto' }}
          exit={{ opacity: 0, height: 0 }}
          className="validation-message error"
        >
          {validationMessage}
        </motion.div>
      )}

      {/* 调整信息提示 */}
      {adjustmentInfo && adjustmentInfo.is_adjusted && (
        <motion.div
          initial={{ opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: 'auto' }}
          exit={{ opacity: 0, height: 0 }}
          className="adjustment-info"
        >
          <div className="adjustment-icon">⚠️</div>
          <div className="adjustment-content">
            <div className="adjustment-title">时间范围已自动调整</div>
            <div className="adjustment-details">
              {adjustmentInfo.user_start_date} 至 {adjustmentInfo.user_end_date} → {adjustmentInfo.adjusted_start_date} 至 {adjustmentInfo.adjusted_end_date}
            </div>
            <div className="adjustment-reason">{adjustmentInfo.adjustment_reason}</div>
          </div>
        </motion.div>
      )}

      {/* 新增：验证消息 */}
      {validationResult && !validationResult.isValid && (
        <motion.div
          initial={{ opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: 'auto' }}
          exit={{ opacity: 0, height: 0 }}
          className="validation-message error"
        >
          <div className="validation-icon">⚠️</div>
          <div className="validation-content">
            <div className="validation-title">时间范围验证失败</div>
            <div className="validation-details">{validationResult.message}</div>
            {validationSuggestions.length > 0 && (
              <button
                className="show-suggestions-button"
                onClick={() => setShowValidationSuggestions(!showValidationSuggestions)}
              >
                {showValidationSuggestions ? '隐藏建议' : '查看建议'}
              </button>
            )}
          </div>
        </motion.div>
      )}

      {/* 新增：验证建议面板 */}
      {showValidationSuggestions && validationSuggestions.length > 0 && (
        <motion.div
          initial={{ opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: 'auto' }}
          exit={{ opacity: 0, height: 0 }}
          className="validation-suggestions"
        >
          <div className="suggestions-header">
            <span>推荐时间范围：</span>
            <button
              className="close-suggestions"
              onClick={() => setShowValidationSuggestions(false)}
            >
              ✕
            </button>
          </div>
          <div className="suggestions-list">
            {validationSuggestions.map((suggestion, index) => (
              <div
                key={index}
                className="suggestion-item"
                onClick={() => applyValidationSuggestion(suggestion)}
              >
                <div className="suggestion-name">{suggestion.name}</div>
                <div className="suggestion-info">
                  <span className="suggestion-range">
                    {suggestion.startDate} 至 {suggestion.endDate}
                  </span>
                  <span className="suggestion-description">{suggestion.description}</span>
                </div>
              </div>
            ))}
          </div>
        </motion.div>
      )}

      {/* 展开内容 */}
      <AnimatePresence>
        {isExpanded && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            className="expanded-content"
          >
            {/* 数据源信息 */}
            {showDataSourceInfo && dataSourceInfo && (
              <div className="data-source-info">
                <h4 className="section-title">📊 数据源信息</h4>
                <div className="data-source-details">
                  <div className="info-item">
                    <span className="info-label">数据源:</span>
                    <span className="info-value">{dataSourceInfo.data_source}</span>
                  </div>
                  <div className="info-item">
                    <span className="info-label">可用范围:</span>
                    <span className="info-value">
                      {dataSourceInfo.earliest_date} 至 {dataSourceInfo.latest_date}
                    </span>
                  </div>
                  <div className="info-item">
                    <span className="info-label">总记录数:</span>
                    <span className="info-value">{dataSourceInfo.total_records.toLocaleString()}</span>
                  </div>
                  <div className="info-item">
                    <span className="info-label">最后更新:</span>
                    <span className="info-value">
                      {new Date(dataSourceInfo.last_updated).toLocaleString()}
                    </span>
                  </div>
                </div>
                <button
                  type="button"
                  className="reset-button"
                  onClick={resetToFullRange}
                  disabled={disabled}
                >
                  重置为全部可用数据
                </button>
              </div>
            )}

            {/* 时间范围建议 */}
            {showSuggestions && suggestions.length > 0 && (
              <div className="suggestions-section">
                <h4 className="section-title">💡 时间范围建议</h4>
                <div className="suggestions-grid">
                  {suggestions.map((suggestion, index) => (
                    <motion.button
                      key={index}
                      type="button"
                      className="suggestion-item"
                      onClick={() => applySuggestion(suggestion)}
                      disabled={disabled}
                      whileHover={{ scale: 1.02 }}
                      whileTap={{ scale: 0.98 }}
                    >
                      <div className="suggestion-name">{suggestion.name}</div>
                      <div className="suggestion-info">
                        <span className="suggestion-range">
                          {suggestion.start_date} 至 {suggestion.end_date}
                        </span>
                        <span className="suggestion-description">{suggestion.description}</span>
                      </div>
                    </motion.button>
                  ))}
                </div>
              </div>
            )}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
};

export default TimeRangeSelector;
