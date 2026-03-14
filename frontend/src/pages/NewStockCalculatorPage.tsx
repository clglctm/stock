/**
 * 打新计算器页面
 * ==============
 *
 * 功能特性：
 * - 新股申购中签率计算
 * - 申购资金需求计算
 * - 中签收益预估
 * - 申购策略建议
 * - 历史数据参考
 *
 * 作者: 股票分析大师团队
 * 版本: v4.0
 * 创建时间: 2025-09-18
 * 更新时间: 2026-03-04 (v4.0 UI 迁移)
 */

import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { V4PageWrapper, HolographicCard } from '../components/ui';
import '../styles/v4-shared.css';

// 数据类型定义
interface NewStockInfo {
  code: string;
  name: string;
  issuePrice: number;
  issueDate: string;
  listingDate: string;
  totalShares: number;
  onlineShares: number;
  market: 'sh' | 'sz' | 'bj';
  subscriptionStartDate: string;
  subscriptionEndDate: string;
}

interface CalculationResult {
  subscriptionAmount: number;
  hitRate: number;
  expectedProfit: number;
  riskLevel: 'low' | 'medium' | 'high';
  recommendation: string;
}

interface HistoricalData {
  stockCode: string;
  stockName: string;
  issuePrice: number;
  listingPrice: number;
  profitRate: number;
  hitRate: number;
  date: string;
}

