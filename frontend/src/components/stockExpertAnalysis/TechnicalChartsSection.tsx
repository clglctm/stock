/**
 * 技术指标图表模块
 * ================
 * 
 * 展示K线图、MACD、RSI、KDJ、BOLL等技术指标图表
 * 复用TechnicalAnalysisContainer组件
 */

import React from 'react';
import TechnicalAnalysisContainer from '../charts/TechnicalAnalysisContainer';
import './TechnicalChartsSection.css';

interface TechnicalChartsSectionProps {
  stockCode: string;
  stockName: string;
}

const TechnicalChartsSection: React.FC<TechnicalChartsSectionProps> = ({
  stockCode,
  stockName,
}) => {
  if (!stockCode) {
    return null;
  }

  return (
    <div className="technical-charts-section">
      <div className="section-title">技术指标分析</div>
      <TechnicalAnalysisContainer
        stockCode={stockCode}
        stockName={stockName}
        period="daily"
      />
    </div>
  );
};

export default TechnicalChartsSection;
