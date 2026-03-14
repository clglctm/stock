// 批量股票更新组件
// 功能：提供批量股票数据更新功能，支持实时进度反馈
// 创建时间：2025-01-14

import React, { useState, useCallback, useEffect } from 'react';
import { useWebSocketProgress } from '../hooks/useWebSocketProgress';

interface BatchUpdateRequest {
  stock_codes: string[];
  period: string;
  start_date?: string;
  end_date?: string;
}

interface BatchUpdateResult {
  success: boolean;
  message: string;
  data: {
    results: Array<{
      stock_code: string;
      success: boolean;
      message: string;
      data_count: number;
      incremental_count: number;
    }>;
    success_count: number;
    failed_count: number;
    total_count: number;
  };
}

interface BatchStockUpdateProps {
  onComplete?: (result: BatchUpdateResult) => void;
  onError?: (error: string) => void;
}

const BatchStockUpdate: React.FC<BatchStockUpdateProps> = ({
  onComplete,
  onError
}) => {
  const [stockCodes, setStockCodes] = useState<string>('');
  const [period, setPeriod] = useState<string>('daily');
  const [startDate, setStartDate] = useState<string>('');
  const [endDate, setEndDate] = useState<string>('');
  const [isUpdating, setIsUpdating] = useState<boolean>(false);
  const [progress, setProgress] = useState<number>(0);
  const [currentStage, setCurrentStage] = useState<string>('');
  const [currentMessage, setCurrentMessage] = useState<string>('');
  const [results, setResults] = useState<BatchUpdateResult | null>(null);

  const { isConnected, connect, disconnect, currentProgress } = useWebSocketProgress({
    onProgress: (data) => {
      setProgress(data.progress);
      setCurrentStage(data.stage);
      setCurrentMessage(data.message);
    },
    onComplete: (data) => {
      setProgress(100);
      setCurrentStage('completed');
      setCurrentMessage(data.message);
      setIsUpdating(false);
    },
    onError: (error) => {
      setCurrentMessage(`错误: ${error}`);
      setIsUpdating(false);
      onError?.(error);
    }
  });

  // 生成任务ID
  const generateTaskId = useCallback(() => {
    return `batch_update_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }, []);

  // 解析股票代码
  const parseStockCodes = useCallback((input: string): string[] => {
    return input
      .split(/[,\n\s]+/)
      .map(code => code.trim())
      .filter(code => code.length === 6 && /^\d{6}$/.test(code));
  }, []);

  // 执行批量更新
  const handleBatchUpdate = useCallback(async () => {
    if (!stockCodes.trim()) {
      onError?.('请输入股票代码');
      return;
    }

    const codes = parseStockCodes(stockCodes);
    if (codes.length === 0) {
      onError?.('请输入有效的股票代码（6位数字）');
      return;
    }

    if (codes.length > 100) {
      onError?.('单次最多支持100只股票');
      return;
    }

    setIsUpdating(true);
    setProgress(0);
    setCurrentStage('preparing');
    setCurrentMessage('准备批量更新...');
    setResults(null);

    try {
      // 连接WebSocket
      const clientId = `client_${Date.now()}`;
      connect(clientId);

      // 生成任务ID
      const taskId = generateTaskId();

      // 构建请求
      const request: BatchUpdateRequest = {
        stock_codes: codes,
        period,
        start_date: startDate || undefined,
        end_date: endDate || undefined
      };

      // 发送批量更新请求
      const response = await fetch('/api/v1/kline/batch-update-kline-data', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          ...request,
          task_id: taskId,
          client_id: clientId
        }),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `HTTP error! status: ${response.status}`);
      }

      const result: BatchUpdateResult = await response.json();
      setResults(result);
      onComplete?.(result);

    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : '批量更新失败';
      setCurrentMessage(`错误: ${errorMessage}`);
      onError?.(errorMessage);
    } finally {
      setIsUpdating(false);
    }
  }, [stockCodes, period, startDate, endDate, parseStockCodes, generateTaskId, connect, onComplete, onError]);

  // 停止更新
  const handleStop = useCallback(() => {
    setIsUpdating(false);
    setCurrentMessage('用户取消更新');
    disconnect();
  }, [disconnect]);

  // 重置表单
  const handleReset = useCallback(() => {
    setStockCodes('');
    setStartDate('');
    setEndDate('');
    setProgress(0);
    setCurrentStage('');
    setCurrentMessage('');
    setResults(null);
    disconnect();
  }, [disconnect]);

  // 组件卸载时断开连接
  useEffect(() => {
    return () => {
      disconnect();
    };
  }, [disconnect]);

  return (
    <div className="batch-stock-update">
      <div className="update-form">
        <h3>批量股票数据更新</h3>
        
        <div className="form-group">
          <label htmlFor="stockCodes">股票代码（每行一个或逗号分隔）:</label>
          <textarea
            id="stockCodes"
            value={stockCodes}
            onChange={(e) => setStockCodes(e.target.value)}
            placeholder="例如：000001,000002,000003"
            rows={4}
            disabled={isUpdating}
          />
          <small>支持6位数字股票代码，最多100只股票</small>
        </div>

        <div className="form-group">
          <label htmlFor="period">数据周期:</label>
          <select
            id="period"
            value={period}
            onChange={(e) => setPeriod(e.target.value)}
            disabled={isUpdating}
          >
            <option value="daily">日线</option>
            <option value="weekly">周线</option>
            <option value="monthly">月线</option>
          </select>
        </div>

        <div className="form-row">
          <div className="form-group">
            <label htmlFor="startDate">开始日期:</label>
            <input
              type="date"
              id="startDate"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              disabled={isUpdating}
            />
          </div>
          <div className="form-group">
            <label htmlFor="endDate">结束日期:</label>
            <input
              type="date"
              id="endDate"
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              disabled={isUpdating}
            />
          </div>
        </div>

        <div className="form-actions">
          <button
            onClick={handleBatchUpdate}
            disabled={isUpdating || !stockCodes.trim()}
            className="btn-primary"
          >
            {isUpdating ? '更新中...' : '开始批量更新'}
          </button>
          
          {isUpdating && (
            <button
              onClick={handleStop}
              className="btn-secondary"
            >
              停止更新
            </button>
          )}
          
          <button
            onClick={handleReset}
            disabled={isUpdating}
            className="btn-secondary"
          >
            重置
          </button>
        </div>
      </div>

      {/* 进度显示 */}
      {isUpdating && (
        <div className="progress-section">
          <h4>更新进度</h4>
          <div className="progress-bar">
            <div 
              className="progress-fill" 
              style={{ width: `${progress}%` }}
            />
          </div>
          <div className="progress-info">
            <span className="stage">{currentStage}</span>
            <span className="message">{currentMessage}</span>
            <span className="percentage">{progress}%</span>
          </div>
        </div>
      )}

      {/* 结果显示 */}
      {results && (
        <div className="results-section">
          <h4>更新结果</h4>
          <div className="result-summary">
            <div className="summary-item success">
              <span className="label">成功:</span>
              <span className="value">{results.data.success_count}</span>
            </div>
            <div className="summary-item failed">
              <span className="label">失败:</span>
              <span className="value">{results.data.failed_count}</span>
            </div>
            <div className="summary-item total">
              <span className="label">总计:</span>
              <span className="value">{results.data.total_count}</span>
            </div>
          </div>
          
          <div className="result-details">
            <h5>详细结果:</h5>
            <div className="result-list">
              {results.data.results.map((result, index) => (
                <div 
                  key={index} 
                  className={`result-item ${result.success ? 'success' : 'failed'}`}
                >
                  <span className="stock-code">{result.stock_code}</span>
                  <span className="status">{result.success ? '成功' : '失败'}</span>
                  <span className="data-count">{result.data_count} 条数据</span>
                  <span className="message">{result.message}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      <style>{`
        .batch-stock-update {
          max-width: 800px;
          margin: 0 auto;
          padding: 20px;
        }

        .update-form {
          background: #f5f5f5;
          padding: 20px;
          border-radius: 8px;
          margin-bottom: 20px;
        }

        .form-group {
          margin-bottom: 15px;
        }

        .form-row {
          display: flex;
          gap: 15px;
        }

        .form-row .form-group {
          flex: 1;
        }

        .batch-stock-update label {
          display: block;
          margin-bottom: 5px;
          font-weight: bold;
        }

        .batch-stock-update input, 
        .batch-stock-update select, 
        .batch-stock-update textarea {
          width: 100%;
          padding: 8px;
          border: 1px solid #ddd;
          border-radius: 4px;
          font-size: 14px;
        }

        .batch-stock-update textarea {
          resize: vertical;
        }

        .batch-stock-update small {
          color: #666;
          font-size: 12px;
        }

        .form-actions {
          display: flex;
          gap: 10px;
          margin-top: 20px;
        }

        .btn-primary, .btn-secondary {
          padding: 10px 20px;
          border: none;
          border-radius: 4px;
          cursor: pointer;
          font-size: 14px;
        }

        .btn-primary {
          background: #007bff;
          color: white;
        }

        .btn-primary:disabled {
          background: #ccc;
          cursor: not-allowed;
        }

        .btn-secondary {
          background: #6c757d;
          color: white;
        }

        .progress-section {
          background: #e9ecef;
          padding: 20px;
          border-radius: 8px;
          margin-bottom: 20px;
        }

        .progress-bar {
          width: 100%;
          height: 20px;
          background: #ddd;
          border-radius: 10px;
          overflow: hidden;
          margin-bottom: 10px;
        }

        .progress-fill {
          height: 100%;
          background: #28a745;
          transition: width 0.3s ease;
        }

        .progress-info {
          display: flex;
          justify-content: space-between;
          align-items: center;
        }

        .stage {
          font-weight: bold;
          text-transform: capitalize;
        }

        .results-section {
          background: #f8f9fa;
          padding: 20px;
          border-radius: 8px;
        }

        .result-summary {
          display: flex;
          gap: 20px;
          margin-bottom: 20px;
        }

        .summary-item {
          display: flex;
          flex-direction: column;
          align-items: center;
          padding: 10px;
          border-radius: 4px;
        }

        .summary-item.success {
          background: #d4edda;
          color: #155724;
        }

        .summary-item.failed {
          background: #f8d7da;
          color: #721c24;
        }

        .summary-item.total {
          background: #d1ecf1;
          color: #0c5460;
        }

        .summary-item .label {
          font-size: 12px;
          margin-bottom: 5px;
        }

        .summary-item .value {
          font-size: 18px;
          font-weight: bold;
        }

        .result-list {
          max-height: 300px;
          overflow-y: auto;
        }

        .result-item {
          display: flex;
          align-items: center;
          padding: 8px;
          border-bottom: 1px solid #eee;
          gap: 15px;
        }

        .result-item.success {
          background: #d4edda;
        }

        .result-item.failed {
          background: #f8d7da;
        }

        .stock-code {
          font-weight: bold;
          min-width: 80px;
        }

        .status {
          min-width: 50px;
        }

        .data-count {
          min-width: 80px;
        }

        .message {
          flex: 1;
          font-size: 12px;
          color: #666;
        }
      `}</style>
    </div>
  );
};

export default BatchStockUpdate;
