/**
 * 神奇排序错误分析组件
 * ===================
 * 
 * 专门用于分析神奇排序批量更新过程中的错误：
 * 1. 错误分类统计
 * 2. 失败原因分析
 * 3. 改进建议生成
 * 4. 详细错误信息展示
 * 
 * 特点：
 * - 智能错误分类
 * - 失败原因详细分析
 * - 提供改进建议
 * - 支持错误筛选和搜索
 * 
 * 作者: 股票分析大师团队
 * 版本: v4.0
 * 创建时间: 2025-01-25
 */

import React, { useState, useMemo } from 'react';
import { motion } from 'framer-motion';
import '../../styles/magic-sort-error-analyzer.css';

interface MagicSortErrorAnalyzerProps {
  stageResults: {
    stockDataUpdate: StageResult;
    rocCalculation: StageResult;
    roeCalculation: StageResult;
    magicSortUpdate: StageResult;
  };
  totalErrors: number;
  className?: string;
}

interface StageResult {
  stageName: string;
  status: 'completed' | 'failed';
  processedStocks: number;
  successCount: number;
  errorCount: number;
  executionTime: number;
  errors?: Array<{
    stockCode: string;
    reason: string;
    timestamp: string;
  }>;
}

interface ErrorCategory {
  category: string;
  count: number;
  percentage: number;
  description: string;
  icon: string;
  color: string;
  examples: string[];
}

