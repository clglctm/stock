/**
 * 图表工具栏组件
 * ==============
 * 
 * 功能特性：
 * - 图表缩放控制
 * - 图表平移控制
 * - 十字线切换
 * - 全屏模式
 * - 导出功能
 * - 设置面板
 * 
 * 作者: 股票分析大师团队
 * 版本: v3.0
 * 创建时间: 2025-01-14
 */

import React, { useState, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import './ChartToolbar.css';

// 数据类型定义
export interface ChartToolbarProps {
  onZoomIn?: () => void;
  onZoomOut?: () => void;
  onZoomReset?: () => void;
  onPanLeft?: () => void;
  onPanRight?: () => void;
  onCrosshairToggle?: (enabled: boolean) => void;
  onFullscreenToggle?: () => void;
  onExport?: (format: 'png' | 'jpg' | 'svg' | 'pdf') => void;
  onSettingsOpen?: () => void;
  className?: string;
  variant?: 'default' | 'compact' | 'floating';
  position?: 'top' | 'bottom' | 'left' | 'right';
  showLabels?: boolean;
  disabled?: boolean;
}

// 工具栏按钮配置
interface ToolbarButton {
  id: string;
  icon: string;
  label: string;
  shortcut?: string;
  action: () => void;
  enabled: boolean;
  active?: boolean;
  group?: string;
}

const ChartToolbar: React.FC<ChartToolbarProps> = ({
  onZoomIn,
  onZoomOut,
  onZoomReset,
  onPanLeft,
  onPanRight,
  onCrosshairToggle,
  onFullscreenToggle,
  onExport,
  onSettingsOpen,
  className = '',
  variant = 'default',
  position = 'top',
  showLabels = true,
  disabled = false
}) => {
  const [crosshairEnabled, setCrosshairEnabled] = useState<boolean>(true);
  const [isFullscreen, setIsFullscreen] = useState<boolean>(false);
  const [showExportMenu, setShowExportMenu] = useState<boolean>(false);
  const [showSettings, setShowSettings] = useState<boolean>(false);

  // 处理十字线切换
  const handleCrosshairToggle = useCallback(() => {
    const newState = !crosshairEnabled;
    setCrosshairEnabled(newState);
    onCrosshairToggle?.(newState);
  }, [crosshairEnabled, onCrosshairToggle]);

  // 处理全屏切换
  const handleFullscreenToggle = useCallback(() => {
    const newState = !isFullscreen;
    setIsFullscreen(newState);
    onFullscreenToggle?.();
  }, [isFullscreen, onFullscreenToggle]);

  // 处理导出
  const handleExport = useCallback((format: 'png' | 'jpg' | 'svg' | 'pdf') => {
    onExport?.(format);
    setShowExportMenu(false);
  }, [onExport]);

  // 处理设置
  const handleSettingsOpen = useCallback(() => {
    onSettingsOpen?.();
    setShowSettings(!showSettings);
  }, [onSettingsOpen, showSettings]);

  // 工具栏按钮配置
  const toolbarButtons: ToolbarButton[] = [
    // 缩放组
    {
      id: 'zoom-in',
      icon: '🔍+',
      label: '放大',
      shortcut: 'Ctrl++',
      action: onZoomIn || (() => {}),
      enabled: !disabled,
      group: 'zoom'
    },
    {
      id: 'zoom-out',
      icon: '🔍-',
      label: '缩小',
      shortcut: 'Ctrl+-',
      action: onZoomOut || (() => {}),
      enabled: !disabled,
      group: 'zoom'
    },
    {
      id: 'zoom-reset',
      icon: '🎯',
      label: '重置缩放',
      shortcut: 'Ctrl+0',
      action: onZoomReset || (() => {}),
      enabled: !disabled,
      group: 'zoom'
    },
    
    // 平移组
    {
      id: 'pan-left',
      icon: '⬅️',
      label: '向左平移',
      shortcut: '←',
      action: onPanLeft || (() => {}),
      enabled: !disabled,
      group: 'pan'
    },
    {
      id: 'pan-right',
      icon: '➡️',
      label: '向右平移',
      shortcut: '→',
      action: onPanRight || (() => {}),
      enabled: !disabled,
      group: 'pan'
    },
    
    // 显示组
    {
      id: 'crosshair',
      icon: '➕',
      label: '十字线',
      shortcut: 'C',
      action: handleCrosshairToggle,
      enabled: !disabled,
      active: crosshairEnabled,
      group: 'display'
    },
    {
      id: 'fullscreen',
      icon: isFullscreen ? '🔳' : '🔲',
      label: isFullscreen ? '退出全屏' : '全屏',
      shortcut: 'F11',
      action: handleFullscreenToggle,
      enabled: !disabled,
      active: isFullscreen,
      group: 'display'
    },
    
    // 功能组
    {
      id: 'export',
      icon: '📤',
      label: '导出',
      action: () => setShowExportMenu(!showExportMenu),
      enabled: !disabled,
      group: 'function'
    },
    {
      id: 'settings',
      icon: '⚙️',
      label: '设置',
      action: handleSettingsOpen,
      enabled: !disabled,
      active: showSettings,
      group: 'function'
    }
  ];

  // 按组分组按钮
  const groupedButtons = toolbarButtons.reduce((acc, button) => {
    const group = button.group || 'other';
    if (!acc[group]) {
      acc[group] = [];
    }
    acc[group].push(button);
    return acc;
  }, {} as Record<string, ToolbarButton[]>);

  // 渲染按钮
  const renderButton = (button: ToolbarButton) => (
    <motion.button
      key={button.id}
      className={`toolbar-button ${button.active ? 'active' : ''} ${!button.enabled ? 'disabled' : ''}`}
      onClick={button.action}
      disabled={!button.enabled}
      whileHover={button.enabled ? { scale: 1.05 } : {}}
      whileTap={button.enabled ? { scale: 0.95 } : {}}
      title={`${button.label}${button.shortcut ? ` (${button.shortcut})` : ''}`}
    >
      <span className="button-icon">{button.icon}</span>
      {showLabels && (
        <span className="button-label">{button.label}</span>
      )}
    </motion.button>
  );

  // 渲染按钮组
  const renderButtonGroup = (groupName: string, buttons: ToolbarButton[]) => (
    <div key={groupName} className="button-group">
      {buttons.map(renderButton)}
    </div>
  );

  // 渲染导出菜单
  const renderExportMenu = () => (
    <AnimatePresence>
      {showExportMenu && (
        <motion.div
          className="export-menu"
          initial={{ opacity: 0, scale: 0.95, y: -10 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          exit={{ opacity: 0, scale: 0.95, y: -10 }}
          transition={{ duration: 0.2 }}
        >
          <div className="export-options">
            <button
              className="export-option"
              onClick={() => handleExport('png')}
            >
              <span className="export-icon">🖼️</span>
              <span className="export-label">PNG</span>
            </button>
            <button
              className="export-option"
              onClick={() => handleExport('jpg')}
            >
              <span className="export-icon">📷</span>
              <span className="export-label">JPG</span>
            </button>
            <button
              className="export-option"
              onClick={() => handleExport('svg')}
            >
              <span className="export-icon">🎨</span>
              <span className="export-label">SVG</span>
            </button>
            <button
              className="export-option"
              onClick={() => handleExport('pdf')}
            >
              <span className="export-icon">📄</span>
              <span className="export-label">PDF</span>
            </button>
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  );

  // 渲染设置面板
  const renderSettingsPanel = () => (
    <AnimatePresence>
      {showSettings && (
        <motion.div
          className="settings-panel"
          initial={{ opacity: 0, scale: 0.95, y: -10 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          exit={{ opacity: 0, scale: 0.95, y: -10 }}
          transition={{ duration: 0.2 }}
        >
          <div className="settings-content">
            <h4 className="settings-title">图表设置</h4>
            <div className="settings-options">
              <div className="setting-item">
                <label className="setting-label">显示网格</label>
                <input type="checkbox" defaultChecked className="setting-checkbox" />
              </div>
              <div className="setting-item">
                <label className="setting-label">显示成交量</label>
                <input type="checkbox" defaultChecked className="setting-checkbox" />
              </div>
              <div className="setting-item">
                <label className="setting-label">显示价格标签</label>
                <input type="checkbox" defaultChecked className="setting-checkbox" />
              </div>
              <div className="setting-item">
                <label className="setting-label">显示日期标签</label>
                <input type="checkbox" defaultChecked className="setting-checkbox" />
              </div>
            </div>
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  );

  // 根据变体渲染不同样式
  if (variant === 'compact') {
    return (
      <div className={`chart-toolbar compact ${className}`}>
        <div className="toolbar-content">
          {Object.entries(groupedButtons).map(([groupName, buttons]) => (
            <div key={groupName} className="button-group compact">
              {buttons.map(button => (
                <button
                  key={button.id}
                  className={`toolbar-button compact ${button.active ? 'active' : ''} ${!button.enabled ? 'disabled' : ''}`}
                  onClick={button.action}
                  disabled={!button.enabled}
                  title={button.label}
                >
                  {button.icon}
                </button>
              ))}
            </div>
          ))}
        </div>
        {renderExportMenu()}
        {renderSettingsPanel()}
      </div>
    );
  }

  if (variant === 'floating') {
    return (
      <div className={`chart-toolbar floating ${className}`}>
        <div className="toolbar-content floating">
          {Object.entries(groupedButtons).map(([groupName, buttons]) => (
            <div key={groupName} className="button-group floating">
              {buttons.map(button => (
                <button
                  key={button.id}
                  className={`toolbar-button floating ${button.active ? 'active' : ''} ${!button.enabled ? 'disabled' : ''}`}
                  onClick={button.action}
                  disabled={!button.enabled}
                  title={button.label}
                >
                  {button.icon}
                </button>
              ))}
            </div>
          ))}
        </div>
        {renderExportMenu()}
        {renderSettingsPanel()}
      </div>
    );
  }

  // 默认模式
  return (
    <div className={`chart-toolbar ${position} ${className}`}>
      <div className="toolbar-content">
        {Object.entries(groupedButtons).map(([groupName, buttons]) => 
          renderButtonGroup(groupName, buttons)
        )}
      </div>
      {renderExportMenu()}
      {renderSettingsPanel()}
    </div>
  );
};

export default ChartToolbar;