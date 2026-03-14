/**
 * AI MACD信号提醒系统
 * ====================
 * 
 * 功能特性：
 * - 实时信号监控
 * - 智能提醒规则
 * - 多渠道通知
 * - 提醒历史管理
 * - 用户偏好设置
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import React, { useState, useEffect, useCallback, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import './SignalAlertSystem.css';

// 类型定义
interface AlertRule {
  id: string;
  name: string;
  stockCode: string;
  signalType: string;
  minStrength: number;
  minConfidence: number;
  maxRiskLevel: string;
  timeframes: string[];
  enabled: boolean;
  notificationMethods: NotificationMethod[];
  created_at: string;
  updated_at: string;
}

interface NotificationMethod {
  type: 'browser' | 'email' | 'sms' | 'webhook';
  enabled: boolean;
  config: Record<string, any>;
}

interface Alert {
  id: string;
  ruleId: string;
  stockCode: string;
  stockName: string;
  signalType: string;
  signalStrength: number;
  confidence: number;
  riskLevel: string;
  message: string;
  timestamp: string;
  status: 'pending' | 'sent' | 'failed' | 'read';
  notificationMethods: NotificationMethod[];
}

interface AlertSettings {
  globalEnabled: boolean;
  defaultNotificationMethods: NotificationMethod[];
  quietHours: {
    enabled: boolean;
    start: string;
    end: string;
  };
  maxAlertsPerHour: number;
  alertSound: boolean;
  alertVibration: boolean;
}

interface SignalAlertSystemProps {
  stockCode?: string;
  onAlert?: (alert: Alert) => void;
  className?: string;
}

// 浏览器通知权限管理
class NotificationManager {
  private static instance: NotificationManager;
  private permission: NotificationPermission = 'default';

  static getInstance(): NotificationManager {
    if (!NotificationManager.instance) {
      NotificationManager.instance = new NotificationManager();
    }
    return NotificationManager.instance;
  }

  async requestPermission(): Promise<NotificationPermission> {
    if (!('Notification' in window)) {
      console.warn('此浏览器不支持通知');
      return 'denied';
    }

    this.permission = await Notification.requestPermission();
    return this.permission;
  }

  async showNotification(title: string, options: NotificationOptions): Promise<void> {
    if (this.permission !== 'granted') {
      console.warn('通知权限未授予');
      return;
    }

    try {
      const notification = new Notification(title, {
        icon: '/logo.png',
        badge: '/logo.png',
        ...options
      });

      notification.onclick = () => {
        window.focus();
        notification.close();
      };

      // 自动关闭通知
      setTimeout(() => {
        notification.close();
      }, 5000);
    } catch (error) {
      console.error('显示通知失败:', error);
    }
  }

  getPermission(): NotificationPermission {
    return this.permission;
  }
}

// 信号提醒系统组件
const SignalAlertSystem: React.FC<SignalAlertSystemProps> = ({
  stockCode,
  onAlert,
  className = ''
}) => {
  // 状态管理
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [rules, setRules] = useState<AlertRule[]>([]);
  const [settings, setSettings] = useState<AlertSettings>({
    globalEnabled: true,
    defaultNotificationMethods: [
      { type: 'browser', enabled: true, config: {} }
    ],
    quietHours: {
      enabled: false,
      start: '22:00',
      end: '08:00'
    },
    maxAlertsPerHour: 10,
    alertSound: true,
    alertVibration: true
  });
  
  const [showSettings, setShowSettings] = useState(false);
  const [showRules, setShowRules] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);
  
  // 引用
  const notificationManager = useRef(NotificationManager.getInstance());
  const alertSoundRef = useRef<HTMLAudioElement | null>(null);
  const lastAlertTimeRef = useRef<Date | null>(null);
  const alertCountRef = useRef(0);

  // 初始化
  useEffect(() => {
    initializeAlertSystem();
    loadSettings();
    loadRules();
    loadAlerts();
  }, []);

  // 初始化提醒系统
  const initializeAlertSystem = useCallback(async () => {
    // 请求通知权限
    await notificationManager.current.requestPermission();
    
    // 加载提示音
    if (settings.alertSound) {
      alertSoundRef.current = new Audio('/sounds/alert.mp3');
    }
    
    // 设置定时器检查新信号
    const checkInterval = setInterval(checkForNewSignals, 30000); // 30秒检查一次
    
    return () => {
      clearInterval(checkInterval);
    };
  }, [settings.alertSound]);

  // 加载设置
  const loadSettings = useCallback(() => {
    const savedSettings = localStorage.getItem('ai-macd-alert-settings');
    if (savedSettings) {
      setSettings(JSON.parse(savedSettings));
    }
  }, []);

  // 保存设置
  const saveSettings = useCallback((newSettings: AlertSettings) => {
    setSettings(newSettings);
    localStorage.setItem('ai-macd-alert-settings', JSON.stringify(newSettings));
  }, []);

  // 加载规则
  const loadRules = useCallback(() => {
    const savedRules = localStorage.getItem('ai-macd-alert-rules');
    if (savedRules) {
      setRules(JSON.parse(savedRules));
    }
  }, []);

  // 保存规则
  const saveRules = useCallback((newRules: AlertRule[]) => {
    setRules(newRules);
    localStorage.setItem('ai-macd-alert-rules', JSON.stringify(newRules));
  }, []);

  // 加载提醒历史
  const loadAlerts = useCallback(() => {
    const savedAlerts = localStorage.getItem('ai-macd-alerts');
    if (savedAlerts) {
      const alertsData = JSON.parse(savedAlerts);
      setAlerts(alertsData);
      setUnreadCount(alertsData.filter((alert: Alert) => alert.status === 'pending').length);
    }
  }, []);

  // 保存提醒历史
  const saveAlerts = useCallback((newAlerts: Alert[]) => {
    setAlerts(newAlerts);
    localStorage.setItem('ai-macd-alerts', JSON.stringify(newAlerts));
  }, []);

  // 检查新信号
  const checkForNewSignals = useCallback(async () => {
    if (!settings.globalEnabled) return;
    
    try {
      // 这里应该调用AI MACD服务检查新信号
      // TODO: 实现真实的信号检查逻辑
    } catch (error) {
      console.error('检查新信号失败:', error);
    }
  }, [settings.globalEnabled]);

  // 处理信号
  const processSignal = useCallback(async (signal: any) => {
    // 检查是否在静默时间
    if (isInQuietHours()) return;
    
    // 检查每小时提醒限制
    if (isAlertLimitReached()) return;
    
    // 查找匹配的规则
    const matchingRules = rules.filter(rule => 
      rule.enabled && 
      (rule.stockCode === '*' || rule.stockCode === signal.stockCode) &&
      rule.signalType === signal.type &&
      signal.strength >= rule.minStrength &&
      signal.confidence >= rule.minConfidence &&
      isRiskLevelAcceptable(signal.riskLevel, rule.maxRiskLevel)
    );
    
    if (matchingRules.length === 0) return;
    
    // 创建提醒
    const alert: Alert = {
      id: generateAlertId(),
      ruleId: matchingRules[0].id,
      stockCode: signal.stockCode,
      stockName: signal.stockName || `股票${signal.stockCode}`,
      signalType: signal.type,
      signalStrength: signal.strength,
      confidence: signal.confidence,
      riskLevel: signal.riskLevel,
      message: generateAlertMessage(signal, matchingRules[0]),
      timestamp: new Date().toISOString(),
      status: 'pending',
      notificationMethods: matchingRules[0].notificationMethods
    };
    
    // 发送通知
    await sendNotification(alert);
    
    // 保存提醒
    const newAlerts = [alert, ...alerts.slice(0, 99)]; // 保留最近100条
    saveAlerts(newAlerts);
    setUnreadCount(prev => prev + 1);
    
    // 更新统计
    lastAlertTimeRef.current = new Date();
    alertCountRef.current++;
    
    // 回调通知
    onAlert?.(alert);
  }, [rules, alerts, settings, onAlert, saveAlerts]);

  // 检查是否在静默时间
  const isInQuietHours = useCallback((): boolean => {
    if (!settings.quietHours.enabled) return false;
    
    const now = new Date();
    const currentTime = now.getHours() * 60 + now.getMinutes();
    const startTime = parseTime(settings.quietHours.start);
    const endTime = parseTime(settings.quietHours.end);
    
    if (startTime <= endTime) {
      return currentTime >= startTime && currentTime <= endTime;
    } else {
      return currentTime >= startTime || currentTime <= endTime;
    }
  }, [settings.quietHours]);

  // 解析时间字符串
  const parseTime = useCallback((timeStr: string): number => {
    const [hours, minutes] = timeStr.split(':').map(Number);
    return hours * 60 + minutes;
  }, []);

  // 检查提醒限制
  const isAlertLimitReached = useCallback((): boolean => {
    if (!lastAlertTimeRef.current) return false;
    
    const now = new Date();
    const timeDiff = now.getTime() - lastAlertTimeRef.current.getTime();
    const hoursDiff = timeDiff / (1000 * 60 * 60);
    
    if (hoursDiff >= 1) {
      alertCountRef.current = 0;
      return false;
    }
    
    return alertCountRef.current >= settings.maxAlertsPerHour;
  }, [settings.maxAlertsPerHour]);

  // 检查风险等级是否可接受
  const isRiskLevelAcceptable = useCallback((signalRisk: string, maxRisk: string): boolean => {
    const riskLevels = ['low', 'medium', 'high', 'critical'];
    const signalIndex = riskLevels.indexOf(signalRisk);
    const maxIndex = riskLevels.indexOf(maxRisk);
    
    return signalIndex <= maxIndex;
  }, []);

  // 生成提醒ID
  const generateAlertId = useCallback((): string => {
    return `alert_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }, []);

  // 生成提醒消息
  const generateAlertMessage = useCallback((signal: any, rule: AlertRule): string => {
    const signalTypeMap: Record<string, string> = {
      'golden_cross': '金叉信号',
      'death_cross': '死叉信号',
      'zero_line_cross_up': '零轴上穿',
      'zero_line_cross_down': '零轴下穿',
      'divergence_bullish': '看涨背离',
      'divergence_bearish': '看跌背离'
    };
    
    const signalTypeName = signalTypeMap[signal.type] || signal.type;
    
    return `${signal.stockName}(${signal.stockCode}) 出现${signalTypeName}，强度${signal.strength.toFixed(1)}，置信度${(signal.confidence * 100).toFixed(1)}%`;
  }, []);

  // 发送通知
  const sendNotification = useCallback(async (alert: Alert) => {
    for (const method of alert.notificationMethods) {
      if (!method.enabled) continue;
      
      try {
        switch (method.type) {
          case 'browser':
            await sendBrowserNotification(alert);
            break;
          case 'email':
            await sendEmailNotification(alert, method.config);
            break;
          case 'sms':
            await sendSMSNotification(alert, method.config);
            break;
          case 'webhook':
            await sendWebhookNotification(alert, method.config);
            break;
        }
      } catch (error) {
        console.error(`发送${method.type}通知失败:`, error);
      }
    }
    
    // 播放提示音
    if (settings.alertSound && alertSoundRef.current) {
      try {
        await alertSoundRef.current.play();
      } catch (error) {
        console.error('播放提示音失败:', error);
      }
    }
    
    // 震动
    if (settings.alertVibration && 'vibrate' in navigator) {
      navigator.vibrate([200, 100, 200]);
    }
  }, [settings.alertSound, settings.alertVibration]);

  // 发送浏览器通知
  const sendBrowserNotification = useCallback(async (alert: Alert) => {
    await notificationManager.current.showNotification(
      'AI MACD信号提醒',
      {
        body: alert.message,
        tag: alert.id,
        data: alert,
        actions: [
          { action: 'view', title: '查看详情' },
          { action: 'dismiss', title: '忽略' }
        ]
      }
    );
  }, []);

  // 发送邮件通知
  const sendEmailNotification = useCallback(async (alert: Alert, config: Record<string, any>) => {
    // 这里应该调用邮件服务API
    console.log('发送邮件通知:', alert, config);
  }, []);

  // 发送短信通知
  const sendSMSNotification = useCallback(async (alert: Alert, config: Record<string, any>) => {
    // 这里应该调用短信服务API
    console.log('发送短信通知:', alert, config);
  }, []);

  // 发送Webhook通知
  const sendWebhookNotification = useCallback(async (alert: Alert, config: Record<string, any>) => {
    // 这里应该调用Webhook API
    console.log('发送Webhook通知:', alert, config);
  }, []);

  // 标记提醒为已读
  const markAlertAsRead = useCallback((alertId: string) => {
    const updatedAlerts = alerts.map(alert => 
      alert.id === alertId ? { ...alert, status: 'read' as const } : alert
    );
    saveAlerts(updatedAlerts);
    setUnreadCount(prev => Math.max(0, prev - 1));
  }, [alerts, saveAlerts]);

  // 删除提醒
  const deleteAlert = useCallback((alertId: string) => {
    const updatedAlerts = alerts.filter(alert => alert.id !== alertId);
    saveAlerts(updatedAlerts);
    setUnreadCount(prev => Math.max(0, prev - 1));
  }, [alerts, saveAlerts]);

  // 清空所有提醒
  const clearAllAlerts = useCallback(() => {
    saveAlerts([]);
    setUnreadCount(0);
  }, [saveAlerts]);

  // 添加规则
  const addRule = useCallback((rule: Omit<AlertRule, 'id' | 'created_at' | 'updated_at'>) => {
    const newRule: AlertRule = {
      ...rule,
      id: `rule_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString()
    };
    
    const newRules = [...rules, newRule];
    saveRules(newRules);
  }, [rules, saveRules]);

  // 更新规则
  const updateRule = useCallback((ruleId: string, updates: Partial<AlertRule>) => {
    const updatedRules = rules.map(rule => 
      rule.id === ruleId 
        ? { ...rule, ...updates, updated_at: new Date().toISOString() }
        : rule
    );
    saveRules(updatedRules);
  }, [rules, saveRules]);

  // 删除规则
  const deleteRule = useCallback((ruleId: string) => {
    const updatedRules = rules.filter(rule => rule.id !== ruleId);
    saveRules(updatedRules);
  }, [rules, saveRules]);

  return (
    <div className={`signal-alert-system ${className}`}>
      {/* 提醒状态指示器 */}
      <div className="alert-indicator">
        <button
          className={`alert-toggle ${settings.globalEnabled ? 'enabled' : 'disabled'}`}
          onClick={() => saveSettings({ ...settings, globalEnabled: !settings.globalEnabled })}
        >
          <div className="toggle-icon">
            {settings.globalEnabled ? '🔔' : '🔕'}
          </div>
          <span className="toggle-text">
            {settings.globalEnabled ? '提醒开启' : '提醒关闭'}
          </span>
        </button>
        
        {unreadCount > 0 && (
          <div className="unread-badge">
            {unreadCount}
          </div>
        )}
      </div>

      {/* 提醒列表 */}
      <AnimatePresence>
        {alerts.length > 0 && (
          <motion.div
            className="alert-list"
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
          >
            <div className="alert-list-header">
              <h4>信号提醒</h4>
              <div className="alert-actions">
                <button onClick={() => setShowSettings(true)}>设置</button>
                <button onClick={() => setShowRules(true)}>规则</button>
                <button onClick={clearAllAlerts}>清空</button>
              </div>
            </div>
            
            <div className="alert-items">
              {alerts.slice(0, 10).map((alert) => (
                <motion.div
                  key={alert.id}
                  className={`alert-item ${alert.status}`}
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, x: 20 }}
                >
                  <div className="alert-content">
                    <div className="alert-header">
                      <span className="alert-stock">{alert.stockName}</span>
                      <span className="alert-time">
                        {new Date(alert.timestamp).toLocaleTimeString()}
                      </span>
                    </div>
                    
                    <div className="alert-message">{alert.message}</div>
                    
                    <div className="alert-metrics">
                      <span className="metric">
                        强度: <strong>{alert.signalStrength.toFixed(1)}</strong>
                      </span>
                      <span className="metric">
                        置信度: <strong>{(alert.confidence * 100).toFixed(1)}%</strong>
                      </span>
                      <span className={`metric risk-${alert.riskLevel}`}>
                        风险: <strong>{alert.riskLevel}</strong>
                      </span>
                    </div>
                  </div>
                  
                  <div className="alert-actions">
                    <button
                      onClick={() => markAlertAsRead(alert.id)}
                      disabled={alert.status === 'read'}
                    >
                      已读
                    </button>
                    <button onClick={() => deleteAlert(alert.id)}>
                      删除
                    </button>
                  </div>
                </motion.div>
              ))}
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* 设置面板 */}
      <AnimatePresence>
        {showSettings && (
          <motion.div
            className="settings-panel"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
          >
            <div className="panel-header">
              <h3>提醒设置</h3>
              <button onClick={() => setShowSettings(false)}>×</button>
            </div>
            
            <div className="panel-content">
              <div className="setting-group">
                <label>
                  <input
                    type="checkbox"
                    checked={settings.globalEnabled}
                    onChange={(e) => saveSettings({ ...settings, globalEnabled: e.target.checked })}
                  />
                  启用全局提醒
                </label>
              </div>
              
              <div className="setting-group">
                <label>
                  <input
                    type="checkbox"
                    checked={settings.alertSound}
                    onChange={(e) => saveSettings({ ...settings, alertSound: e.target.checked })}
                  />
                  播放提示音
                </label>
              </div>
              
              <div className="setting-group">
                <label>
                  <input
                    type="checkbox"
                    checked={settings.alertVibration}
                    onChange={(e) => saveSettings({ ...settings, alertVibration: e.target.checked })}
                  />
                  震动提醒
                </label>
              </div>
              
              <div className="setting-group">
                <label>
                  每小时最大提醒数:
                  <input
                    type="number"
                    min="1"
                    max="100"
                    value={settings.maxAlertsPerHour}
                    onChange={(e) => saveSettings({ ...settings, maxAlertsPerHour: parseInt(e.target.value) })}
                  />
                </label>
              </div>
              
              <div className="setting-group">
                <label>
                  <input
                    type="checkbox"
                    checked={settings.quietHours.enabled}
                    onChange={(e) => saveSettings({ 
                      ...settings, 
                      quietHours: { ...settings.quietHours, enabled: e.target.checked }
                    })}
                  />
                  启用静默时间
                </label>
                
                {settings.quietHours.enabled && (
                  <div className="quiet-hours">
                    <input
                      type="time"
                      value={settings.quietHours.start}
                      onChange={(e) => saveSettings({ 
                        ...settings, 
                        quietHours: { ...settings.quietHours, start: e.target.value }
                      })}
                    />
                    <span>至</span>
                    <input
                      type="time"
                      value={settings.quietHours.end}
                      onChange={(e) => saveSettings({ 
                        ...settings, 
                        quietHours: { ...settings.quietHours, end: e.target.value }
                      })}
                    />
                  </div>
                )}
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* 规则管理面板 */}
      <AnimatePresence>
        {showRules && (
          <motion.div
            className="rules-panel"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
          >
            <div className="panel-header">
              <h3>提醒规则</h3>
              <button onClick={() => setShowRules(false)}>×</button>
            </div>
            
            <div className="panel-content">
              <div className="rules-list">
                {rules.map((rule) => (
                  <div key={rule.id} className="rule-item">
                    <div className="rule-info">
                      <h4>{rule.name}</h4>
                      <p>股票: {rule.stockCode === '*' ? '全部' : rule.stockCode}</p>
                      <p>信号类型: {rule.signalType}</p>
                      <p>最小强度: {rule.minStrength}</p>
                      <p>最小置信度: {(rule.minConfidence * 100).toFixed(1)}%</p>
                    </div>
                    
                    <div className="rule-actions">
                      <label>
                        <input
                          type="checkbox"
                          checked={rule.enabled}
                          onChange={(e) => updateRule(rule.id, { enabled: e.target.checked })}
                        />
                        启用
                      </label>
                      <button onClick={() => deleteRule(rule.id)}>删除</button>
                    </div>
                  </div>
                ))}
              </div>
              
              <button className="add-rule-btn" onClick={() => {
                // 这里应该打开添加规则的对话框
                console.log('添加新规则');
              }}>
                添加规则
              </button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
};

export default SignalAlertSystem;