const MagicSortErrorAnalyzer: React.FC<MagicSortErrorAnalyzerProps> = ({
  stageResults,
  totalErrors,
  className = ''
}) => {
  const [selectedStage, setSelectedStage] = useState<string>('all');
  const [selectedCategory, setSelectedCategory] = useState<string>('all');
  const [searchTerm, setSearchTerm] = useState('');

  // 收集所有错误
  const allErrors = useMemo(() => {
    const errors: Array<{
      stockCode: string;
      reason: string;
      timestamp: string;
      stage: string;
      category: string;
    }> = [];

    Object.entries(stageResults).forEach(([stageKey, stageResult]) => {
      if (stageResult.errors) {
        stageResult.errors.forEach(error => {
          const category = categorizeError(error.reason);
          errors.push({
            ...error,
            stage: stageResult.stageName,
            category
          });
        });
      }
    });

    return errors;
  }, [stageResults]);

  // 错误分类函数
  const categorizeError = (reason: string): string => {
    const reasonLower = reason.toLowerCase();
    
    if (reasonLower.includes('网络') || reasonLower.includes('timeout') || reasonLower.includes('连接')) {
      return 'network';
    } else if (reasonLower.includes('数据') || reasonLower.includes('格式') || reasonLower.includes('解析')) {
      return 'data';
    } else if (reasonLower.includes('计算') || reasonLower.includes('分母') || reasonLower.includes('除零')) {
      return 'calculation';
    } else if (reasonLower.includes('数据库') || reasonLower.includes('sql') || reasonLower.includes('事务')) {
      return 'database';
    } else if (reasonLower.includes('验证') || reasonLower.includes('必填') || reasonLower.includes('缺失')) {
      return 'validation';
    } else {
      return 'other';
    }
  };

  // 错误分类统计
  const errorCategories = useMemo((): ErrorCategory[] => {
    const categoryMap = new Map<string, number>();
    
    allErrors.forEach(error => {
      categoryMap.set(error.category, (categoryMap.get(error.category) || 0) + 1);
    });

    const categories: ErrorCategory[] = [
      {
        category: 'network',
        count: categoryMap.get('network') || 0,
        percentage: ((categoryMap.get('network') || 0) / totalErrors) * 100,
        description: '网络连接和数据获取错误',
        icon: '🌐',
        color: '#ff9800',
        examples: ['网络超时', '连接失败', 'API限制']
      },
      {
        category: 'data',
        count: categoryMap.get('data') || 0,
        percentage: ((categoryMap.get('data') || 0) / totalErrors) * 100,
        description: '数据格式和解析错误',
        icon: '📊',
        color: '#2196f3',
        examples: ['数据格式错误', '字段缺失', '数据类型不匹配']
      },
      {
        category: 'calculation',
        count: categoryMap.get('calculation') || 0,
        percentage: ((categoryMap.get('calculation') || 0) / totalErrors) * 100,
        description: 'ROC/ROE计算错误',
        icon: '🧮',
        color: '#9c27b0',
        examples: ['分母为零', '计算异常', '数值溢出']
      },
      {
        category: 'database',
        count: categoryMap.get('database') || 0,
        percentage: ((categoryMap.get('database') || 0) / totalErrors) * 100,
        description: '数据库操作错误',
        icon: '🗄️',
        color: '#f44336',
        examples: ['连接失败', '事务回滚', '约束违反']
      },
      {
        category: 'validation',
        count: categoryMap.get('validation') || 0,
        percentage: ((categoryMap.get('validation') || 0) / totalErrors) * 100,
        description: '数据验证错误',
        icon: '✅',
        color: '#4caf50',
        examples: ['必填字段缺失', '数据范围错误', '格式验证失败']
      },
      {
        category: 'other',
        count: categoryMap.get('other') || 0,
        percentage: ((categoryMap.get('other') || 0) / totalErrors) * 100,
        description: '其他未知错误',
        icon: '❓',
        color: '#607d8b',
        examples: ['未知错误', '系统异常', '配置错误']
      }
    ];

    return categories.filter(cat => cat.count > 0);
  }, [allErrors, totalErrors]);

  // 过滤错误
  const filteredErrors = useMemo(() => {
    return allErrors.filter(error => {
      const stageMatch = selectedStage === 'all' || error.stage === selectedStage;
      const categoryMatch = selectedCategory === 'all' || error.category === selectedCategory;
      const searchMatch = searchTerm === '' || 
        error.stockCode.toLowerCase().includes(searchTerm.toLowerCase()) ||
        error.reason.toLowerCase().includes(searchTerm.toLowerCase());
      
      return stageMatch && categoryMatch && searchMatch;
    });
  }, [allErrors, selectedStage, selectedCategory, searchTerm]);

  // 获取改进建议
  const getRecommendations = (): string[] => {
    const recommendations: string[] = [];
    
    errorCategories.forEach(category => {
      switch (category.category) {
        case 'network':
          recommendations.push('检查网络连接，考虑增加重试机制');
          recommendations.push('优化数据获取策略，避免API限制');
          break;
        case 'data':
          recommendations.push('增强数据验证和清洗机制');
          recommendations.push('完善数据源适配器，处理格式变化');
          break;
        case 'calculation':
          recommendations.push('增加计算前的数据有效性检查');
          recommendations.push('优化ROC/ROE计算公式，处理边界情况');
          break;
        case 'database':
          recommendations.push('优化数据库连接池配置');
          recommendations.push('增加数据库事务重试机制');
          break;
        case 'validation':
          recommendations.push('完善数据验证规则');
          recommendations.push('增加缺失数据的自动填充机制');
          break;
      }
    });

    return [...new Set(recommendations)];
  };

  return (
    <motion.div
      initial={{ opacity: 0, height: 0 }}
      animate={{ opacity: 1, height: 'auto' }}
      exit={{ opacity: 0, height: 0 }}
      className={`magic-sort-error-analyzer ${className}`}
    >
      <div className="error-analyzer-header">
        <h4>🔍 失败原因分析</h4>
        <div className="error-summary">
          共发现 <span className="error-count">{totalErrors}</span> 个错误
        </div>
      </div>

      {/* 错误分类统计 */}
      <div className="error-categories">
        <h5>错误分类统计</h5>
        <div className="categories-grid">
          {errorCategories.map((category, index) => (
            <motion.div
              key={category.category}
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ delay: index * 0.1 }}
              className={`category-card ${selectedCategory === category.category ? 'selected' : ''}`}
              onClick={() => setSelectedCategory(
                selectedCategory === category.category ? 'all' : category.category
              )}
              style={{ borderLeftColor: category.color }}
            >
              <div className="category-header">
                <span className="category-icon">{category.icon}</span>
                <span className="category-name">{category.description}</span>
              </div>
              <div className="category-stats">
                <span className="category-count">{category.count}</span>
                <span className="category-percentage">
                  ({category.percentage.toFixed(1)}%)
                </span>
              </div>
              <div className="category-examples">
                {category.examples.slice(0, 2).join('、')}
              </div>
            </motion.div>
          ))}
        </div>
      </div>

      {/* 过滤和搜索 */}
      <div className="error-filters">
        <div className="filter-group">
          <label>阶段筛选：</label>
          <select
            value={selectedStage}
            onChange={(e) => setSelectedStage(e.target.value)}
          >
            <option value="all">所有阶段</option>
            <option value={stageResults.stockDataUpdate.stageName}>
              {stageResults.stockDataUpdate.stageName}
            </option>
            <option value={stageResults.rocCalculation.stageName}>
              {stageResults.rocCalculation.stageName}
            </option>
            <option value={stageResults.roeCalculation.stageName}>
              {stageResults.roeCalculation.stageName}
            </option>
            <option value={stageResults.magicSortUpdate.stageName}>
              {stageResults.magicSortUpdate.stageName}
            </option>
          </select>
        </div>
        
        <div className="filter-group">
          <label>搜索：</label>
          <input
            type="text"
            placeholder="搜索股票代码或错误原因..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
          />
        </div>
      </div>

      {/* 详细错误列表 */}
      <div className="error-details">
        <h5>详细错误信息</h5>
        <div className="errors-list">
          {filteredErrors.length === 0 ? (
            <div className="no-errors">
              没有找到匹配的错误信息
            </div>
          ) : (
            filteredErrors.map((error, index) => (
              <motion.div
                key={`${error.stockCode}-${index}`}
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: index * 0.05 }}
                className="error-detail-item"
              >
                <div className="error-item-header">
                  <span className="error-stock-code">{error.stockCode}</span>
                  <span className="error-stage">{error.stage}</span>
                  <span className="error-time">
                    {new Date(error.timestamp).toLocaleString()}
                  </span>
                </div>
                <div className="error-reason">{error.reason}</div>
                <div className="error-category">
                  分类：{errorCategories.find(cat => cat.category === error.category)?.description || '未知'}
                </div>
              </motion.div>
            ))
          )}
        </div>
      </div>

      {/* 改进建议 */}
      <div className="recommendations">
        <h5>💡 改进建议</h5>
        <div className="recommendations-list">
          {getRecommendations().map((recommendation, index) => (
            <motion.div
              key={index}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: index * 0.1 }}
              className="recommendation-item"
            >
              <span className="recommendation-icon">💡</span>
              <span className="recommendation-text">{recommendation}</span>
            </motion.div>
          ))}
        </div>
      </div>
    </motion.div>
  );
};

export default MagicSortErrorAnalyzer;
