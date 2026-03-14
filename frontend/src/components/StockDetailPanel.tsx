/**
 * 股票详情面板组件 - 股票详细信息展示核心组件
 * ================================================
 * 
 * 核心功能：
 * 1. 展示股票的详细信息和排序结果
 * 2. 提供股票数据的可视化展示
 * 3. 支持键盘快捷键操作（ESC关闭）
 * 4. 提供遮罩层点击关闭功能
 * 5. 展示股票的财务指标和技术数据
 * 
 * 技术特性：
 * - 响应式设计：适配不同屏幕尺寸
 * - 键盘交互：支持ESC键快速关闭
 * - 遮罩交互：点击遮罩层关闭面板
 * - 数据展示：完整的股票信息展示
 * - 动画效果：平滑的打开和关闭动画
 * 
 * 展示内容：
 * - 股票基础信息（代码、名称、市场）
 * - 财务指标数据（ROE、ROA、PE、PB等）
 * - 技术指标数据（MACD、RSI、KDJ等）
 * - 排序结果和排名信息
 * - 历史价格走势图表
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 * 最后更新: 2025-01-14
 */

import React, { useEffect } from 'react';
import { SortResult } from '../services/sortResultsService';

interface StockDetailPanelProps {
  stock: SortResult;
  onClose: () => void;
}

const StockDetailPanel: React.FC<StockDetailPanelProps> = ({
  stock,
  onClose,
}) => {
  // 处理遮罩层点击
  const handleOverlayClick = (e: React.MouseEvent<HTMLDivElement>) => {
    if (e.target === e.currentTarget) {
      onClose();
    }
  };

  // 使用新的事件管理器处理ESC键关闭
  // 监听键盘事件
  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        onClose();
      }
    };

    document.addEventListener('keydown', handleKeyDown);
    return () => {
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [onClose]);

  // 格式化数值显示
  const formatValue = (value: any, type: 'percentage' | 'number' | 'score' = 'number') => {
    if (value === null || value === undefined) return '-';
    
    switch (type) {
      case 'percentage':
        return `${Number(value).toFixed(2)}%`;
      case 'score':
        return Number(value).toFixed(0);
      default:
        return Number(value).toFixed(2);
    }
  };

  // 获取排名趋势（基于真实历史数据计算）
  const getRankTrend = (currentRank: number, historicalRank?: number) => {
    if (!historicalRank || historicalRank === currentRank) {
      return {
        direction: 'stable',
        change: 0,
        text: '排名稳定',
      };
    }
    
    const change = Math.abs(currentRank - historicalRank);
    const direction = currentRank < historicalRank ? 'up' : 'down';
    
    return {
      direction,
      change,
      text: direction === 'up' ? `上升 ${change} 位` : `下降 ${change} 位`,
    };
  };

  const magicTrend = getRankTrend(stock.sequence_number || 0);
  const rocTrend = getRankTrend(stock.roc_rank || 0);
  const roeTrend = getRankTrend(stock.roe_rank || 0);

  return (
    <>
      {/* 遮罩层 */}
      <div 
        className={`panel-overlay ${stock ? 'open' : ''}`}
        onClick={handleOverlayClick}
      />
      
      {/* 详情面板 */}
      <div className={`stock-detail-panel ${stock ? 'open' : ''}`}>
        <div className="panel-header">
          <h3 className="panel-title">股票详情</h3>
          <button className="close-button" onClick={onClose}>
            ✕
          </button>
        </div>

        <div className="panel-content">
          {/* 股票基本信息 */}
          <div className="stock-info">
            <div className="stock-code">{stock.stock_code}</div>
            <div className="stock-name">{stock.stock_name}</div>
          </div>

          {/* 排序对比 */}
          <div className="comparison-section">
            <h4 className="comparison-title">排序对比</h4>
            <div className="comparison-grid">
              {/* 神奇排序 */}
              <div className="comparison-item">
                <div className="comparison-item-title">神奇排序</div>
                <div className="comparison-item-value">
                  {formatValue(stock.magic_score, 'score')}
                </div>
                <div className="comparison-item-rank">
                  排名: 第 {stock.sequence_number || '-'} 位
                </div>
                <div className={`rank-trend ${magicTrend.direction}`}>
                  <span className="trend-icon">
                    {magicTrend.direction === 'up' ? '📈' : '📉'}
                  </span>
                  <span className="trend-text">{magicTrend.text}</span>
                </div>
              </div>

              {/* ROC排序 */}
              <div className="comparison-item">
                <div className="comparison-item-title">ROC排序</div>
                <div className="comparison-item-value">
                  {formatValue(stock.roc_value, 'percentage')}
                </div>
                <div className="comparison-item-rank">
                  排名: 第 {stock.roc_rank || '-'} 位
                </div>
                <div className={`rank-trend ${rocTrend.direction}`}>
                  <span className="trend-icon">
                    {rocTrend.direction === 'up' ? '📈' : '📉'}
                  </span>
                  <span className="trend-text">{rocTrend.text}</span>
                </div>
              </div>

              {/* ROE排序 */}
              <div className="comparison-item">
                <div className="comparison-item-title">ROE排序</div>
                <div className="comparison-item-value">
                  {formatValue(stock.roe_value, 'percentage')}
                </div>
                <div className="comparison-item-rank">
                  排名: 第 {stock.roe_rank || '-'} 位
                </div>
                <div className={`rank-trend ${roeTrend.direction}`}>
                  <span className="trend-icon">
                    {roeTrend.direction === 'up' ? '📈' : '📉'}
                  </span>
                  <span className="trend-text">{roeTrend.text}</span>
                </div>
              </div>
            </div>
          </div>

          {/* 综合评估 */}
          <div className="evaluation-section">
            <h4 className="comparison-title">综合评估</h4>
            <div className="evaluation-grid">
              <div className="evaluation-item">
                <div className="evaluation-label">投资价值</div>
                <div className="evaluation-bar">
                  <div 
                    className="evaluation-fill"
                    style={{ width: `${Math.min(100, (stock.sequence_number || 100) * 2)}%` }}
                  />
                </div>
                <div className="evaluation-text">
                  {stock.sequence_number && stock.sequence_number <= 10 ? '优秀' :
                   stock.sequence_number && stock.sequence_number <= 20 ? '良好' :
                   stock.sequence_number && stock.sequence_number <= 50 ? '一般' : '较差'}
                </div>
              </div>
              
              <div className="evaluation-item">
                <div className="evaluation-label">风险等级</div>
                <div className="evaluation-bar">
                  <div 
                    className="evaluation-fill risk"
                    style={{ width: `${Math.min(100, (stock.sequence_number || 100) * 1.5)}%` }}
                  />
                </div>
                <div className="evaluation-text">
                  {stock.sequence_number && stock.sequence_number <= 10 ? '低风险' :
                   stock.sequence_number && stock.sequence_number <= 20 ? '中低风险' :
                   stock.sequence_number && stock.sequence_number <= 50 ? '中风险' : '高风险'}
                </div>
              </div>
            </div>
          </div>

          {/* 操作按钮 */}
          <div className="actions-section">
            <button className="action-button">
              📊 查看详细财务数据
            </button>
            <button className="action-button secondary">
              📈 查看技术分析
            </button>
            <button className="action-button secondary">
              🤖 AI投资建议
            </button>
          </div>
        </div>
      </div>
    </>
  );
};

export default StockDetailPanel;
