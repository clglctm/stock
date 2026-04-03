import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Card } from './ui/Card';
import { Button } from './ui/Button';
import {
  RefreshCw,
  Database,
  CheckCircle,
  AlertCircle,
  Clock,
} from 'lucide-react';
import '../styles/stock-basic-info-card.css';

interface StockBasicInfoCardProps {
  onUpdate?: () => Promise<void>;
  loading?: boolean;
}

interface CleanupResult {
  deleted_count: number;
  stats: {
    total: number;
    delisted: number;
    non_a_stock: number;
    invalid_format: number;
  };
  message: string;
}

interface UpdateProgress {
  total: number;
  processed: number;
  success: number;
  errors: number;
  percentage: number;
  currentMarket: 'SH' | 'SZ' | 'ALL';
  status: 'idle' | 'processing' | 'completed' | 'error';
  finalStats?: {
    inserted: number;
    updated: number;
    errors: number;
    cleanup_result?: CleanupResult;
  };
}

const StockBasicInfoCard: React.FC<StockBasicInfoCardProps> = ({
  onUpdate,
  loading = false,
}) => {
  const [progress, setProgress] = useState<UpdateProgress>({
    total: 0,
    processed: 0,
    success: 0,
    errors: 0,
    percentage: 0,
    currentMarket: 'ALL',
    status: 'idle',
  });

  const [stockCount, setStockCount] = useState(0);
  const [lastUpdateTime, setLastUpdateTime] = useState<string | undefined>();
  const [isUpdating, setIsUpdating] = useState(false);
  const [updateResult, setUpdateResult] = useState<{
    success: boolean;
    message: string;
    details?: any;
  } | null>(null);

  // 获取统计信息
  useEffect(() => {
    const fetchStats = async () => {
      try {
        const response = await fetch(
          'http://127.0.0.1:8000/api/v1/stock-basic-info/stats'
        );
        const result = await response.json();

        if (result.success) {
          setStockCount(result.data.total_count);
          setLastUpdateTime(result.data.last_update_time);
        }
      } catch (error) {
        console.error('获取统计信息失败:', error);
      }
    };

    fetchStats();
  }, []);

  // 模拟进度更新（实际实现中将通过WebSocket接收）
  useEffect(() => {
    if (isUpdating && progress.status === 'processing') {
      const interval = setInterval(() => {
        setProgress(prev => {
          if (prev.processed >= prev.total) {
            clearInterval(interval);
            return {
              ...prev,
              status: 'completed',
              percentage: 100,
            };
          }

          const newProcessed = Math.min(
            prev.processed + Math.floor(Math.random() * 50) + 10,
            prev.total
          );
          const newSuccess = Math.floor(newProcessed * 0.95);
          const newErrors = newProcessed - newSuccess;

          return {
            ...prev,
            processed: newProcessed,
            success: newSuccess,
            errors: newErrors,
            percentage: Math.round((newProcessed / prev.total) * 100),
          };
        });
      }, 200);

      return () => clearInterval(interval);
    }
  }, [isUpdating, progress.status]);

  const handleUpdate = async () => {
    if (isUpdating) return;

    setIsUpdating(true);
    setUpdateResult(null);

    // 初始化进度
    setProgress({
      total: 5000, // 预估股票总数
      processed: 0,
      success: 0,
      errors: 0,
      percentage: 0,
      currentMarket: 'ALL',
      status: 'processing',
    });

    try {
      // 调用更新API
      const response = await fetch(
        'http://127.0.0.1:8000/api/v1/stock-basic-info/update-all',
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
        }
      );

      const result = await response.json();

      if (result.success) {
        const taskId = result.data.task_id;

        // 开始轮询进度
        pollProgress(taskId);

        setUpdateResult({
          success: true,
          message: '股票基本信息更新任务已启动',
          details: result.data,
        });
      } else {
        setUpdateResult({
          success: false,
          message: result.message || '更新失败',
          details: result.data,
        });
        setIsUpdating(false);
      }
    } catch (error) {
      setUpdateResult({
        success: false,
        message: '网络错误，请检查连接',
        details: error,
      });
      setIsUpdating(false);
    }
  };

  const pollProgress = async (taskId: string) => {
    const pollInterval = setInterval(async () => {
      try {
        const response = await fetch(
          `http://127.0.0.1:8000/api/v1/stock-basic-info/progress/${taskId}`
        );

        if (response.status === 404) {
          // 任务不存在，可能是服务重启或任务已完成
          clearInterval(pollInterval);
          setIsUpdating(false);
          setUpdateResult({
            success: false,
            message: '任务状态丢失，请重新启动更新',
            details: { taskId, status: 'not_found' },
          });
          return;
        }

        const result = await response.json();

        if (result.success) {
          const progressData = result.progress;

          setProgress({
            total: progressData.total,
            processed: progressData.processed,
            success: progressData.success,
            errors: progressData.errors,
            percentage: progressData.percentage,
            currentMarket: progressData.current_market,
            status: result.status as
              | 'idle'
              | 'processing'
              | 'completed'
              | 'error',
            finalStats: progressData.final_stats,
          });

          // 如果任务完成或出错，停止轮询
          if (result.status === 'completed' || result.status === 'error') {
            clearInterval(pollInterval);
            setIsUpdating(false);

            if (result.status === 'completed') {
              // 存储最终统计信息（包含清理结果）
              if (progressData.final_stats) {
                setProgress(prev => ({
                  ...prev,
                  finalStats: progressData.final_stats,
                }));
              }

              setUpdateResult({
                success: true,
                message: '股票基本信息更新完成',
                details: progressData,
              });

              // 刷新统计信息
              const statsResponse = await fetch(
                'http://127.0.0.1:8000/api/v1/stock-basic-info/stats'
              );
              const statsResult = await statsResponse.json();
              if (statsResult.success) {
                setStockCount(statsResult.data.total_count);
                setLastUpdateTime(statsResult.data.last_update_time);
              }
            } else {
              setUpdateResult({
                success: false,
                message: result.message || '更新失败',
                details: progressData,
              });
            }
          }
        } else {
          clearInterval(pollInterval);
          setIsUpdating(false);
          setUpdateResult({
            success: false,
            message: result.message || '获取进度失败',
            details: result,
          });
        }
      } catch (error) {
        console.error('获取进度失败:', error);
        clearInterval(pollInterval);
        setIsUpdating(false);
        setUpdateResult({
          success: false,
          message: '获取更新进度失败',
          details: error,
        });
      }
    }, 1000); // 每秒轮询一次
  };

  const getStatusIcon = () => {
    switch (progress.status) {
      case 'processing':
        return <RefreshCw className='w-4 h-4 animate-spin text-blue-400' />;
      case 'completed':
        return <CheckCircle className='w-4 h-4 text-green-400' />;
      case 'error':
        return <AlertCircle className='w-4 h-4 text-red-400' />;
      default:
        return <Database className='w-4 h-4 text-gray-400' />;
    }
  };

  const getStatusText = () => {
    switch (progress.status) {
      case 'processing':
        return '更新中...';
      case 'completed':
        return '更新完成';
      case 'error':
        return '更新失败';
      default:
        return '待更新';
    }
  };

  return (
    <div className='stock-basic-info-card'>
      <div
        className='feature-header'
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <div className='feature-icon'>📈</div>
          <h3>股票基本信息</h3>
        </div>
      </div>

      <div className='feature-content'>
        <p>
          用于更新股票的基本信息，包括：序号、股票代码、股票名称、所属市场、所属行业、创建日期、更新日期。
        </p>

        {/* 统计信息 */}
        <div className='stats-grid'>
          <div className='stat-item'>
            <div className='stat-label'>当前股票数量</div>
            <div className='stat-value'>{stockCount.toLocaleString()}</div>
          </div>
          <div className='stat-item'>
            <div className='stat-label'>最后更新</div>
            <div className='stat-value-small'>
              {lastUpdateTime
                ? new Date(lastUpdateTime).toLocaleString()
                : '从未更新'}
            </div>
          </div>
        </div>

        {/* 进度显示 */}
        {isUpdating && progress.status === 'processing' && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            className='progress-section'
          >
            <div className='progress-header'>
              <span className='progress-label'>更新进度</span>
              <span className='progress-percentage'>
                {progress.percentage}%
              </span>
            </div>
            <div className='progress-bar'>
              <motion.div
                className='progress-fill'
                initial={{ width: 0 }}
                animate={{ width: `${progress.percentage}%` }}
                transition={{ duration: 0.3 }}
              />
            </div>
            <div className='progress-stats'>
              <span>已处理: {progress.processed.toLocaleString()}</span>
              <span>成功: {progress.success.toLocaleString()}</span>
              <span>失败: {progress.errors.toLocaleString()}</span>
            </div>
          </motion.div>
        )}

        {/* 结果反馈 */}
        {updateResult && (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className={`result-feedback ${updateResult.success ? 'success' : 'error'}`}
          >
            <div className='result-content'>
              {updateResult.success ? (
                <CheckCircle className='result-icon success' />
              ) : (
                <AlertCircle className='result-icon error' />
              )}
              <span className='result-message'>{updateResult.message}</span>
            </div>

            {/* 更新详情统计 */}
            {updateResult.success && progress.finalStats && (
              <div className='update-details'>
                <div className='detail-row'>
                  <span>新增股票:</span>
                  <span className='text-green-400'>
                    {progress.finalStats.inserted}
                  </span>
                </div>
                <div className='detail-row'>
                  <span>更新股票:</span>
                  <span className='text-blue-400'>
                    {progress.finalStats.updated}
                  </span>
                </div>
                {progress.finalStats.cleanup_result &&
                  progress.finalStats.cleanup_result.deleted_count > 0 && (
                    <>
                      <div className='detail-row cleanup'>
                        <span>清理退市股票:</span>
                        <span>
                          {progress.finalStats.cleanup_result.stats.delisted}
                        </span>
                      </div>
                      <div className='detail-row cleanup'>
                        <span>清理非A股:</span>
                        <span>
                          {progress.finalStats.cleanup_result.stats.non_a_stock}
                        </span>
                      </div>
                    </>
                  )}
              </div>
            )}
          </motion.div>
        )}
      </div>

      <div className='feature-footer'>
        <Button
          onClick={handleUpdate}
          disabled={isUpdating}
          className='update-button'
          variant={isUpdating ? 'secondary' : 'default'}
        >
          {isUpdating ? (
            <>
              <RefreshCw className='button-icon animate-spin' />
              更新中...
            </>
          ) : (
            <>
              <Database className='button-icon' />
              更新股票基本信息
            </>
          )}
        </Button>
      </div>
    </div>
  );
};

export default StockBasicInfoCard;
