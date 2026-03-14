import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useTheme } from '../../contexts/ThemeContext';

interface AnalysisSection {
  id: string;
  title: string;
  priority: 'high' | 'medium' | 'low';
  content: string;
}

interface SectionNavigationProps {
  sections: AnalysisSection[];
  activeSection: string | null;
  onSectionSelect: (sectionId: string) => void;
  onBackToOverview: () => void;
}

const SectionNavigation: React.FC<SectionNavigationProps> = ({
  sections,
  activeSection,
  onSectionSelect,
  onBackToOverview}) => {
  const { currentTheme } = useTheme();
  const [searchQuery, setSearchQuery] = useState('');
  const [priorityFilter, setPriorityFilter] = useState<'all' | 'high' | 'medium' | 'low'>('all');

  // 获取优先级配置
  const getPriorityConfig = (priority: string) => {
    switch (priority) {
      case 'high':
        return {
          icon: '🔥',
          label: '高优先级',
          color: '#ef4444',
          bgColor: 'rgba(239, 68, 68, 0.1)',
          borderColor: 'rgba(239, 68, 68, 0.3)'
        };
      case 'medium':
        return {
          icon: '📋',
          label: '中优先级',
          color: '#f59e0b',
          bgColor: 'rgba(245, 158, 11, 0.1)',
          borderColor: 'rgba(245, 158, 11, 0.3)'
        };
      case 'low':
        return {
          icon: '📄',
          label: '低优先级',
          color: '#6b7280',
          bgColor: 'rgba(107, 114, 128, 0.1)',
          borderColor: 'rgba(107, 114, 128, 0.3)'
        };
      default:
        return {
          icon: '📊',
          label: '普通',
          color: '#3b82f6',
          bgColor: 'rgba(59, 130, 246, 0.1)',
          borderColor: 'rgba(59, 130, 246, 0.3)'
        };
    }
  };

  // 过滤章节
  const filteredSections = sections.filter(section => {
    const matchesSearch = section.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
                         section.content.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesPriority = priorityFilter === 'all' || section.priority === priorityFilter;
    return matchesSearch && matchesPriority;
  });

  // 按优先级排序
  const sortedSections = filteredSections.sort((a, b) => {
    const priorityOrder = { high: 0, medium: 1, low: 2 };
    return priorityOrder[a.priority] - priorityOrder[b.priority];
  });

  // 获取章节统计
  const sectionStats = sections.reduce((acc, section) => {
    acc[section.priority] = (acc[section.priority] || 0) + 1;
    return acc;
  }, {} as Record<string, number>);

  return (
    <div className="section-navigation">
      {/* 导航头部 */}
      <div className="nav-header">
        <div className="nav-title">
          <button 
            className="back-button"
            onClick={onBackToOverview}
            title="返回概览"
          >
            ← 返回概览
          </button>
          <h3>📋 章节导航</h3>
        </div>
        
        <div className="nav-stats">
          <div className="stat-item">
            <span className="stat-label">总计:</span>
            <span className="stat-value">{sections.length}章</span>
          </div>
          {sectionStats.high && (
            <div className="stat-item">
              <span className="stat-label">高优先级:</span>
              <span className="stat-value high">{sectionStats.high}</span>
            </div>
          )}
        </div>
      </div>

      {/* 搜索和筛选 */}
      <div className="nav-controls">
        <div className="search-box">
          <input
            type="text"
            placeholder="搜索章节..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="search-input"
          />
          <span className="search-icon">🔍</span>
        </div>
        
        <div className="priority-filter">
          <select
            value={priorityFilter}
            onChange={(e) => setPriorityFilter(e.target.value as any)}
            className="filter-select"
          >
            <option value="all">所有优先级</option>
            <option value="high">高优先级</option>
            <option value="medium">中优先级</option>
            <option value="low">低优先级</option>
          </select>
        </div>
      </div>

      {/* 章节列表 */}
      <div className="sections-list">
        <AnimatePresence>
          {sortedSections.map((section, index) => {
            const priorityConfig = getPriorityConfig(section.priority);
            const isActive = activeSection === section.id;
            
            return (
              <motion.div
                key={section.id}
                className={`section-item ${isActive ? 'active' : ''} ${section.priority}`}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -20 }}
                transition={{ delay: index * 0.05 }}
                onClick={() => onSectionSelect(section.id)}
                style={{
                  '--priority-color': priorityConfig.color,
                  '--priority-bg': priorityConfig.bgColor,
                  '--priority-border': priorityConfig.borderColor,
                } as any}
              >
                <div className="section-header">
                  <div className="section-priority">
                    <span className="priority-icon">{priorityConfig.icon}</span>
                    <span className="priority-label">{priorityConfig.label}</span>
                  </div>
                  
                  <div className="section-title">
                    {section.title}
                  </div>
                </div>

                <div className="section-preview">
                  <p>{section.content.slice(0, 120)}...</p>
                </div>

                <div className="section-meta">
                  <span className="content-length">
                    {section.content.length} 字符
                  </span>
                  {isActive && (
                    <span className="active-indicator">
                      当前查看
                    </span>
                  )}
                </div>
              </motion.div>
            );
          })}
        </AnimatePresence>

        {filteredSections.length === 0 && (
          <motion.div
            className="no-results"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
          >
            <div className="no-results-icon">🔍</div>
            <p>未找到匹配的章节</p>
            <button 
              className="clear-filters"
              onClick={() => {
                setSearchQuery('');
                setPriorityFilter('all');
              }}
            >
              清除筛选条件
            </button>
          </motion.div>
        )}
      </div>

      {/* 快速操作 */}
      <div className="quick-actions">
        <div className="actions-title">⚡ 快速操作</div>
        <div className="actions-grid">
          <button 
            className="action-btn"
            onClick={() => setPriorityFilter('high')}
            title="只显示高优先级章节"
          >
            🔥 高优先级
          </button>
          <button 
            className="action-btn"
            onClick={() => {
              const firstHighPriority = sections.find(s => s.priority === 'high');
              if (firstHighPriority) {
                onSectionSelect(firstHighPriority.id);
              }
            }}
            title="跳转到第一个高优先级章节"
          >
            📈 关键分析
          </button>
          <button 
            className="action-btn"
            onClick={() => {
              const riskSection = sections.find(s => s.title.includes('风险'));
              if (riskSection) {
                onSectionSelect(riskSection.id);
              }
            }}
            title="跳转到风险分析章节"
          >
            ⚠️ 风险评估
          </button>
        </div>
      </div>
    </div>
  );
};

export default SectionNavigation;
