import React from 'react';

interface ProgressIndicatorProps {
  progress: number; // 0-100
  size?: 'sm' | 'md' | 'lg';
  type?: 'circular' | 'linear';
  color?: 'primary' | 'secondary' | 'success' | 'warning' | 'error';
  showPercentage?: boolean;
  text?: string;
  className?: string;
}

const ProgressIndicator: React.FC<ProgressIndicatorProps> = ({
  progress,
  size = 'md',
  type = 'linear',
  color = 'primary',
  showPercentage = false,
  text,
  className = '',
}) => {
  const sizeClasses = {
    sm: 'progress-sm',
    md: 'progress-md',
    lg: 'progress-lg',
  };

  const colorClasses = {
    primary: 'progress-primary',
    secondary: 'progress-secondary',
    success: 'progress-success',
    warning: 'progress-warning',
    error: 'progress-error',
  };

  const renderCircularProgress = () => {
    const sizeMap = {
      sm: 40,
      md: 60,
      lg: 80,
    };

    const radius = sizeMap[size];
    const strokeWidth = size === 'sm' ? 3 : size === 'md' ? 4 : 5;
    const normalizedRadius = radius - strokeWidth * 2;
    const circumference = normalizedRadius * 2 * Math.PI;
    const strokeDashoffset = circumference - (progress / 100) * circumference;

    return (
      <div className={`progress-circular ${sizeClasses[size]} ${className}`}>
        <svg
          height={radius * 2}
          width={radius * 2}
          className="progress-svg"
        >
          <circle
            stroke="currentColor"
            fill="transparent"
            strokeWidth={strokeWidth}
            strokeDasharray={circumference + ' ' + circumference}
            style={{ strokeDashoffset }}
            r={normalizedRadius}
            cx={radius}
            cy={radius}
            className={`progress-circle ${colorClasses[color]}`}
          />
        </svg>
        <div className="progress-text">
          {showPercentage && (
            <span className="progress-percentage">{Math.round(progress)}%</span>
          )}
          {text && <span className="progress-label">{text}</span>}
        </div>
      </div>
    );
  };

  const renderLinearProgress = () => {
    return (
      <div className={`progress-linear ${sizeClasses[size]} ${className}`}>
        <div className="progress-track">
          <div
            className={`progress-bar ${colorClasses[color]}`}
            style={{ width: `${Math.min(100, Math.max(0, progress))}%` }}
          />
        </div>
        {(showPercentage || text) && (
          <div className="progress-info">
            {showPercentage && (
              <span className="progress-percentage">{Math.round(progress)}%</span>
            )}
            {text && <span className="progress-label">{text}</span>}
          </div>
        )}
      </div>
    );
  };

  return type === 'circular' ? renderCircularProgress() : renderLinearProgress();
};

export default ProgressIndicator;
