/**
 * 短线技术选股页面
 * ================
 * 
 * 功能：
 * 1. 显示"巨力飞天选股清单"卡片
 * 2. 标题栏：左侧标题，右侧"重新选股"按钮 + 时间选择器
 * 3. 表格展示选股清单
 * 4. 进度提示
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2026-01-26
 */

import React, { useState, useEffect, useCallback, useRef } from 'react';
import shortTermTechnicalService, {
  ShortTermInvestingItem,
  ProgressResponse,
} from '../services/shortTermTechnicalService';
import './ShortTermTechnicalPage.css';

interface ShortTermTechnicalPageProps {
  technique?: string;
}

const ShortTermTechnicalPage: React.FC<ShortTermTechnicalPageProps> = ({
  technique = '巨力飞天',
}) => {
  const [stockList, setStockList] = useState<ShortTermInvestingItem[]>([]);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedDate, setSelectedDate] = useState<string | null>(null);
  const [availableDates, setAvailableDates] = useState<string[]>([]);
  const [filterTime, setFilterTime] = useState<string | null>(null);
  const [isReselecting, setIsReselecting] = useState<boolean>(false);
  const [progress, setProgress] = useState<ProgressResponse | null>(null);
  const [taskId, setTaskId] = useState<string | null>(null);
  const progressIntervalRef = useRef<NodeJS.Timeout | null>(null);

  // 加载选股清单
  const loadStockList = useCallback(async (date?: string) => {
    setLoading(true);
    setError(null);

    try {
      const result = await shortTermTechnicalService.getStockList(technique, date);
      
      if (result.success) {
        setStockList(result.data);
        setSelectedDate(result.selected_date || null);
        
        // 提取所有可用日期和筛选时间
        const dates = new Set<string>();
        let latestTime: string | null = null;
        result.data.forEach(item => {
          if (item.created_at) {
            const dateStr = item.created_at.split('T')[0];
            dates.add(dateStr);
            // 获取最新的创建时间
            if (!latestTime || item.created_at > latestTime) {
              latestTime = item.created_at;
            }
          }
        });
        setAvailableDates(Array.from(dates).sort().reverse());
        // 如果有数据，设置筛选时间（使用第一条记录的创建时间，或选中的日期对应的第一条记录）
        if (result.data.length > 0) {
          const firstItem = result.data[0];
          setFilterTime(firstItem.created_at);
        } else {
          setFilterTime(null);
        }
      } else {
        setError(result.message || '获取选股清单失败');
      }
    } catch (err: any) {
      console.error('加载选股清单失败:', err);
      setError(err.message || '加载选股清单失败');
    } finally {
      setLoading(false);
    }
  }, [technique]);

  // 初始加载
  useEffect(() => {
    loadStockList();
  }, [loadStockList]);

  // 处理日期选择
  const handleDateChange = useCallback((date: string) => {
    setSelectedDate(date);
    loadStockList(date);
  }, [loadStockList]);

  // 处理重新选股
  const handleReselect = useCallback(async () => {
    if (isReselecting) return;

    setIsReselecting(true);
    setError(null);
    setProgress(null);

    try {
      const result = await shortTermTechnicalService.reselectStocks(technique);
      
      if (result.success && result.task_id) {
        setTaskId(result.task_id);
        
        // 开始轮询进度
        const pollProgress = async () => {
          try {
            const progressResult = await shortTermTechnicalService.getProgress(result.task_id!);
            setProgress(progressResult);
            
            // 如果任务完成或失败，停止轮询并重新加载列表
            if (progressResult.status === 'completed' || progressResult.status === 'failed') {
              if (progressIntervalRef.current) {
                clearInterval(progressIntervalRef.current);
                progressIntervalRef.current = null;
              }
              
              // 任务完成后重新加载列表
              if (progressResult.status === 'completed') {
                setTimeout(() => {
                  loadStockList();
                }, 1000);
              }
              
              setIsReselecting(false);
            }
          } catch (err) {
            console.error('查询进度失败:', err);
          }
        };
        
        // 立即查询一次
        pollProgress();
        
        // 每2秒轮询一次
        progressIntervalRef.current = setInterval(pollProgress, 2000);
      } else {
        setError(result.message || '启动选股任务失败');
        setIsReselecting(false);
      }
    } catch (err: any) {
      console.error('启动选股任务失败:', err);
      setError(err.message || '启动选股任务失败');
      setIsReselecting(false);
    }
  }, [technique, isReselecting, loadStockList]);

  // 清理定时器
  useEffect(() => {
    return () => {
      if (progressIntervalRef.current) {
        clearInterval(progressIntervalRef.current);
      }
    };
  }, []);

  return (
    <div className="short-term-technical-page">
      {/* 卡片容器 */}
      <div className="analysis-section">
        {/* 标题栏 */}
        <div className="analysis-section-header">
          <h2>{technique}选股清单</h2>
          <div className="header-right">
            <div className="batch-time-container">
                  {stockList.length > 0 && (
                <>
                  <span className="stock-count">
                    股票数量：{stockList.length}
                  </span>
                  {filterTime && (
                    <span className="batch-time">
                      筛选时间：{new Date(filterTime).toLocaleString()}
                    </span>
                  )}
                </>
              )}
            </div>
            <div className="card-actions">
              {/* 时间选择器 */}
              <select
                className="date-selector"
                value={selectedDate || ''}
                onChange={(e) => handleDateChange(e.target.value)}
                disabled={loading || isReselecting}
              >
                <option value="">最新日期</option>
                {availableDates.map(date => (
                  <option key={date} value={date}>
                    {date}
                  </option>
                ))}
              </select>
              
              {/* 重新选股按钮 */}
              <button
                className="reselect-button"
                onClick={handleReselect}
                disabled={loading || isReselecting}
              >
                {isReselecting ? '选股中...' : '重新选股'}
              </button>
            </div>
          </div>
        </div>

        {/* 进度提示 */}
        {progress && (
          <div className="progress-container">
            <div className="progress-bar">
              <div
                className="progress-fill"
                style={{ width: `${progress.progress}%` }}
              />
            </div>
            <div className="progress-info">
              <span>{progress.message || `处理中: ${progress.current}/${progress.total}`}</span>
              <span>已找到: {progress.found} 只</span>
            </div>
          </div>
        )}

        {/* 错误提示 */}
        {error && (
          <div className="error-message">
            {error}
          </div>
        )}

        {/* 表格 */}
        <div className="strong-signal-table-container">
          {loading && stockList.length === 0 ? (
            <div className="magic-nine-turn-table-loading">
              <div className="loading-spinner" />
              <p>正在加载数据...</p>
            </div>
          ) : stockList.length === 0 ? (
            <div className="magic-nine-turn-table-empty">
              <p>暂无选股数据</p>
              <p className="empty-hint">点击"重新选股"按钮开始选股</p>
            </div>
          ) : (
            <div className="table-scroll-wrapper">
              <table className="strong-signal-table">
                <thead>
                  <tr>
                    <th>股票代码</th>
                    <th>股票名称</th>
                    <th>当前价格</th>
                    <th>短线技术</th>
                    <th>创建时间</th>
                  </tr>
                </thead>
                <tbody>
                  {stockList.map((item) => (
                    <tr key={item.id}>
                      <td>{item.stock_code}</td>
                      <td>{item.stock_name}</td>
                      <td>{item.current_price.toFixed(2)}</td>
                      <td>{item.short_term_technique}</td>
                      <td>{item.created_at ? new Date(item.created_at).toLocaleString() : '-'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default ShortTermTechnicalPage;
