/**
 * 新闻情感分析页面
 * =============
 * 提供新闻列表展示、情感趋势分析、情感分数统计功能
 *
 * 功能：
 * 1. 新闻数据获取（AkShare 真实数据）
 * 2. 情感分析展示（关键词 + LLM）
 * 3. 情感趋势图表
 *
 * 作者: 股票分析大师团队
 * 版本: v2.0
 * 更新时间: 2026-03-28
 */

import React, { useState, useEffect } from 'react';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  LineElement,
  PointElement,
  Title,
  Tooltip,
  Legend,
  Filler,
} from 'chart.js';
import { Bar, Line } from 'react-chartjs-2';
import newsSentimentService, {
  NewsSentiment,
  SentimentData,
  SentimentTrendResponse,
} from '../services/newsSentimentService';
import '../styles/NewsSentimentPage.css';

// 注册 Chart.js 组件
ChartJS.register(
  CategoryScale,
  LinearScale,
  BarElement,
  LineElement,
  PointElement,
  Title,
  Tooltip,
  Legend,
  Filler
);

interface NewsSentimentPageProps {
  onBackToMain?: () => void;
}

const NewsSentimentPage: React.FC<NewsSentimentPageProps> = ({
  onBackToMain,
}) => {
  // 状态管理
  const [news, setNews] = useState<NewsSentiment[]>([]);
  const [selectedDateRange, setSelectedDateRange] = useState('7d');
  const [sentimentTrend, setSentimentTrend] =
    useState<SentimentTrendResponse | null>(null);
  const [stockFilter, setStockFilter] = useState<string>('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [fetchingNews, setFetchingNews] = useState(false);

  // 加载新闻情感数据
  useEffect(() => {
    loadNewsSentiment();
  }, [selectedDateRange, stockFilter]);

  // 当股票筛选变化时加载趋势
  useEffect(() => {
    if (stockFilter) {
      loadSentimentTrend();
    }
  }, [stockFilter, selectedDateRange]);

  const loadNewsSentiment = async () => {
    setLoading(true);
    setError(null);

    try {
      const data: SentimentData = await newsSentimentService.fetchNews(
        selectedDateRange,
        stockFilter || undefined
      );

      if (data.success) {
        setNews(data.results || []);
      } else {
        setNews([]);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : '加载数据失败');
      setNews([]);
    } finally {
      setLoading(false);
    }
  };

  const loadSentimentTrend = async () => {
    if (!stockFilter) {
      setSentimentTrend(null);
      return;
    }

    try {
      const days = parseInt(selectedDateRange.replace(/\D/g, ''), 10) || 30;
      const data = await newsSentimentService.getSentimentTrend(
        stockFilter,
        days
      );
      setSentimentTrend(data);
    } catch (err) {
      console.error('加载趋势失败:', err);
      setSentimentTrend(null);
    }
  };

  // 抓取新闻
  const handleFetchNews = async () => {
    if (!stockFilter) {
      setError('请输入股票代码');
      return;
    }

    setFetchingNews(true);
    setError(null);

    try {
      const result = await newsSentimentService.fetchAndSaveNews(
        stockFilter,
        parseInt(selectedDateRange.replace(/\D/g, ''), 10) || 7,
        false // 默认不使用 LLM，成本较高
      );

      if (result.success) {
        // 刷新新闻列表
        await loadNewsSentiment();
        await loadSentimentTrend();
      } else {
        setError(result.error || '抓取失败');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : '抓取失败');
    } finally {
      setFetchingNews(false);
    }
  };

  // 获取情感统计
  const getSentimentStats = () => {
    if (news.length === 0) return null;

    const positiveCount = news.filter(
      n => n.sentiment_label === 'positive'
    ).length;
    const negativeCount = news.filter(
      n => n.sentiment_label === 'negative'
    ).length;
    const neutralCount = news.filter(
      n => n.sentiment_label === 'neutral'
    ).length;
    const total = news.length;

    return {
      positiveCount,
      negativeCount,
      neutralCount,
      total,
      positiveRatio: ((positiveCount / total) * 100).toFixed(1),
      negativeRatio: ((negativeCount / total) * 100).toFixed(1),
      neutralRatio: ((neutralCount / total) * 100).toFixed(1),
    };
  };

  // 获取情感标签样式
  const getSentimentClass = (sentiment: string) => {
    switch (sentiment) {
      case 'positive':
        return 'sentiment-positive';
      case 'negative':
        return 'sentiment-negative';
      case 'neutral':
        return 'sentiment-neutral';
      default:
        return '';
    }
  };

  // 获取情感标签文本
  const getSentimentLabel = (sentiment: string) => {
    switch (sentiment) {
      case 'positive':
        return '利好';
      case 'negative':
        return '利空';
      case 'neutral':
        return '中性';
      default:
        return '未知';
    }
  };

  // 获取影响程度标签
  const getImpactLabel = (level?: string) => {
    switch (level) {
      case 'high':
        return '高影响';
      case 'medium':
        return '中影响';
      case 'low':
        return '低影响';
      default:
        return null;
    }
  };

  // 获取影响程度样式
  const getImpactClass = (level?: string) => {
    switch (level) {
      case 'high':
        return 'impact-high';
      case 'medium':
        return 'impact-medium';
      case 'low':
        return 'impact-low';
      default:
        return '';
    }
  };

  // 渲染情感分布图表数据 - 中国股市配色：利好=红色，利空=绿色
  const getSentimentDistributionData = () => {
    const stats = getSentimentStats();
    if (!stats) return null;

    return {
      labels: ['利好', '利空', '中性'],
      datasets: [
        {
          label: '情感分布',
          data: [stats.positiveCount, stats.negativeCount, stats.neutralCount],
          backgroundColor: [
            'rgba(239, 68, 68, 0.8)', // 红色 - 利好
            'rgba(34, 197, 94, 0.8)', // 绿色 - 利空
            'rgba(156, 163, 175, 0.8)', // 灰色 - 中性
          ],
          borderColor: [
            'rgba(239, 68, 68, 1)',
            'rgba(34, 197, 94, 1)',
            'rgba(156, 163, 175, 1)',
          ],
          borderWidth: 2,
          borderRadius: 8,
        },
      ],
    };
  };

  // 渲染情感趋势图表数据
  const getSentimentTrendData = () => {
    if (
      !sentimentTrend ||
      !sentimentTrend.trends ||
      sentimentTrend.trends.length === 0
    )
      return null;

    return {
      labels: sentimentTrend.trends.map(item => item.date),
      datasets: [
        {
          label: '情感分数',
          data: sentimentTrend.trends.map(item => item.avg_score),
          borderColor: 'rgb(24, 144, 255)',
          backgroundColor: 'rgba(24, 144, 255, 0.1)',
          fill: true,
          tension: 0.3,
        },
      ],
    };
  };

  return (
    <div className='news-sentiment-page'>
      <div className='page-header'>
        <h1>新闻情感分析</h1>
        <button className='back-button' onClick={onBackToMain}>
          返回主菜单
        </button>
      </div>

      {/* 过滤器区 */}
      <div className='filter-section'>
        <div className='filter-group'>
          <label>时间范围:</label>
          <select
            value={selectedDateRange}
            onChange={e => setSelectedDateRange(e.target.value)}
          >
            <option value='1d'>近1天</option>
            <option value='3d'>近3天</option>
            <option value='7d'>近7天</option>
            <option value='30d'>近30天</option>
            <option value='90d'>近90天</option>
          </select>
        </div>

        <div className='filter-group'>
          <label>股票代码:</label>
          <input
            type='text'
            value={stockFilter}
            onChange={e => setStockFilter(e.target.value.toUpperCase())}
            placeholder='输入股票代码筛选 (如 000001)'
          />
        </div>

        <button
          className='fetch-button'
          onClick={handleFetchNews}
          disabled={fetchingNews || !stockFilter}
        >
          {fetchingNews ? '抓取中...' : '抓取新闻'}
        </button>
      </div>

      {/* 情感统计 */}
      <div className='sentiment-stats'>
        <h2>情感分布统计</h2>
        {getSentimentStats() && (
          <>
            <div className='stats-cards'>
              <div className='stat-card stat-positive'>
                <span className='stat-label'>利好新闻</span>
                <span className='stat-value'>
                  {getSentimentStats()?.positiveCount}
                </span>
              </div>
              <div className='stat-card stat-negative'>
                <span className='stat-label'>利空新闻</span>
                <span className='stat-value'>
                  {getSentimentStats()?.negativeCount}
                </span>
              </div>
              <div className='stat-card stat-neutral'>
                <span className='stat-label'>中性新闻</span>
                <span className='stat-value'>
                  {getSentimentStats()?.neutralCount}
                </span>
              </div>
              <div className='stat-card stat-total'>
                <span className='stat-label'>总计</span>
                <span className='stat-value'>{getSentimentStats()?.total}</span>
              </div>
            </div>

            <div className='sentiment-ratio'>
              <div className='ratio-item'>
                <div className='ratio-header'>
                  <span className='ratio-label'>利好率</span>
                  <span className='ratio-value positive'>
                    {getSentimentStats()?.positiveRatio}%
                  </span>
                </div>
                <div className='ratio-bar'>
                  <div
                    className='ratio-fill positive'
                    style={{ width: `${getSentimentStats()?.positiveRatio}%` }}
                  />
                </div>
              </div>
              <div className='ratio-item'>
                <div className='ratio-header'>
                  <span className='ratio-label'>利空率</span>
                  <span className='ratio-value negative'>
                    {getSentimentStats()?.negativeRatio}%
                  </span>
                </div>
                <div className='ratio-bar'>
                  <div
                    className='ratio-fill negative'
                    style={{ width: `${getSentimentStats()?.negativeRatio}%` }}
                  />
                </div>
              </div>
              <div className='ratio-item'>
                <div className='ratio-header'>
                  <span className='ratio-label'>中性率</span>
                  <span className='ratio-value neutral'>
                    {getSentimentStats()?.neutralRatio}%
                  </span>
                </div>
                <div className='ratio-bar'>
                  <div
                    className='ratio-fill neutral'
                    style={{ width: `${getSentimentStats()?.neutralRatio}%` }}
                  />
                </div>
              </div>
            </div>
          </>
        )}
      </div>

      {/* 图表区域 */}
      <div className='charts-section'>
        <div className='chart-container'>
          <h3>情感分布</h3>
          {getSentimentDistributionData() ? (
            <Bar
              data={getSentimentDistributionData()!}
              options={barChartOptions}
            />
          ) : (
            <div className='no-data-message'>暂无数据</div>
          )}
        </div>

        <div className='chart-container'>
          <h3>情感趋势 {stockFilter ? `(${stockFilter})` : ''}</h3>
          {getSentimentTrendData() ? (
            <Line data={getSentimentTrendData()!} options={lineChartOptions} />
          ) : (
            <div className='no-data-message'>
              {stockFilter
                ? '暂无趋势数据，请先抓取新闻'
                : '请输入股票代码查看趋势'}
            </div>
          )}
        </div>
      </div>

      {/* 新闻列表 */}
      <div className='news-list-section'>
        <h3>最新新闻列表 {stockFilter && `(${stockFilter})`}</h3>
        {loading ? (
          <div className='loading-state'>加载中...</div>
        ) : news.length === 0 ? (
          <div className='no-data-message'>
            {stockFilter
              ? '暂无新闻数据，点击"抓取新闻"获取最新资讯'
              : '请输入股票代码筛选新闻'}
          </div>
        ) : (
          <div className='news-container'>
            {news.slice(0, 30).map((newsItem, index) => (
              <div key={newsItem.id || index} className='news-item'>
                <div
                  className={`news-header ${getSentimentClass(newsItem.sentiment_label)}`}
                >
                  <span className='news-source'>{newsItem.source}</span>
                  <span className='sentiment-label'>
                    {getSentimentLabel(newsItem.sentiment_label)}
                  </span>
                  <span className='sentiment-score'>
                    分数: {newsItem.sentiment_score?.toFixed(2)}
                  </span>
                  <span className='confidence'>
                    置信度: {(newsItem.confidence * 100)?.toFixed(0)}%
                  </span>
                  {newsItem.analyzed_by === 'llm' && (
                    <span className='llm-badge'>LLM分析</span>
                  )}
                </div>
                <div className='news-title'>{newsItem.title}</div>

                {/* 新增：影响程度和关键因素展示 */}
                {newsItem.impact_level && (
                  <div className='news-impact'>
                    <span
                      className={`impact-tag ${getImpactClass(newsItem.impact_level)}`}
                    >
                      {getImpactLabel(newsItem.impact_level)}
                    </span>
                    {newsItem.impact_duration && (
                      <span className='duration-tag'>
                        {newsItem.impact_duration === 'short'
                          ? '短期影响'
                          : newsItem.impact_duration === 'medium'
                            ? '中期影响'
                            : '长期影响'}
                      </span>
                    )}
                  </div>
                )}

                {/* 关键因素展示 */}
                {newsItem.key_factors && newsItem.key_factors.length > 0 && (
                  <div className='key-factors'>
                    <span className='factors-label'>关键因素:</span>
                    {newsItem.key_factors.slice(0, 3).map((factor, i) => (
                      <span key={i} className='factor-tag'>
                        {factor}
                      </span>
                    ))}
                  </div>
                )}

                <div className='news-meta'>
                  <span className='stock-code'>
                    股票: {newsItem.stock_code} {newsItem.stock_name}
                  </span>
                  <span className='publish-time'>{newsItem.publish_time}</span>
                </div>

                <div
                  className={`news-content ${getSentimentClass(newsItem.sentiment_label)}`}
                >
                  <p>
                    {newsItem.content?.substring(0, 300)}
                    {newsItem.content && newsItem.content.length > 300
                      ? '...'
                      : ''}
                  </p>
                </div>

                {/* 分析理由 */}
                {newsItem.reasoning && (
                  <div className='reasoning'>
                    <span className='reasoning-label'>分析理由:</span>
                    <span className='reasoning-text'>{newsItem.reasoning}</span>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {error && <div className='error-message'>{error}</div>}
    </div>
  );
};

// 图表配置
const barChartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  scales: {
    y: {
      beginAtZero: true,
      ticks: {
        stepSize: 1,
      },
    },
  },
  plugins: {
    legend: {
      display: false,
    },
  },
};

const lineChartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  scales: {
    y: {
      beginAtZero: false,
      max: 1,
      min: -1,
    },
  },
  plugins: {
    legend: {
      display: false,
    },
    tooltip: {
      mode: 'index' as const,
      intersect: false,
      callbacks: {
        label: function (context: any) {
          return `分数: ${context.parsed.y.toFixed(2)}`;
        },
      },
    },
  },
};

export default NewsSentimentPage;
