import React from 'react';

interface LoadingSpinnerProps {
  size?: 'small' | 'medium' | 'large';
  color?: string;
  className?: string;
}

export const LoadingSpinner: React.FC<LoadingSpinnerProps> = ({ 
  size = 'medium', 
  color = '#3b82f6',
  className = '',
}) => {
  const sizeClasses = {
    small: 'w-4 h-4',
    medium: 'w-8 h-8',
    large: 'w-12 h-12',
  };

  return (
    <div className={`inline-block ${sizeClasses[size]} ${className}`}>
      <div 
        className="animate-spin rounded-full border-2 border-gray-300 border-t-blue-600"
        style={{ borderTopColor: color }}
      />
    </div>
  );
};

interface ProgressBarProps {
  progress: number;
  className?: string;
  showPercentage?: boolean;
}

export const ProgressBar: React.FC<ProgressBarProps> = ({ 
  progress, 
  className = '',
  showPercentage = true,
}) => {
  return (
    <div className={`w-full ${className}`}>
      <div className="flex justify-between items-center mb-2">
        <span className="text-sm font-medium text-gray-700">分析进度</span>
        {showPercentage && (
          <span className="text-sm text-gray-500">{Math.round(progress)}%</span>
        )}
      </div>
      <div className="w-full bg-gray-200 rounded-full h-2">
        <div 
          className="bg-blue-600 h-2 rounded-full transition-all duration-300 ease-out"
          style={{ width: `${Math.min(100, Math.max(0, progress))}%` }}
        />
      </div>
    </div>
  );
};

interface TypingIndicatorProps {
  className?: string;
}

export const TypingIndicator: React.FC<TypingIndicatorProps> = ({ className = '' }) => {
  return (
    <div className={`flex items-center space-x-1 ${className}`}>
      <span className="text-gray-600">AI正在思考</span>
      <div className="flex space-x-1">
        <div className="w-2 h-2 bg-blue-500 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
        <div className="w-2 h-2 bg-blue-500 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
        <div className="w-2 h-2 bg-blue-500 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
      </div>
    </div>
  );
};

interface StreamingCursorProps {
  className?: string;
}

export const StreamingCursor: React.FC<StreamingCursorProps> = ({ className = '' }) => {
  return (
    <span className={`inline-block w-0.5 h-5 bg-blue-600 animate-pulse ml-1 ${className}`} />
  );
};

interface AnalysisStatusProps {
  status: 'idle' | 'analyzing' | 'streaming' | 'completed' | 'error';
  message?: string;
  className?: string;
}

export const AnalysisStatus: React.FC<AnalysisStatusProps> = ({ 
  status, 
  message,
  className = '',
}) => {
  const getStatusIcon = () => {
    switch (status) {
      case 'analyzing':
        return <LoadingSpinner size="small" />;
      case 'streaming':
        return <TypingIndicator />;
      case 'completed':
        return <span className="text-green-500">✅</span>;
      case 'error':
        return <span className="text-red-500">❌</span>;
      default:
        return <span className="text-gray-400">⏸️</span>;
    }
  };

  const getStatusText = () => {
    if (message) return message;
    
    switch (status) {
      case 'analyzing':
        return '正在分析中...';
      case 'streaming':
        return '实时生成中...';
      case 'completed':
        return '分析完成';
      case 'error':
        return '分析失败';
      default:
        return '等待开始';
    }
  };

  return (
    <div className={`flex items-center space-x-2 ${className}`}>
      {getStatusIcon()}
      <span className="text-sm text-gray-600">{getStatusText()}</span>
    </div>
  );
};

interface PulseLoaderProps {
  className?: string;
}

export const PulseLoader: React.FC<PulseLoaderProps> = ({ className = '' }) => {
  return (
    <div className={`flex justify-center items-center ${className}`}>
      <div className="relative">
        <div className="w-12 h-12 bg-blue-200 rounded-full animate-ping" />
        <div className="absolute top-0 left-0 w-12 h-12 bg-blue-600 rounded-full animate-pulse" />
      </div>
    </div>
  );
};

interface SkeletonLoaderProps {
  lines?: number;
  className?: string;
}

export const SkeletonLoader: React.FC<SkeletonLoaderProps> = ({ 
  lines = 3, 
  className = '',
}) => {
  return (
    <div className={`animate-pulse ${className}`}>
      {Array.from({ length: lines }).map((_, index) => (
        <div key={index} className="mb-3">
          <div className="h-4 bg-gray-200 rounded w-full mb-2" />
          {index === 0 && <div className="h-4 bg-gray-200 rounded w-3/4" />}
          {index === 1 && <div className="h-4 bg-gray-200 rounded w-1/2" />}
        </div>
      ))}
    </div>
  );
};

export default {
  LoadingSpinner,
  ProgressBar,
  TypingIndicator,
  StreamingCursor,
  AnalysisStatus,
  PulseLoader,
  SkeletonLoader,
};
