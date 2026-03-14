/**
 * 插件管理器组件
 * ==================
 * 
 * 功能特性：
 * - 插件列表展示和管理
 * - 插件安装和卸载
 * - 插件配置和设置
 * - 插件状态监控
 * - 插件市场浏览
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import React, { useState, useEffect, useCallback } from 'react';
import pluginSystemService, { PluginInstance, PluginManifest } from '../services/pluginSystemService';
import './PluginManager.css';

interface PluginManagerProps {
  isOpen: boolean;
  onClose: () => void;
  className?: string;
}

interface PluginCardProps {
  plugin: PluginManifest | PluginInstance;
  isInstalled?: boolean;
  onInstall?: (pluginId: string) => void;
  onUninstall?: (pluginId: string) => void;
  onEnable?: (pluginId: string) => void;
  onDisable?: (pluginId: string) => void;
  onConfigure?: (pluginId: string) => void;
}

const PluginCard: React.FC<PluginCardProps> = ({
  plugin,
  isInstalled = false,
  onInstall,
  onUninstall,
  onEnable,
  onDisable,
  onConfigure,
}) => {
  const manifest = 'manifest' in plugin ? plugin.manifest : plugin;
  const instance = 'instance' in plugin ? plugin : null;
  const state = instance?.state;

  const handleToggleEnabled = useCallback(() => {
    if (state?.enabled) {
      onDisable?.(manifest.id);
    } else {
      onEnable?.(manifest.id);
    }
  }, [state?.enabled, manifest.id, onEnable, onDisable]);

  const handleInstall = useCallback(() => {
    onInstall?.(manifest.id);
  }, [manifest.id, onInstall]);

  const handleUninstall = useCallback(() => {
    onUninstall?.(manifest.id);
  }, [manifest.id, onUninstall]);

  const handleConfigure = useCallback(() => {
    onConfigure?.(manifest.id);
  }, [manifest.id, onConfigure]);

  return (
    <div className={`plugin-card ${state?.status || 'available'} ${state?.enabled ? 'enabled' : 'disabled'}`}>
      <div className="plugin-header">
        <div className="plugin-info">
          <h3 className="plugin-name">{manifest.name}</h3>
          <p className="plugin-version">v{manifest.version}</p>
          <p className="plugin-author">by {manifest.author}</p>
        </div>
        <div className="plugin-status">
          {state && (
            <div className={`status-indicator ${state.status}`}>
              {state.status === 'loaded' && '✅'}
              {state.status === 'loading' && '⏳'}
              {state.status === 'error' && '❌'}
              {state.status === 'disabled' && '⏸️'}
            </div>
          )}
        </div>
      </div>

      <div className="plugin-description">
        <p>{manifest.description}</p>
      </div>

      {manifest.homepage && (
        <div className="plugin-links">
          <a href={manifest.homepage} target="_blank" rel="noopener noreferrer" className="plugin-link">
            🌐 主页
          </a>
        </div>
      )}

      {state?.error && (
        <div className="plugin-error">
          <p>❌ {state.error}</p>
        </div>
      )}

      <div className="plugin-actions">
        {!isInstalled ? (
          <button
            className="plugin-button install-button"
            onClick={handleInstall}
            disabled={state?.status === 'loading'}
          >
            📦 安装
          </button>
        ) : (
          <>
            {manifest.settings && manifest.settings.length > 0 && (
              <button
                className="plugin-button configure-button"
                onClick={handleConfigure}
              >
                ⚙️ 配置
              </button>
            )}
            
            <button
              className="plugin-button toggle-button"
              onClick={handleToggleEnabled}
              disabled={state?.status === 'loading'}
            >
              {state?.enabled ? '⏸️ 禁用' : '▶️ 启用'}
            </button>
            
            <button
              className="plugin-button uninstall-button"
              onClick={handleUninstall}
              disabled={state?.status === 'loading'}
            >
              🗑️ 卸载
            </button>
          </>
        )}
      </div>

      {state?.loadTime && (
        <div className="plugin-stats">
          <span className="load-time">加载时间: {state.loadTime.toFixed(2)}ms</span>
        </div>
      )}
    </div>
  );
};

const PluginManager: React.FC<PluginManagerProps> = ({
  isOpen,
  onClose,
  className = '',
}) => {
  const [activeTab, setActiveTab] = useState<'installed' | 'available' | 'market'>('installed');
  const [installedPlugins, setInstalledPlugins] = useState<PluginInstance[]>([]);
  const [availablePlugins, setAvailablePlugins] = useState<PluginManifest[]>([]);
  const [marketPlugins, setMarketPlugins] = useState<PluginManifest[]>([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [selectedPlugin, setSelectedPlugin] = useState<string | null>(null);

  // 加载插件数据
  useEffect(() => {
    if (isOpen) {
      loadPlugins();
    }
  }, [isOpen]);

  const loadPlugins = useCallback(async () => {
    setIsLoading(true);
    try {
      // 加载已安装的插件
      const installed = pluginSystemService.getLoadedPlugins();
      setInstalledPlugins(installed);

      // 加载可用的插件
      const available = pluginSystemService.getRegisteredPlugins();
      setAvailablePlugins(available);

      // 模拟加载市场插件
      await loadMarketPlugins();
    } catch (error) {
      console.error('❌ 加载插件数据失败:', error);
    } finally {
      setIsLoading(false);
    }
  }, []);

  const loadMarketPlugins = useCallback(async () => {
    // 模拟市场插件数据
    const mockMarketPlugins: PluginManifest[] = [
      {
        id: 'theme-dark-mode',
        name: '暗色主题',
        version: '1.2.0',
        description: '为编辑器提供暗色主题支持',
        author: '主题开发者',
        main: 'dark-theme/index.js',
        homepage: 'https://example.com/dark-theme',
      },
      {
        id: 'export-pdf',
        name: 'PDF导出',
        version: '2.1.0',
        description: '将编辑器内容导出为PDF格式',
        author: '导出工具团队',
        main: 'pdf-export/index.js',
        homepage: 'https://example.com/pdf-export',
      },
      {
        id: 'collaborative-editing',
        name: '协作编辑',
        version: '1.5.0',
        description: '支持多用户实时协作编辑',
        author: '协作工具团队',
        main: 'collaborative/index.js',
        homepage: 'https://example.com/collaborative',
      },
    ];
    
    setMarketPlugins(mockMarketPlugins);
  }, []);

  const handleInstallPlugin = useCallback(async (pluginId: string) => {
    try {
      setIsLoading(true);
      await pluginSystemService.loadPlugin(pluginId);
      await loadPlugins();
      console.log(`✅ 插件安装成功: ${pluginId}`);
    } catch (error) {
      console.error(`❌ 插件安装失败: ${pluginId}`, error);
    } finally {
      setIsLoading(false);
    }
  }, [loadPlugins]);

  const handleUninstallPlugin = useCallback(async (pluginId: string) => {
    try {
      setIsLoading(true);
      await pluginSystemService.unloadPlugin(pluginId);
      await loadPlugins();
      console.log(`✅ 插件卸载成功: ${pluginId}`);
    } catch (error) {
      console.error(`❌ 插件卸载失败: ${pluginId}`, error);
    } finally {
      setIsLoading(false);
    }
  }, [loadPlugins]);

  const handleTogglePlugin = useCallback(async (pluginId: string) => {
    try {
      setIsLoading(true);
      const plugin = pluginSystemService.getPlugin(pluginId);
      if (plugin) {
        await pluginSystemService.setPluginEnabled(pluginId, !plugin.state.enabled);
        await loadPlugins();
        console.log(`✅ 插件状态更新成功: ${pluginId}`);
      }
    } catch (error) {
      console.error(`❌ 插件状态更新失败: ${pluginId}`, error);
    } finally {
      setIsLoading(false);
    }
  }, [loadPlugins]);

  const handleConfigurePlugin = useCallback((pluginId: string) => {
    setSelectedPlugin(pluginId);
    // 这里可以打开插件配置对话框
    console.log(`⚙️ 配置插件: ${pluginId}`);
  }, []);

  // 过滤插件
  const filterPlugins = useCallback((plugins: (PluginManifest | PluginInstance)[]) => {
    if (!searchQuery.trim()) {
      return plugins;
    }
    
    const query = searchQuery.toLowerCase();
    return plugins.filter(plugin => {
      const manifest = 'manifest' in plugin ? plugin.manifest : plugin;
      return (
        manifest.name.toLowerCase().includes(query) ||
        manifest.description.toLowerCase().includes(query) ||
        manifest.author.toLowerCase().includes(query)
      );
    });
  }, [searchQuery]);

  // 获取当前标签页的插件列表
  const getCurrentPlugins = useCallback(() => {
    switch (activeTab) {
      case 'installed':
        return filterPlugins(installedPlugins);
      case 'available':
        return filterPlugins(availablePlugins);
      case 'market':
        return filterPlugins(marketPlugins);
      default:
        return [];
    }
  }, [activeTab, installedPlugins, availablePlugins, marketPlugins, filterPlugins]);

  if (!isOpen) {
    return null;
  }

  return (
    <div className={`plugin-manager-overlay ${className}`}>
      <div className="plugin-manager">
        <div className="plugin-manager-header">
          <h2>插件管理器</h2>
          <button className="close-button" onClick={onClose}>
            ✕
          </button>
        </div>

        <div className="plugin-manager-tabs">
          <button
            className={`tab-button ${activeTab === 'installed' ? 'active' : ''}`}
            onClick={() => setActiveTab('installed')}
          >
            📦 已安装 ({installedPlugins.length})
          </button>
          <button
            className={`tab-button ${activeTab === 'available' ? 'active' : ''}`}
            onClick={() => setActiveTab('available')}
          >
            🔧 可用 ({availablePlugins.length})
          </button>
          <button
            className={`tab-button ${activeTab === 'market' ? 'active' : ''}`}
            onClick={() => setActiveTab('market')}
          >
            🛒 市场 ({marketPlugins.length})
          </button>
        </div>

        <div className="plugin-manager-search">
          <input
            type="text"
            placeholder="搜索插件..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="search-input"
          />
        </div>

        <div className="plugin-manager-content">
          {isLoading && (
            <div className="loading-indicator">
              <div className="spinner" />
              <span>加载中...</span>
            </div>
          )}

          {!isLoading && (
            <div className="plugin-grid">
              {getCurrentPlugins().map((plugin) => {
                const manifest = 'manifest' in plugin ? plugin.manifest : plugin;
                const isInstalled = 'state' in plugin;
                
                return (
                  <PluginCard
                    key={manifest.id}
                    plugin={plugin}
                    isInstalled={isInstalled}
                    onInstall={handleInstallPlugin}
                    onUninstall={handleUninstallPlugin}
                    onEnable={handleTogglePlugin}
                    onDisable={handleTogglePlugin}
                    onConfigure={handleConfigurePlugin}
                  />
                );
              })}
            </div>
          )}

          {!isLoading && getCurrentPlugins().length === 0 && (
            <div className="empty-state">
              <div className="empty-icon">
                {activeTab === 'installed' && '📦'}
                {activeTab === 'available' && '🔧'}
                {activeTab === 'market' && '🛒'}
              </div>
              <h3>暂无插件</h3>
              <p>
                {activeTab === 'installed' && '还没有安装任何插件'}
                {activeTab === 'available' && '没有可用的插件'}
                {activeTab === 'market' && '市场中没有插件'}
              </p>
            </div>
          )}
        </div>

        <div className="plugin-manager-footer">
          <button className="refresh-button" onClick={loadPlugins} disabled={isLoading}>
            🔄 刷新
          </button>
          <button className="settings-button" onClick={() => console.log('插件设置')}>
            ⚙️ 设置
          </button>
        </div>
      </div>
    </div>
  );
};

export default PluginManager;
export { type PluginManagerProps, type PluginCardProps };
