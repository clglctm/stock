/**
 * 用户反馈组件
 * 提供技术分析功能的用户反馈和帮助
 */

import React, { useState, useCallback } from 'react';
import './UserFeedback.css';

interface UserFeedbackProps {
  onFeedback?: (feedback: FeedbackData) => void;
  onHelp?: () => void;
  className?: string;
}

interface FeedbackData {
  type: 'bug' | 'feature' | 'improvement' | 'question';
  title: string;
  description: string;
  priority: 'low' | 'medium' | 'high';
  contact?: string;
  timestamp: string;
}

const UserFeedback: React.FC<UserFeedbackProps> = ({ 
  onFeedback, 
  onHelp, 
  className = '' 
}) => {
  const [isOpen, setIsOpen] = useState(false);
  const [feedback, setFeedback] = useState<Partial<FeedbackData>>({
    type: 'improvement',
    priority: 'medium'
  });
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitStatus, setSubmitStatus] = useState<'idle' | 'success' | 'error'>('idle');

  const handleSubmit = useCallback(async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!feedback.title || !feedback.description) {
      setSubmitStatus('error');
      return;
    }

    setIsSubmitting(true);
    setSubmitStatus('idle');

    try {
      const feedbackData: FeedbackData = {
        type: feedback.type || 'improvement',
        title: feedback.title,
        description: feedback.description,
        priority: feedback.priority || 'medium',
        contact: feedback.contact,
        timestamp: new Date().toISOString()
      };

      // 调用反馈处理回调
      if (onFeedback) {
        await onFeedback(feedbackData);
      }

      // 模拟提交延迟
      await new Promise(resolve => setTimeout(resolve, 1000));

      setSubmitStatus('success');
      
      // 重置表单
      setFeedback({
        type: 'improvement',
        priority: 'medium'
      });

      // 3秒后关闭弹窗
      setTimeout(() => {
        setIsOpen(false);
        setSubmitStatus('idle');
      }, 3000);

    } catch (error) {
      console.error('提交反馈失败:', error);
      setSubmitStatus('error');
    } finally {
      setIsSubmitting(false);
    }
  }, [feedback, onFeedback]);

  const handleInputChange = useCallback((field: keyof FeedbackData, value: string) => {
    setFeedback(prev => ({ ...prev, [field]: value }));
  }, []);

  const handleHelpClick = useCallback(() => {
    if (onHelp) {
      onHelp();
    } else {
      // 默认帮助行为
      alert('技术分析帮助：\n\n1. 输入股票代码（如：000001）\n2. 选择时间周期（日K、周K等）\n3. 选择技术指标（MA、RSI、MACD等）\n4. 点击"读取数据"获取分析结果\n\n如有问题，请提交反馈。');
    }
  }, [onHelp]);

  return (
    <div className={`user-feedback ${className}`}>
      {/* 反馈按钮 */}
      <div className="feedback-buttons">
        <button 
          className="feedback-button help-button"
          onClick={handleHelpClick}
          title="获取帮助"
        >
          ❓ 帮助
        </button>
        <button 
          className="feedback-button feedback-trigger"
          onClick={() => setIsOpen(true)}
          title="提交反馈"
        >
          💬 反馈
        </button>
      </div>

      {/* 反馈弹窗 */}
      {isOpen && (
        <div className="feedback-modal-overlay" onClick={() => setIsOpen(false)}>
          <div className="feedback-modal" onClick={(e) => e.stopPropagation()}>
            <div className="feedback-modal-header">
              <h3>技术分析反馈</h3>
              <button 
                className="close-button"
                onClick={() => setIsOpen(false)}
              >
                ×
              </button>
            </div>

            <form className="feedback-form" onSubmit={handleSubmit}>
              <div className="form-group">
                <label htmlFor="feedback-type">反馈类型</label>
                <select
                  id="feedback-type"
                  value={feedback.type || 'improvement'}
                  onChange={(e) => handleInputChange('type', e.target.value as any)}
                >
                  <option value="bug">🐛 错误报告</option>
                  <option value="feature">✨ 功能建议</option>
                  <option value="improvement">🔧 改进建议</option>
                  <option value="question">❓ 问题咨询</option>
                </select>
              </div>

              <div className="form-group">
                <label htmlFor="feedback-priority">优先级</label>
                <select
                  id="feedback-priority"
                  value={feedback.priority || 'medium'}
                  onChange={(e) => handleInputChange('priority', e.target.value as any)}
                >
                  <option value="low">🟢 低</option>
                  <option value="medium">🟡 中</option>
                  <option value="high">🔴 高</option>
                </select>
              </div>

              <div className="form-group">
                <label htmlFor="feedback-title">标题 *</label>
                <input
                  id="feedback-title"
                  type="text"
                  value={feedback.title || ''}
                  onChange={(e) => handleInputChange('title', e.target.value)}
                  placeholder="简要描述问题或建议"
                  required
                />
              </div>

              <div className="form-group">
                <label htmlFor="feedback-description">详细描述 *</label>
                <textarea
                  id="feedback-description"
                  value={feedback.description || ''}
                  onChange={(e) => handleInputChange('description', e.target.value)}
                  placeholder="请详细描述您遇到的问题、建议或想法..."
                  rows={4}
                  required
                />
              </div>

              <div className="form-group">
                <label htmlFor="feedback-contact">联系方式（可选）</label>
                <input
                  id="feedback-contact"
                  type="text"
                  value={feedback.contact || ''}
                  onChange={(e) => handleInputChange('contact', e.target.value)}
                  placeholder="邮箱或微信号，方便我们回复"
                />
              </div>

              <div className="form-actions">
                <button 
                  type="button" 
                  className="cancel-button"
                  onClick={() => setIsOpen(false)}
                >
                  取消
                </button>
                <button 
                  type="submit" 
                  className="submit-button"
                  disabled={isSubmitting}
                >
                  {isSubmitting ? '提交中...' : '提交反馈'}
                </button>
              </div>

              {/* 提交状态 */}
              {submitStatus === 'success' && (
                <div className="submit-status success">
                  ✅ 反馈提交成功！感谢您的建议。
                </div>
              )}
              {submitStatus === 'error' && (
                <div className="submit-status error">
                  ❌ 提交失败，请检查必填字段或稍后重试。
                </div>
              )}
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default UserFeedback;
