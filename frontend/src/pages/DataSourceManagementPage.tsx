import React, { useState, useEffect } from 'react';
import { useInterval } from '../hooks/useTimerManager';
import { motion } from 'framer-motion';
import { useNavigate } from 'react-router-dom';
import { Button } from '../components/ui/Button';
import { Card } from '../components/ui/Card';

interface DataSourceConfig {
  name: string;
  enabled: boolean;
  status: 'healthy' | 'warning' | 'error' | 'unknown';
  last_check?: string;
  response_time?: number;
}

const DataSourceManagementPage: React.FC = () => {
  const navigate = useNavigate();
  const [dataSources, setDataSources] = useState<DataSourceConfig[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  // 获取数据源配置
  const fetchDataSourceConfig = async () => {
    try {
      const response = await fetch('http://127.0.0.1:8000/api/v1/stock/monitor');
      const data = await response.json();
      
      if (data.success && data.data) {
        const sources = Object.entries(data.data.sources || {}).map(([name, status]: [string, any]) => {
          return {
            name: name,
            enabled: status.healthy !== false,
            status: (status.healthy ? 'healthy' : 'error') as 'healthy' | 'warning' | 'error' | 'unknown',
            last_check: status.last_check,
            response_time: status.performance?.avg_response_time || 0,
          };
        });
        setDataSources(sources);
      }
    } catch (error) {
      console.error('获取数据源配置失败:', error);
    }
  };

  useEffect(() => {
    const loadData = async () => {
      setIsLoading(true);
      await fetchDataSourceConfig();
      setIsLoading(false);
    };

    loadData();
  }, []);

  // 使用新的定时器管理器，每30秒刷新
  useInterval(async () => {
    await fetchDataSourceConfig();
  }, 30000);

  const handleEnableSource = async (sourceName: string) => {
    try {
      const response = await fetch(`http://127.0.0.1:8000/api/v1/stock/sources/${sourceName}/enable`, {
        method: 'POST',
      });
      const data = await response.json();
      
      if (data.success) {
        alert(`数据源 ${sourceName} 已启用`);
        fetchDataSourceConfig();
      } else {
        alert(`启用数据源失败: ${data.message}`);
      }
    } catch (error) {
      alert('启用数据源时发生错误');
    }
  };

  const handleDisableSource = async (sourceName: string) => {
    try {
      const response = await fetch(`http://127.0.0.1:8000/api/v1/stock/sources/${sourceName}/disable`, {
        method: 'POST',
      });
      const data = await response.json();
      
      if (data.success) {
        alert(`数据源 ${sourceName} 已禁用`);
        fetchDataSourceConfig();
      } else {
        alert(`禁用数据源失败: ${data.message}`);
      }
    } catch (error) {
      alert('禁用数据源时发生错误');
    }
  };

  const handleTestSource = async (sourceName: string) => {
    try {
      const response = await fetch(`http://127.0.0.1:8000/api/v1/stock/test-source/${sourceName}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({}),
      });
      const data = await response.json();
      
      if (data.success) {
        alert(`数据源 ${sourceName} 测试成功！`);
        fetchDataSourceConfig();
      } else {
        alert(`数据源 ${sourceName} 测试失败: ${data.message}`);
      }
    } catch (error) {
      alert(`测试数据源 ${sourceName} 时发生错误`);
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'healthy':
        return 'text-green-400';
      case 'warning':
        return 'text-yellow-400';
      case 'error':
        return 'text-red-400';
      default:
        return 'text-gray-400';
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'healthy':
        return '🟢';
      case 'warning':
        return '🟡';
      case 'error':
        return '🔴';
      default:
        return '⚪';
    }
  };

  if (isLoading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-slate-900 via-blue-900 to-slate-900 flex items-center justify-center">
        <div className="text-white text-xl">加载中...</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-blue-900 to-slate-900">
      {/* 顶部导航栏 */}
      <motion.nav 
        className="bg-white/10 backdrop-blur-md border-b border-white/20"
        initial={{ y: -100 }}
        animate={{ y: 0 }}
        transition={{ duration: 0.5 }}
      >
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-16">
            <div className="flex items-center">
              <h1 className="text-2xl font-bold text-white">🔧 数据源管理</h1>
            </div>
            <div className="flex items-center space-x-4">
              <Button 
                variant="ghost" 
                size="sm" 
                className="text-white hover:bg-white/20"
                onClick={() => navigate('/')}
              >
                返回首页
              </Button>
            </div>
          </div>
        </div>
      </motion.nav>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* 数据源列表 */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.2 }}
        >
          <Card className="bg-white/10 backdrop-blur-md border-white/20">
            <div className="p-6">
              <h2 className="text-xl font-semibold text-white mb-6">🔧 数据源配置</h2>
              
              <div className="space-y-4">
                {dataSources.map((source) => (
                  <div
                    key={source.name}
                    className={`
                      p-4 rounded-lg border transition-all duration-300
                      ${source.status === 'healthy' 
                        ? 'bg-green-500/20 border-green-500/30' 
                        : source.status === 'warning'
                        ? 'bg-yellow-500/20 border-yellow-500/30'
                        : 'bg-red-500/20 border-red-500/30'
                      }
                    `}
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center space-x-4">
                        <span className="text-2xl">📈</span>
                        <div>
                          <h3 className="text-lg font-semibold text-white">
                            {source.name}
                          </h3>
                          <p className="text-white/70 text-sm">
                            状态: {source.status} | 响应时间: {source.response_time ? `${source.response_time}ms` : '--'}
                          </p>
                        </div>
                      </div>
                      
                      <div className="flex items-center space-x-4">
                        <span className={`text-sm ${getStatusColor(source.status)}`}>
                          {getStatusIcon(source.status)} {source.status}
                        </span>
                        
                        <div className="flex space-x-2">
                          <Button
                            size="sm"
                            variant="secondary"
                            onClick={() => handleTestSource(source.name)}
                          >
                            测试
                          </Button>
                          
                          {source.enabled ? (
                            <Button
                              size="sm"
                              variant="danger"
                              onClick={() => handleDisableSource(source.name)}
                            >
                              禁用
                            </Button>
                          ) : (
                            <Button
                              size="sm"
                              variant="primary"
                              onClick={() => handleEnableSource(source.name)}
                            >
                              启用
                            </Button>
                          )}
                        </div>
                      </div>
                    </div>
                    
                    {/* 详细信息 */}
                    <div className="mt-4 grid grid-cols-2 md:grid-cols-3 gap-4 text-sm text-white/70">
                      <div>
                        <span className="text-white/50">响应时间:</span>
                        <span className="ml-2">{source.response_time ? `${source.response_time}ms` : '--'}</span>
                      </div>
                      <div>
                        <span className="text-white/50">最后检查:</span>
                        <span className="ml-2">{source.last_check ? new Date(source.last_check).toLocaleString() : '--'}</span>
                      </div>
                      <div>
                        <span className="text-white/50">状态:</span>
                        <span className="ml-2">{source.enabled ? '启用' : '禁用'}</span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </Card>
        </motion.div>
      </div>
    </div>
  );
};

export default DataSourceManagementPage;