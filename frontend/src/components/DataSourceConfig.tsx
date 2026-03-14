/**
 * 数据源配置组件
 * 提供数据源配置的查看、编辑和管理功能
 */

import React, { useState, useEffect } from 'react';
import { 
  Card, 
  CardHeader, 
  CardBody as CardContent,
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
  Button,
  Input,
  Label,
  Select,
  Switch,
  Badge,
  Alert,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger
} from '@/components/ui';
import { 
  Settings, 
  Save, 
  RefreshCw, 
  History, 
  Camera, 
  RotateCcw,
  AlertCircle,
  CheckCircle,
  Clock
} from 'lucide-react';

interface DataSourceConfig {
  name: string;
  enabled: boolean;
  is_default: boolean;
  api_key?: string;
  endpoint?: string;
  timeout: number;
  rate_limit?: number;
  retry_count: number;
  daily_limit: number;
}

interface DynamicWeights {
  [key: string]: number;
}

interface DataTypePreferences {
  realtime: string;
  financial: string;
  technical: string;
  search: string;
}

interface HybridStrategy {
  primary_source: string;
  fallback_sources: string[];
  parallel_sources: string[];
  fusion_enabled: boolean;
  timeout: number;
  retry_count: number;
}

interface ConfigData {
  data_sources: { [key: string]: DataSourceConfig };
  dynamic_selector: {
    base_weights: DynamicWeights;
    performance_multipliers: DynamicWeights;
    user_preference_multipliers: DynamicWeights;
    data_type_preferences: DataTypePreferences;
  };
  hybrid_strategies: { [key: string]: HybridStrategy };
  available_sources: string[];
  available_data_types: string[];
}

