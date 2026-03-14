/**
 * 调试页面
 * ================
 *
 * 功能：
 * - 系统状态监控
 * - 错误日志收集
 * - 功能测试工具
 *
 * 作者: 股票分析大师团队
 * 版本: v4.0
 * 创建时间: 2025-01-14
 * 更新时间: 2026-03-04 (v4.0 UI 迁移)
 */

import React, { useState, useEffect } from 'react';
import { V4PageWrapper, HolographicCard } from '../components/ui';
import '../styles/v4-shared.css';

const DebugPage: React.FC = () => {
  const [systemInfo, setSystemInfo] = useState<any>({});
  const [errors, setErrors] = useState<string[]>([]);

  // 收集系统信息
  useEffect(() => {
    const info = {
      userAgent: navigator.userAgent,
      timestamp: new Date().toISOString(),
      url: window.location.href,
      referrer: document.referrer,
      screenWidth: window.screen.width,
      screenHeight: window.screen.height,
      windowWidth: window.innerWidth,
      windowHeight: window.innerHeight
    };
    setSystemInfo(info);
  }, []);

  // 监听控制台错误
  useEffect(() => {
    const originalError = console.error;
    const originalWarn = console.warn;

    console.error = (...args) => {
      setErrors(prev => [...prev, `ERROR: ${args.join(' ')}`]);
      originalError.apply(console, args);
    };

    console.warn = (...args) => {
      setErrors(prev => [...prev, `WARN: ${args.join(' ')}`]);
      originalWarn.apply(console, args);
    };

    return () => {
      console.error = originalError;
      console.warn = originalWarn;
    };
  }, []);

  return (
    <V4PageWrapper
      title="系统调试"
      subtitle="实时监控系统状态与错误日志"
      showParticles={true}
      particleCount={30}
      backgroundColor="main"
      contentClassName="v4-debug-content"
    >
      <style>{`
        .v4-debug-content {
          padding: 0;
        }

        .v4-debug-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
          gap: 1.5rem;
        }

        .v4-debug-card {
          background: rgba(24, 144, 255, 0.05);
          border: 1px solid rgba(24, 144, 255, 0.1);
          border-radius: 12px;
          padding: 1rem;
        }

        .v4-debug-header {
          font-size: 1.125rem;
          font-weight: 600;
          margin-bottom: 1rem;
          color: #40A9FF;
        }

        .v4-info-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
          gap: 0.5rem 0.75rem;
        }

        .v4-info-label {
          font-size: 0.875rem;
          color: rgba(255, 255, 255, 0.7);
        }

        .v4-info-value {
          font-size: 1rem;
          color: white;
          word-break: break-all;
        }

        .v4-error-item {
          font-family: 'Courier New', monospace;
          font-size: 0.8125rem;
          padding: 0.5rem;
          border-radius: 4px;
          line-height: 1.5;
        }

        .v4-error-item.success {
          background: rgba(82, 196, 26, 0.1);
        border-left: 3px solid rgba(82, 196, 26, 0.5);
        padding-left: 1rem;
        margin: 0;
        margin-right: 0.5rem;
        border-radius: 0 8px 0 4px 0;
        color: rgba(255, 255, 255, 0.9);
        }

        .v4-error-item.error {
          background: rgba(220, 38, 38, 0.1);
          border-left: 3px solid rgba(220, 38, 38, 0.5);
          padding-left: 1rem;
          margin: 0;
          margin-right: 0.5rem;
          border-radius: 0 8px 0 4px 0;
          color: rgba(255, 255, 255, 0.9);
        }

        .v4-test-buttons {
          display: flex;
          gap: 1rem;
          flex-wrap: wrap;
        }

        .v4-test-btn {
          padding: 0.75rem 1.5rem;
          background: linear-gradient(135deg, rgba(24, 144, 255, 0.2), rgba(114, 46, 209, 0.2));
          border: none;
          border-radius: 20px;
          color: white;
          font-size: 0.875rem;
          font-weight: 600;
          cursor: pointer;
          transition: all 0.3s ease;
        }

        .v4-test-btn:hover:not(:disabled) {
          transform: translateY(-2px);
          box-shadow: 0 4px 12px rgba(24, 144, 255, 0.4);
        }

        .v4-test-btn:disabled {
          opacity: 0.6;
          cursor: not-allowed;
        }

        .v4-status-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
          gap: 0.75rem 1rem;
        }

        @media (max-width: 768px) {
          .v4-debug-grid {
            grid-template-columns: 1fr;
          }

          .v4-info-grid {
            grid-template-columns: 1fr;
          }
        }
      `}</style>

      <div className="v4-debug-grid">
        {/* 系统信息卡片 */}
        <HolographicCard
          icon="💻"
          title="系统状态"
          description="运行正常"
          glowColor="cyan"
          variant="default"
        />
        <HolographicCard
          icon="🔧"
          title="调试工具"
          description="错误监控与日志收集"
          glowColor="blue"
          variant="default"
        />
        <HolographicCard
          icon="📊"
          title="屏幕信息"
          description={`${systemInfo.screenWidth} x ${systemInfo.screenHeight}`}
          glowColor="purple"
          variant="default"
        />
      </div>

      {/* 系统信息 */}
      <div className="v4-debug-section">
        <h2 className="v4-section-title v4-gradient-text-blue">💻 系统信息</h2>
        <div className="v4-info-grid">
          <div>
            <span className="v4-info-label">浏览器</span>
            <span className="v4-info-value">{systemInfo.userAgent}</span>
          </div>
          <div>
            <span className="v4-info-label">时间</span>
            <span className="v4-info-value">{new Date().toLocaleString()}</span>
          </div>
          <div>
            <span className="v4-info-label">URL</span>
            <span className="v4-info-value">{systemInfo.url}</span>
          </div>
          <div>
            <span className="v4-info-label">来源</span>
            <span className="v4-info-value">{systemInfo.referrer}</span>
          </div>
          <div>
            <span className="v4-info-label">窗口</span>
            <span className="v4-info-value">{systemInfo.windowWidth} x {systemInfo.windowHeight}</span>
          </div>
        </div>
      </div>

      {/* 错误日志 */}
      <div className="v4-debug-section">
        <h2 className="v4-section-title v4-gradient-text-red">❌ 错误日志</h2>
        {errors.length === 0 ? (
          <div className="v4-empty-state v4-glass">
            <span>暂无错误</span>
          </div>
        ) : (
          <div className="v4-error-log">
            {errors.slice(-10).map((error, index) => (
              <div key={index} className="v4-error-item">
                {error.startsWith('SUCCESS') ? (
                  <span className="success-tag">✓</span>
                ) : error.startsWith('WARN') ? (
                  <span className="warn-tag">⚠</span>
                ) : (
                  <span className="error-tag">✗</span>
                )}
                <span>{error}</span>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* 功能测试 */}
      <div className="v4-debug-section">
        <h2 className="v4-section-title v4-gradient-text-v2">🧪 功能测试</h2>
        <div className="v4-test-buttons">
          <button className="v4-test-btn">
            测试强化学习系统
          </button>
          <button className="v4-test-btn">
            刷新页面
          </button>
          <button className="v4-test-btn">
            清除错误日志
          </button>
        </div>
      </div>
    </V4PageWrapper>
  );
};

export default DebugPage;
