import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Title,
  Tooltip,
  Legend,
  ArcElement,
  RadialLinearScale,
  Filler,
} from 'chart.js';

// 注册 Chart.js 组件
ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Title,
  Tooltip,
  Legend,
  ArcElement,
  RadialLinearScale,
  Filler
);

// 主题配置
export const chartTheme = {
  light: {
    backgroundColor: 'rgba(255, 255, 255, 0.05)',
    borderColor: 'rgba(255, 255, 255, 0.1)',
    textColor: 'rgba(255, 255, 255, 0.9)',
    gridColor: 'rgba(255, 255, 255, 0.1)',
    tooltipBackground: 'rgba(0, 0, 0, 0.8)',
    tooltipBorder: 'rgba(255, 255, 255, 0.2)',
  },
  dark: {
    backgroundColor: 'rgba(255, 255, 255, 0.05)',
    borderColor: 'rgba(255, 255, 255, 0.1)',
    textColor: 'rgba(255, 255, 255, 0.9)',
    gridColor: 'rgba(255, 255, 255, 0.1)',
    tooltipBackground: 'rgba(0, 0, 0, 0.9)',
    tooltipBorder: 'rgba(255, 255, 255, 0.2)',
  }
};

// 默认图表选项（用于各图表组件）
export const defaultChartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: {
      display: true,
      position: 'top' as const,
      labels: {
        color: 'rgba(255, 255, 255, 0.9)',
        font: {
          size: 12,
          family: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif'
        },
        usePointStyle: true,
        padding: 20,
      }
    },
    tooltip: {
      backgroundColor: 'rgba(0, 0, 0, 0.8)',
      titleColor: 'rgba(255, 255, 255, 0.9)',
      bodyColor: 'rgba(255, 255, 255, 0.8)',
      borderColor: 'rgba(255, 255, 255, 0.2)',
      borderWidth: 1,
      cornerRadius: 8,
      displayColors: true,
      intersect: false,
      mode: 'index' as const,
    }
  },
  scales: {
    x: {
      grid: {
        color: 'rgba(255, 255, 255, 0.1)',
        drawBorder: false,
      },
      ticks: {
        color: 'rgba(255, 255, 255, 0.7)',
        font: {
          size: 11,
          family: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif'
        }
      }
    },
    y: {
      grid: {
        color: 'rgba(255, 255, 255, 0.1)',
        drawBorder: false,
      },
      ticks: {
        color: 'rgba(255, 255, 255, 0.7)',
        font: {
          size: 11,
          family: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif'
        }
      }
    }
  }
};

// 默认图表配置（用于 ChartConfig 类型）
export const defaultChartConfig = {
  responsive: false,
  maintainAspectRatio: false,
  plugins: {
    legend: {
      position: 'top' as const,
      labels: {
        color: 'rgba(255, 255, 255, 0.9)',
        font: {
          size: 12,
          family: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif'
        },
        padding: 20,
        usePointStyle: true,
      }
    },
    tooltip: {
      backgroundColor: 'rgba(0, 0, 0, 0.8)',
      titleColor: 'rgba(255, 255, 255, 0.9)',
      bodyColor: 'rgba(255, 255, 255, 0.8)',
      borderColor: 'rgba(255, 255, 255, 0.2)',
      borderWidth: 1,
      cornerRadius: 8,
      displayColors: true,
      intersect: false,
      mode: 'index' as const,
    }
  },
  scales: {
    x: {
      grid: {
        color: 'rgba(255, 255, 255, 0.1)',
        drawBorder: false,
      },
      ticks: {
        color: 'rgba(255, 255, 255, 0.7)',
        font: {
          size: 11,
          family: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif'
        }
      }
    },
    y: {
      grid: {
        color: 'rgba(255, 255, 255, 0.1)',
        drawBorder: false,
      },
      ticks: {
        color: 'rgba(255, 255, 255, 0.7)',
        font: {
          size: 11,
          family: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif'
        }
      }
    }
  },
  elements: {
    point: {
      radius: 4,
      hoverRadius: 6,
      borderWidth: 2,
    },
    line: {
      tension: 0.1,
      borderWidth: 2,
    },
    bar: {
      borderRadius: 4,
      borderSkipped: false,
    }
  },
  interaction: {
    intersect: false,
    mode: 'index' as const,
  },
  animation: {
    duration: 1000,
    easing: 'easeInOutQuart' as const,
  }
};