const DataSourceConfig: React.FC = () => {
  const [configData, setConfigData] = useState<ConfigData | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState('data-sources');
  
  // 编辑状态
  const [editingSource, setEditingSource] = useState<string | null>(null);
  const [editingWeights, setEditingWeights] = useState<DynamicWeights>({});
  const [editingPreferences, setEditingPreferences] = useState<DataTypePreferences>({
    realtime: 'akshare',
    financial: 'akshare',
    technical: 'akshare',
    search: 'akshare'
  });
  const [editingStrategy, setEditingStrategy] = useState<HybridStrategy | null>(null);
  const [editingStrategyType, setEditingStrategyType] = useState<string | null>(null);

  // 快照和历史
  const [snapshots, setSnapshots] = useState<any[]>([]);
  const [changeHistory, setChangeHistory] = useState<any[]>([]);
  const [showSnapshotDialog, setShowSnapshotDialog] = useState(false);
  const [snapshotVersion, setSnapshotVersion] = useState('');

  useEffect(() => {
    loadConfigData();
  }, []);

  const loadConfigData = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const response = await fetch('/api/v1/data-source-config');
      if (!response.ok) {
        throw new Error('获取配置失败');
      }
      
      const data = await response.json();
      setConfigData(data.data);
      
      // 初始化编辑状态
      if (data.data) {
        setEditingWeights({ ...data.data.dynamic_selector.base_weights });
        setEditingPreferences({ ...data.data.dynamic_selector.data_type_preferences });
      }
      
    } catch (err) {
      setError(err instanceof Error ? err.message : '加载配置失败');
    } finally {
      setLoading(false);
    }
  };

  const saveDataSourceConfig = async (sourceName: string, updates: Partial<DataSourceConfig>) => {
    try {
      setSaving(true);
      setError(null);
      
      const response = await fetch(`/api/v1/data-source-config/data-sources/${sourceName}`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(updates),
      });
      
      if (!response.ok) {
        throw new Error('保存配置失败');
      }
      
      setSuccess('数据源配置已保存');
      setEditingSource(null);
      await loadConfigData();
      
    } catch (err) {
      setError(err instanceof Error ? err.message : '保存配置失败');
    } finally {
      setSaving(false);
    }
  };

  const saveDynamicWeights = async () => {
    try {
      setSaving(true);
      setError(null);
      
      const response = await fetch('/api/v1/data-source-config/dynamic-weights', {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(editingWeights),
      });
      
      if (!response.ok) {
        throw new Error('保存权重配置失败');
      }
      
      setSuccess('动态权重已保存');
      await loadConfigData();
      
    } catch (err) {
      setError(err instanceof Error ? err.message : '保存权重配置失败');
    } finally {
      setSaving(false);
    }
  };

  const saveDataTypePreferences = async () => {
    try {
      setSaving(true);
      setError(null);
      
      const response = await fetch('/api/v1/data-source-config/data-type-preferences', {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(editingPreferences),
      });
      
      if (!response.ok) {
        throw new Error('保存数据类型偏好失败');
      }
      
      setSuccess('数据类型偏好已保存');
      await loadConfigData();
      
    } catch (err) {
      setError(err instanceof Error ? err.message : '保存数据类型偏好失败');
    } finally {
      setSaving(false);
    }
  };

  const saveHybridStrategy = async () => {
    if (!editingStrategyType || !editingStrategy) return;
    
    try {
      setSaving(true);
      setError(null);
      
      const response = await fetch(`/api/v1/data-source-config/hybrid-strategies/${editingStrategyType}`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(editingStrategy),
      });
      
      if (!response.ok) {
        throw new Error('保存混合策略失败');
      }
      
      setSuccess('混合策略已保存');
      setEditingStrategy(null);
      setEditingStrategyType(null);
      await loadConfigData();
      
    } catch (err) {
      setError(err instanceof Error ? err.message : '保存混合策略失败');
    } finally {
      setSaving(false);
    }
  };

  const reloadConfig = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const response = await fetch('/api/v1/data-source-config/reload', {
        method: 'POST',
      });
      
      if (!response.ok) {
        throw new Error('重新加载配置失败');
      }
      
      setSuccess('配置已重新加载');
      await loadConfigData();
      
    } catch (err) {
      setError(err instanceof Error ? err.message : '重新加载配置失败');
    } finally {
      setLoading(false);
    }
  };

  const createSnapshot = async () => {
    try {
      setSaving(true);
      setError(null);
      
      const response = await fetch('/api/v1/data-source-config/snapshots', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ version: snapshotVersion }),
      });
      
      if (!response.ok) {
        throw new Error('创建快照失败');
      }
      
      setSuccess('配置快照已创建');
      setShowSnapshotDialog(false);
      setSnapshotVersion('');
      await loadSnapshots();
      
    } catch (err) {
      setError(err instanceof Error ? err.message : '创建快照失败');
    } finally {
      setSaving(false);
    }
  };

  const loadSnapshots = async () => {
    try {
      const response = await fetch('/api/v1/data-source-config/snapshots');
      if (response.ok) {
        const data = await response.json();
        setSnapshots(data.data || []);
      }
    } catch (err) {
      console.error('加载快照失败:', err);
    }
  };

  const loadChangeHistory = async () => {
    try {
      const response = await fetch('/api/v1/data-source-config/history');
      if (response.ok) {
        const data = await response.json();
        setChangeHistory(data.data || []);
      }
    } catch (err) {
      console.error('加载变更历史失败:', err);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center p-8">
        <RefreshCw className="h-8 w-8 animate-spin" />
        <span className="ml-2">加载配置中...</span>
      </div>
    );
  }

  if (!configData) {
    return (
      <Alert>
        <AlertCircle className="h-4 w-4" />
        <div>
          无法加载配置数据
        </div>
      </Alert>
    );
  }

  return (
    <div className="space-y-6">
      {/* 头部操作 */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">数据源配置管理</h2>
          <p className="text-gray-600">管理数据源配置、权重和策略</p>
        </div>
        <div className="flex space-x-2">
          <Button onClick={reloadConfig} variant="outline" disabled={loading}>
            <RefreshCw className="h-4 w-4 mr-2" />
            重新加载
          </Button>
          <Dialog open={showSnapshotDialog} onOpenChange={setShowSnapshotDialog}>
            <DialogTrigger asChild>
              <Button variant="outline">
                <Camera className="h-4 w-4 mr-2" />
                创建快照
              </Button>
            </DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>创建配置快照</DialogTitle>
                <DialogDescription>
                  为当前配置创建一个快照，以便后续恢复
                </DialogDescription>
              </DialogHeader>
              <div className="space-y-4">
                <div>
                  <Label htmlFor="snapshot-version">快照版本</Label>
                  <Input
                    id="snapshot-version"
                    value={snapshotVersion}
                    onChange={(e) => setSnapshotVersion(e.target.value)}
                    placeholder="例如: v1.0.0"
                  />
                </div>
              </div>
              <DialogFooter>
                <Button variant="outline" onClick={() => setShowSnapshotDialog(false)}>
                  取消
                </Button>
                <Button onClick={createSnapshot} disabled={!snapshotVersion || saving}>
                  {saving ? '创建中...' : '创建快照'}
                </Button>
              </DialogFooter>
            </DialogContent>
          </Dialog>
        </div>
      </div>

      {/* 状态提示 */}
      {error && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <div>{error}</div>
        </Alert>
      )}
      
      {success && (
        <Alert>
          <CheckCircle className="h-4 w-4" />
          <div>{success}</div>
        </Alert>
      )}

      {/* 配置标签页 */}
      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList className="grid w-full grid-cols-4">
          <TabsTrigger value="data-sources">数据源配置</TabsTrigger>
          <TabsTrigger value="dynamic-weights">动态权重</TabsTrigger>
          <TabsTrigger value="data-type-preferences">数据类型偏好</TabsTrigger>
          <TabsTrigger value="hybrid-strategies">混合策略</TabsTrigger>
        </TabsList>

        {/* 数据源配置 */}
        <TabsContent value="data-sources" className="space-y-4">
          <Card>
            <CardHeader>
              <h3 className="text-lg font-semibold">数据源配置</h3>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {Object.entries(configData.data_sources).map(([name, config]) => (
                  <Card key={name} className="p-4">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center space-x-4">
                        <div>
                          <h3 className="font-semibold">{name}</h3>
                          <div className="flex items-center space-x-2 text-sm text-gray-600">
                            <Badge variant={config.enabled ? 'default' : 'secondary'}>
                              {config.enabled ? '启用' : '禁用'}
                            </Badge>
                            {config.is_default && (
                              <Badge variant="outline">默认</Badge>
                            )}
                          </div>
                        </div>
                      </div>
                      <div className="flex space-x-2">
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => setEditingSource(editingSource === name ? null : name)}
                        >
                          {editingSource === name ? '取消' : '编辑'}
                        </Button>
                      </div>
                    </div>
                    
                    {editingSource === name && (
                      <div className="mt-4 space-y-4 border-t pt-4">
                        <div className="grid grid-cols-2 gap-4">
                          <div className="flex items-center space-x-2">
                            <Switch
                              id={`enabled-${name}`}
                              checked={config.enabled}
                              onCheckedChange={(checked) => 
                                saveDataSourceConfig(name, { enabled: checked })
                              }
                            />
                            <Label htmlFor={`enabled-${name}`}>启用</Label>
                          </div>
                          <div className="flex items-center space-x-2">
                            <Switch
                              id={`default-${name}`}
                              checked={config.is_default}
                              onCheckedChange={(checked) => 
                                saveDataSourceConfig(name, { is_default: checked })
                              }
                            />
                            <Label htmlFor={`default-${name}`}>设为默认</Label>
                          </div>
                        </div>
                        
                        <div className="grid grid-cols-2 gap-4">
                          <div>
                            <Label htmlFor={`timeout-${name}`}>超时时间 (秒)</Label>
                            <Input
                              id={`timeout-${name}`}
                              type="number"
                              value={config.timeout}
                              onChange={(e) => 
                                saveDataSourceConfig(name, { timeout: Number(e.target.value) })
                              }
                            />
                          </div>
                          <div>
                            <Label htmlFor={`retry-${name}`}>重试次数</Label>
                            <Input
                              id={`retry-${name}`}
                              type="number"
                              value={config.retry_count}
                              onChange={(e) => 
                                saveDataSourceConfig(name, { retry_count: Number(e.target.value) })
                              }
                            />
                          </div>
                        </div>
                        
                        {config.api_key && (
                          <div>
                            <Label htmlFor={`api-key-${name}`}>API密钥</Label>
                            <Input
                              id={`api-key-${name}`}
                              type="password"
                              value={config.api_key}
                              onChange={(e) => 
                                saveDataSourceConfig(name, { api_key: e.target.value })
                              }
                            />
                          </div>
                        )}
                      </div>
                    )}
                  </Card>
                ))}
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        {/* 动态权重配置 */}
        <TabsContent value="dynamic-weights" className="space-y-4">
          <Card>
            <CardHeader>
              <h3 className="text-lg font-semibold">动态权重配置</h3>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {Object.entries(editingWeights).map(([source, weight]) => (
                  <div key={source} className="flex items-center space-x-4">
                    <Label className="w-32">{source}</Label>
                    <Input
                      type="number"
                      min="0.1"
                      max="1.0"
                      step="0.1"
                      value={weight}
                      onChange={(e) => 
                        setEditingWeights(prev => ({
                          ...prev,
                          [source]: Number(e.target.value)
                        }))
                      }
                      className="w-32"
                    />
                    <div className="w-16 text-sm text-gray-600">
                      {Math.round(weight * 100)}%
                    </div>
                  </div>
                ))}
                <div className="flex justify-end">
                  <Button onClick={saveDynamicWeights} disabled={saving}>
                    <Save className="h-4 w-4 mr-2" />
                    {saving ? '保存中...' : '保存权重'}
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        {/* 数据类型偏好配置 */}
        <TabsContent value="data-type-preferences" className="space-y-4">
          <Card>
            <CardHeader>
              <h3 className="text-lg font-semibold">数据类型偏好配置</h3>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {Object.entries(editingPreferences).map(([dataType, preferredSource]) => (
                  <div key={dataType} className="flex items-center space-x-4">
                    <Label className="w-24 capitalize">{dataType}</Label>
                    <Select
                      value={preferredSource}
                      onChange={(value) => 
                        setEditingPreferences(prev => ({
                          ...prev,
                          [dataType]: value
                        }))
                      }
                      options={configData.available_sources.map(source => ({
                        value: source,
                        label: source
                      }))}
                      className="w-48"
                    />
                  </div>
                ))}
                <div className="flex justify-end">
                  <Button onClick={saveDataTypePreferences} disabled={saving}>
                    <Save className="h-4 w-4 mr-2" />
                    {saving ? '保存中...' : '保存偏好'}
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        {/* 混合策略配置 */}
        <TabsContent value="hybrid-strategies" className="space-y-4">
          <Card>
            <CardHeader>
              <h3 className="text-lg font-semibold">混合策略配置</h3>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {Object.entries(configData.hybrid_strategies).map(([dataType, strategy]) => (
                  <Card key={dataType} className="p-4">
                    <div className="flex items-center justify-between">
                      <div>
                        <h3 className="font-semibold capitalize">{dataType}</h3>
                        <div className="text-sm text-gray-600">
                          主数据源: {strategy.primary_source} | 
                          融合: {strategy.fusion_enabled ? '启用' : '禁用'}
                        </div>
                      </div>
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => {
                          setEditingStrategyType(dataType);
                          setEditingStrategy({ ...strategy });
                        }}
                      >
                        编辑
                      </Button>
                    </div>
                  </Card>
                ))}
                
                {editingStrategy && editingStrategyType && (
                  <Card className="p-4 border-blue-200 bg-blue-50">
                    <h3 className="font-semibold mb-4">编辑策略: {editingStrategyType}</h3>
                    <div className="space-y-4">
                      <div>
                        <Label>主数据源</Label>
                        <Select
                          value={editingStrategy.primary_source}
                          onChange={(value) => 
                            setEditingStrategy(prev => prev ? { ...prev, primary_source: value } : null)
                          }
                          options={configData.available_sources.map(source => ({
                            value: source,
                            label: source
                          }))}
                        />
                      </div>
                      
                      <div className="flex items-center space-x-2">
                        <Switch
                          id="fusion-enabled"
                          checked={editingStrategy.fusion_enabled}
                          onCheckedChange={(checked) => 
                            setEditingStrategy(prev => prev ? { ...prev, fusion_enabled: checked } : null)
                          }
                        />
                        <Label htmlFor="fusion-enabled">启用数据融合</Label>
                      </div>
                      
                      <div className="grid grid-cols-2 gap-4">
                        <div>
                          <Label>超时时间 (秒)</Label>
                          <Input
                            type="number"
                            value={editingStrategy.timeout}
                            onChange={(e) => 
                              setEditingStrategy(prev => prev ? { ...prev, timeout: Number(e.target.value) } : null)
                            }
                          />
                        </div>
                        <div>
                          <Label>重试次数</Label>
                          <Input
                            type="number"
                            value={editingStrategy.retry_count}
                            onChange={(e) => 
                              setEditingStrategy(prev => prev ? { ...prev, retry_count: Number(e.target.value) } : null)
                            }
                          />
                        </div>
                      </div>
                      
                      <div className="flex justify-end space-x-2">
                        <Button
                          variant="outline"
                          onClick={() => {
                            setEditingStrategy(null);
                            setEditingStrategyType(null);
                          }}
                        >
                          取消
                        </Button>
                        <Button onClick={saveHybridStrategy} disabled={saving}>
                          <Save className="h-4 w-4 mr-2" />
                          {saving ? '保存中...' : '保存策略'}
                        </Button>
                      </div>
                    </div>
                  </Card>
                )}
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default DataSourceConfig;
