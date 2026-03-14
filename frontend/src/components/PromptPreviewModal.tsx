import React, { useState, useEffect } from 'react';
import './PromptPreviewModal.css';

interface PromptPreviewModalProps {
  isOpen: boolean;
  onClose: () => void;
  onConfirm: () => void;
  promptData: {
    prompt: string;
    stock_code: string;
    stock_name: string;
    analysis_type: string;
    model: string;
    prompt_length: number;
    has_financial_data: boolean;
  } | null;
  loading?: boolean;
}

const PromptPreviewModal: React.FC<PromptPreviewModalProps> = ({
  isOpen,
  onClose,
  onConfirm,
  promptData,
  loading = false,
}) => {
  const [copySuccess, setCopySuccess] = useState(false);

  useEffect(() => {
    if (isOpen) {
      console.log('🔄 [提示词预览] 模态框打开，promptData:', promptData ? '有数据' : '无数据');
      setCopySuccess(false);
    }
  }, [isOpen, promptData]);

  useEffect(() => {
    console.log('🔄 [提示词预览] isOpen状态变化:', isOpen);
    console.log('🔄 [提示词预览] promptData状态:', promptData ? '有数据' : '无数据');
    console.log('🔄 [提示词预览] loading状态:', loading);
  }, [isOpen, promptData, loading]);

  if (!isOpen) {
    console.log('❌ [提示词预览] isOpen为false，不渲染模态框');
    return null;
  }

  console.log('✅ [提示词预览] 渲染模态框');

  const handleConfirm = () => {
    onConfirm();
    onClose();
  };

  const handleCancel = () => {
    onClose();
  };

  const handleCopy = async () => {
    if (!promptData?.prompt) {
      return;
    }

    try {
      await navigator.clipboard.writeText(promptData.prompt);
      setCopySuccess(true);
      // 2秒后恢复按钮文字
      setTimeout(() => {
        setCopySuccess(false);
      }, 2000);
    } catch (err) {
      console.error('复制失败:', err);
      // 降级方案：使用传统方法
      const textArea = document.createElement('textarea');
      textArea.value = promptData.prompt;
      textArea.style.position = 'fixed';
      textArea.style.opacity = '0';
      document.body.appendChild(textArea);
      textArea.select();
      try {
        document.execCommand('copy');
        setCopySuccess(true);
        setTimeout(() => {
          setCopySuccess(false);
        }, 2000);
      } catch (fallbackErr) {
        console.error('降级复制方法也失败:', fallbackErr);
      }
      document.body.removeChild(textArea);
    }
  };

  const formatPrompt = (prompt: string) => {
    return prompt.split('\n').map((line, index) => {
      if (line.startsWith('#')) {
        return (
          <div key={index} className="prompt-section-header">
            {line}
          </div>
        );
      } else if (line.startsWith('- ')) {
        return (
          <div key={index} className="prompt-list-item">
            {line}
          </div>
        );
      } else if (line.trim() === '') {
        return <div key={index} className="prompt-empty-line" />;
      } else {
        return (
          <div key={index} className="prompt-text">
            {line}
          </div>
        );
      }
    });
  };

  return (
    <div className="prompt-preview-overlay">
      <div className="prompt-preview-modal">
        <div className="prompt-preview-header">
          <h2>AI分析提示词预览</h2>
          <div className="header-actions">
            <button 
              className="copy-button" 
              onClick={handleCopy}
              disabled={loading || !promptData}
              title="复制完整提示词"
            >
              {copySuccess ? '✓ 已复制' : '📋 复制'}
            </button>
            <button className="close-button" onClick={handleCancel}>
              ×
            </button>
          </div>
        </div>

        <div className="prompt-preview-content">
          {loading ? (
            <div className="loading-container">
              <div className="loading-spinner" />
              <p>正在生成提示词...</p>
            </div>
          ) : promptData ? (
            <div className="prompt-content">
              <div className="prompt-text-container expanded">
                {formatPrompt(promptData.prompt)}
              </div>
            </div>
          ) : (
            <div className="error-container">
              <p>提示词生成失败</p>
            </div>
          )}
        </div>

        <div className="prompt-preview-footer">
          <button className="cancel-button" onClick={handleCancel}>
            取消
          </button>
          <button 
            className="confirm-button" 
            onClick={handleConfirm}
            disabled={loading || !promptData}
          >
            确认并开始AI分析
          </button>
        </div>
      </div>
    </div>
  );
};

export default PromptPreviewModal;
