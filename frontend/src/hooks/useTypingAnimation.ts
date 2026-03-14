import { useState, useEffect, useCallback, useRef } from 'react';

interface UseTypingAnimationOptions {
  speed?: number; // 打字速度（毫秒）
  delay?: number; // 开始延迟（毫秒）
  pauseOnPunctuation?: boolean; // 标点符号处暂停
  pauseDuration?: number; // 标点符号暂停时长
  onComplete?: () => void; // 完成回调
  onProgress?: (progress: number) => void; // 进度回调
}

interface UseTypingAnimationReturn {
  displayText: string;
  isTyping: boolean;
  progress: number;
  startTyping: () => void;
  stopTyping: () => void;
  resetTyping: () => void;
  skipToEnd: () => void;
}

export const useTypingAnimation = (
  text: string,
  options: UseTypingAnimationOptions = {},
): UseTypingAnimationReturn => {
  const {
    speed = 30,
    delay = 0,
    pauseOnPunctuation = true,
    pauseDuration = 200,
    onComplete,
    onProgress,
  } = options;

  const [displayText, setDisplayText] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const [progress, setProgress] = useState(0);
  
  const timeoutRef = useRef<NodeJS.Timeout | null>(null);
  const currentIndexRef = useRef(0);
  const isActiveRef = useRef(false);

  // 标点符号检测
  const isPunctuation = (char: string): boolean => {
    return /[.!?;:，。！？；：]/.test(char);
  };

  // 计算暂停时间
  const getPauseTime = (char: string): number => {
    if (pauseOnPunctuation && isPunctuation(char)) {
      return pauseDuration;
    }
    return speed;
  };

  // 开始打字动画
  const startTyping = useCallback(() => {
    if (!text || isTyping) return;
    
    setIsTyping(true);
    isActiveRef.current = true;
    currentIndexRef.current = 0;
    setDisplayText('');
    setProgress(0);

    const typeNextChar = () => {
      if (!isActiveRef.current || currentIndexRef.current >= text.length) {
        setIsTyping(false);
        isActiveRef.current = false;
        onComplete?.();
        return;
      }

      const currentChar = text[currentIndexRef.current];
      setDisplayText(prev => prev + currentChar);
      currentIndexRef.current++;
      
      const newProgress = (currentIndexRef.current / text.length) * 100;
      setProgress(newProgress);
      onProgress?.(newProgress);

      const pauseTime = getPauseTime(currentChar || '');
      timeoutRef.current = setTimeout(typeNextChar, pauseTime);
    };

    // 开始延迟
    if (delay > 0) {
      timeoutRef.current = setTimeout(typeNextChar, delay);
    } else {
      typeNextChar();
    }
  }, [text, speed, delay, pauseOnPunctuation, pauseDuration, onComplete, onProgress, isTyping]);

  // 停止打字动画
  const stopTyping = useCallback(() => {
    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current);
      timeoutRef.current = null;
    }
    setIsTyping(false);
    isActiveRef.current = false;
  }, []);

  // 重置打字动画
  const resetTyping = useCallback(() => {
    stopTyping();
    setDisplayText('');
    setProgress(0);
    currentIndexRef.current = 0;
  }, [stopTyping]);

  // 跳过到结尾
  const skipToEnd = useCallback(() => {
    stopTyping();
    setDisplayText(text);
    setProgress(100);
    currentIndexRef.current = text.length;
    onComplete?.();
  }, [text, stopTyping, onComplete]);

  // 清理定时器
  useEffect(() => {
    return () => {
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current);
      }
    };
  }, []);

  // 文本变化时自动重置
  useEffect(() => {
    if (text !== displayText) {
      resetTyping();
    }
  }, [text, resetTyping, displayText]);

  return {
    displayText,
    isTyping,
    progress,
    startTyping,
    stopTyping,
    resetTyping,
    skipToEnd,
  };
};

// 高级打字机效果Hook - 支持多种动画模式
interface AdvancedTypingOptions extends UseTypingAnimationOptions {
  mode?: 'normal' | 'fast' | 'slow' | 'dramatic';
  highlightKeywords?: string[]; // 高亮关键词
  showCursor?: boolean; // 显示光标
  cursorChar?: string; // 光标字符
}

export const useAdvancedTypingAnimation = (
  text: string,
  options: AdvancedTypingOptions = {},
) => {
  const {
    mode = 'normal',
    highlightKeywords = [],
    showCursor = true,
    cursorChar = '|',
    ...baseOptions
  } = options;

  // 根据模式调整速度
  const getSpeedByMode = (baseSpeed: number): number => {
    switch (mode) {
      case 'fast': return baseSpeed * 0.5;
      case 'slow': return baseSpeed * 2;
      case 'dramatic': return baseSpeed * 0.3;
      default: return baseSpeed;
    }
  };

  const typingOptions = {
    ...baseOptions,
    speed: getSpeedByMode(baseOptions.speed || 30),
  };

  const typingResult = useTypingAnimation(text, typingOptions);

  // 高亮关键词处理
  const getHighlightedText = (text: string): string => {
    if (highlightKeywords.length === 0) return text;
    
    let highlightedText = text;
    highlightKeywords.forEach(keyword => {
      const regex = new RegExp(`(${keyword})`, 'gi');
      highlightedText = highlightedText.replace(
        regex, 
        '<span class="typing-highlight">$1</span>',
      );
    });
    return highlightedText;
  };

  // 添加光标
  const getTextWithCursor = (text: string): string => {
    if (!showCursor || !typingResult.isTyping) return text;
    return text + `<span class="typing-cursor">${cursorChar}</span>`;
  };

  return {
    ...typingResult,
    displayText: getTextWithCursor(getHighlightedText(typingResult.displayText)),
    highlightedText: getHighlightedText(typingResult.displayText),
  };
};

// 批量打字机效果Hook - 支持多段文本依次显示
interface BatchTypingOptions {
  texts: string[];
  interval?: number; // 段落间间隔
  speed?: number;
  onAllComplete?: () => void;
  onSegmentComplete?: (index: number) => void;
}

export const useBatchTypingAnimation = (
  options: BatchTypingOptions,
) => {
  const { texts, interval = 1000, speed = 30, onAllComplete, onSegmentComplete } = options;
  
  const [currentIndex, setCurrentIndex] = useState(0);
  const [isActive, setIsActive] = useState(false);
  const [allComplete, setAllComplete] = useState(false);

  const currentText = texts[currentIndex] || '';
  
  const typingResult = useTypingAnimation(currentText, {
    speed,
    onComplete: () => {
      onSegmentComplete?.(currentIndex);
      
      if (currentIndex < texts.length - 1) {
        setTimeout(() => {
          setCurrentIndex(prev => prev + 1);
        }, interval);
      } else {
        setAllComplete(true);
        onAllComplete?.();
      }
    },
  });

  const startBatchTyping = useCallback(() => {
    setCurrentIndex(0);
    setIsActive(true);
    setAllComplete(false);
    typingResult.startTyping();
  }, [typingResult]);

  const stopBatchTyping = useCallback(() => {
    setIsActive(false);
    typingResult.stopTyping();
  }, [typingResult]);

  const resetBatchTyping = useCallback(() => {
    setCurrentIndex(0);
    setIsActive(false);
    setAllComplete(false);
    typingResult.resetTyping();
  }, [typingResult]);

  return {
    ...typingResult,
    currentIndex,
    isActive,
    allComplete,
    startBatchTyping,
    stopBatchTyping,
    resetBatchTyping,
    totalSegments: texts.length,
  };
};

export default useTypingAnimation;
