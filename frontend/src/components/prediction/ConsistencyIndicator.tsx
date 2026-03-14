/**
 * 一致性指示器组件
 * 可视化展示分类和回归的一致性评分
 */

import React from 'react';

interface ConsistencyIndicatorProps {
  score: number;  // 0-1
  showLabel?: boolean;
}

const ConsistencyIndicator: React.FC<ConsistencyIndicatorProps> = ({
  score,
  showLabel = true
}) => {
  const getColor = (score: number): string => {
    if (score >= 0.8) return '#00ff88';  // 绿色 - 优秀
    if (score >= 0.5) return '#ffaa00';  // 黄色 - 中等
    return '#ff4444';  // 红色 - 差
  };

  const getLabel = (score: number): string => {
    if (score >= 0.9) return '完美一致';
    if (score >= 0.8) return '高度一致';
    if (score >= 0.6) return '基本一致';
    if (score >= 0.4) return '有分歧';
    return '差异较大';
  };

  const getIcon = (score: number): string => {
    if (score >= 0.8) return '✓';
    if (score >= 0.5) return '~';
    return '✗';
  };

  const color = getColor(score);
  const percentage = Math.round(score * 100);

  return (
    <div style={{
      display: 'inline-flex',
      alignItems: 'center',
      gap: '10px'
    }}>
      {/* 环形进度 */}
      <div style={{
        position: 'relative',
        width: '60px',
        height: '60px'
      }}>
        {/* 背景圆 */}
        <svg width="60" height="60" style={{ transform: 'rotate(-90deg)' }}>
          <circle
            cx="30"
            cy="30"
            r="25"
            fill="none"
            stroke="rgba(255, 255, 255, 0.1)"
            strokeWidth="5"
          />
          {/* 进度圆 */}
          <circle
            cx="30"
            cy="30"
            r="25"
            fill="none"
            stroke={color}
            strokeWidth="5"
            strokeDasharray={`${2 * Math.PI * 25 * score} ${2 * Math.PI * 25}`}
            strokeLinecap="round"
            style={{ transition: 'stroke-dasharray 0.5s ease' }}
          />
        </svg>
        
        {/* 中心文字 */}
        <div style={{
          position: 'absolute',
          top: '50%',
          left: '50%',
          transform: 'translate(-50%, -50%)',
          fontSize: '16px',
          fontWeight: '700',
          color: color
        }}>
          {percentage}
        </div>
      </div>

      {/* 标签 */}
      {showLabel && (
        <div>
          <div style={{
            color: color,
            fontSize: '14px',
            fontWeight: '600',
            marginBottom: '2px'
          }}>
            {getIcon(score)} {getLabel(score)}
          </div>
          <div style={{
            color: '#888',
            fontSize: '11px'
          }}>
            一致性评分
          </div>
        </div>
      )}
    </div>
  );
};

export default ConsistencyIndicator;

