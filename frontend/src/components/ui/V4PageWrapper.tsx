import React, { useEffect, useState } from 'react';
import { ParticlesBackground } from './ParticlesBackground';
import './V4PageWrapper.css';

export interface V4PageWrapperProps {
  children: React.ReactNode;
  title?: string;
  subtitle?: string;
  showParticles?: boolean;
  particleCount?: number;
  backgroundColor?: 'main' | 'subtle' | 'mesh' | 'custom' | 'transparent';
  customBackground?: string;
  showAmbientGlow?: boolean;
  className?: string;
  contentClassName?: string;
}

/**
 * V4PageWrapper - v4.0科技感页面包装组件
 *
 * 功能：
 * - 粒子背景集成（可配置数量和颜色）
 * - 环境光晕效果
 * - 统一的页面布局
 * - 渐变背景选项
 *
 * 使用示例：
 * ```tsx
 * <V4PageWrapper
 *   title="页面标题"
 *   subtitle="副标题"
 *   showParticles={true}
 *   particleCount={50}
 *   backgroundColor="main"
 * >
 *   <YourPageContent />
 * </V4PageWrapper>
 * ```
 */
export const V4PageWrapper: React.FC<V4PageWrapperProps> = ({
  children,
  title,
  subtitle,
  showParticles = true,
  particleCount = 50,
  backgroundColor = 'main',
  customBackground,
  showAmbientGlow = true,
  className = '',
  contentClassName = '',
}) => {
  const [isMobile, setIsMobile] = useState(false);

  // 检测移动设备以关闭粒子效果
  useEffect(() => {
    const checkMobile = () => {
      setIsMobile(window.innerWidth < 768);
    };

    checkMobile();
    window.addEventListener('resize', checkMobile);
    return () => window.removeEventListener('resize', checkMobile);
  }, []);

  // 根据背景类型选择背景类
  const getBackgroundClass = () => {
    switch (backgroundColor) {
      case 'transparent':
        return 'v4-page-bg-transparent';
      case 'subtle':
        return 'v4-page-bg-subtle';
      case 'mesh':
        return 'v4-page-bg-mesh';
      case 'custom':
        return 'v4-page-bg-custom';
      case 'main':
      default:
        return 'v4-page-bg-main';
    }
  };

  return (
    <div
      className={`v4-page-wrapper ${getBackgroundClass()} ${className}`}
      style={customBackground ? { background: customBackground } : undefined}
    >
      {/* 粒子背景（移动端自动关闭） */}
      {showParticles && !isMobile && (
        <div className="v4-particles-container">
          <ParticlesBackground particleCount={particleCount} />
        </div>
      )}

      {/* 环境光晕效果 */}
      {showAmbientGlow && (
        <div className="v4-ambient-glow">
          <div className="v4-ambient-glow-1"></div>
          <div className="v4-ambient-glow-2"></div>
          <div className="v4-ambient-glow-3"></div>
        </div>
      )}

      {/* 页面内容 */}
      <div className={`v4-page-content ${contentClassName}`}>
        {/* 页面标题区 */}
        {(title || subtitle) && (
          <div className="v4-page-header">
            {title && <h1 className="v4-page-title v4-gradient-text">{title}</h1>}
            {subtitle && <p className="v4-page-subtitle">{subtitle}</p>}
          </div>
        )}

        {/* 主要内容 */}
        <div className="v4-page-main">
          {children}
        </div>
      </div>
    </div>
  );
};
