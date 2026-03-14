import React from 'react';

interface SkeletonLoaderProps {
  type?: 'text' | 'card' | 'table' | 'circle' | 'rect';
  width?: string | number;
  height?: string | number;
  lines?: number;
  className?: string;
}

const SkeletonLoader: React.FC<SkeletonLoaderProps> = ({ 
  type = 'text', 
  width, 
  height, 
  lines = 1,
  className = '', 
}) => {
  const getSkeletonStyle = () => {
    const baseStyle: React.CSSProperties = {
      background: 'linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%)',
      backgroundSize: '200% 100%',
      animation: 'skeleton-loading 1.5s infinite',
    };

    if (width) baseStyle.width = typeof width === 'number' ? `${width}px` : width;
    if (height) baseStyle.height = typeof height === 'number' ? `${height}px` : height;

    return baseStyle;
  };

  const renderSkeleton = () => {
    switch (type) {
      case 'text':
        return (
          <div className="skeleton-text">
            {Array.from({ length: lines }).map((_, index) => (
              <div
                key={index}
                className="skeleton-line"
                style={{
                  ...getSkeletonStyle(),
                  height: '16px',
                  marginBottom: index < lines - 1 ? '8px' : '0',
                  width: index === lines - 1 ? '60%' : '100%',
                }}
              />
            ))}
          </div>
        );

      case 'card':
        return (
          <div className="skeleton-card" style={getSkeletonStyle()}>
            <div className="skeleton-card-header">
              <div 
                className="skeleton-circle" 
                style={{ ...getSkeletonStyle(), width: '40px', height: '40px', borderRadius: '50%' }}
              />
              <div className="skeleton-card-title">
                <div 
                  className="skeleton-line" 
                  style={{ ...getSkeletonStyle(), height: '20px', width: '80%', marginBottom: '8px' }}
                />
                <div 
                  className="skeleton-line" 
                  style={{ ...getSkeletonStyle(), height: '14px', width: '60%' }}
                />
              </div>
            </div>
            <div className="skeleton-card-content">
              {Array.from({ length: 3 }).map((_, index) => (
                <div
                  key={index}
                  className="skeleton-line"
                  style={{
                    ...getSkeletonStyle(),
                    height: '14px',
                    marginBottom: '8px',
                    width: index === 2 ? '40%' : '100%',
                  }}
                />
              ))}
            </div>
          </div>
        );

      case 'table':
        return (
          <div className="skeleton-table">
            <div className="skeleton-table-header">
              {Array.from({ length: 4 }).map((_, index) => (
                <div
                  key={index}
                  className="skeleton-table-cell"
                  style={{
                    ...getSkeletonStyle(),
                    height: '40px',
                    width: '100%',
                  }}
                />
              ))}
            </div>
            {Array.from({ length: 5 }).map((_, rowIndex) => (
              <div key={rowIndex} className="skeleton-table-row">
                {Array.from({ length: 4 }).map((_, colIndex) => (
                  <div
                    key={colIndex}
                    className="skeleton-table-cell"
                    style={{
                      ...getSkeletonStyle(),
                      height: '32px',
                      width: '100%',
                    }}
                  />
                ))}
              </div>
            ))}
          </div>
        );

      case 'circle':
        return (
          <div
            className="skeleton-circle"
            style={{
              ...getSkeletonStyle(),
              width: width || '40px',
              height: height || '40px',
              borderRadius: '50%',
            }}
          />
        );

      case 'rect':
        return (
          <div
            className="skeleton-rect"
            style={{
              ...getSkeletonStyle(),
              width: width || '100%',
              height: height || '20px',
              borderRadius: '4px',
            }}
          />
        );

      default:
        return (
          <div
            className="skeleton-default"
            style={{
              ...getSkeletonStyle(),
              width: width || '100%',
              height: height || '20px',
              borderRadius: '4px',
            }}
          />
        );
    }
  };

  return (
    <div className={`skeleton-loader ${className}`}>
      {renderSkeleton()}
    </div>
  );
};

export default SkeletonLoader;