const NewStockCalculatorPage: React.FC = () => {
  const [stockCode, setStockCode] = useState('');
  const [stockInfo, setStockInfo] = useState<NewStockInfo | null>(null);
  const [subscriptionShares, setSubscriptionShares] = useState(1000);
  const [availableFunds, setAvailableFunds] = useState(100000);
  const [calculationResult, setCalculationResult] = useState<CalculationResult | null>(null);
  const [historicalData, setHistoricalData] = useState<HistoricalData[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  return (
    <V4PageWrapper
      title="打新计算器"
      subtitle="新股申购中签率计算与收益预估系统"
      showParticles={true}
      particleCount={30}
      backgroundColor="subtle"
      contentClassName="v4-calculator-content"
    >
      <style>{`
        .v4-calculator-content {
          padding: 0;
        }

        .v4-header-actions {
          display: flex;
          gap: 1rem;
          justify-content: center;
          margin-bottom: 1.5rem;
        }

        .v4-header-btn {
          padding: 0.625rem 1.25rem;
          background: linear-gradient(135deg, #FAAD14, #D48806);
          border: none;
          border-radius: 20px;
          color: white;
          font-size: 0.875rem;
          font-weight: 600;
          cursor: pointer;
          transition: all 0.3s ease;
        }

        .v4-header-btn:hover:not(:disabled) {
          transform: translateY(-2px);
          box-shadow: 0 4px 12px rgba(250, 173, 20, 0.4);
        }

        .v4-header-btn:disabled {
          opacity: 0.6;
          cursor: not-allowed;
        }

        .v4-input-group {
          display: grid;
          grid-template-columns: 1fr 1fr;
          gap: 1rem;
          margin-bottom: 1.5rem;
        }

        .v4-section {
          background: rgba(255, 255, 255, 0.03);
          border: 1px solid rgba(255, 255, 255, 0.1);
          border-radius: 16px;
          padding: 1.5rem;
          margin-bottom: 1.5rem;
        }

        .v4-section-title {
          font-size: 1.125rem;
          font-weight: 600;
          margin-bottom: 1rem;
        }

        .v4-form-group {
          display: flex;
          flex-direction: column;
          gap: 0.75rem;
        }

        .v4-form-label {
          font-size: 0.875rem;
          color: rgba(255, 255, 255, 0.8);
          margin-bottom: 0.375rem;
        }

        .v4-form-input {
          padding: 0.625rem 1rem;
          background: rgba(255, 255, 255, 0.05);
          border: 1px solid rgba(255, 255, 255, 0.15);
          border-radius: 8px;
          color: white;
          font-size: 1rem;
          transition: all 0.3s ease;
        }

        .v4-form-input:focus {
          outline: none;
          border-color: #FAAD14;
          box-shadow: 0 0 0 3px rgba(250, 173, 20, 0.2);
        }

        .v4-result-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
          gap: 1rem;
        }

        .v4-result-value {
          font-size: 1.125rem;
          font-weight: 600;
          color: white;
        }

        .v4-result-label {
          font-size: 0.875rem;
          color: rgba(255, 255, 255, 0.7);
        }

        .v4-table {
          width: 100%;
          border-collapse: collapse;
        }

        .v4-table th,
        .v4-table td {
          padding: 0.75rem 1rem;
          text-align: left;
          border-bottom: 1px solid rgba(255, 255, 255, 0.1);
        }

        .v4-table th {
          font-size: 0.875rem;
          font-weight: 600;
          color: rgba(255, 255, 255, 0.6);
          background: rgba(255, 255, 255, 0.05);
        }

        .v4-positive {
          color: #52C41A;
        }

        .v4-negative {
          color: #FF4D4F;
        }

        .v4-low-risk {
          color: #52C41A;
        }

        .v4-medium-risk {
          color: #FAAD14;
        }

        .v4-high-risk {
          color: #FF4D4F;
        }

        @media (max-width: 768px) {
          .v4-input-group {
            grid-template-columns: 1fr;
          }

          .v4-result-grid {
            grid-template-columns: 1fr;
          }
        }
      `}</style>

      <div className="new-stock-calculator-page" style={{padding: 0}}>
        {/* 页面头部 */}
        <div className="v4-header-actions">
          <h1 className="v4-page-title v4-gradient-text-orange">🎯 打新计算器</h1>
        </div>

        {/* 错误提示 */}
        {error && (
          <div className="v4-error-banner v4-glass-orange">
            <span className="v4-error-icon">❌</span>
            <span className="v4-error-title">查询失败</span>
            <span>{error}</span>
          </div>
        )}

        {/* 主要内容区 */}
        <div className="v4-content-flow">
          {/* 股票搜索区域 */}
          <HolographicCard
            icon="🔍"
            title="新股信息查询"
            description="输入新股代码查询详细信息"
            glowColor="orange"
            variant="default"
            className="v4-search-card"
          >
            <div className="v4-search-section">
              <h2 className="v4-section-title v4-gradient-text-orange">📋 新股信息查询</h2>
              <div className="v4-search-form">
                <input
                  type="text"
                  value={stockCode}
                  onChange={(e) => setStockCode(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' && stockCode.trim()) {
                      const btn = document.querySelector('.v4-search-btn');
                      if (btn) {
                        btn.click();
                      }
                    }
                  }}
                  placeholder="输入新股代码（如：688001）"
                  className="v4-form-input"
                  maxLength={6}
                />
                <button
                  className="v4-header-btn"
                  onClick={() => {
                    if (stockCode.trim()) {
                      // 这里应该是触发搜索功能，暂时显示提示
                      alert('搜索功能需要后端API支持，请使用主页面功能查询');
                    }
                  }}
                  disabled={!stockCode.trim()}
                >
                  查询新股
                </button>
              </div>
            </div>
          </HolographicCard>

          {/* 新股信息展示 */}
          {stockInfo && (
            <HolographicCard
              icon="📊"
              title="新股基本信息"
              description={stockInfo.name}
              glowColor="orange"
              variant="default"
              className="v4-stock-info-card"
            >
              <div className="v4-stock-info">
                <div className="v4-info-grid">
                  <div className="v4-info-item">
                    <span className="v4-info-label">股票代码</span>
                    <span className="v4-info-value">{stockInfo.code}</span>
                  </div>
                  <div className="v4-info-item">
                    <span className="v4-info-label">股票名称</span>
                    <span className="v4-info-value">{stockInfo.name}</span>
                  </div>
                  <div className="v4-info-item">
                    <span className="v4-info-label">发行价格</span>
                    <span className="v4-info-value">¥{stockInfo.issuePrice}</span>
                  </div>
                  <div className="v4-info-item">
                    <span className="v4-info-label">发行日期</span>
                    <span className="v4-info-value">{stockInfo.issueDate}</span>
                  </div>
                  <div className="v4-info-item">
                    <span className="v4-info-label">上市日期</span>
                    <span className="v4-info-value">{stockInfo.listingDate}</span>
                  </div>
                  <div className="v4-info-item">
                    <span className="v4-info-label">网上发行量</span>
                    <span className="v4-info-value">{(stockInfo.onlineShares / 10000).toFixed(0)}万股</span>
                  </div>
                  <div className="v4-info-item">
                    <span className="v4-info-label">市场</span>
                    <span className="v4-info-value">{stockInfo.market === 'sh' ? '上海' : stockInfo.market === 'sz' ? '深圳' : '北京'}</span>
                  </div>
                </div>
              </div>
            </HolographicCard>
          )}

          {/* 申购计算区域 */}
          <HolographicCard
            icon="💰"
            title="申购计算"
            description="设置申购参数计算中签率"
            glowColor="blue"
            variant="default"
            className="v4-calc-card"
          >
            <div className="v4-calc-section">
              <h2 className="v4-section-title v4-gradient-text-blue">💰 申购计算</h2>
              <div className="v4-form-group">
                <label className="v4-form-label">申购股数（股）</label>
                <input
                  type="number"
                  value={subscriptionShares}
                  onChange={(e) => setSubscriptionShares(Number(e.target.value))}
                  className="v4-form-input"
                  min="1000"
                  step="1000"
                />
                <label className="v4-form-label">可用资金（元）</label>
                <input
                  type="number"
                  value={availableFunds}
                  onChange={(e) => setAvailableFunds(Number(e.target.value))}
                  className="v4-form-input"
                  min="0"
                />
              </div>
            </div>
          </HolographicCard>

          {/* 计算结果展示 */}
          {calculationResult && (
            <HolographicCard
              icon="📈"
              title="计算结果"
              description="中签率、预期收益与投资建议"
              glowColor="cyan"
              variant="default"
              className="v4-result-card"
            >
              <div className="v4-result-grid">
                <div>
                  <span className="v4-result-label">申购金额</span>
                  <span className="v4-result-value">¥{calculationResult.subscriptionAmount.toLocaleString()}</span>
                </div>
                <div>
                  <span className="v4-result-label">预估中签率</span>
                  <span className="v4-result-value">{calculationResult.hitRate.toFixed(2)}%</span>
                </div>
                <div>
                  <span className="v4-result-label">预期收益</span>
                  <span className="v4-result-value">¥{calculationResult.expectedProfit.toLocaleString()}</span>
                </div>
                <div>
                  <span className="v4-result-label">风险等级</span>
                  <span className={`v4-result-value risk-${calculationResult.riskLevel}`}>
                    {calculationResult.riskLevel === 'low' ? '低风险' :
                     calculationResult.riskLevel === 'medium' ? '中风险' : '高风险'}
                  </span>
                </div>
              </div>
            </HolographicCard>
          )}

          {/* 投资建议 */}
          {calculationResult && (
            <HolographicCard
              icon="💡"
              title="投资建议"
              description={`风险等级：${calculationResult.riskLevel}`}
              glowColor="purple"
              variant="default"
              className="v4-strategy-card"
            >
              <div className="v4-strategy-content">
                <div className="v4-strategy-item">
                  <h3 className="v4-strategy-title">💰 资金配置</h3>
                  <p className="v4-strategy-text">
                    建议将可用资金的30-50%用于新股申购，避免全部资金投入单一股票。
                  </p>
                </div>
                <div className="v4-strategy-item">
                  <h3 className="v4-strategy-title">🕐 申购时机</h3>
                  <p className="v4-strategy-text">
                    关注申购开始时间，通常在交易日9:30-15:00之间，建议在开盘后1小时内完成申购。
                  </p>
                </div>
                <div className="v4-strategy-item">
                  <h3 className="v4-strategy-title">🎯 选股策略</h3>
                  <p className="v4-strategy-text">
                    优先选择行业前景好、估值合理的新股，关注发行市盈率与行业平均水平的比较。
                  </p>
                </div>
                <div className="v4-strategy-item">
                  <h3 className="v4-strategy-title">⚠️ 风险提示</h3>
                  <p className="v4-strategy-text">
                    新股申购存在破发风险，建议分散投资，不要将所有资金投入新股申购。
                  </p>
                </div>
              </div>
            </HolographicCard>
          )}

          {/* 历史数据参考 */}
          {historicalData.length > 0 && (
            <HolographicCard
              icon="📜"
              title="历史数据参考"
              description="近期新股申购数据参考"
              glowColor="purple"
              variant="default"
              className="v4-history-card"
            >
              <div className="v4-history-section">
                <h2 className="v4-section-title v4-gradient-text-purple">📜 历史数据参考</h2>
                <table className="v4-table">
                  <thead>
                    <tr>
                      <th>股票代码</th>
                      <th>股票名称</th>
                      <th>发行价</th>
                      <th>上市价</th>
                      <th>涨幅</th>
                      <th>中签率</th>
                      <th>日期</th>
                    </tr>
                  </thead>
                  <tbody>
                    {historicalData.map((item, index) => (
                      <tr key={index}>
                        <td>{item.stockCode}</td>
                        <td>{item.stockName}</td>
                        <td>¥{item.issuePrice}</td>
                        <td>¥{item.listingPrice}</td>
                        <td className={item.profitRate > 0 ? 'v4-positive' : 'v4-negative'}>
                          {item.profitRate > 0 ? '+' : ''}{item.profitRate.toFixed(1)}%
                        </td>
                        <td>{item.hitRate.toFixed(2)}%</td>
                        <td>{item.date}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </HolographicCard>
          )}
        </div>
      </div>
    </V4PageWrapper>
  );
};

export default NewStockCalculatorPage;
