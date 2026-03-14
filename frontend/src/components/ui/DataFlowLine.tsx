import React, { useRef, useEffect, useState } from 'react';
import './DataFlowLine.css';

interface DataFlowLineProps {
  width?: number | string;
  height?: number;
  strokeColor?: string;
  strokeWidth?: number;
  particleCount?: number;
  particleColor?: string;
  animationDuration?: number;
  className?: string;
}

export const DataFlowLine: React.FC<DataFlowLineProps> = ({
  width = '100%',
  height = 2,
  strokeColor = 'rgba(114, 46, 209, 0.3)',
  strokeWidth = 2,
  particleCount = 5,
  particleColor = '#722ED1',
  animationDuration = 2000,
  className = '',
}) => {
  const [particles, setParticles] = useState<number[]>([]);

  useEffect(() => {
    // Create particles with random start delays
    const newParticles = Array.from({ length: particleCount }, (_, i) =>
      (i / particleCount) * animationDuration
    );
    setParticles(newParticles);
  }, [particleCount, animationDuration]);

  return (
    <div className={`data-flow-line ${className}`} style={{ width, height: typeof height === 'number' ? `${height}px` : height }}>
      <svg width="100%" height="100%" preserveAspectRatio="none">
        {/* Base line */}
        <line
          x1="0"
          y1={height / 2}
          x2="100%"
          y2={height / 2}
          stroke={strokeColor}
          strokeWidth={strokeWidth}
          strokeDasharray="4,4"
        />

        {/* Animated particles */}
        {particles.map((delay, i) => (
          <circle
            key={i}
            r={3}
            fill={particleColor}
            filter="url(#glow)"
          >
            <animateMotion
              dur={`${animationDuration}ms`}
              repeatCount="indefinite"
              begin={`${delay}ms`}
              path="M 0,0 L 10000,0"
            />
          </circle>
        ))}

        {/* Glow filter definition */}
        <defs>
          <filter id="glow">
            <feGaussianBlur stdDeviation="2" result="coloredBlur" />
            <feMerge>
              <feMergeNode in="coloredBlur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
        </filter>
      </defs>
      </svg>
    </div>
  );
};
