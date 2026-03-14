import React, { useState, useEffect } from 'react';
import { useInterval } from '../hooks/useTimerManager';

interface FastDataDisplayProps {
  symbol: string;
  dataSource: string;
  autoRefresh?: boolean;
  refreshInterval?: number;
  onDataUpdate?: (data: any) => void;
  onError?: (error: string) => void;
}

interface StockData {
  symbol: string;
  name: string;
  price: number;
  change: number;
  changePercent: number;
  volume: number;
  high: number;
  low: number;
  open: number;
  previousClose: number;
  timestamp: string;
}

const FastDataDisplay: React.FC<FastDataDisplayProps> = ({
  symbol,
  dataSource,
  autoRefresh = true,
  refreshInterval = 10000,
  onDataUpdate,
  onError,
}) => {
  const [data, setData] = useState<StockData | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchData = async () => {
    if (!symbol) return;
    
    setLoading(true);
    setError(null);
    
    try {
      const response = await fetch(`http://127.0.0.1:8000/api/v1/fast-stocks/realtime/${symbol}?source=${dataSource}`);
      const result = await response.json();
      
      if (response.ok && result.success && result.data) {
        setData(result.data);
        onDataUpdate?.(result.data);
      } else {
        const errorMsg = result.message || '获取数据失败';
        setError(errorMsg);
        onError?.(errorMsg);
      }
    } catch (err) {
      const errorMsg = '网络错误，无法获取数据';
      setError(errorMsg);
      onError?.(errorMsg);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [symbol, dataSource]);

  // 使用新的定时器管理器进行自动刷新
  useInterval(fetchData, autoRefresh ? refreshInterval : null);

  if (loading && !data) {
    return (
      <div className="flex items-center justify-center p-4">
        <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-white" />
        <span className="ml-2 text-white/70">加载中...</span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-red-500/20 border border-red-500/30 rounded-lg p-3">
        <p className="text-red-300 text-sm">{error}</p>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="bg-white/10 rounded-lg p-4">
        <p className="text-white/70 text-sm">暂无数据</p>
      </div>
    );
  }

  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
      <div className="bg-white/20 rounded-lg p-3">
        <p className="text-white/70 text-sm">当前价格</p>
        <p className="text-white font-semibold text-lg">
          ¥{data.price?.toFixed(2) || '--'}
        </p>
      </div>
      
      <div className={`rounded-lg p-3 ${data.changePercent >= 0 ? 'bg-green-500/20' : 'bg-red-500/20'}`}>
        <p className={`text-sm ${data.changePercent >= 0 ? 'text-green-300' : 'text-red-300'}`}>
          涨跌幅
        </p>
        <p className="text-white font-semibold text-lg">
          {data.changePercent >= 0 ? '+' : ''}{data.changePercent?.toFixed(2) || '--'}%
        </p>
      </div>
      
      <div className="bg-blue-500/20 rounded-lg p-3">
        <p className="text-blue-300 text-sm">成交量</p>
        <p className="text-white font-semibold text-lg">
          {data.volume ? `${(data.volume / 10000).toFixed(1)}万手` : '--'}
        </p>
      </div>
      
      <div className="bg-purple-500/20 rounded-lg p-3">
        <p className="text-purple-300 text-sm">最高价</p>
        <p className="text-white font-semibold text-lg">
          ¥{data.high?.toFixed(2) || '--'}
        </p>
      </div>
    </div>
  );
};

export default FastDataDisplay;