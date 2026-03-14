/**
 * 浏览器控制组件
 * ================
 * 
 * 提供浏览器导航控制按钮
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import React from 'react';
import { motion } from 'framer-motion';
import { BrowserControlsProps } from '../../types/miniBrowser.types';

const BrowserControls: React.FC<BrowserControlsProps> = ({
  onBack,
  onForward,
  onRefresh,
  onHome,
  onFullscreen,
  canGoBack,
  canGoForward,
  isLoading,
  className = '',
}) => {
  return (
    <div className={`browser-controls ${className}`}>
      <div className="control-buttons">
        {/* 后退按钮 */}
        <motion.button
          className={`control-button back-button ${!canGoBack ? 'disabled' : ''}`}
          onClick={onBack}
          disabled={!canGoBack}
          whileHover={canGoBack ? { scale: 1.05 } : {}}
          whileTap={canGoBack ? { scale: 0.95 } : {}}
          title="后退 (Ctrl+←)"
        >
          <span className="button-icon">←</span>
        </motion.button>

        {/* 前进按钮 */}
        <motion.button
          className={`control-button forward-button ${!canGoForward ? 'disabled' : ''}`}
          onClick={onForward}
          disabled={!canGoForward}
          whileHover={canGoForward ? { scale: 1.05 } : {}}
          whileTap={canGoForward ? { scale: 0.95 } : {}}
          title="前进 (Ctrl+→)"
        >
          <span className="button-icon">→</span>
        </motion.button>

        {/* 刷新按钮 */}
        <motion.button
          className="control-button refresh-button"
          onClick={onRefresh}
          whileHover={{ scale: 1.05 }}
          whileTap={{ scale: 0.95 }}
          title="刷新 (Ctrl+R)"
        >
          <span className={`button-icon ${isLoading ? 'spinning' : ''}`}>
            🔄
          </span>
        </motion.button>

        {/* 主页按钮 */}
        <motion.button
          className="control-button home-button"
          onClick={onHome}
          whileHover={{ scale: 1.05 }}
          whileTap={{ scale: 0.95 }}
          title="主页 (Ctrl+H)"
        >
          <span className="button-icon">🏠</span>
        </motion.button>
      </div>

      {/* 分隔线 */}
      <div className="control-separator" />

      {/* 额外功能按钮 */}
      <div className="extra-controls">
        {/* 全屏按钮 */}
        {onFullscreen && (
          <motion.button
            className="control-button fullscreen-button"
            onClick={onFullscreen}
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
            title="全屏 (F11)"
          >
            <span className="button-icon">⛶</span>
          </motion.button>
        )}

        {/* 开发者工具按钮 */}
        <motion.button
          className="control-button devtools-button"
          onClick={() => {
            // 可以在这里添加开发者工具功能
            console.log('开发者工具功能待实现');
          }}
          whileHover={{ scale: 1.05 }}
          whileTap={{ scale: 0.95 }}
          title="开发者工具 (F12)"
        >
          <span className="button-icon">🔧</span>
        </motion.button>
      </div>

      {/* 状态指示器 */}
      <div className="status-indicators">
        {isLoading && (
          <motion.div
            className="loading-indicator"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
          >
        <div className="loading-dots">
          <span />
          <span />
          <span />
        </div>
          </motion.div>
        )}
      </div>
    </div>
  );
};

export default BrowserControls;
