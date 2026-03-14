import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { V4PageWrapper, HolographicCard } from '../components/ui';
import { Button } from '../components/ui/Button/Button';
import { Card } from '../components/ui/Card/Card';
import { ArrowLeft, Save, Database, Brain } from 'lucide-react';
import { useConfig, useAIConfig } from '../hooks/useConfig';
import StockBasicInfoCard from '../components/StockBasicInfoCard';
import StockDailyDataCard from '../components/StockDailyDataCard';
import IndexDataCard from '../components/IndexDataCard';

const SettingsPage: React.FC = () => {
  const { systemConfig, dataSourcesConfig, isLoading: configLoading } = useConfig();
  const { aiConfig, selectedModel, updateModel, updateConfig, testModelConnection } = useAIConfig();
  const [activeTab, setActiveTab] = useState<'deepseek' | 'qwen'>('deepseek');
  const [isSaving, setIsSaving] = useState(false);
  const [message, setMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);
  
  // 本地状态管理，避免每次输入都触发配置更新
  const [localAiConfig, setLocalAiConfig] = useState(aiConfig);

  // 同步TAB状态和选择的模型
  useEffect(() => {
    if (selectedModel) {
      setActiveTab(selectedModel as 'deepseek' | 'qwen');
    }
  }, [selectedModel]);

  // 同步本地配置状态
  useEffect(() => {
    setLocalAiConfig(aiConfig);
  }, [aiConfig]);

  const handleSave = async () => {
    setIsSaving(true);
    setMessage(null);
    
    try {
      // 验证配置
      if (!validateConfig()) {
        return;
      }

          const response = await fetch('http://127.0.0.1:8000/api/v1/config', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          ai: {
            selected_model: selectedModel,
            deepseek: localAiConfig.deepseek,
            qwen: localAiConfig.qwen
          }
        }),
      });
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const result = await response.json();
      
      if (result.success) {
        setMessage({ 
          type: 'success', 
          text: '配置保存成功！系统已自动应用新配置。', 
        });
      } else {
        setMessage({ type: 'error', text: '配置保存失败' });
      }
    } catch (error) {
      console.error('保存配置失败:', error);
      setMessage({ type: 'error', text: '保存配置失败，请检查网络连接和后端服务' });
    } finally {
      setIsSaving(false);
    }
  };

  const validateConfig = (): boolean => {
    // 验证选择的模型是否有对应的API密钥
    if (selectedModel === 'deepseek' && !localAiConfig.deepseek.api_key) {
      setMessage({ type: 'error', text: '请填写DeepSeek API密钥' });
      return false;
    }
    
    if (selectedModel === 'qwen' && !localAiConfig.qwen.api_key) {
      setMessage({ type: 'error', text: '请填写QWEN API密钥' });
      return false;
    }

    return true;
  };

  const handleInputChange = (model: 'deepseek' | 'qwen', field: string, value: string) => {
    setLocalAiConfig(prev => ({
      ...prev,
      [model]: {
        ...prev[model],
        [field]: value
      }
    }));
  };

  const handleGoBack = () => {
    window.history.back();
  };

  return (
    <V4PageWrapper
      title="系统设置"
      subtitle="AI模型配置、数据源管理与系统参数"
      showParticles={true}
      particleCount={35}
      backgroundColor="subtle"
      contentClassName="v4-settings-content"
    >
      <style>{`
        .v4-settings-content {
          padding: 0;
        }

        .v4-header-actions {
          display: flex;
          gap: 1rem;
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

        .v4-features-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
          gap: 1.5rem;
          margin-bottom: 2rem;
        }

        @media (max-width: 768px) {
          .v4-features-grid {
            grid-template-columns: 1fr;
          }
        }
      `}</style>

      <div className="welcome-page" style={{padding: 0}}>
      {/* 主标题区域 */}
      <motion.div
        className="header"
        initial={{ opacity: 0, y: 30 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.8 }}
      >
        <div className="relative">
          <h1>⚙️ 系统设置</h1>
          <div>AI模型配置与系统参数管理</div>
          <div>支持DeepSeek和QWEN双模型，本地化部署保障数据安全</div>
          
          {/* 保存按钮 - 右下角 */}
          <div className="absolute bottom-0 right-0">
            <button
              onClick={handleSave}
              disabled={isSaving || configLoading}
              className={`save-config-button ${isSaving || configLoading ? 'disabled' : ''}`}
            >
              {isSaving ? (
                <>
                  <div className="animate-spin rounded-full h-3 w-3 border-b-2 border-white mr-1 inline-block" />
                  保存中...
                </>
              ) : (
                <>
                  <Save className="w-3 h-3 mr-1 inline-block" />
                  保存配置
                </>
              )}
            </button>
          </div>
        </div>
      </motion.div>

      {/* 消息提示 */}
      {message && (
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className={`mb-6 p-4 rounded-lg mx-auto max-w-4xl ${
            message.type === 'success' 
              ? 'bg-green-500/20 border border-green-500/30 text-green-300' 
              : 'bg-red-500/20 border border-red-500/30 text-red-300'
          }`}
        >
          {message.text}
        </motion.div>
      )}

      {/* 加载状态 */}
      {configLoading && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="text-center py-8"
        >
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-white mx-auto mb-4" />
          <p className="text-white/80">正在加载配置...</p>
        </motion.div>
      )}

      {/* 功能特性展示 */}
      {!configLoading && (
        <motion.div
          className="features"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.5, duration: 0.8 }}
        >
        {/* DeepSeek配置卡片 */}
        <motion.div
          className="feature-card"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.7, duration: 0.6 }}
          whileHover={{ y: -5 }}
        >
          <div className="feature-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <div className="feature-icon">🔮</div>
              <h3>DeepSeek设置</h3>
            </div>
            <label className="flex items-center space-x-2 cursor-pointer">
              <input
                type="radio"
                name="ai_model"
                value="deepseek"
                checked={selectedModel === 'deepseek'}
                onChange={async (e) => {
                  setActiveTab('deepseek');
                  await updateModel('deepseek');
                }}
                className="w-4 h-4 text-blue-500 bg-white/10 border-white/20 focus:ring-blue-500 focus:ring-2"
              />
              <span className="text-white text-sm">选择</span>
            </label>
          </div>
          <p>配置DeepSeek API密钥、地址和模型参数</p>
          <div className="mt-4 space-y-3 -mx-2">
            <div>
              <label className="block text-xs font-medium text-white/80 mb-1">API密钥：</label>
              <input
                type="text"
                value={localAiConfig.deepseek.api_key}
                onChange={(e) => handleInputChange('deepseek', 'api_key', e.target.value)}
                className="w-[210px] h-[30px] px-3 py-2 bg-white/10 border border-white/20 rounded text-white placeholder-white/50 focus:outline-none focus:ring-1 focus:ring-purple-500 text-sm"
                placeholder="请输入API密钥"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-white/80 mb-1">API地址：</label>
              <input
                type="text"
                value={localAiConfig.deepseek.api_url}
                onChange={(e) => handleInputChange('deepseek', 'api_url', e.target.value)}
                className="w-full px-3 py-2 bg-white/10 border border-white/20 rounded text-white placeholder-white/50 focus:outline-none focus:ring-1 focus:ring-purple-500 text-sm"
                placeholder="https://api.deepseek.com/v1"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-white/80 mb-1">模型名称：</label>
              <input
                type="text"
                value={localAiConfig.deepseek.model}
                onChange={(e) => handleInputChange('deepseek', 'model', e.target.value)}
                className="w-full px-3 py-2 bg-white/10 border border-white/20 rounded text-white placeholder-white/50 focus:outline-none focus:ring-1 focus:ring-purple-500 text-sm"
                placeholder="deepseek-chat"
              />
            </div>
          </div>
        </motion.div>

        {/* QWEN配置卡片 */}
        <motion.div
          className="feature-card"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.8, duration: 0.6 }}
          whileHover={{ y: -5 }}
        >
          <div className="feature-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <div className="feature-icon">🌟</div>
              <h3>QWEN设置</h3>
            </div>
            <label className="flex items-center space-x-2 cursor-pointer">
              <input
                type="radio"
                name="ai_model"
                value="qwen"
                checked={selectedModel === 'qwen'}
                onChange={async (e) => {
                  setActiveTab('qwen');
                  await updateModel('qwen');
                }}
                className="w-4 h-4 text-purple-500 bg-white/10 border-white/20 focus:ring-purple-500 focus:ring-2"
              />
              <span className="text-white text-sm">选择</span>
            </label>
          </div>
          <p>配置QWEN API密钥、地址和模型参数</p>
          <div className="mt-4 space-y-3 -mx-2">
            <div>
              <label className="block text-xs font-medium text-white/80 mb-1">API密钥：</label>
              <input
                type="text"
                value={localAiConfig.qwen.api_key}
                onChange={(e) => handleInputChange('qwen', 'api_key', e.target.value)}
                className="w-full px-3 py-2 bg-white/10 border border-white/20 rounded text-white placeholder-white/50 focus:outline-none focus:ring-1 focus:ring-blue-500 text-sm"
                placeholder="请输入API密钥"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-white/80 mb-1">API地址：</label>
              <input
                type="text"
                value={localAiConfig.qwen.api_url}
                onChange={(e) => handleInputChange('qwen', 'api_url', e.target.value)}
                className="w-full px-3 py-2 bg-white/10 border border-white/20 rounded text-white placeholder-white/50 focus:outline-none focus:ring-1 focus:ring-blue-500 text-sm"
                placeholder="http://36.213.69.43:8000/v1"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-white/80 mb-1">模型名称：</label>
              <input
                type="text"
                value={localAiConfig.qwen.model}
                onChange={(e) => handleInputChange('qwen', 'model', e.target.value)}
                className="w-full px-3 py-2 bg-white/10 border border-white/20 rounded text-white placeholder-white/50 focus:outline-none focus:ring-1 focus:ring-blue-500 text-sm"
                placeholder="llm"
              />
            </div>
          </div>
        </motion.div>

        {/* 股票基本信息卡片 */}
        <motion.div
          className="feature-card"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 1.0, duration: 0.6 }}
          whileHover={{ y: -5 }}
        >
          <StockBasicInfoCard />
        </motion.div>

        {/* 股票日交易数据下载卡片 */}
        <motion.div
          className="feature-card"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 1.2, duration: 0.6 }}
          whileHover={{ y: -5 }}
        >
          <StockDailyDataCard />
        </motion.div>

        {/* 指数数据下载卡片 */}
        <motion.div
          className="feature-card"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 1.4, duration: 0.6 }}
          whileHover={{ y: -5 }}
        >
          <IndexDataCard />
        </motion.div>
        </motion.div>
      )}
    </div>
    </V4PageWrapper>
  );
};

export default SettingsPage;