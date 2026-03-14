import { useRef, useCallback, useState, useEffect } from 'react';
import { Chart as ChartJS } from 'chart.js';

interface ChartInteractionsConfig {
  enableZoom?: boolean;
  enablePan?: boolean;
  enableTooltip?: boolean;
  enableAnimation?: boolean;
  animationDuration?: number;
  zoomSensitivity?: number;
  panSensitivity?: number;
}

interface ChartInteractionsReturn {
  chartRef: React.RefObject<ChartJS>;
  isAnimating: boolean;
  zoomLevel: number;
  panOffset: { x: number; y: number };
  handleZoom: (direction: 'in' | 'out' | 'reset') => void;
  handlePan: (offset: { x: number; y: number }) => void;
  handleAnimation: (type: 'fadeIn' | 'slideUp' | 'scaleIn') => void;
  exportChart: (format: 'png' | 'svg' | 'pdf') => void;
  resetChart: () => void;
}

export const useChartInteractions = (
  config: ChartInteractionsConfig = {}
): ChartInteractionsReturn => {
  const {
    enableZoom = true,
    enablePan = true,
    enableTooltip = true,
    enableAnimation = true,
    animationDuration = 1000,
    zoomSensitivity = 0.1,
    panSensitivity = 10,
  } = config;

  const chartRef = useRef<ChartJS>(null);
  const [isAnimating, setIsAnimating] = useState(false);
  const [zoomLevel, setZoomLevel] = useState(1);
  const [panOffset, setPanOffset] = useState({ x: 0, y: 0 });

  // 缩放处理
  const handleZoom = useCallback((direction: 'in' | 'out' | 'reset') => {
    if (!enableZoom || !chartRef.current) return;

    const chart = chartRef.current;
    const currentZoom = zoomLevel;

    let newZoom = currentZoom;
    switch (direction) {
      case 'in':
        newZoom = Math.min(currentZoom + zoomSensitivity, 3);
        break;
      case 'out':
        newZoom = Math.max(currentZoom - zoomSensitivity, 0.5);
        break;
      case 'reset':
        newZoom = 1;
        setPanOffset({ x: 0, y: 0 });
        break;
    }

    if (newZoom !== currentZoom) {
      setZoomLevel(newZoom);
      
      // 应用缩放变换
      if (chart.canvas) {
        const ctx = chart.canvas.getContext('2d');
        if (ctx) {
          ctx.save();
          ctx.scale(newZoom, newZoom);
          chart.update('none'); // 不带动画的更新
          ctx.restore();
        }
      }
    }
  }, [enableZoom, zoomLevel, zoomSensitivity]);

  // 平移处理
  const handlePan = useCallback((offset: { x: number; y: number }) => {
    if (!enablePan || !chartRef.current) return;

    const newOffset = {
      x: panOffset.x + offset.x * panSensitivity,
      y: panOffset.y + offset.y * panSensitivity,
    };

    setPanOffset(newOffset);

    // 应用平移变换
    const chart = chartRef.current;
    if (chart.canvas) {
      const ctx = chart.canvas.getContext('2d');
      if (ctx) {
        ctx.save();
        ctx.translate(newOffset.x, newOffset.y);
        chart.update('none');
        ctx.restore();
      }
    }
  }, [enablePan, panOffset, panSensitivity]);

  // 动画处理
  const handleAnimation = useCallback((type: 'fadeIn' | 'slideUp' | 'scaleIn') => {
    if (!enableAnimation || !chartRef.current) return;

    const chart = chartRef.current;
    setIsAnimating(true);

    // 根据动画类型设置初始状态
    const canvas = chart.canvas;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const originalData = chart.data;
    const animationSteps = 60; // 动画帧数
    let currentStep = 0;

    const animate = () => {
      if (currentStep >= animationSteps) {
        setIsAnimating(false);
        return;
      }

      const progress = currentStep / animationSteps;
      const easedProgress = 1 - Math.pow(1 - progress, 3); // ease-out cubic

      // 根据动画类型计算变换
      let transform = '';
      switch (type) {
        case 'fadeIn':
          ctx.globalAlpha = easedProgress;
          break;
        case 'slideUp':
          transform = `translateY(${(1 - easedProgress) * 50}px)`;
          break;
        case 'scaleIn':
          transform = `scale(${0.8 + easedProgress * 0.2})`;
          break;
      }

      // 应用变换并重绘
      ctx.save();
      if (transform) {
        ctx.transform(1, 0, 0, 1, 0, (1 - easedProgress) * 50);
      }
      
      chart.update('none');
      ctx.restore();

      currentStep++;
      requestAnimationFrame(animate);
    };

    animate();
  }, [enableAnimation, animationDuration]);

  // 导出图表
  const exportChart = useCallback((format: 'png' | 'svg' | 'pdf') => {
    if (!chartRef.current) return;

    const chart = chartRef.current;
    const canvas = chart.canvas;

    switch (format) {
      case 'png':
        // PNG导出
        const pngDataUrl = canvas.toDataURL('image/png', 1.0);
        const pngLink = document.createElement('a');
        pngLink.download = `chart-${Date.now()}.png`;
        pngLink.href = pngDataUrl;
        pngLink.click();
        break;

      case 'svg':
        // SVG导出（需要额外的库支持）
        break;

      case 'pdf':
        // PDF导出（需要额外的库支持）
        break;
    }
  }, []);

  // 重置图表
  const resetChart = useCallback(() => {
    setZoomLevel(1);
    setPanOffset({ x: 0, y: 0 });
    setIsAnimating(false);
    
    if (chartRef.current) {
      chartRef.current.reset();
    }
  }, []);

  // 键盘快捷键
  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (!chartRef.current) return;

      switch (event.key) {
        case '+':
        case '=':
          handleZoom('in');
          break;
        case '-':
          handleZoom('out');
          break;
        case '0':
          handleZoom('reset');
          break;
        case 'Escape':
          resetChart();
          break;
        case 'ArrowUp':
          handlePan({ x: 0, y: -1 });
          break;
        case 'ArrowDown':
          handlePan({ x: 0, y: 1 });
          break;
        case 'ArrowLeft':
          handlePan({ x: -1, y: 0 });
          break;
        case 'ArrowRight':
          handlePan({ x: 1, y: 0 });
          break;
      }
    };

    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [handleZoom, handlePan, resetChart]);

  // 鼠标滚轮缩放
  useEffect(() => {
    const handleWheel = (event: WheelEvent) => {
      if (!enableZoom || !chartRef.current) return;

      event.preventDefault();
      const direction = event.deltaY > 0 ? 'out' : 'in';
      handleZoom(direction);
    };

    const canvas = chartRef.current?.canvas;
    if (canvas) {
      canvas.addEventListener('wheel', handleWheel, { passive: false });
      return () => canvas.removeEventListener('wheel', handleWheel);
    }
    
    return undefined;
  }, [enableZoom, handleZoom]);

  return {
    chartRef,
    isAnimating,
    zoomLevel,
    panOffset,
    handleZoom,
    handlePan,
    handleAnimation,
    exportChart,
    resetChart,
  };
};

export default useChartInteractions;
