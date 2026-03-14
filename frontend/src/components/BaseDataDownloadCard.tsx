import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Button } from './ui/Button';
import { RefreshCw, Database, CheckCircle, AlertCircle, Info } from 'lucide-react';
import '../styles/data-download-card.css';

export interface UpdateProgress {
  total: number;
  processed: number;
  success: number;
  errors: number;
  percentage: number;
  status: 'idle' | 'processing' | 'completed' | 'error';
}

export interface RadioOption {
  value: string;
  label: string;
}

export interface BaseDataDownloadCardProps {
  title: string;
  icon: string;
  description: string;
  statsEndpoint?: string;
  downloadEndpoint: string;
  progressEndpoint?: (taskId: string) => string;
  getStatsData?: (response: any) => { count: number; lastUpdate?: string };
  getProgressData?: (response: any) => UpdateProgress;
  requestBody?: any;
  requestMethod?: 'POST' | 'GET';
  onDownloadStart?: (dateRange?: { start_date: string; end_date: string }) => Promise<any>;
  buttonText?: string;
  disabled?: boolean;
  disabledMessage?: string;
  radioOptions?: RadioOption[];
  defaultRadioValue?: string;
  onRadioChange?: (value: string) => void;
}

const BaseDataDownloadCard: React.FC<BaseDataDownloadCardProps> = ({
  title,
  icon,
  description,
  statsEndpoint,
  downloadEndpoint,
  progressEndpoint,
  getStatsData,
  getProgressData,
  requestBody,
  requestMethod = 'POST',
  onDownloadStart,
  buttonText = '开始下载',
  disabled = false,
  disabledMessage,
  radioOptions,
  defaultRadioValue,
  onRadioChange
}) => {
  const [progress, setProgress] = useState<UpdateProgress>({
    total: 0,
    processed: 0,
    success: 0,
    errors: 0,
    percentage: 0,
    status: 'idle'
  });

  const [stats, setStats] = useState<{ count: number; lastUpdate?: string } | null>(null);
  const [isUpdating, setIsUpdating] = useState(false);
  const [isLoadingStats, setIsLoadingStats] = useState(false);
  const [updateResult, setUpdateResult] = useState<{
    success: boolean;
    message: string;
    details?: any;
  } | null>(null);
  const [currentTaskId, setCurrentTaskId] = useState<string | null>(null);
  const [selectedRadioValue, setSelectedRadioValue] = useState<string>(
    defaultRadioValue || (radioOptions && radioOptions.length > 0 ? radioOptions[0].value : '')
  );

  // 获取统计信息
  useEffect(() => {
    if (statsEndpoint) {
      const fetchStats = async () => {
        setIsLoadingStats(true);
        try {
          const response = await fetch(statsEndpoint);
          if (response.ok) {
            const result = await response.json();
            if (getStatsData) {
              setStats(getStatsData(result));
            } else if (result.success && result.data) {
              setStats({
                count: result.data.total_count || 0,
                lastUpdate: result.data.last_update_time
              });
            }
          }
        } catch (error) {
          console.error('获取统计信息失败:', error);
        } finally {
          setIsLoadingStats(false);
        }
      };

      fetchStats();
    }
  }, [statsEndpoint, getStatsData]);

  // 进度轮询
  useEffect(() => {
    if (isUpdating && progress.status === 'processing' && currentTaskId && progressEndpoint) {
      const pollInterval = setInterval(async () => {
        try {
          const response = await fetch(progressEndpoint(currentTaskId));
          
          if (response.status === 404) {
            clearInterval(pollInterval);
            setIsUpdating(false);
            setUpdateResult({
              success: false,
              message: '任务状态丢失，请重新启动下载',
              details: { taskId: currentTaskId, status: 'not_found' }
            });
            return;
          }

          if (!response.ok) {
            return; // 继续轮询
          }

          const result = await response.json();

          if (result.success) {
            const progressData = getProgressData ? getProgressData(result) : {
              total: result.progress?.total || 0,
              processed: result.progress?.processed || 0,
              success: result.progress?.success || 0,
              errors: result.progress?.errors || 0,
              percentage: result.progress?.percentage || 0,
              status: (result.status || 'idle') as 'idle' | 'processing' | 'completed' | 'error'
            };

            setProgress(progressData);

            if (result.status === 'completed' || result.status === 'error') {
              clearInterval(pollInterval);
              setIsUpdating(false);

              if (result.status === 'completed') {
                setUpdateResult({
                  success: true,
                  message: '数据下载完成',
                  details: progressData
                });

                // 刷新统计信息
                if (statsEndpoint) {
                  const statsResponse = await fetch(statsEndpoint);
                  if (statsResponse.ok) {
                    const statsResult = await statsResponse.json();
                    if (getStatsData) {
                      setStats(getStatsData(statsResult));
                    } else if (statsResult.success && statsResult.data) {
                      setStats({
                        count: statsResult.data.total_count || 0,
                        lastUpdate: statsResult.data.last_update_time
                      });
                    }
                  }
                }
              } else {
                setUpdateResult({
                  success: false,
                  message: result.message || '下载失败',
                  details: progressData
                });
              }
            }
          } else {
            clearInterval(pollInterval);
            setIsUpdating(false);
            setUpdateResult({
              success: false,
              message: result.message || '获取进度失败',
              details: result
            });
          }
        } catch (error) {
          console.error('获取进度失败:', error);
        }
      }, 1000); // 每秒轮询一次

      return () => clearInterval(pollInterval);
    }
  }, [isUpdating, progress.status, currentTaskId, progressEndpoint, getProgressData, statsEndpoint, getStatsData]);

  // 计算日期范围
  const calculateDateRange = (radioValue: string): { start_date: string; end_date: string } => {
    const today = new Date();
    const todayStr = today.toISOString().split('T')[0];
    
    if (radioValue === 'five_years') {
      // 五年数据：当前日期往前推5年
      const fiveYearsAgo = new Date(today);
      fiveYearsAgo.setFullYear(today.getFullYear() - 5);
      const fiveYearsAgoStr = fiveYearsAgo.toISOString().split('T')[0];
      return {
        start_date: fiveYearsAgoStr,
        end_date: todayStr
      };
    } else if (radioValue === 'today') {
      // 当日数据：开始和结束日期都是今天
      return {
        start_date: todayStr,
        end_date: todayStr
      };
    }
    
    // 默认返回当日数据
    return {
      start_date: todayStr,
      end_date: todayStr
    };
  };

  // 处理单选按钮变化
  const handleRadioChange = (value: string) => {
    setSelectedRadioValue(value);
    if (onRadioChange) {
      onRadioChange(value);
    }
  };

  const handleDownload = async () => {
    if (isUpdating || disabled) return;

    setIsUpdating(true);
    setUpdateResult(null);

    // 初始化进度
    setProgress({
      total: 0,
      processed: 0,
      success: 0,
      errors: 0,
      percentage: 0,
      status: 'processing'
    });

    try {
      let response;

      // 计算日期范围
      const dateRange = calculateDateRange(selectedRadioValue);

      // 如果有自定义下载启动函数，先调用它
      if (onDownloadStart) {
        try {
          const startResult = await onDownloadStart(dateRange);
          if (startResult.task_id) {
            setCurrentTaskId(startResult.task_id);
            setProgress(prev => ({ ...prev, status: 'processing' }));
            setUpdateResult({
              success: true,
              message: '下载任务已启动',
              details: startResult
            });
            return;
          } else if (startResult.success !== undefined) {
            // 如果返回了同步完成的结果（有success字段但没有task_id），直接设置为完成状态
            setIsUpdating(false);
            setProgress(prev => ({ ...prev, status: 'completed', percentage: 100 }));
            setUpdateResult({
              success: startResult.success,
              message: startResult.message || (startResult.success ? '下载完成' : '下载失败'),
              details: startResult
            });

            // 刷新统计信息
            if (statsEndpoint) {
              const statsResponse = await fetch(statsEndpoint);
              if (statsResponse.ok) {
                const statsResult = await statsResponse.json();
                if (getStatsData) {
                  setStats(getStatsData(statsResult));
                } else if (statsResult.success && statsResult.data) {
                  setStats({
                    count: statsResult.data.total_count || 0,
                    lastUpdate: statsResult.data.last_update_time
                  });
                }
              }
            }
            return;
          }
        } catch (error) {
          // 如果onDownloadStart抛出错误，直接显示错误信息
          setIsUpdating(false);
          setUpdateResult({
            success: false,
            message: error instanceof Error ? error.message : '下载失败',
            details: error
          });
          return;
        }
      }

      // 标准API调用
      const fetchOptions: RequestInit = {
        method: requestMethod,
        headers: {
          'Content-Type': 'application/json',
        },
      };

      // 构建请求体，合并日期范围参数
      let finalRequestBody = requestBody || {};
      if (requestMethod === 'POST') {
        finalRequestBody = {
          ...finalRequestBody,
          ...dateRange
        };
        fetchOptions.body = JSON.stringify(finalRequestBody);
      }

      response = await fetch(downloadEndpoint, fetchOptions);

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || errorData.message || `HTTP error! status: ${response.status}`);
      }

      const result = await response.json();

      if (result.success) {
        const taskId = result.data?.task_id || result.task_id;
        
        if (taskId && progressEndpoint) {
          setCurrentTaskId(taskId);
          setProgress(prev => ({ ...prev, status: 'processing' }));
          setUpdateResult({
            success: true,
            message: '下载任务已启动',
            details: result.data || result
          });
        } else {
          // 没有进度跟踪，直接完成
          setIsUpdating(false);
          setProgress(prev => ({ ...prev, status: 'completed', percentage: 100 }));
          setUpdateResult({
            success: true,
            message: result.message || '下载完成',
            details: result.data || result
          });

          // 刷新统计信息
          if (statsEndpoint) {
            const statsResponse = await fetch(statsEndpoint);
            if (statsResponse.ok) {
              const statsResult = await statsResponse.json();
              if (getStatsData) {
                setStats(getStatsData(statsResult));
              } else if (statsResult.success && statsResult.data) {
                setStats({
                  count: statsResult.data.total_count || 0,
                  lastUpdate: statsResult.data.last_update_time
                });
              }
            }
          }
        }
      } else {
        setIsUpdating(false);
        setUpdateResult({
          success: false,
          message: result.message || '下载失败',
          details: result.data || result
        });
      }
    } catch (error) {
      setIsUpdating(false);
      setUpdateResult({
        success: false,
        message: error instanceof Error ? error.message : '网络错误，请检查连接',
        details: error
      });
    }
  };

  return (
    <div className="data-download-card">
      <div className="feature-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <div className="feature-icon">{icon}</div>
          <h3>{title}</h3>
        </div>
      </div>

      <div className="feature-content">
        <p>{description}</p>

        {/* 统计信息 */}
        {stats !== null && (
          <div className="stats-grid">
            <div className="stat-item">
              <div className="stat-label">数据数量</div>
              <div className="stat-value">
                {isLoadingStats ? '加载中...' : stats.count.toLocaleString()}
              </div>
            </div>
            {stats.lastUpdate && (
              <div className="stat-item">
                <div className="stat-label">最后更新</div>
                <div className="stat-value-small">
                  {new Date(stats.lastUpdate).toLocaleString()}
                </div>
              </div>
            )}
          </div>
        )}

        {/* 单选按钮组 */}
        {radioOptions && radioOptions.length > 0 && (
          <div className="radio-group">
            {radioOptions.map((option) => (
              <div key={option.value} className="radio-option">
                <input
                  type="radio"
                  id={`radio-${option.value}`}
                  name={`radio-${title}`}
                  value={option.value}
                  checked={selectedRadioValue === option.value}
                  onChange={(e) => handleRadioChange(e.target.value)}
                  disabled={false}
                />
                <label htmlFor={`radio-${option.value}`}>{option.label}</label>
              </div>
            ))}
          </div>
        )}

        {/* 禁用提示 */}
        {disabled && disabledMessage && (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="result-feedback info"
          >
            <div className="result-content">
              <Info className="result-icon info" />
              <span className="result-message">{disabledMessage}</span>
            </div>
          </motion.div>
        )}

        {/* 进度显示 */}
        {isUpdating && progress.status === 'processing' && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            className="progress-section"
          >
            <div className="progress-header">
              <span className="progress-label">下载进度</span>
              <span className="progress-percentage">{progress.percentage}%</span>
            </div>
            <div className="progress-bar">
              <motion.div
                className="progress-fill"
                initial={{ width: 0 }}
                animate={{ width: `${progress.percentage}%` }}
                transition={{ duration: 0.3 }}
              />
            </div>
            {progress.total > 0 && (
              <div className="progress-stats">
                <span>已处理: {progress.processed.toLocaleString()}</span>
                <span>成功: {progress.success.toLocaleString()}</span>
                <span>失败: {progress.errors.toLocaleString()}</span>
              </div>
            )}
          </motion.div>
        )}

        {/* 结果反馈 */}
        {updateResult && (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className={`result-feedback ${updateResult.success ? 'success' : 'error'}`}
          >
            <div className="result-content">
              {updateResult.success ? (
                <CheckCircle className="result-icon success" />
              ) : (
                <AlertCircle className="result-icon error" />
              )}
              <span className="result-message">{updateResult.message}</span>
            </div>
          </motion.div>
        )}
      </div>

      <div className="feature-footer">
        <Button
          onClick={handleDownload}
          disabled={isUpdating || disabled}
          className="update-button"
          variant={isUpdating || disabled ? "secondary" : "default"}
        >
          {isUpdating ? (
            <>
              <RefreshCw className="button-icon animate-spin" />
              下载中...
            </>
          ) : (
            <>
              <Database className="button-icon" />
              {buttonText}
            </>
          )}
        </Button>
      </div>
    </div>
  );
};

export default BaseDataDownloadCard;

