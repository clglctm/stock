/**
 * 预测反馈组件
 * ==============
 * 
 * 提供用户反馈功能：
 * - 星级评分
 * - 有帮助/无帮助
 * - 文字反馈
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { knnPredictionService } from '../../services/knnPredictionService';

interface PredictionFeedbackProps {
  predictionId: string;
  onFeedbackSubmitted?: () => void;
}

const PredictionFeedback: React.FC<PredictionFeedbackProps> = ({
  predictionId,
  onFeedbackSubmitted
}) => {
  const [rating, setRating] = useState<number>(0);
  const [hoveredRating, setHoveredRating] = useState<number>(0);
  const [isHelpful, setIsHelpful] = useState<boolean | null>(null);
  const [feedbackText, setFeedbackText] = useState<string>('');
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);
  const [submitted, setSubmitted] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async () => {
    if (!rating && isHelpful === null && !feedbackText.trim()) {
      setError('请至少提供一项反馈');
      return;
    }

    setIsSubmitting(true);
    setError(null);

    try {
      await knnPredictionService.submitFeedback({
        prediction_id: predictionId,
        user_rating: rating || undefined,
        is_helpful: isHelpful !== null ? isHelpful : undefined,
        feedback_text: feedbackText.trim() || undefined
      });

      setSubmitted(true);
      if (onFeedbackSubmitted) {
        onFeedbackSubmitted();
      }

      // 3秒后重置
      setTimeout(() => {
        setSubmitted(false);
      }, 3000);

    } catch (err) {
      console.error('提交反馈失败:', err);
      setError('提交失败，请重试');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleReset = () => {
    setRating(0);
    setIsHelpful(null);
    setFeedbackText('');
    setError(null);
  };

  if (submitted) {
    return (
      <motion.div
        className="feedback-success"
        initial={{ opacity: 0, scale: 0.9 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ duration: 0.3 }}
      >
        <div className="success-icon">✅</div>
        <div className="success-message">感谢您的反馈！</div>
        <div className="success-note">您的反馈将帮助我们改进预测模型</div>
      </motion.div>
    );
  }

  return (
    <div className="prediction-feedback">
      <h3>预测反馈</h3>
      <p className="feedback-description">
        您的反馈将帮助我们不断优化预测模型
      </p>

      {/* 星级评分 */}
      <div className="rating-section">
        <div className="section-label">预测质量评分</div>
        <div className="star-rating">
          {[1, 2, 3, 4, 5].map((star) => (
            <motion.button
              key={star}
              className={`star ${star <= (hoveredRating || rating) ? 'filled' : ''}`}
              onMouseEnter={() => setHoveredRating(star)}
              onMouseLeave={() => setHoveredRating(0)}
              onClick={() => setRating(star)}
              whileHover={{ scale: 1.2 }}
              whileTap={{ scale: 0.9 }}
            >
              ⭐
            </motion.button>
          ))}
        </div>
        {rating > 0 && (
          <div className="rating-text">
            {rating === 5 ? '非常满意' :
             rating === 4 ? '满意' :
             rating === 3 ? '一般' :
             rating === 2 ? '不满意' :
             '非常不满意'}
          </div>
        )}
      </div>

      {/* 有帮助/无帮助 */}
      <div className="helpful-section">
        <div className="section-label">这个预测对您有帮助吗？</div>
        <div className="helpful-buttons">
          <motion.button
            className={`helpful-btn ${isHelpful === true ? 'selected positive' : ''}`}
            onClick={() => setIsHelpful(true)}
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
          >
            <span className="btn-icon">👍</span>
            <span className="btn-text">有帮助</span>
          </motion.button>
          <motion.button
            className={`helpful-btn ${isHelpful === false ? 'selected negative' : ''}`}
            onClick={() => setIsHelpful(false)}
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
          >
            <span className="btn-icon">👎</span>
            <span className="btn-text">无帮助</span>
          </motion.button>
        </div>
      </div>

      {/* 文字反馈 */}
      <div className="text-feedback-section">
        <div className="section-label">详细反馈（可选）</div>
        <textarea
          className="feedback-textarea"
          placeholder="请描述您对预测结果的看法，或提出改进建议..."
          value={feedbackText}
          onChange={(e) => setFeedbackText(e.target.value)}
          maxLength={500}
          rows={4}
        />
        <div className="char-count">
          {feedbackText.length}/500
        </div>
      </div>

      {/* 错误提示 */}
      {error && (
        <motion.div
          className="feedback-error"
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
        >
          {error}
        </motion.div>
      )}

      {/* 操作按钮 */}
      <div className="feedback-actions">
        <button
          className="reset-btn"
          onClick={handleReset}
          disabled={isSubmitting}
        >
          重置
        </button>
        <motion.button
          className="submit-btn"
          onClick={handleSubmit}
          disabled={isSubmitting}
          whileHover={{ scale: 1.05 }}
          whileTap={{ scale: 0.95 }}
        >
          {isSubmitting ? (
            <>
              <span className="loading-spinner"></span>
              提交中...
            </>
          ) : (
            '提交反馈'
          )}
        </motion.button>
      </div>
    </div>
  );
};

export default PredictionFeedback;

