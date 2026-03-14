import React, { useEffect, useRef, useState } from 'react';
import './CounterAnimation.css';

interface CounterAnimationProps {
  target: number;
  duration?: number;
  decimals?: number;
  suffix?: string;
  prefix?: string;
  className?: string;
  triggerOnce?: boolean;
}

export const CounterAnimation: React.FC<CounterAnimationProps> = ({
  target,
  duration = 1500,
  decimals = 0,
  suffix = '',
  prefix = '',
  className = '',
  triggerOnce = true,
}) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const [count, setCount] = useState('0');
  const [hasStarted, setHasStarted] = useState(false);
  const startTimestampRef = useRef<number | null>(null);
  const animationFrameRef = useRef<number | null>(null);

  useEffect(() => {
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting && (!triggerOnce || !hasStarted)) {
            setHasStarted(true);
            startAnimation();
          }
        });
      },
      { threshold: 0.1 }
    );

    if (containerRef.current) {
      observer.observe(containerRef.current);
    }

    return () => {
      observer.disconnect();
      if (animationFrameRef.current) {
        cancelAnimationFrame(animationFrameRef.current);
      }
    };
  }, [triggerOnce, hasStarted, target, duration, decimals]);

  const startAnimation = () => {
    const animate = (timestamp: number) => {
      if (!startTimestampRef.current) {
        startTimestampRef.current = timestamp;
      }

      const elapsed = timestamp - startTimestampRef.current;
      const progress = Math.min(elapsed / duration, 1);

      // Easing function (ease-out cubic)
      const easeOut = 1 - Math.pow(1 - progress, 3);
      const currentCount = easeOut * target;

      if (progress < 1) {
        setCount(currentCount.toFixed(decimals));
        animationFrameRef.current = requestAnimationFrame(animate);
      } else {
        setCount(target.toFixed(decimals));
      }
    };

    startTimestampRef.current = null;
    animationFrameRef.current = requestAnimationFrame(animate);
  };

  return (
    <div ref={containerRef} className={`counter-animation ${className}`}>
      {prefix}{count}{suffix}
    </div>
  );
};
