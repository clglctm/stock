import React, { useEffect, useRef, useState } from 'react';
import { motion } from 'framer-motion';
import {
  ParticlesBackground,
  HolographicCard,
  TypewriterText,
  DataFlowLine,
} from './ui';
import './WelcomePage.css';
import '../styles/welcome-page-v4.css';

interface WelcomePageProps {
  onStartAnalysis?: (action?: string) => void;
}

// ===== TypeScript 接口定义 =====

interface CoreHighlight {
  id: string;
  icon: string;
  title: string;
  subtitle: string;
  description: string;
  features: string[];
  metrics: {
    label: string;
    value: string;
    unit?: string;
    color: string;
  }[];
  badge?: {
    text: string;
    color: string;
  };
  glowColor: 'blue' | 'purple' | 'cyan' | 'orange';
}

interface FeatureNav {
  id: string;
  icon: string;
  title: string;
  action: string;
}

const WelcomePage: React.FC<WelcomePageProps> = ({ onStartAnalysis }) => {
  const observerRef = useRef<IntersectionObserver | null>(null);
  const [visibleElements, setVisibleElements] = useState<Set<string>>(
    new Set()
  );

  // ===== 核心亮点数据配置 (v4.0 重新排序: KNN→LSTM-KNN→DQN) =====
  const coreHighlights: CoreHighlight[] = [
    {
      id: 'knn-v3',
      icon: '🤖',
      title: 'KNN集成学习预测系统',
      subtitle: '机器学习驱动的智能预测引擎',
      description: '业界首创4模型集成架构，精准预测股票价格与趋势',
      features: [
        '4模型并行集成：KNN + RF + XGBoost + 决策树',
        '60+特征工程，智能筛选至40维最优特征',
        '方向预测：5分类输出 + 概率分布',
        '价格预测：加权集成，精确预测未来价格',
      ],
      metrics: [
        { label: '响应时间', value: '1.26', unit: '秒', color: '#1890ff' },
        { label: '一致性评分', value: '86', unit: '%', color: '#52c41a' },
        { label: '置信度', value: '88', unit: '%', color: '#722ed1' },
      ],
      badge: { text: '🔥 核心引擎', color: '#ff4d4f' },
      glowColor: 'blue',
    },
    {
      id: 'lstm-knn-hybrid',
      icon: '🧬',
      title: 'LSTM-KNN 混合预测模型',
      subtitle: '融合深度学习与近邻算法',
      description: 'LSTM 捕捉时序趋势，KNN 精炼短期波动，动态权重融合',
      features: [
        '双阶段建模：LSTM 提取时序 + KNN 校准波动',
        '自适应权重融合：实时调整模型输出占比',
        '特征增强：差分、波动率等 30+ 因子融合',
        '误差重加权：基于误差分布动态缩小偏差',
      ],
      metrics: [
        { label: 'RMSE降幅', value: '12', unit: '%', color: '#13c2c2' },
        { label: '年化收益提升', value: '8.5', unit: '%', color: '#fa8c16' },
        { label: '训练样本', value: '200', unit: '+', color: '#722ed1' },
      ],
      badge: { text: '🧬 混合模型', color: '#13c2c2' },
      glowColor: 'cyan',
    },
    {
      id: 'dqn-strategy',
      icon: '🧠',
      title: 'DQN交易策略预测',
      subtitle: '深度强化学习驱动',
      description: '基于深度Q网络的强化学习模型，自动学习最优交易策略',
      features: [
        '深度强化学习：DQN算法自动学习策略',
        '三动作预测：买入/卖出/持有，Q值量化评估',
        '置信度评估：量化预测可靠性',
        '模型训练：支持自定义训练步数和参数',
      ],
      metrics: [
        { label: '训练步数', value: '200', unit: 'K', color: '#1890ff' },
        { label: '动作空间', value: '3', unit: '种', color: '#52c41a' },
        { label: '评估指标', value: '5', unit: '+', color: '#722ed1' },
      ],
      badge: { text: '🚀 强化学习', color: '#722ed1' },
      glowColor: 'purple',
    },
  ];

  // ===== 功能导航配置 (简化版) =====
  const featureNav: FeatureNav[] = [
    { id: 'stock-query', icon: '🔍', title: '股票查询', action: 'searchStock' },
    {
      id: 'industry-analysis',
      icon: '🏢',
      title: '行业分析',
      action: 'industryAnalysis',
    },
    { id: 'magic-sort', icon: '✨', title: '神奇排序', action: 'magicSort' },
    {
      id: 'technical-analysis',
      icon: '📈',
      title: '技术分析',
      action: 'technicalAnalysis',
    },
    {
      id: 'trend-analysis',
      icon: '📊',
      title: '趋势分析',
      action: 'trendAnalysis',
    },
    { id: 'ai-reports', icon: '📝', title: 'AI报告', action: 'aiReports' },
    {
      id: 'batch-prediction',
      icon: '🚀',
      title: '批量预测',
      action: 'batchPrediction',
    },
    {
      id: 'data-download',
      icon: '💾',
      title: '数据下载',
      action: 'dataDownload',
    },
  ];

  // ===== 智能决策流程配置 (5步精简) =====
  const decisionFlow = [
    { number: '1', icon: '🔍', title: '股票查询', label: '了解基本面' },
    { number: '2', icon: '✨', title: '神奇排序', label: '构建股票池' },
    { number: '3', icon: '📈', title: '技术分析', label: '判断技术面' },
    { number: '4', icon: '🎯', title: '热门股票', label: '发现交易机会' },
    { number: '5', icon: '🤖', title: 'AI预测', label: '精准决策' },
  ];

  // ===== 技术栈配置 =====
  const techStack = [
    'React 18 + TypeScript',
    'FastAPI + PostgreSQL 17',
    'DeepSeek / Qwen AI',
    'KNN + LSTM + DQN ML',
    'Chart.js / Recharts',
    'WebSocket实时通信',
  ];

  // ===== 滚动动画钩子 =====
  useEffect(() => {
    const observer = new IntersectionObserver(
      entries => {
        entries.forEach(entry => {
          if (entry.isIntersecting) {
            const id = entry.target.getAttribute('data-scroll-id');
            if (id) {
              setVisibleElements(prev => new Set([...prev, id]));
            }
          }
        });
      },
      { threshold: 0.1 }
    );

    const elements = document.querySelectorAll('[data-scroll-id]');
    elements.forEach(el => observer.observe(el));

    observerRef.current = observer;

    return () => {
      if (observerRef.current) {
        observerRef.current.disconnect();
      }
    };
  }, []);

  // ===== 渲染核心亮点卡片 =====
  const renderCoreHighlight = (highlight: CoreHighlight, index: number) => {
    const isVisible = visibleElements.has(`core-${highlight.id}`);
    const delay = index * 100;

    return (
      <div
        key={highlight.id}
        data-scroll-id={`core-${highlight.id}`}
        className={`welcome-scroll-fade-in welcome-stagger-${index + 1} ${isVisible ? 'welcome-visible' : ''}`}
        style={{ transitionDelay: `${delay}ms` }}
      >
        <HolographicCard
          icon={highlight.icon}
          title={highlight.title}
          description={highlight.subtitle}
          features={highlight.features}
          glowColor={highlight.glowColor}
          variant='featured'
        >
          <p className='holographic-card-description-detail'>
            {highlight.description}
          </p>
          {highlight.badge && (
            <div
              className='holographic-card-badge'
              style={{ backgroundColor: highlight.badge.color }}
            >
              {highlight.badge.text}
            </div>
          )}
          <div className='holographic-card-metrics'>
            {highlight.metrics.map((metric, idx) => (
              <div key={idx} className='holographic-metric-item'>
                <div
                  className='holographic-metric-value'
                  style={{ color: metric.color }}
                >
                  {metric.value}
                  {metric.unit && (
                    <span className='holographic-metric-unit'>
                      {metric.unit}
                    </span>
                  )}
                </div>
                <div className='holographic-metric-label'>{metric.label}</div>
              </div>
            ))}
          </div>
        </HolographicCard>
      </div>
    );
  };

  // ===== 渲染功能导航项 =====
  const renderFeatureNavItem = (feature: FeatureNav, index: number) => {
    const isVisible = visibleElements.has(`feature-${feature.id}`);
    const delay = index * 50;

    return (
      <div
        key={feature.id}
        data-scroll-id={`feature-${feature.id}`}
        className={`welcome-scroll-fade-in ${isVisible ? 'welcome-visible' : ''}`}
        style={{ transitionDelay: `${delay}ms` }}
        onClick={() => onStartAnalysis?.(feature.action)}
      >
        <div className='welcome-feature-nav-item'>
          <span className='welcome-feature-nav-icon'>{feature.icon}</span>
          <span className='welcome-feature-nav-label'>{feature.title}</span>
        </div>
      </div>
    );
  };

  return (
    <div className='welcome-page-v4'>
      {/* 粒子背景 */}
      <div className='welcome-particles-container'>
        <ParticlesBackground particleCount={50} />
      </div>

      <div className='welcome-page-v4-content'>
        <div className='welcome-page-scrollable'>
          {/* ===== 英雄区 ===== */}
          <div className='welcome-hero-section'>
            <motion.div
              className='welcome-hero-content'
              initial={{ opacity: 0, y: 30 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.8 }}
            >
              <div className='welcome-version-badge'>
                <span>✨</span>
                <span>v4.0 全新升级</span>
              </div>
              <h1 className='welcome-hero-title'>股票分析大师</h1>
              <div className='welcome-hero-actions'>
                <motion.button
                  className='welcome-primary-button'
                  onClick={() => onStartAnalysis?.()}
                  whileHover={{ scale: 1.05 }}
                  whileTap={{ scale: 0.95 }}
                >
                  开始分析
                </motion.button>
                <motion.button
                  className='welcome-secondary-button'
                  whileHover={{ scale: 1.05 }}
                  whileTap={{ scale: 0.95 }}
                >
                  了解更多
                </motion.button>
              </div>
            </motion.div>
          </div>

          {/* ===== v4.0 AI智能引擎区 ===== */}
          <div className='welcome-ai-engine-section'>
            <motion.h2
              className='welcome-section-title'
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.3 }}
              data-scroll-id='engine-title'
            >
              v4.0 AI智能引擎
            </motion.h2>
            <p className='welcome-section-subtitle'>
              四大核心AI引擎协同工作，打造专业级投资决策系统
            </p>

            <div className='welcome-ai-engine-grid'>
              <div className='welcome-ai-engine-flow-container'>
                {/* 连接线 */}
                <div className='welcome-engine-connection-line-1'>
                  <DataFlowLine width='100%' height={2} />
                </div>
              </div>

              {coreHighlights.map(renderCoreHighlight)}
            </div>
          </div>

          {/* ===== 快速功能导航区 ===== */}
          <div className='welcome-features-nav-section'>
            <motion.h2
              className='welcome-section-title'
              data-scroll-id='features-title'
            >
              快速功能导航
            </motion.h2>
            <p className='welcome-section-subtitle'>一键访问所有核心功能</p>

            <div className='welcome-features-grid'>
              {featureNav.map(renderFeatureNavItem)}
            </div>
          </div>

          {/* ===== 智能决策流程 ===== */}
          <div className='welcome-decision-flow-section'>
            <motion.h2
              className='welcome-section-title'
              data-scroll-id='flow-title'
            >
              智能决策流程
            </motion.h2>
            <p className='welcome-section-subtitle'>5步构建专业投资决策体系</p>

            <div className='welcome-flow-steps'>
              {decisionFlow.map((step, index) => {
                const isVisible = visibleElements.has(`flow-${step.number}`);
                return (
                  <div
                    key={step.number}
                    data-scroll-id={`flow-${step.number}`}
                    className={`welcome-scroll-fade-in ${isVisible ? 'welcome-visible' : ''}`}
                    style={{ transitionDelay: `${index * 100}ms` }}
                  >
                    <div className='welcome-flow-step'>
                      <div className='welcome-flow-step-number'>
                        {step.number}
                      </div>
                      <div className='welcome-flow-step-icon'>{step.icon}</div>
                      <h4 className='welcome-flow-step-title'>{step.title}</h4>
                      <p className='welcome-flow-step-label'>{step.label}</p>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* ===== 技术栈展示 ===== */}
          <div className='welcome-tech-stack-section'>
            <motion.h2
              className='welcome-section-title'
              data-scroll-id='tech-title'
            >
              技术栈
            </motion.h2>
            <p className='welcome-section-subtitle'>
              业界领先技术栈，打造专业级金融分析平台
            </p>

            <div className='welcome-tech-stack-list'>
              {techStack.map((tech, index) => {
                const isVisible = visibleElements.has(`tech-${index}`);
                return (
                  <div
                    key={index}
                    data-scroll-id={`tech-${index}`}
                    className={`welcome-scroll-fade-in ${isVisible ? 'welcome-visible' : ''}`}
                    style={{ transitionDelay: `${index * 60}ms` }}
                  >
                    <span className='welcome-tech-badge'>{tech}</span>
                  </div>
                );
              })}
            </div>
          </div>
        </div>

        <style>{`
        .welcome-primary-button {
          padding: 12px 32px;
          background: linear-gradient(135deg, #1890FF, #722ED1);
          border: none;
          border-radius: 30px;
          color: white;
          font-size: 1rem;
          font-weight: 600;
          cursor: pointer;
          box-shadow: 0 4px 16px rgba(24, 144, 255, 0.4);
          transition: all 0.3s ease;
        }

        .welcome-primary-button:hover {
          box-shadow: 0 6px 24px rgba(24, 144, 255, 0.6);
        }

        .welcome-secondary-button {
          padding: 12px 32px;
          background: transparent;
          border: 2px solid rgba(24, 144, 255, 0.5);
          border-radius: 30px;
          color: white;
          font-size: 1rem;
          font-weight: 600;
          cursor: pointer;
          transition: all 0.3s ease;
        }

        .welcome-secondary-button:hover {
          background: rgba(24, 144, 255, 0.1);
          border-color: rgba(24, 144, 255, 0.8);
        }

        .holographic-card-description-detail {
          font-size: 0.875rem;
          color: var(--text-secondary, rgba(255, 255, 255, 0.7));
          margin-bottom: 16px;
          line-height: 1.6;
        }

        .holographic-card-badge {
          display: inline-block;
          padding: 4px 12px;
          border-radius: 12px;
          font-size: 0.75rem;
          font-weight: 600;
          margin-bottom: 16px;
          color: white;
        }

        .holographic-card-metrics {
          display: grid;
          grid-template-columns: repeat(3, 1fr);
          gap: 12px;
          margin-top: 16px;
        }

        .holographic-metric-item {
          text-align: center;
        }

        .holographic-metric-value {
          font-size: 1.25rem;
          font-weight: 700;
        }

        .holographic-metric-unit {
          font-size: 0.875rem;
          margin-left: 2px;
        }

        .holographic-metric-label {
          font-size: 0.75rem;
          color: var(--text-tertiary, rgba(255, 255, 255, 0.6));
          margin-top: 4px;
        }

        .welcome-engine-connection-line-1 {
          position: absolute;
          top: 50%;
          left: 0;
          right: 0;
          transform: translateY(-50%);
          z-index: 0;
        }

        @media (max-width: 1024px) {
          .holographic-card-metrics {
            grid-template-columns: repeat(2, 1fr);
          }
        }

        @media (max-width: 768px) {
          .holographic-card-metrics {
            grid-template-columns: 1fr;
          }
        }
      `}</style>
      </div>
    </div>
  );
};

export default WelcomePage;
