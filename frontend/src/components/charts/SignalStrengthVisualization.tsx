/**
 * 信号强度可视化组件
 * ==================
 * 
 * 功能特性：
 * - 信号强度仪表盘
 * - 置信度可视化
 * - 风险评估展示
 * - 技术因子雷达图
 * - 实时强度监控
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import React, { useState, useEffect, useRef, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import './SignalStrengthVisualization.css';

// 类型定义
interface SignalStrength {
  strength: number; // 0-100
  confidence: number; // 0-1
  risk_level: 'low' | 'medium' | 'high' | 'critical';
  quality_score: number; // 0-1
  reliability: number; // 0-1
  market_context: string;
  ai_advice: string;
  technical_factors: Record<string, number>;
  fundamental_factors: Record<string, number>;
}

interface TechnicalFactor {
  name: string;
  value: number; // 0-1
  weight: number; // 权重
  description: string;
}

interface SignalStrengthVisualizationProps {
  signalStrength: SignalStrength;
  technicalFactors: TechnicalFactor[];
  showDetails?: boolean;
  showRadarChart?: boolean;
  showGauge?: boolean;
  height?: number;
  className?: string;
}

interface GaugeDimensions {
  centerX: number;
  centerY: number;
  radius: number;
  innerRadius: number;
  outerRadius: number;
}

const SignalStrengthVisualization: React.FC<SignalStrengthVisualizationProps> = ({
  signalStrength,
  technicalFactors = [],
  showDetails = true,
  showRadarChart = true,
  showGauge = true,
  height = 400,
  className = ''
}) => {
  // 状态管理
  const [dimensions, setDimensions] = useState({ width: 0, height });
  const [hoveredFactor, setHoveredFactor] = useState<string | null>(null);
  const [selectedView, setSelectedView] = useState<'gauge' | 'radar' | 'factors'>('gauge');
  
  // 引用
  const containerRef = useRef<HTMLDivElement>(null);
  const gaugeCanvasRef = useRef<HTMLCanvasElement>(null);
  const radarCanvasRef = useRef<HTMLCanvasElement>(null);
  
  // 计算仪表盘尺寸
  const gaugeDimensions: GaugeDimensions = {
    centerX: dimensions.width / 2,
    centerY: dimensions.height / 2,
    radius: Math.min(dimensions.width, dimensions.height) * 0.3,
    innerRadius: Math.min(dimensions.width, dimensions.height) * 0.2,
    outerRadius: Math.min(dimensions.width, dimensions.height) * 0.35
  };
  
  // 获取强度颜色
  const getStrengthColor = useCallback((strength: number) => {
    if (strength >= 80) return '#4CAF50';
    if (strength >= 60) return '#FF9800';
    if (strength >= 40) return '#FF5722';
    return '#F44336';
  }, []);
  
  // 获取风险颜色
  const getRiskColor = useCallback((riskLevel: string) => {
    switch (riskLevel) {
      case 'low': return '#4CAF50';
      case 'medium': return '#FF9800';
      case 'high': return '#FF5722';
      case 'critical': return '#F44336';
      default: return '#666';
    }
  }, []);
  
  // 绘制仪表盘
  const drawGauge = useCallback((ctx: CanvasRenderingContext2D) => {
    const { centerX, centerY, radius, innerRadius, outerRadius } = gaugeDimensions;
    
    // 清空画布
    ctx.clearRect(0, 0, dimensions.width, dimensions.height);
    
    // 绘制背景弧
    ctx.beginPath();
    ctx.arc(centerX, centerY, radius, Math.PI, 2 * Math.PI);
    ctx.strokeStyle = '#333';
    ctx.lineWidth = 20;
    ctx.stroke();
    
    // 绘制强度弧
    const strengthAngle = (signalStrength.strength / 100) * Math.PI;
    ctx.beginPath();
    ctx.arc(centerX, centerY, radius, Math.PI, Math.PI + strengthAngle);
    ctx.strokeStyle = getStrengthColor(signalStrength.strength);
    ctx.lineWidth = 20;
    ctx.lineCap = 'round';
    ctx.stroke();
    
    // 绘制刻度
    for (let i = 0; i <= 10; i++) {
      const angle = Math.PI + (i / 10) * Math.PI;
      const x1 = centerX + Math.cos(angle) * (radius - 10);
      const y1 = centerY + Math.sin(angle) * (radius - 10);
      const x2 = centerX + Math.cos(angle) * (radius + 10);
      const y2 = centerY + Math.sin(angle) * (radius + 10);
      
      ctx.beginPath();
      ctx.moveTo(x1, y1);
      ctx.lineTo(x2, y2);
      ctx.strokeStyle = '#666';
      ctx.lineWidth = 2;
      ctx.stroke();
      
      // 绘制刻度标签
      if (i % 2 === 0) {
        const labelX = centerX + Math.cos(angle) * (radius + 25);
        const labelY = centerY + Math.sin(angle) * (radius + 25);
        
        ctx.fillStyle = '#ccc';
        ctx.font = '12px Arial';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText((i * 10).toString(), labelX, labelY);
      }
    }
    
    // 绘制中心圆
    ctx.beginPath();
    ctx.arc(centerX, centerY, innerRadius, 0, 2 * Math.PI);
    ctx.fillStyle = '#1a1a1a';
    ctx.fill();
    ctx.strokeStyle = '#444';
    ctx.lineWidth = 2;
    ctx.stroke();
    
    // 绘制强度数值
    ctx.fillStyle = '#fff';
    ctx.font = 'bold 24px Arial';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(signalStrength.strength.toFixed(1), centerX, centerY - 10);
    
    // 绘制强度标签
    ctx.fillStyle = '#888';
    ctx.font = '14px Arial';
    ctx.fillText('强度', centerX, centerY + 15);
    
    // 绘制指针
    const pointerAngle = Math.PI + strengthAngle;
    const pointerLength = radius - 30;
    const pointerX = centerX + Math.cos(pointerAngle) * pointerLength;
    const pointerY = centerY + Math.sin(pointerAngle) * pointerLength;
    
    ctx.beginPath();
    ctx.moveTo(centerX, centerY);
    ctx.lineTo(pointerX, pointerY);
    ctx.strokeStyle = '#fff';
    ctx.lineWidth = 3;
    ctx.stroke();
    
    // 绘制指针端点
    ctx.beginPath();
    ctx.arc(pointerX, pointerY, 4, 0, 2 * Math.PI);
    ctx.fillStyle = '#fff';
    ctx.fill();
  }, [signalStrength.strength, gaugeDimensions, dimensions, getStrengthColor]);
  
  // 绘制雷达图
  const drawRadarChart = useCallback((ctx: CanvasRenderingContext2D) => {
    if (!technicalFactors.length) return;
    
    const centerX = dimensions.width / 2;
    const centerY = dimensions.height / 2;
    const radius = Math.min(dimensions.width, dimensions.height) * 0.35;
    
    ctx.clearRect(0, 0, dimensions.width, dimensions.height);
    
    // 绘制网格
    for (let i = 1; i <= 5; i++) {
      const gridRadius = (radius * i) / 5;
      ctx.beginPath();
      ctx.arc(centerX, centerY, gridRadius, 0, 2 * Math.PI);
      ctx.strokeStyle = '#333';
      ctx.lineWidth = 1;
      ctx.stroke();
    }
    
    // 绘制轴线
    const angleStep = (2 * Math.PI) / technicalFactors.length;
    technicalFactors.forEach((factor, index) => {
      const angle = index * angleStep - Math.PI / 2;
      const x = centerX + Math.cos(angle) * radius;
      const y = centerY + Math.sin(angle) * radius;
      
      ctx.beginPath();
      ctx.moveTo(centerX, centerY);
      ctx.lineTo(x, y);
      ctx.strokeStyle = '#444';
      ctx.lineWidth = 1;
      ctx.stroke();
      
      // 绘制因子标签
      const labelX = centerX + Math.cos(angle) * (radius + 30);
      const labelY = centerY + Math.sin(angle) * (radius + 30);
      
      ctx.fillStyle = '#ccc';
      ctx.font = '12px Arial';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(factor.name, labelX, labelY);
    });
    
    // 绘制数据多边形
    ctx.beginPath();
    technicalFactors.forEach((factor, index) => {
      const angle = index * angleStep - Math.PI / 2;
      const valueRadius = (radius * factor.value);
      const x = centerX + Math.cos(angle) * valueRadius;
      const y = centerY + Math.sin(angle) * valueRadius;
      
      if (index === 0) {
        ctx.moveTo(x, y);
      } else {
        ctx.lineTo(x, y);
      }
    });
    ctx.closePath();
    
    // 填充数据区域
    ctx.fillStyle = 'rgba(33, 150, 243, 0.2)';
    ctx.fill();
    
    // 绘制数据边框
    ctx.strokeStyle = '#2196F3';
    ctx.lineWidth = 2;
    ctx.stroke();
    
    // 绘制数据点
    technicalFactors.forEach((factor, index) => {
      const angle = index * angleStep - Math.PI / 2;
      const valueRadius = (radius * factor.value);
      const x = centerX + Math.cos(angle) * valueRadius;
      const y = centerY + Math.sin(angle) * valueRadius;
      
      ctx.beginPath();
      ctx.arc(x, y, 4, 0, 2 * Math.PI);
      ctx.fillStyle = '#2196F3';
      ctx.fill();
      ctx.strokeStyle = '#fff';
      ctx.lineWidth = 2;
      ctx.stroke();
    });
  }, [technicalFactors, dimensions]);
  
  // 更新尺寸
  useEffect(() => {
    const updateDimensions = () => {
      if (containerRef.current) {
        const rect = containerRef.current.getBoundingClientRect();
        setDimensions(prev => ({
          ...prev,
          width: rect.width
        }));
      }
    };
    
    updateDimensions();
    window.addEventListener('resize', updateDimensions);
    
    return () => {
      window.removeEventListener('resize', updateDimensions);
    };
  }, []);
  
  // 绘制图表
  useEffect(() => {
    if (selectedView === 'gauge' && gaugeCanvasRef.current) {
      const ctx = gaugeCanvasRef.current.getContext('2d');
      if (ctx) {
        drawGauge(ctx);
      }
    }
    
    if (selectedView === 'radar' && radarCanvasRef.current) {
      const ctx = radarCanvasRef.current.getContext('2d');
      if (ctx) {
        drawRadarChart(ctx);
      }
    }
  }, [selectedView, drawGauge, drawRadarChart, dimensions]);
  
  return (
    <div className={`signal-strength-visualization ${className}`} ref={containerRef}>
      {/* 视图选择器 */}
      <div className="view-selector">
        <button
          className={`view-btn ${selectedView === 'gauge' ? 'active' : ''}`}
          onClick={() => setSelectedView('gauge')}
        >
          仪表盘
        </button>
        <button
          className={`view-btn ${selectedView === 'radar' ? 'active' : ''}`}
          onClick={() => setSelectedView('radar')}
        >
          雷达图
        </button>
        <button
          className={`view-btn ${selectedView === 'factors' ? 'active' : ''}`}
          onClick={() => setSelectedView('factors')}
        >
          因子详情
        </button>
      </div>
      
      {/* 仪表盘视图 */}
      <AnimatePresence>
        {selectedView === 'gauge' && (
          <motion.div
            className="gauge-view"
            initial={{ opacity: 0, scale: 0.8 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.8 }}
            transition={{ duration: 0.3 }}
          >
            <canvas
              ref={gaugeCanvasRef}
              width={dimensions.width}
              height={dimensions.height}
              className="gauge-canvas"
            />
            
            {/* 强度信息 */}
            <div className="strength-info">
              <div className="strength-metric">
                <span className="metric-label">信号强度</span>
                <span className="metric-value" style={{ color: getStrengthColor(signalStrength.strength) }}>
                  {signalStrength.strength.toFixed(1)}
                </span>
              </div>
              
              <div className="strength-metric">
                <span className="metric-label">置信度</span>
                <span className="metric-value">
                  {(signalStrength.confidence * 100).toFixed(1)}%
                </span>
              </div>
              
              <div className="strength-metric">
                <span className="metric-label">质量得分</span>
                <span className="metric-value">
                  {(signalStrength.quality_score * 100).toFixed(1)}%
                </span>
              </div>
              
              <div className="strength-metric">
                <span className="metric-label">可靠性</span>
                <span className="metric-value">
                  {(signalStrength.reliability * 100).toFixed(1)}%
                </span>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
      
      {/* 雷达图视图 */}
      <AnimatePresence>
        {selectedView === 'radar' && (
          <motion.div
            className="radar-view"
            initial={{ opacity: 0, scale: 0.8 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.8 }}
            transition={{ duration: 0.3 }}
          >
            <canvas
              ref={radarCanvasRef}
              width={dimensions.width}
              height={dimensions.height}
              className="radar-canvas"
            />
            
            {/* 技术因子图例 */}
            <div className="factor-legend">
              {technicalFactors.map((factor, index) => (
                <div
                  key={factor.name}
                  className="legend-item"
                  onMouseEnter={() => setHoveredFactor(factor.name)}
                  onMouseLeave={() => setHoveredFactor(null)}
                >
                  <div className="legend-color" style={{ backgroundColor: '#2196F3' }} />
                  <span className="legend-label">{factor.name}</span>
                  <span className="legend-value">{(factor.value * 100).toFixed(1)}%</span>
                </div>
              ))}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
      
      {/* 因子详情视图 */}
      <AnimatePresence>
        {selectedView === 'factors' && (
          <motion.div
            className="factors-view"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 20 }}
            transition={{ duration: 0.3 }}
          >
            <div className="factors-grid">
              {technicalFactors.map((factor) => (
                <div
                  key={factor.name}
                  className="factor-card"
                  onMouseEnter={() => setHoveredFactor(factor.name)}
                  onMouseLeave={() => setHoveredFactor(null)}
                >
                  <div className="factor-header">
                    <h4 className="factor-name">{factor.name}</h4>
                    <span className="factor-weight">权重: {(factor.weight * 100).toFixed(0)}%</span>
                  </div>
                  
                  <div className="factor-progress">
                    <div className="progress-bar">
                      <div
                        className="progress-fill"
                        style={{
                          width: `${factor.value * 100}%`,
                          backgroundColor: getStrengthColor(factor.value * 100)
                        }}
                      />
                    </div>
                    <span className="progress-value">{(factor.value * 100).toFixed(1)}%</span>
                  </div>
                  
                  <p className="factor-description">{factor.description}</p>
                </div>
              ))}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
      
      {/* 详细信息面板 */}
      {showDetails && (
        <div className="details-panel">
          <div className="panel-section">
            <h4>风险评估</h4>
            <div className="risk-indicator">
              <div
                className="risk-level"
                style={{ backgroundColor: getRiskColor(signalStrength.risk_level) }}
              >
                {signalStrength.risk_level.toUpperCase()}
              </div>
              <span className="risk-description">
                {signalStrength.risk_level === 'low' && '低风险，信号可靠'}
                {signalStrength.risk_level === 'medium' && '中等风险，需要关注'}
                {signalStrength.risk_level === 'high' && '高风险，谨慎操作'}
                {signalStrength.risk_level === 'critical' && '极高风险，建议避免'}
              </span>
            </div>
          </div>
          
          <div className="panel-section">
            <h4>市场环境</h4>
            <p className="market-context">{signalStrength.market_context}</p>
          </div>
          
          <div className="panel-section">
            <h4>AI建议</h4>
            <div className="ai-advice">
              <div className="advice-icon">🤖</div>
              <p>{signalStrength.ai_advice}</p>
            </div>
          </div>
        </div>
      )}
      
      {/* 悬停提示 */}
      <AnimatePresence>
        {hoveredFactor && (
          <motion.div
            className="factor-tooltip"
            initial={{ opacity: 0, scale: 0.8 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.8 }}
          >
            {technicalFactors.find(f => f.name === hoveredFactor) && (
              <>
                <h5>{hoveredFactor}</h5>
                <p>{technicalFactors.find(f => f.name === hoveredFactor)?.description}</p>
                <div className="tooltip-metrics">
                  <span>数值: {(technicalFactors.find(f => f.name === hoveredFactor)?.value || 0) * 100}%</span>
                  <span>权重: {(technicalFactors.find(f => f.name === hoveredFactor)?.weight || 0) * 100}%</span>
                </div>
              </>
            )}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
};

export default SignalStrengthVisualization;
