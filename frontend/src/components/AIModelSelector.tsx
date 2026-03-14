/**
 * AI模型选择器组件
 * =================
 * 
 * 提供现代化的AI模型选择界面，支持实时状态显示和交互反馈
 */
import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Brain, CheckCircle, XCircle, Loader, TestTube } from 'lucide-react';
import { Card } from './ui/Card';
import '../styles/ai-model-selector.css';

// 模型配置接口
interface ModelConfig {
  api_key: string;
  api_url: string;
  model: string;
}

interface AIModelSelectorProps {
  selectedModel: string;
  onModelChange: (model: 'deepseek' | 'qwen') => Promise<void>;
  onTestConnection: (model: string) => Promise<{ success: boolean; message?: string }>;
  deepseekConfig: ModelConfig;
  qwenConfig: ModelConfig;
  isLoading?: boolean;
}

interface ModelStatus {
  deepseek: 'unknown' | 'connected' | 'disconnected' | 'testing';
  qwen: 'unknown' | 'connected' | 'disconnected' | 'testing';
}

const AIModelSelector: React.FC<AIModelSelectorProps> = ({
  selectedModel,
  onModelChange,
  onTestConnection,
  deepseekConfig,
  qwenConfig,
  isLoading = false
}) => {
  const [modelStatus, setModelStatus] = useState<ModelStatus>({
    deepseek: 'unknown',
    qwen: 'unknown'
  });
  const [isChanging, setIsChanging] = useState(false);

  // 检测模型配置状态
  useEffect(() => {
    const checkModelStatus = () => {
      setModelStatus(prev => ({
        deepseek: deepseekConfig.api_key && deepseekConfig.api_key !== 'empty' ? 'connected' : 'disconnected',
        qwen: qwenConfig.api_key && qwenConfig.api_key !== 'empty' ? 'connected' : 'disconnected'
      }));
    };

    checkModelStatus();
  }, [deepseekConfig, qwenConfig]);

  // 处理模型切换
  const handleModelChange = async (model: 'deepseek' | 'qwen') => {
    if (model === selectedModel || isChanging) return;

    setIsChanging(true);
    try {
      await onModelChange(model);
    } catch (error) {
      console.error('模型切换失败:', error);
    } finally {
      setIsChanging(false);
    }
  };

  // 测试模型连接
  const handleTestConnection = async (model: 'deepseek' | 'qwen') => {
    setModelStatus(prev => ({ ...prev, [model]: 'testing' }));
    
    try {
      const result = await onTestConnection(model);
      setModelStatus(prev => ({ 
        ...prev, 
        [model]: result.success ? 'connected' : 'disconnected' 
      }));
    } catch (error) {
      setModelStatus(prev => ({ ...prev, [model]: 'disconnected' }));
    }
  };

  // 获取状态图标
  const getStatusIcon = (status: ModelStatus[keyof ModelStatus]) => {
    switch (status) {
      case 'connected':
        return <CheckCircle className="w-4 h-4 text-green-500" />;
      case 'disconnected':
        return <XCircle className="w-4 h-4 text-red-500" />;
      case 'testing':
        return <Loader className="w-4 h-4 text-yellow-500 animate-spin" />;
      default:
        return <XCircle className="w-4 h-4 text-gray-500" />;
    }
  };

  // 获取状态文本
  const getStatusText = (status: ModelStatus[keyof ModelStatus]) => {
    switch (status) {
      case 'connected':
        return '已连接';
      case 'disconnected':
        return '未连接';
      case 'testing':
        return '测试中';
      default:
        return '未知';
    }
  };

  // 获取状态颜色
  const getStatusColor = (status: ModelStatus[keyof ModelStatus]) => {
    switch (status) {
      case 'connected':
        return 'text-green-400';
      case 'disconnected':
        return 'text-red-400';
      case 'testing':
        return 'text-yellow-400';
      default:
        return 'text-gray-400';
    }
  };

  return (
    <Card className="p-6">
      <div className="flex items-center gap-3 mb-6">
        <Brain className="w-6 h-6 text-blue-400" />
        <h3 className="text-xl font-semibold text-white">AI模型选择</h3>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {/* DeepSeek 模型卡片 */}
        <motion.div
          className={`ai-model-card relative overflow-hidden cursor-pointer transition-all duration-300 ${
            selectedModel === 'deepseek' ? 'selected' : ''
          } ${isChanging ? 'opacity-50 pointer-events-none' : ''}`}
          onClick={() => handleModelChange('deepseek')}
          whileHover={{ scale: selectedModel === 'deepseek' ? 1 : 1.02 }}
          whileTap={{ scale: 0.98 }}
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.3 }}
        >
          <div className="p-4">
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2">
                <div className="w-8 h-8 bg-gradient-to-br from-blue-500 to-blue-600 rounded-lg flex items-center justify-center">
                  <Brain className="w-4 h-4 text-white" />
                </div>
                <h4 className="font-semibold text-white">DeepSeek</h4>
              </div>
              <AnimatePresence mode="wait">
                <motion.div
                  key={modelStatus.deepseek}
                  initial={{ opacity: 0, scale: 0.8 }}
                  animate={{ opacity: 1, scale: 1 }}
                  exit={{ opacity: 0, scale: 0.8 }}
                  transition={{ duration: 0.2 }}
                >
                  {getStatusIcon(modelStatus.deepseek)}
                </motion.div>
              </AnimatePresence>
            </div>

            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-300">连接状态</span>
                <span className={`text-sm font-medium ${getStatusColor(modelStatus.deepseek)}`}>
                  {getStatusText(modelStatus.deepseek)}
                </span>
              </div>
              
              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-300">API密钥</span>
                <span className="text-sm text-gray-400">
                  {deepseekConfig.api_key && deepseekConfig.api_key !== 'empty' ? '已配置' : '未配置'}
                </span>
              </div>

              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-300">模型</span>
                <span className="text-sm text-gray-400">{deepseekConfig.model}</span>
              </div>
            </div>

            <div className="mt-4 flex gap-2">
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  handleTestConnection('deepseek');
                }}
                disabled={modelStatus.deepseek === 'testing'}
                className="flex-1 bg-blue-500/20 hover:bg-blue-500/30 text-blue-400 px-3 py-2 rounded-lg text-sm font-medium transition-colors duration-200 flex items-center justify-center gap-2"
              >
                <TestTube className="w-3 h-3" />
                测试连接
              </button>
            </div>
          </div>

          {/* 选中状态指示器 */}
          <AnimatePresence>
            {selectedModel === 'deepseek' && (
              <motion.div
                className="absolute top-0 right-0 w-0 h-0 border-l-[20px] border-t-[20px] border-l-transparent border-t-blue-500"
                initial={{ opacity: 0, scale: 0 }}
                animate={{ opacity: 1, scale: 1 }}
                exit={{ opacity: 0, scale: 0 }}
                transition={{ duration: 0.2 }}
              />
            )}
          </AnimatePresence>
        </motion.div>

        {/* QWEN 模型卡片 */}
        <motion.div
          className={`ai-model-card relative overflow-hidden cursor-pointer transition-all duration-300 ${
            selectedModel === 'qwen' ? 'selected' : ''
          } ${isChanging ? 'opacity-50 pointer-events-none' : ''}`}
          onClick={() => handleModelChange('qwen')}
          whileHover={{ scale: selectedModel === 'qwen' ? 1 : 1.02 }}
          whileTap={{ scale: 0.98 }}
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.3, delay: 0.1 }}
        >
          <div className="p-4">
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2">
                <div className="w-8 h-8 bg-gradient-to-br from-purple-500 to-purple-600 rounded-lg flex items-center justify-center">
                  <Brain className="w-4 h-4 text-white" />
                </div>
                <h4 className="font-semibold text-white">QWEN</h4>
              </div>
              <AnimatePresence mode="wait">
                <motion.div
                  key={modelStatus.qwen}
                  initial={{ opacity: 0, scale: 0.8 }}
                  animate={{ opacity: 1, scale: 1 }}
                  exit={{ opacity: 0, scale: 0.8 }}
                  transition={{ duration: 0.2 }}
                >
                  {getStatusIcon(modelStatus.qwen)}
                </motion.div>
              </AnimatePresence>
            </div>

            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-300">连接状态</span>
                <span className={`text-sm font-medium ${getStatusColor(modelStatus.qwen)}`}>
                  {getStatusText(modelStatus.qwen)}
                </span>
              </div>
              
              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-300">API密钥</span>
                <span className="text-sm text-gray-400">
                  {qwenConfig.api_key && qwenConfig.api_key !== 'empty' ? '已配置' : '未配置'}
                </span>
              </div>

              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-300">模型</span>
                <span className="text-sm text-gray-400">{qwenConfig.model}</span>
              </div>
            </div>

            <div className="mt-4 flex gap-2">
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  handleTestConnection('qwen');
                }}
                disabled={modelStatus.qwen === 'testing'}
                className="flex-1 bg-purple-500/20 hover:bg-purple-500/30 text-purple-400 px-3 py-2 rounded-lg text-sm font-medium transition-colors duration-200 flex items-center justify-center gap-2"
              >
                <TestTube className="w-3 h-3" />
                测试连接
              </button>
            </div>
          </div>

          {/* 选中状态指示器 */}
          <AnimatePresence>
            {selectedModel === 'qwen' && (
              <motion.div
                className="absolute top-0 right-0 w-0 h-0 border-l-[20px] border-t-[20px] border-l-transparent border-t-purple-500"
                initial={{ opacity: 0, scale: 0 }}
                animate={{ opacity: 1, scale: 1 }}
                exit={{ opacity: 0, scale: 0 }}
                transition={{ duration: 0.2 }}
              />
            )}
          </AnimatePresence>
        </motion.div>
      </div>

      {/* 加载状态覆盖层 */}
      <AnimatePresence>
        {isChanging && (
          <motion.div
            className="absolute inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center rounded-lg"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
          >
            <div className="flex items-center gap-3 text-white">
              <Loader className="w-5 h-5 animate-spin" />
              <span>正在切换模型...</span>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </Card>
  );
};

export default AIModelSelector;
