import { useEffect, useRef, useState } from 'react';

export function useCounterAnimation(
  target: number,
  duration: number = 1500,
  decimals: number = 0
): string {
  const [count, setCount] = useState('0');
  const observerRef = useRef<IntersectionObserver | null>(null);
  const hasStartedRef = useRef(false);
  const startTimestampRef = useRef<number | null>(null);

  useEffect(() => {
    const container = document.querySelector(`[data-counter="${target}-${decimals}"]`)?.parentElement;

    if (!container) return;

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
        requestAnimationFrame(animate);
      } else {
        setCount(target.toFixed(decimals));
      }
    };

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting && !hasStartedRef.current) {
            hasStartedRef.current = true;
            startTimestampRef.current = null;
            requestAnimationFrame(animate);
          }
        });
      },
      { threshold: 0.1 }
    );

    observer.observe(container);
    observerRef.current = observer;

    return () => {
      if (observerRef.current) {
        observerRef.current.disconnect();
      }
    };
  }, [target, duration, decimals]);

  return count;
}
