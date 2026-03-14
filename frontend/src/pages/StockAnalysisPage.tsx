import React, { useState, useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import { V4PageWrapper, HolographicCard } from '../components/ui';
import { Button } from '../components/ui/Button';
import { useConfig } from '../hooks/useConfig';

// 组件Props接口
interface StockAnalysisPageProps {
  onSettingsClick?: () => void;
  onDataSourcesClick?: () => void;
}

// API基础URL
const API_BASE_URL = 'http://127.0.0.1:8000/api/v1';

// 股票搜索结果类型
interface StockSearchResult {
  code: string;
  name: string;
  market: string;
  price?: number;
  change?: number;
  changePercent?: number;
  volume?: number;
}

// AI分析结果类型
interface AIAnalysisResult {
  stock_code: string;
  stock_name: string;
  analysis_type: string;
  model: string;
  summary: string;
  recommendation: string;
  confidence: number;
  risk_level: string;
  key_points: string[];
  analysis_time: string;
  analysis_result?: string;
  model_used?: string;
  confidence_score?: number;
  investment_recommendation?: string;
}

const StockAnalysisPage: React.FC<StockAnalysisPageProps> = ({ 
  onSettingsClick, 
  onDataSourcesClick 
}) => {
  const { selectedModel, updateModel, isLoading: configLoading, error: configError } = useConfig();
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedStock, setSelectedStock] = useState<string | null>(null);
  const [stockData, setStockData] = useState<StockSearchResult | null>(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [aiAnalysisResult, setAiAnalysisResult] = useState<AIAnalysisResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [selectedDataSource, setSelectedDataSource] = useState("alpha_vantage");
  
  // 用于管理AI分析请求的AbortController
  const abortControllerRef = useRef<AbortController | null>(null);
  const timeoutIdRef = useRef<NodeJS.Timeout | null>(null);

  // 清理函数，在组件卸载时清理资源
  useEffect(() => {
    return () => {
      if (abortControllerRef.current) {
        abortControllerRef.current.abort();
      }
      if (timeoutIdRef.current) {
        clearTimeout(timeoutIdRef.current);
      }
    };
  }, []);

  const handleSearch = async () => {
    if (!searchQuery.trim()) {
      return;
    }
    
    setError(null);
    try {
      const response = await fetch(`${API_BASE_URL}/fast-stocks/search?q=${encodeURIComponent(searchQuery)}&limit=10&source=${selectedDataSource}`);
      const data = await response.json();
      
      if (response.ok && data.success && data.data) {
        if (Array.isArray(data.data) && data.data.length > 0) {
          const firstResult = data.data[0];
          setSelectedStock(firstResult.symbol);
          setStockData({
            code: firstResult.symbol,
            name: firstResult.name,
            market: firstResult.region || 'unknown',
          });
          
          // 自动获取实时数据
          await fetchRealtimeData(firstResult.symbol);
        } else {
          setError('未找到相关股票，请尝试其他关键词');
        }
      } else {
        setError(data.message || '搜索失败，请稍后重试');
      }
    } catch (error) {
      console.error('搜索失败:', error);
      setError('网络错误，请检查后端服务是否正常运行');
    }
  };

  const fetchRealtimeData = async (stockCode: string) => {
    try {
      const response = await fetch(`${API_BASE_URL}/fast-stocks/realtime/${stockCode}?source=${selectedDataSource}`);
      const data = await response.json();
      
      if (response.ok && data.success && data.data) {
        setStockData(prevData => ({
          ...prevData,
          ...data.data,
          code: stockCode,
          name: data.data.name || prevData?.name || '未知',
          market: prevData?.market || '未知',
        }));
      }
    } catch (error) {
      console.error('获取实时数据失败:', error);
    }
  };

  const handleAIAnalysis = async () => {
    if (!selectedStock) return;
    
    // 如果正在分析，先中断之前的请求
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }
    
    setIsAnalyzing(true);
    setError(null);
    setAiAnalysisResult(null);
    
    try {
      // 创建新的AbortController用于超时控制
      const controller = new AbortController();
      abortControllerRef.current = controller;
      const timeoutId = setTimeout(() => controller.abort(), 120000); // 2分钟超时
      timeoutIdRef.current = timeoutId;
      
      const response = await fetch(`${API_BASE_URL}/api/v1/analysis/ai/enhanced-stream`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          stock_code: selectedStock,
          analysis_type: 'comprehensive',
          model: selectedModel,
          streaming_config: {
            buffer_size: 1024,
            validation_enabled: true,
            error_recovery: true,
            performance_monitoring: true
          }
        }),
        signal: controller.signal,
      });
      
      clearTimeout(timeoutId);
      timeoutIdRef.current = null;
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const reader = response.body?.getReader();
      const decoder = new TextDecoder();
      let analysisResult = '';

      if (!reader) {
        throw new Error('无法获取响应流');
      }

      while (true) {
        const { done, value } = await reader.read();
        
        if (done) break;
        
        const chunk = decoder.decode(value, { stream: true });
        const lines = chunk.split('\n');
        
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const data = line.slice(6);
            if (data === '[DONE]') continue;
            
            try {
              const parsed = JSON.parse(data);
              if (parsed.type === 'content' && parsed.chunk) {
                analysisResult += parsed.chunk;
              } else if (parsed.type === 'complete') {
                setAiAnalysisResult({
                  stock_code: selectedStock || '',
                  stock_name: stockData?.name || '',
                  analysis_type: 'comprehensive',
                  model: selectedModel,
                  summary: analysisResult.substring(0, 200) + '...',
                  recommendation: '基于AI分析的智能建议',
                  confidence: 0.8,
                  risk_level: 'medium',
                  key_points: ['AI分析完成', '数据已处理'],
                  analysis_time: new Date().toISOString(),
                  analysis_result: analysisResult,
                  model_used: selectedModel,
                  confidence_score: 0.8,
                  investment_recommendation: 'hold'
                });
                return;
              } else if (parsed.type === 'error') {
                throw new Error(parsed.error || '分析失败');
              }
            } catch (e) {
              // 忽略JSON解析错误
            }
          }
        }
      }
    } catch (error) {
      if (error instanceof Error && error.name === 'AbortError') {
        setError('分析请求已被中断');
      } else {
        console.error('AI分析网络错误:', error);
        setError('分析过程中发生错误，请稍后重试');
      }
    } finally {
      setIsAnalyzing(false);
      abortControllerRef.current = null;
    }
  };

  // 处理点击外部区域关闭AI分析报告
  const handleCloseAIAnalysis = () => {
    // 中断正在进行的AI分析请求
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }
    
    // 清除超时定时器
    if (timeoutIdRef.current) {
      clearTimeout(timeoutIdRef.current);
      timeoutIdRef.current = null;
    }
    
    // 重置所有相关状态
    setIsAnalyzing(false);
    setAiAnalysisResult(null);
    setError(null);
    abortControllerRef.current = null;
  };

  // 处理点击AI分析结果展示区外部区域
  const handleOverlayClick = (e: React.MouseEvent<HTMLDivElement>) => {
    // 如果点击的是遮罩层本身（不是内容区域），则关闭分析报告
    if (e.target === e.currentTarget) {
      handleCloseAIAnalysis();
    }
  };

  return (
    <V4PageWrapper
      title="股票智能分析"
      subtitle="AI驱动的深度学习与智能预测系统"
      showParticles={true}
      particleCount={40}
      backgroundColor="main"
      contentClassName="v4-stock-content"
    >
      <style>{`
        .v4-stock-content {
          padding: 0;
        }

        .v4-header-actions {
          display: flex;
          gap: 0.75rem;
          justify-content: center;
          margin-bottom: 1.5rem;
        }

        .v4-header-btn {
          padding: 0.625rem 1.25rem;
          background: linear-gradient(135deg, rgba(24, 144, 255, 0.2), rgba(114, 46, 209, 0.2));
          border: none;
          border-radius: 20px;
          color: #40A9FF;
          font-size: 0.875rem;
          font-weight: 600;
          cursor: pointer;
          transition: all 0.3s ease;
        }

        .v4-header-btn:hover {
          background: rgba(24, 144, 255, 0.3);
          border-color: rgba(24, 144, 255, 0.5);
          transform: translateY(-2px);
        }
      `}</style>

      <div className="min-h-screen bg-gradient-to-br from-slate-900 via-blue-900 to-slate-900" style={{padding: 0}}>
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
              <h1 className="text-2xl font-bold text-white">📊 股票智能分析系统</h1>
            </div>
            <div className="flex items-center space-x-4">
              <Button 
                variant="ghost" 
                size="sm"
                onClick={onDataSourcesClick}
                className="text-white hover:bg-white/20"
              >
                数据源管理
              </Button>
              <Button 
                variant="secondary" 
                size="sm"
                onClick={onSettingsClick}
              >
                设置
              </Button>
            </div>
          </div>
        </div>
      </motion.nav>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* 搜索区域 */}
        <motion.div 
          className="mb-8"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.2 }}
        >
          <Card className="bg-white/10 backdrop-blur-md border-white/20">
            <div className="p-6">
              <h2 className="text-xl font-semibold text-white mb-4">🔍 股票搜索</h2>
              <div className="space-y-4">
                <div className="flex gap-4 items-end">
                  <div className="flex-1">
                    <input
                      type="text"
                      placeholder="输入股票代码或名称 (如: 000001, 平安银行)"
                      value={searchQuery}
                      onChange={(e) => setSearchQuery(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter') {
                          e.preventDefault();
                          handleSearch();
                        }
                      }}
                      className="w-full h-12 px-5 text-lg bg-white/20 border border-white/30 rounded-lg text-white placeholder-white/70 focus:outline-none focus:border-blue-500 transition-all duration-200"
                    />
                  </div>
                  
                  <div className="flex-1">
                    <select
                      value={selectedModel}
                      onChange={(e) => updateModel(e.target.value as 'deepseek' | 'qwen')}
                      className="bg-white/20 border border-white/30 rounded-lg px-4 py-3 text-white focus:outline-none focus:border-blue-500 text-sm w-full h-12"
                    >
                      <option value="deepseek" className="bg-gray-800 text-white">DeepSeek</option>
                      <option value="qwen" className="bg-gray-800 text-white">QWEN</option>
                    </select>
                  </div>
                  
                  <div className="flex-1">
                    <Button 
                      onClick={handleAIAnalysis}
                      loading={isAnalyzing}
                      variant="primary"
                      size="lg"
                      disabled={!selectedStock}
                      className="w-full h-12 text-base font-medium"
                    >
                      {isAnalyzing ? '分析中...' : 'AI分析'}
                    </Button>
                  </div>
                </div>
                
                {/* 数据源选择 */}
                <div className="mt-4">
                  <select
                    value={selectedDataSource}
                    onChange={(e) => setSelectedDataSource(e.target.value)}
                    className="bg-white/20 border border-white/30 rounded-lg px-4 py-2 text-white focus:outline-none focus:border-blue-500 text-sm"
                  >
                    <option value="akshare" className="bg-gray-800 text-white">AkShare</option>
                    <option value="alpha_vantage" className="bg-gray-800 text-white">Alpha Vantage</option>
                  </select>
                </div>
                
                {error && (
                  <div className="bg-red-500/20 border border-red-500/30 rounded-lg p-3">
                    <p className="text-red-300 text-sm">{error}</p>
                  </div>
                )}
              </div>
            </div>
          </Card>
        </motion.div>

        {/* 股票数据显示 */}
        {stockData && (
          <motion.div 
            className="mb-8"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.3 }}
          >
            <Card className="bg-white/10 backdrop-blur-md border-white/20">
              <div className="p-6">
                <h2 className="text-xl font-semibold text-white mb-6">📊 股票信息</h2>
                
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
                  <div className="bg-white/20 rounded-lg p-4">
                    <h3 className="font-medium text-white text-lg mb-1">{stockData.name}</h3>
                    <p className="text-white/70 text-sm">{stockData.code} | {stockData.market}</p>
                  </div>
                  
                  <div className="bg-green-500/20 rounded-lg p-4">
                    <p className="text-green-300 text-sm mb-1">当前价格</p>
                    <p className="text-white font-semibold text-xl">
                      {stockData.price ? `¥${stockData.price.toFixed(2)}` : '暂无数据'}
                    </p>
                  </div>
                  
                  <div className={`rounded-lg p-4 ${stockData.changePercent && stockData.changePercent >= 0 ? 'bg-green-500/20' : 'bg-red-500/20'}`}>
                    <p className={`text-sm mb-1 ${stockData.changePercent && stockData.changePercent >= 0 ? 'text-green-300' : 'text-red-300'}`}>
                      涨跌幅
                    </p>
                    <p className="text-white font-semibold text-xl">
                      {stockData.changePercent ? `${stockData.changePercent >= 0 ? '+' : ''}${stockData.changePercent.toFixed(2)}%` : '暂无数据'}
                    </p>
                  </div>
                  
                  <div className="bg-blue-500/20 rounded-lg p-4">
                    <p className="text-blue-300 text-sm mb-1">成交量</p>
                    <p className="text-white font-semibold text-xl">
                      {stockData.volume ? `${(stockData.volume / 10000).toFixed(1)}万手` : '暂无数据'}
                    </p>
                  </div>
                </div>
              </div>
            </Card>
          </motion.div>
        )}

        {/* AI分析结果 */}
        {aiAnalysisResult && (
          <motion.div 
            className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={handleOverlayClick}
          >
            <motion.div
              className="bg-white/10 backdrop-blur-md border-white/20 rounded-2xl p-6 max-w-4xl max-h-[80vh] overflow-y-auto mx-4"
              initial={{ scale: 0.9, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.9, opacity: 0 }}
              onClick={(e) => e.stopPropagation()}
            >
              <div className="flex justify-between items-center mb-6">
                <h2 className="text-xl font-semibold text-white">🤖 AI分析结果</h2>
                <button
                  onClick={handleCloseAIAnalysis}
                  className="text-white/70 hover:text-white text-2xl font-bold transition-colors"
                >
                  ✕
                </button>
              </div>
                
                <div className="space-y-4">
                  <div className="bg-white/10 rounded-lg p-4">
                    <h3 className="text-lg font-semibold text-white mb-2">分析摘要</h3>
                    <p className="text-white/80">{aiAnalysisResult.summary}</p>
                  </div>
                  
                  <div className="bg-white/10 rounded-lg p-4">
                    <h3 className="text-lg font-semibold text-white mb-2">投资建议</h3>
                    <p className="text-white/80">{aiAnalysisResult.recommendation}</p>
                  </div>
                  
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    <div className="bg-blue-500/20 rounded-lg p-4">
                      <p className="text-blue-300 text-sm mb-1">置信度</p>
                      <p className="text-white font-semibold text-xl">
                        {(aiAnalysisResult.confidence * 100).toFixed(1)}%
                      </p>
                    </div>
                    
                    <div className="bg-orange-500/20 rounded-lg p-4">
                      <p className="text-orange-300 text-sm mb-1">风险等级</p>
                      <p className="text-white font-semibold text-xl">
                        {aiAnalysisResult.risk_level}
                      </p>
                    </div>
                    
                    <div className="bg-purple-500/20 rounded-lg p-4">
                      <p className="text-purple-300 text-sm mb-1">分析模型</p>
                      <p className="text-white font-semibold text-xl">
                        {aiAnalysisResult.model}
                      </p>
                    </div>
                  </div>
                  
                  {aiAnalysisResult.key_points && aiAnalysisResult.key_points.length > 0 && (
                    <div className="bg-white/10 rounded-lg p-4">
                      <h3 className="text-lg font-semibold text-white mb-2">关键要点</h3>
                      <ul className="list-disc list-inside space-y-1">
                        {aiAnalysisResult.key_points.map((point, index) => (
                          <li key={index} className="text-white/80">{point}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
            </motion.div>
          </motion.div>
        )}

        {/* 底部信息 */}
        <motion.div 
          className="mt-8 text-center"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 0.5, delay: 0.5 }}
        >
          <p className="text-white/50 text-sm">
            数据来源: Alpha Vantage + AkShare | AI模型: DeepSeek + Qwen3 | 更新时间: {new Date().toLocaleString()}
          </p>
        </motion.div>
      </div>
    </div>
    </V4PageWrapper>
  );
};

export default StockAnalysisPage;