// 颜色调色板
export const chartColors = {
  primary: [
    '#3b82f6', // blue
    '#10b981', // emerald
    '#f59e0b', // amber
    '#ef4444', // red
    '#8b5cf6', // violet
    '#06b6d4', // cyan
    '#84cc16', // lime
    '#f97316', // orange
  ],
  financial: {
    positive: '#10b981', // green
    negative: '#ef4444', // red
    neutral: '#6b7280', // gray
    warning: '#f59e0b', // amber
  },
  candlestick: {
    up: '#FF1744',     // 红色表示上涨（中国股市传统）
    down: '#00C853',   // 绿色表示下跌（中国股市传统）
    upAlpha: 'rgba(255, 23, 68, 0.3)',   // 上涨透明度
    downAlpha: 'rgba(0, 200, 83, 0.3)',  // 下跌透明度
    volumeUp: 'rgba(255, 23, 68, 0.6)',   // 成交量上涨透明度
    volumeDown: 'rgba(0, 200, 83, 0.6)',  // 成交量下跌透明度
  },
  risk: {
    low: '#10b981', // green
    medium: '#f59e0b', // amber
    high: '#ef4444', // red
  },
  sectors: [
    '#3b82f6', // Technology
    '#10b981', // Healthcare
    '#f59e0b', // Financial
    '#ef4444', // Energy
    '#8b5cf6', // Consumer
    '#06b6d4', // Industrial
    '#84cc16', // Materials
    '#f97316', // Utilities
  ]
};

// 获取颜色函数
export const getColor = (index: number, palette: string[] = chartColors.primary): string => {
  // 确保 palette 不为空，如果为空则使用默认调色板
  const safePalette = palette.length > 0 ? palette : chartColors.primary;
  const colorIndex = index % safePalette.length;
  const selectedColor = safePalette[colorIndex];

  // 如果选中的颜色存在则返回，否则返回默认的第一个颜色
  return selectedColor ?? safePalette[0] ?? '#3b82f6';
};

// 渐变背景生成器
export const createGradient = (ctx: CanvasRenderingContext2D, color: string, opacity: number = 0.1) => {
  const gradient = ctx.createLinearGradient(0, 0, 0, 400);
  gradient.addColorStop(0, `${color}${Math.floor(opacity * 255).toString(16).padStart(2, '0')}`);
  gradient.addColorStop(1, `${color}00`);
  return gradient;
};

// 动画配置
export const chartAnimations = {
  fadeIn: {
    opacity: {
      from: 0,
      to: 1,
      duration: 1000,
      easing: 'easeInOutQuart',
    }
  },
  slideUp: {
    y: {
      from: 50,
      to: 0,
      duration: 800,
      easing: 'easeOutQuart',
    }
  },
  scaleIn: {
    scale: {
      from: 0.8,
      to: 1,
      duration: 600,
      easing: 'easeOutBack',
    }
  }
};

// 响应式断点
export const chartBreakpoints = {
  mobile: 480,
  tablet: 768,
  desktop: 1024,
  large: 1200,
};

// 获取响应式配置
export const getResponsiveConfig = (width: number) => {
  if (width < chartBreakpoints.mobile) {
    return {
      fontSize: 10,
      pointRadius: 3,
      borderWidth: 1,
      legendPadding: 10,
    };
  } else if (width < chartBreakpoints.tablet) {
    return {
      fontSize: 11,
      pointRadius: 4,
      borderWidth: 2,
      legendPadding: 15,
    };
  } else {
    return {
      fontSize: 12,
      pointRadius: 4,
      borderWidth: 2,
      legendPadding: 20,
    };
  }
};

export default ChartJS;
