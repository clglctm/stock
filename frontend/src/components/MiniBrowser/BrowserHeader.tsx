/**
 * 浏览器头部组件
 * ================
 * 
 * 显示浏览器标题和地址栏
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import React, { useState, useRef, useEffect } from 'react';
import { motion } from 'framer-motion';
import { BrowserHeaderProps } from '../../types/miniBrowser.types';

const BrowserHeader: React.FC<BrowserHeaderProps> = ({
  title,
  url,
  isLoading,
  onUrlChange,
  className = '',
}) => {
  const [isEditing, setIsEditing] = useState(false);
  const [editUrl, setEditUrl] = useState(url);
  const inputRef = useRef<HTMLInputElement>(null);

  // 当URL变化时更新编辑URL
  useEffect(() => {
    setEditUrl(url);
  }, [url]);

  // 开始编辑URL
  const handleStartEdit = () => {
    if (onUrlChange) {
      setIsEditing(true);
      setEditUrl(url);
      setTimeout(() => {
        inputRef.current?.focus();
        inputRef.current?.select();
      }, 0);
    }
  };

  // 完成编辑URL
  const handleFinishEdit = () => {
    setIsEditing(false);
    if (editUrl !== url && onUrlChange) {
      onUrlChange(editUrl);
    }
  };

  // 取消编辑
  const handleCancelEdit = () => {
    setIsEditing(false);
    setEditUrl(url);
  };

  // 处理键盘事件
  const handleKeyDown = (event: React.KeyboardEvent) => {
    if (event.key === 'Enter') {
      handleFinishEdit();
    } else if (event.key === 'Escape') {
      handleCancelEdit();
    }
  };

  // 处理URL输入变化
  const handleUrlChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    setEditUrl(event.target.value);
  };

  return (
    <div className={`browser-header ${className}`}>
      {/* 浏览器标签页样式 */}
      <div className="browser-tabs">
        <div className="browser-tab active">
          <div className="tab-icon">
            {isLoading ? (
            <div className="loading-dots">
              <span />
              <span />
              <span />
            </div>
            ) : (
              <span className="tab-favicon">🌐</span>
            )}
          </div>
          <div className="tab-content">
            <div className="tab-title" title={title}>
              {title}
            </div>
          </div>
          <div className="tab-close">×</div>
        </div>
      </div>

      {/* 地址栏 */}
      <div className="address-bar">
        <div className="address-bar-content">
          <div className="security-indicator">
            <span className="security-icon">🔒</span>
          </div>
          
          {isEditing ? (
            <input
              ref={inputRef}
              type="text"
              value={editUrl}
              onChange={handleUrlChange}
              onBlur={handleFinishEdit}
              onKeyDown={handleKeyDown}
              className="url-input"
              placeholder="输入网址..."
            />
          ) : (
            <div 
              className="url-display"
              onClick={handleStartEdit}
              title={url}
            >
              {url || 'about:blank'}
            </div>
          )}
          
          <div className="address-bar-actions">
            <button 
              className="refresh-button"
              onClick={() => window.location.reload()}
              title="刷新页面"
            >
              🔄
            </button>
          </div>
        </div>
      </div>

      {/* 加载进度条 */}
      {isLoading && (
        <motion.div
          className="loading-progress"
          initial={{ width: 0 }}
          animate={{ width: '100%' }}
          transition={{ duration: 0.3 }}
        />
      )}
    </div>
  );
};

export default BrowserHeader;
