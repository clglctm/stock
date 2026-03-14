/**
 * 图表图例组件 - 极简版
 * ====================
 * 
 * 功能特性：
 * - 极简的图例显示
 * - 支持基本的显示/隐藏切换
 * - 紧凑的横向布局
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.2
 * 创建时间: 2025-01-14
 */

import React from 'react';
import './ChartLegend.css';

// 图例项接口
export interface LegendItem {
  id: string;
  name: string;
  color: string;
  type: 'line' | 'histogram' | 'area' | 'candlestick';
  visible: boolean;
}

// 组件属性接口
export interface ChartLegendProps {
  items: LegendItem[];
  onToggleVisibility?: (itemId: string) => void;
  className?: string;
}

const ChartLegend: React.FC<ChartLegendProps> = ({
  items,
  onToggleVisibility,
  className = ''
}) => {
  const handleItemClick = (itemId: string) => {
    if (onToggleVisibility) {
      onToggleVisibility(itemId);
    }
  };

  const renderLegendIcon = (item: LegendItem) => {
    const baseStyle = {
      backgroundColor: item.color,
      border: `1px solid ${item.color}`,
      opacity: item.visible ? 1 : 0.3
    };

    switch (item.type) {
      case 'line':
        return <div className="legend-icon line-icon" style={baseStyle} />;
      case 'histogram':
        return <div className="legend-icon histogram-icon" style={baseStyle} />;
      case 'area':
        return <div className="legend-icon area-icon" style={baseStyle} />;
      case 'candlestick':
        return <div className="legend-icon candlestick-icon" style={baseStyle} />;
      default:
        return <div className="legend-icon default-icon" style={baseStyle} />;
    }
  };

  return (
    <div className={`chart-legend ${className}`}>
      <div className="legend-content">
        <div className="legend-grid">
          {items.map((item) => (
            <div 
              key={item.id}
              className={`legend-item ${!item.visible ? 'disabled' : ''}`}
              onClick={() => handleItemClick(item.id)}
              title={item.name}
            >
              <div className="legend-item-content">
                {renderLegendIcon(item)}
                <span className="legend-item-name">{item.name}</span>
                <span className="legend-item-status">
                  {item.visible ? '✓' : '✗'}
                </span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default ChartLegend;
