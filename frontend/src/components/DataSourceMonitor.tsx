/**
 * 数据源监控仪表板组件
 * 提供数据源性能监控、状态查看和实时指标展示
 */

import React, { useState, useEffect } from 'react';
import { useInterval } from '../hooks/useTimerManager';
import { 
  Card, 
  CardHeader, 
  CardBody as CardContent,
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
  Button,
  Badge,
  Alert,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
  Progress,
  Separator
} from '@/components/ui';
import { 
  Activity, 
  RefreshCw, 
  Play, 
  Pause, 
  TrendingUp, 
  TrendingDown,
  AlertCircle,
  CheckCircle,
  Clock,
  Zap,
  BarChart3,
  Settings
} from 'lucide-react';

interface SourceMetrics {
  name: string;
  is_healthy: boolean;
  health_score: number;
  success_rate: number;
  avg_response_time: number;
  data_quality: number;
  last_success: string | null;
  consecutive_failures: number;
  issues: string[];
}

interface PerformanceSummary {
  monitoring_status: {
    is_monitoring: boolean;
    buffer_size: number;
    last_collection: string;
  };
  sources: SourceMetrics[];
  overall_health: string;
  total_sources: number;
  healthy_sources: number;
}

interface RealtimeMetrics {
  metrics: any[];
  realtime_data: { [key: string]: any };
  collection_time: string;
}

interface AdjustmentHistory {
  source_name: string;
  old_weight: number;
  new_weight: number;
  adjustment_reason: string;
  timestamp: number;
  performance_metrics: any;
}

