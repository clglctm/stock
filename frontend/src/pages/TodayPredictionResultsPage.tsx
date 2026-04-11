/**
 * 当天预测结果页面 - V4.0 UI 风格
 * ===================
 *
 * 展示当天最新的股票预测结果
 * 作者: 股票分析大师团队
 * 版本: v4.0
 * 更新时间: 2026-03-05
 */

import React, { useState, useEffect, useCallback } from 'react';
import { V4PageWrapper, HolographicCard } from '../components/ui';
import todayStockService, { TodayStock } from '../services/todayStockService';
import '../styles/TodayPredictionResultsPage.css';
import '../styles/v4-shared.css';

interface TodayPredictionResultsPageProps {
  onBackToMain?: () => void;
}

const TodayPredictionResultsPage: React.FC<TodayPredictionResultsPageProps> = () => {
  const [stocks, setStocks] = useState<TodayStock[]>([]);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [latestDate, setLatestDate] = useState<string>('');
  const [copySuccess, setCopySuccess] = useState<boolean>(false);

  // 加载数据
  const loadTodayStocks = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await todayStockService.getLatestStocks(10);
      setStocks(data);
      if (data.length > 0) {
        setLatestDate(data[0].created_at);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : '加载数据失败');
    } finally {
      setLoading(false);
    }
  }, []);

  // 初始化加载数据
  useEffect(() => {
    loadTodayStocks();
  }, [loadTodayStocks]);

  // 复制表格内容
  const handleCopy = useCallback(async () => {
    if (stocks.length === 0) return;

    // 生成表格文本（制表符分隔）
    const header = '股票代码\t股票名称\t涨跌方向\t九转信号\t创建时间\n';
    const rows = stocks.map(stock =>
      `${stock.stock_code}\t${stock.stock_name}\t${stock.direction}\t${stock.nine_turn_signal || '-'}\t${new Date(stock.created_at).toLocaleString()}`
    ).join('\n');

    const textToCopy = header + rows;

    try {
      await navigator.clipboard.writeText(textToCopy);
      setCopySuccess(true);
      console.log('表格内容复制成功');

      // 2秒后恢复
      setTimeout(() => {
        setCopySuccess(false);
      }, 2000);
    } catch (err) {
      console.error('复制失败:', err);
      alert('复制失败，请手动复制');
    }
  }, [stocks]);

  // 获取方向颜色
  const getDirectionColor = (direction: string) => {
    switch (direction) {
      case '上涨':
        return '#f44336'; // 红色
      case '下跌':
        return '#00c853'; // 绿色
      default:
        return '#ffffff'; // 白色
    }
  };

  // 获取方向V4样式
  const getDirectionBadgeClass = (direction: string) => {
    switch (direction) {
      case '上涨':
        return 'v4-badge-red';
      case '下跌':
        return 'v4-badge-green';
      default:
        return 'v4-badge-blue';
    }
  };

  return (
    <V4PageWrapper
      title="当天预测结果"
      subtitle="展示当天最新的股票预测结果"
      showParticles={true}
      particleCount={30}
      backgroundColor="transparent"
    >
      {/* 加载状态 */}
      {loading && (
        <div className="v4-loading-banner v4-glass-blue">
          <span className="v4-loading-icon">🔄</span>
          <span>正在加载当天预测结果...</span>
        </div>
      )}

      {/* 错误提示 */}
      {error && (
        <div className="v4-error-banner v4-glass-orange">
          <span className="v4-error-icon">⚠️</span>
          <span>{error}</span>
        </div>
      )}

      {/* 预测结果表格 */}
      {!loading && stocks.length > 0 && (
        <div className="v4-table-container v4-glass-blue">
          {/* 表格标题栏 */}
          <div className="v4-table-header">
            <div className="v4-table-title">
              <span className="v4-table-title-icon">🎯</span>
              <span className="v4-table-title-text">最新预测结果</span>
            </div>
            <button
              className={`v4-copy-btn v4-glow-blue ${copySuccess ? 'v4-copy-success' : ''}`}
              onClick={handleCopy}
              title="复制表格内容"
            >
              <span className="v4-copy-btn-icon">{copySuccess ? '✅' : '📋'}</span>
              <span className="v4-copy-btn-text">{copySuccess ? '已复制' : '复制表格'}</span>
            </button>
          </div>

          {/* 表格 */}
          <div className="v4-table-scroll-container">
            <table className="v4-results-table">
              <thead>
                <tr>
                  <th>股票代码</th>
                  <th>股票名称</th>
                  <th>涨跌方向</th>
                  <th>九转信号</th>
                  <th>创建时间</th>
                </tr>
              </thead>
              <tbody>
                {stocks.map((stock, index) => (
                  <tr key={index} className="v4-table-row">
                    <td className="v4-cell-code">{stock.stock_code}</td>
                    <td className="v4-cell-name">{stock.stock_name}</td>
                    <td className="v4-cell-direction">
                      <span className={`v4-badge ${getDirectionBadgeClass(stock.direction)}`}>
                        {stock.direction}
                      </span>
                    </td>
                    <td className="v4-cell-signal">{stock.nine_turn_signal || '-'}</td>
                    <td className="v4-cell-date">
                      {new Date(stock.created_at).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* 空状态 */}
      {!loading && stocks.length === 0 && !error && (
        <div className="v4-empty-state v4-glass-purple">
          <div className="v4-empty-icon">📭</div>
          <div className="v4-empty-title">暂无数据</div>
          <div className="v4-empty-description">
            当天还没有生成预测结果，请稍后再来查看
          </div>
        </div>
      )}
    </V4PageWrapper>
  );
};

export default TodayPredictionResultsPage;