const DataSourceMonitor: React.FC = () => {
  const [performanceSummary, setPerformanceSummary] = useState<PerformanceSummary | null>(null);
  const [realtimeMetrics, setRealtimeMetrics] = useState<RealtimeMetrics | null>(null);
  const [adjustmentHistory, setAdjustmentHistory] = useState<AdjustmentHistory[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [monitoringStatus, setMonitoringStatus] = useState<boolean>(false);
  const [autoAdjustmentStatus, setAutoAdjustmentStatus] = useState<boolean>(false);
  const [activeTab, setActiveTab] = useState('overview');

  const loadMonitorData = async () => {
    try {
      setError(null);
      
      // 并行加载多个数据
      const [summaryRes, realtimeRes, historyRes, monitorStatusRes, adjusterStatusRes] = await Promise.all([
        fetch('/api/v1/data-sources/status'),
        fetch('/api/v1/data-sources/performance'),
        fetch('/api/v1/performance/adjuster/history?limit=20'),
        fetch('/api/v1/performance/monitor/status'),
        fetch('/api/v1/performance/adjuster/weights')
      ]);

      if (summaryRes.ok) {
        const summaryData = await summaryRes.json();
        setPerformanceSummary(summaryData.data);
      }

      if (realtimeRes.ok) {
        const realtimeData = await realtimeRes.json();
        setRealtimeMetrics(realtimeData.data);
      }

      if (historyRes.ok) {
        const historyData = await historyRes.json();
        setAdjustmentHistory(historyData.data.adjustments || []);
      }

      if (monitorStatusRes.ok) {
        const monitorData = await monitorStatusRes.json();
        setMonitoringStatus(monitorData.data.monitoring_status?.is_monitoring || false);
      }

      if (adjusterStatusRes.ok) {
        const adjusterData = await adjusterStatusRes.json();
        setAutoAdjustmentStatus(adjusterData.data.auto_adjustment?.adjusting || false);
      }

    } catch (err) {
      setError(err instanceof Error ? err.message : '加载监控数据失败');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadMonitorData();
  }, []);

  // 使用新的定时器管理器，每5秒刷新
  useInterval(loadMonitorData, 5000);

  const startMonitoring = async () => {
    try {
      const response = await fetch('/api/v1/performance/monitor/start', { method: 'GET' });
      if (response.ok) {
        setMonitoringStatus(true);
        await loadMonitorData();
      }
    } catch (err) {
      setError('启动监控失败');
    }
  };

  const stopMonitoring = async () => {
    try {
      const response = await fetch('/api/v1/performance/monitor/stop', { method: 'GET' });
      if (response.ok) {
        setMonitoringStatus(false);
        await loadMonitorData();
      }
    } catch (err) {
      setError('停止监控失败');
    }
  };

  const startAutoAdjustment = async () => {
    try {
      const response = await fetch('/api/v1/performance/adjuster/start', { method: 'POST' });
      if (response.ok) {
        setAutoAdjustmentStatus(true);
        await loadMonitorData();
      }
    } catch (err) {
      setError('启动自动调整失败');
    }
  };

  const stopAutoAdjustment = async () => {
    try {
      const response = await fetch('/api/v1/performance/adjuster/stop', { method: 'POST' });
      if (response.ok) {
        setAutoAdjustmentStatus(false);
        await loadMonitorData();
      }
    } catch (err) {
      setError('停止自动调整失败');
    }
  };

  const getHealthBadge = (isHealthy: boolean, healthScore: number) => {
    if (isHealthy && healthScore > 0.8) {
      return <Badge className="bg-green-100 text-green-800"><CheckCircle className="h-3 w-3 mr-1" />健康</Badge>;
    } else if (isHealthy && healthScore > 0.5) {
      return <Badge className="bg-yellow-100 text-yellow-800"><Clock className="h-3 w-3 mr-1" />一般</Badge>;
    } else {
      return <Badge className="bg-red-100 text-red-800"><AlertCircle className="h-3 w-3 mr-1" />异常</Badge>;
    }
  };

  const formatTimestamp = (timestamp: number) => {
    return new Date(timestamp * 1000).toLocaleString();
  };

  const getOverallHealthColor = (health: string) => {
    switch (health) {
      case 'healthy': return 'text-green-600';
      case 'degraded': return 'text-yellow-600';
      case 'unhealthy': return 'text-red-600';
      default: return 'text-gray-600';
    }
  };

  if (loading && !performanceSummary) {
    return (
      <div className="flex items-center justify-center p-8">
        <RefreshCw className="h-8 w-8 animate-spin" />
        <span className="ml-2">加载监控数据中...</span>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* 头部控制 */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">数据源监控仪表板</h2>
          <p className="text-gray-600">实时监控数据源性能和状态</p>
        </div>
        <div className="flex space-x-2">
          <Button
            onClick={monitoringStatus ? stopMonitoring : startMonitoring}
            variant={monitoringStatus ? "destructive" : "default"}
            size="sm"
          >
            {monitoringStatus ? <Pause className="h-4 w-4 mr-2" /> : <Play className="h-4 w-4 mr-2" />}
            {monitoringStatus ? '停止监控' : '启动监控'}
          </Button>
          <Button
            onClick={autoAdjustmentStatus ? stopAutoAdjustment : startAutoAdjustment}
            variant={autoAdjustmentStatus ? "destructive" : "outline"}
            size="sm"
          >
            <Settings className="h-4 w-4 mr-2" />
            {autoAdjustmentStatus ? '停止自动调整' : '启动自动调整'}
          </Button>
          <Button onClick={loadMonitorData} variant="outline" size="sm">
            <RefreshCw className="h-4 w-4 mr-2" />
            刷新
          </Button>
        </div>
      </div>

      {/* 状态提示 */}
      {error && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <div>{error}</div>
        </Alert>
      )}

      {/* 整体状态概览 */}
      {performanceSummary && (
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center space-x-2">
                <Activity className="h-5 w-5 text-blue-600" />
                <div>
                  <p className="text-sm text-gray-600">整体状态</p>
                  <p className={`text-lg font-semibold ${getOverallHealthColor(performanceSummary.overall_health)}`}>
                    {performanceSummary.overall_health === 'healthy' ? '健康' : 
                     performanceSummary.overall_health === 'degraded' ? '降级' : '异常'}
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>
          
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center space-x-2">
                <CheckCircle className="h-5 w-5 text-green-600" />
                <div>
                  <p className="text-sm text-gray-600">健康数据源</p>
                  <p className="text-lg font-semibold">
                    {performanceSummary.healthy_sources}/{performanceSummary.total_sources}
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>
          
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center space-x-2">
                <Zap className="h-5 w-5 text-purple-600" />
                <div>
                  <p className="text-sm text-gray-600">监控状态</p>
                  <p className="text-lg font-semibold">
                    {monitoringStatus ? '运行中' : '已停止'}
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>
          
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center space-x-2">
                <Settings className="h-5 w-5 text-orange-600" />
                <div>
                  <p className="text-sm text-gray-600">自动调整</p>
                  <p className="text-lg font-semibold">
                    {autoAdjustmentStatus ? '运行中' : '已停止'}
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {/* 监控标签页 */}
      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList className="grid w-full grid-cols-4">
          <TabsTrigger value="overview">概览</TabsTrigger>
          <TabsTrigger value="realtime">实时指标</TabsTrigger>
          <TabsTrigger value="adjustments">调整历史</TabsTrigger>
          <TabsTrigger value="details">详细信息</TabsTrigger>
        </TabsList>

        {/* 概览标签页 */}
        <TabsContent value="overview" className="space-y-4">
          {performanceSummary && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              {/* 数据源状态列表 */}
              <Card>
            <CardHeader>
              <h3 className="text-lg font-semibold">数据源状态</h3>
            </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    {performanceSummary.sources.map((source) => (
                      <div key={source.name} className="flex items-center justify-between p-3 border rounded-lg">
                        <div className="flex items-center space-x-3">
                          <div>
                            <h4 className="font-medium">{source.name}</h4>
                            <div className="flex items-center space-x-2 text-sm text-gray-600">
                              {getHealthBadge(source.is_healthy, source.health_score)}
                              <span>健康分数: {Math.round(source.health_score * 100)}%</span>
                            </div>
                          </div>
                        </div>
                        <div className="text-right text-sm">
                          <div>成功率: {Math.round(source.success_rate * 100)}%</div>
                          <div>响应时间: {source.avg_response_time.toFixed(0)}ms</div>
                        </div>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>

              {/* 性能图表 */}
              <Card>
                <CardHeader>
                  <h3 className="text-lg font-semibold">性能指标</h3>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    {performanceSummary.sources.map((source) => (
                      <div key={source.name} className="space-y-2">
                        <div className="flex justify-between text-sm">
                          <span>{source.name}</span>
                          <span>{Math.round(source.success_rate * 100)}%</span>
                        </div>
                        <Progress value={source.success_rate * 100} className="h-2" />
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            </div>
          )}
        </TabsContent>

        {/* 实时指标标签页 */}
        <TabsContent value="realtime" className="space-y-4">
          {realtimeMetrics && (
            <Card>
              <CardHeader>
                <h3 className="text-lg font-semibold">实时性能指标</h3>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {Object.entries(realtimeMetrics.realtime_data).map(([sourceName, metrics]) => (
                    <div key={sourceName} className="p-4 border rounded-lg">
                      <h4 className="font-medium mb-2">{sourceName}</h4>
                      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                        <div>
                          <p className="text-gray-600">请求频率</p>
                          <p className="font-semibold">{metrics.requests_per_minute?.toFixed(1) || 0}/分钟</p>
                        </div>
                        <div>
                          <p className="text-gray-600">成功率</p>
                          <p className="font-semibold">{Math.round((metrics.success_rate || 0) * 100)}%</p>
                        </div>
                        <div>
                          <p className="text-gray-600">平均响应时间</p>
                          <p className="font-semibold">{metrics.avg_response_time?.toFixed(0) || 0}ms</p>
                        </div>
                        <div>
                          <p className="text-gray-600">数据质量</p>
                          <p className="font-semibold">{Math.round((metrics.avg_data_quality || 0) * 100)}%</p>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        {/* 调整历史标签页 */}
        <TabsContent value="adjustments" className="space-y-4">
          <Card>
            <CardHeader>
              <h3 className="text-lg font-semibold">权重调整历史</h3>
            </CardHeader>
            <CardContent>
              {adjustmentHistory.length > 0 ? (
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>时间</TableHead>
                      <TableHead>数据源</TableHead>
                      <TableHead>旧权重</TableHead>
                      <TableHead>新权重</TableHead>
                      <TableHead>调整原因</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {adjustmentHistory.map((adjustment, index) => (
                      <TableRow key={index}>
                        <TableCell>{formatTimestamp(adjustment.timestamp)}</TableCell>
                        <TableCell>{adjustment.source_name}</TableCell>
                        <TableCell>{adjustment.old_weight.toFixed(3)}</TableCell>
                        <TableCell>
                          <div className="flex items-center space-x-2">
                            <span>{adjustment.new_weight.toFixed(3)}</span>
                            {adjustment.new_weight > adjustment.old_weight ? (
                              <TrendingUp className="h-4 w-4 text-green-600" />
                            ) : (
                              <TrendingDown className="h-4 w-4 text-red-600" />
                            )}
                          </div>
                        </TableCell>
                        <TableCell>{adjustment.adjustment_reason}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              ) : (
                <div className="text-center py-8 text-gray-500">
                  暂无调整历史记录
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        {/* 详细信息标签页 */}
        <TabsContent value="details" className="space-y-4">
          {performanceSummary && (
            <div className="space-y-4">
              {performanceSummary.sources.map((source) => (
                <Card key={source.name}>
                  <CardHeader>
                    <h3 className="text-lg font-semibold flex items-center space-x-2">
                      {getHealthBadge(source.is_healthy, source.health_score)}
                      <span>{source.name}</span>
                    </h3>
                  </CardHeader>
                  <CardContent>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      <div className="space-y-2">
                        <div className="flex justify-between">
                          <span className="text-gray-600">成功率:</span>
                          <span className="font-semibold">{Math.round(source.success_rate * 100)}%</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-gray-600">平均响应时间:</span>
                          <span className="font-semibold">{source.avg_response_time.toFixed(0)}ms</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-gray-600">数据质量:</span>
                          <span className="font-semibold">{Math.round(source.data_quality * 100)}%</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-gray-600">连续失败次数:</span>
                          <span className="font-semibold">{source.consecutive_failures}</span>
                        </div>
                      </div>
                      <div className="space-y-2">
                        <div className="flex justify-between">
                          <span className="text-gray-600">最后成功时间:</span>
                          <span className="font-semibold">
                            {source.last_success ? new Date(source.last_success).toLocaleString() : '未知'}
                          </span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-gray-600">健康分数:</span>
                          <span className="font-semibold">{Math.round(source.health_score * 100)}%</span>
                        </div>
                      </div>
                    </div>
                    
                    {source.issues.length > 0 && (
                      <div className="mt-4">
                        <Separator className="my-2" />
                        <div>
                          <p className="text-sm font-medium text-red-600 mb-2">问题列表:</p>
                          <ul className="text-sm text-red-600 space-y-1">
                            {source.issues.map((issue, index) => (
                              <li key={index} className="flex items-start space-x-2">
                                <AlertCircle className="h-4 w-4 mt-0.5 flex-shrink-0" />
                                <span>{issue}</span>
                              </li>
                            ))}
                          </ul>
                        </div>
                      </div>
                    )}
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default DataSourceMonitor;
