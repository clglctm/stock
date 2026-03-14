/**
 * 多维价格分析页面
 * ============
 * 
 * 展示多维价格分析结果，包括：
 * - 动态支撑阻力位识别
 * - 市场周期检测
 * - 价格形态识别
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-28
 */

import React, { useMemo, useState } from 'react';
import multiDimensionalPriceAnalysisService, {
  MultiDimensionalAnalysisRequest,
  MultiDimensionalAnalysisResponse,
  PivotPointResponse,
  WaveletCycleResponse,
  PatternRecognitionResponse,
  TradingDecision
} from '../services/multiDimensionalPriceAnalysisService';
import ReactMarkdown from 'react-markdown';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  ReferenceLine,
  CartesianGrid
} from 'recharts';
import '../styles/MultiDimensionalPriceAnalysisPage.css';

interface MultiDimensionalPriceAnalysisPageProps {
  onBackToMain?: () => void;
}

const MultiDimensionalPriceAnalysisPage: React.FC<MultiDimensionalPriceAnalysisPageProps> = ({
  onBackToMain
}) => {
  // 状态管理
  const [stockCode, setStockCode] = useState<string>('');
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [analysisResult, setAnalysisResult] = useState<MultiDimensionalAnalysisResponse | null>(null);
  const [activeTab, setActiveTab] = useState<'overview' | 'pivot' | 'cycles' | 'patterns'>('overview');
  const [copyFeedback, setCopyFeedback] = useState<string>('');

  // 分析参数
  const [includePivotPoints, setIncludePivotPoints] = useState<boolean>(true);
  const [includeCycles, setIncludeCycles] = useState<boolean>(true);
  const [includePatterns, setIncludePatterns] = useState<boolean>(true);
  const [useCache, setUseCache] = useState<boolean>(true);

  const tradingDecision = analysisResult?.trading_decision || null;
  const pivotChartData = useMemo(() => {
    if (!analysisResult?.pivot_points?.levels) {
      return [];
    }
    return analysisResult.pivot_points.levels
      .slice(-30)
      .map((level) => {
        const resistance = Number(level.resistance_1);
        const pivot = Number(level.pivot_base);
        const support = Number(level.support_1);
        return {
          date: level.trade_date,
          resistance,
          pivot,
          support
        };
      })
      .filter(
        (item) =>
          Number.isFinite(item.resistance) ||
          Number.isFinite(item.pivot) ||
          Number.isFinite(item.support)
      );
  }, [analysisResult]);

  const riskLevelLabel = {
    low: '低风险',
    medium: '中风险',
    high: '高风险'
  } as const;

  const handleCopyActionScript = async () => {
    if (!tradingDecision?.action_script) {
      return;
    }
    try {
      await navigator.clipboard.writeText(tradingDecision.action_script);
      setCopyFeedback('已复制');
      setTimeout(() => setCopyFeedback(''), 2000);
    } catch (copyErr) {
      console.error(copyErr);
      setCopyFeedback('复制失败');
      setTimeout(() => setCopyFeedback(''), 2000);
    }
  };

  // 执行分析
  const handleAnalyze = async () => {
    if (!stockCode.trim()) {
      setError('请输入股票代码');
      return;
    }

    setLoading(true);
    setError(null);
    setAnalysisResult(null);

    try {
      const request: MultiDimensionalAnalysisRequest = {
        stock_code: stockCode.trim(),
        period: 'daily',
        include_pivot_points: includePivotPoints,
        include_cycles: includeCycles,
        include_patterns: includePatterns,
        use_cache: useCache
      };

      const result = await multiDimensionalPriceAnalysisService.analyzeAllDimensions(request);
      setAnalysisResult(result);
        setActiveTab('overview');
    } catch (err: any) {
      setError(err.message || '分析失败，请稍后重试');
      console.error('多维价格分析失败:', err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="multi-dimensional-price-analysis-page">
      {/* 左侧控制面板 */}
      <div className="control-panel">
        <div className="panel-header">
          <h2 className="panel-title">多维价格分析</h2>
          {onBackToMain && (
            <button className="btn-secondary btn-small" onClick={onBackToMain}>
              返回主页
            </button>
          )}
        </div>

        <div className="panel-content">
          <div className="input-group">
            <label htmlFor="stock-code">股票代码</label>
            <input
              id="stock-code"
              type="text"
              value={stockCode}
              onChange={(e) => setStockCode(e.target.value)}
              placeholder="如：000001"
              className="stock-input"
              disabled={loading}
              onKeyPress={(e) => {
                if (e.key === 'Enter' && !loading && stockCode.trim()) {
                  handleAnalyze();
                }
              }}
            />
          </div>

          <div className="options-section">
            <h3 className="section-title">分析选项</h3>
            <div className="checkbox-group">
              <label className="checkbox-label">
                <input
                  type="checkbox"
                  checked={includePivotPoints}
                  onChange={(e) => setIncludePivotPoints(e.target.checked)}
                  disabled={loading}
                />
                <span>支撑阻力位分析</span>
              </label>
              <label className="checkbox-label">
                <input
                  type="checkbox"
                  checked={includeCycles}
                  onChange={(e) => setIncludeCycles(e.target.checked)}
                  disabled={loading}
                />
                <span>周期检测</span>
              </label>
              <label className="checkbox-label">
                <input
                  type="checkbox"
                  checked={includePatterns}
                  onChange={(e) => setIncludePatterns(e.target.checked)}
                  disabled={loading}
                />
                <span>形态识别</span>
              </label>
              <label className="checkbox-label">
                <input
                  type="checkbox"
                  checked={useCache}
                  onChange={(e) => setUseCache(e.target.checked)}
                  disabled={loading}
                />
                <span>使用缓存</span>
              </label>
            </div>
          </div>

          <button
            className="btn-primary btn-analyze"
            onClick={handleAnalyze}
            disabled={loading || !stockCode.trim()}
          >
            {loading ? (
              <>
                <span className="loading-spinner"></span>
                分析中...
              </>
            ) : (
              '开始分析'
            )}
          </button>

          {/* 错误提示 */}
          {error && (
            <div className="error-message">{error}</div>
          )}
        </div>
      </div>

      {/* 右侧结果展示区域 */}
      <div className="results-panel">
        {!analysisResult ? (
          <div className="empty-state">
            <div className="empty-icon">📈</div>
            <h3>等待分析</h3>
            <p>请输入股票代码并点击"开始分析"按钮</p>
          </div>
        ) : (
          <>
            {/* 结果页头 */}
            <div className="results-header">
              <div className="results-info">
                <h2>{analysisResult.stock_code}</h2>
                <span className="info-text">
                  {analysisResult.start_date} 至 {analysisResult.end_date}
                </span>
                <span className="info-text">
                  耗时: {analysisResult.analysis_time.toFixed(2)}秒
                </span>
              </div>
            </div>

            {tradingDecision && (
              <>
                <section className="decision-dashboard">
                  <div className="decision-chart-card">
                    <div className="card-header">
                      <div>
                        <h3>买卖决策仪表盘</h3>
                        <p className="card-subtitle">结合支撑阻力与上一交易日收盘价</p>
                      </div>
                      <span className="card-badge">单位：元</span>
                    </div>
                    {pivotChartData.length > 0 ? (
                      <ResponsiveContainer width="100%" height={240}>
                        <AreaChart data={pivotChartData} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
                          <defs>
                            <linearGradient id="supportArea" x1="0" y1="0" x2="0" y2="1">
                              <stop offset="5%" stopColor="#34d399" stopOpacity={0.4} />
                              <stop offset="95%" stopColor="#34d399" stopOpacity={0.05} />
                            </linearGradient>
                            <linearGradient id="resistanceArea" x1="0" y1="0" x2="0" y2="1">
                              <stop offset="5%" stopColor="#f472b6" stopOpacity={0.45} />
                              <stop offset="95%" stopColor="#f472b6" stopOpacity={0.05} />
                            </linearGradient>
                          </defs>
                          <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.08)" />
                          <XAxis dataKey="date" stroke="rgba(255,255,255,0.4)" />
                          <YAxis stroke="rgba(255,255,255,0.4)" domain={['dataMin', 'dataMax']} />
                          <Tooltip
                            formatter={(value: any) => Number(value).toFixed(2)}
                            labelFormatter={(label) => `日期：${label}`}
                          />
                          <Area type="monotone" dataKey="support" stroke="#34d399" fillOpacity={1} fill="url(#supportArea)" name="支撑位" />
                          <Area type="monotone" dataKey="resistance" stroke="#f472b6" fillOpacity={1} fill="url(#resistanceArea)" name="阻力位" />
                          <Area type="monotone" dataKey="pivot" stroke="#60a5fa" fill="rgba(96,165,250,0.15)" name="Pivot" />
                          {tradingDecision.entry_price && (
                            <ReferenceLine y={tradingDecision.entry_price} label={{ value: '上一收盘', position: 'insideTopRight', fill: '#93c5fd' }} stroke="#93c5fd" strokeDasharray="6 4" />
                          )}
                          {tradingDecision.stop_loss_price && (
                            <ReferenceLine y={tradingDecision.stop_loss_price} label={{ value: '止损', position: 'insideBottomRight', fill: '#f87171' }} stroke="#f87171" strokeDasharray="3 3" />
                          )}
                          {tradingDecision.target_price_primary && (
                            <ReferenceLine y={tradingDecision.target_price_primary} label={{ value: '目标一', position: 'insideTopLeft', fill: '#a78bfa' }} stroke="#a78bfa" strokeDasharray="3 3" />
                          )}
                        </AreaChart>
                      </ResponsiveContainer>
                    ) : (
                      <div className="chart-empty">暂无支撑阻力序列数据，以下方卡片为准。</div>
                    )}
                  </div>
                  <div className="decision-metric-grid">
                    <div className="metric-card">
                      <p className="metric-label">买入参考</p>
                      <p className="metric-value">{tradingDecision.entry_price ? tradingDecision.entry_price.toFixed(2) : '--'}</p>
                      <span className="metric-desc">上一交易日收盘价</span>
                    </div>
                    <div className="metric-card">
                      <p className="metric-label">目标价</p>
                      <p className="metric-value">
                        {tradingDecision.target_price_primary ? tradingDecision.target_price_primary.toFixed(2) : '--'}
                        {tradingDecision.target_price_secondary ? ` / ${tradingDecision.target_price_secondary.toFixed(2)}` : ''}
                      </p>
                      <span className="metric-desc">目标一 / 目标二</span>
                    </div>
                    <div className="metric-card">
                      <p className="metric-label">止损价</p>
                      <p className="metric-value">{tradingDecision.stop_loss_price ? tradingDecision.stop_loss_price.toFixed(2) : '--'}</p>
                      <span className="metric-desc">
                        收益风险比 {tradingDecision.reward_risk_ratio ? `${tradingDecision.reward_risk_ratio}:1` : '--'}
                      </span>
                    </div>
                    <div className={`metric-card risk-${tradingDecision.risk_level}`}>
                      <p className="metric-label">风险等级</p>
                      <p className="metric-value">{riskLevelLabel[tradingDecision.risk_level]}</p>
                      <span className="metric-desc">请结合仓位管理</span>
                    </div>
                  </div>
                </section>

                <section className="decision-insights">
                  <div className="summary-card">
                    <div className="card-header">
                      <h3>决策要点</h3>
                    </div>
                    {tradingDecision.decision_summary?.length ? (
                      <ul>
                        {tradingDecision.decision_summary.map((item, index) => (
                          <li key={index}>{item}</li>
                        ))}
                      </ul>
                    ) : (
                      <p>暂无摘要</p>
                    )}
                  </div>
                  <div className="summary-card action-card">
                    <div className="card-header">
                      <h3>操作剧本</h3>
                    </div>
                    <p>{tradingDecision.action_script}</p>
                    <button className="btn-secondary copy-button" onClick={handleCopyActionScript}>
                      复制操作剧本
                    </button>
                    {copyFeedback && <span className="copy-feedback">{copyFeedback}</span>}
                  </div>
                </section>

                <section className="narrative-card">
                  <div className="card-header">
                    <h3>推理过程</h3>
                  </div>
                  <ReactMarkdown>
                    {tradingDecision.rationale_markdown || '暂无详细推理'}
                  </ReactMarkdown>
                </section>

                {tradingDecision.risk_warnings && tradingDecision.risk_warnings.length > 0 && (
                  <section className="risk-warning-card">
                    <h4>风险提示</h4>
                    <ul>
                      {tradingDecision.risk_warnings.map((warning, index) => (
                        <li key={index}>{warning}</li>
                      ))}
                    </ul>
                  </section>
                )}
              </>
            )}

            {/* 标签页切换 */}
            <div className="tabs">
              <button
                className={`tab-button ${activeTab === 'overview' ? 'active' : ''}`}
                onClick={() => setActiveTab('overview')}
              >
                概览
              </button>
              {analysisResult.pivot_points && (
                <button
                  className={`tab-button ${activeTab === 'pivot' ? 'active' : ''}`}
                  onClick={() => setActiveTab('pivot')}
                >
                  支撑阻力位
                </button>
              )}
              {analysisResult.wavelet_cycles && (
                <button
                  className={`tab-button ${activeTab === 'cycles' ? 'active' : ''}`}
                  onClick={() => setActiveTab('cycles')}
                >
                  周期检测
                </button>
              )}
              {analysisResult.patterns && (
                <button
                  className={`tab-button ${activeTab === 'patterns' ? 'active' : ''}`}
                  onClick={() => setActiveTab('patterns')}
                >
                  形态识别
                </button>
              )}
            </div>

            {/* 内容区域 */}
            <div className="tab-content">
            {activeTab === 'overview' && (
              <div className="overview-content">
                <div className="info-card">
                  <h3>分析信息</h3>
                  <p>股票代码：{analysisResult.stock_code}</p>
                  <p>数据周期：{analysisResult.period}</p>
                  <p>日期范围：{analysisResult.start_date} 至 {analysisResult.end_date}</p>
                  <p>分析耗时：{analysisResult.analysis_time.toFixed(2)} 秒</p>
                  <p>分析时间：{new Date(analysisResult.timestamp).toLocaleString()}</p>
                </div>

                {analysisResult.pivot_points && (
                  <div className="info-card">
                    <h3>支撑阻力位概览</h3>
                    {analysisResult.pivot_points.current_pivot && (
                      <div>
                        <p>当前基准点：{analysisResult.pivot_points.current_pivot.pivot_base.toFixed(2)}</p>
                        <p>阻力位1：{analysisResult.pivot_points.current_pivot.resistance_1.toFixed(2)}</p>
                        <p>阻力位2：{analysisResult.pivot_points.current_pivot.resistance_2.toFixed(2)}</p>
                        <p>支撑位1：{analysisResult.pivot_points.current_pivot.support_1.toFixed(2)}</p>
                        <p>支撑位2：{analysisResult.pivot_points.current_pivot.support_2.toFixed(2)}</p>
                        <p>市场状态：{analysisResult.pivot_points.market_regime === 'trending' ? '趋势市' : '震荡市'}</p>
                      </div>
                    )}
                  </div>
                )}

                {analysisResult.wavelet_cycles && (
                  <div className="info-card">
                    <h3>周期检测概览</h3>
                    <p>检测到周期数：{analysisResult.wavelet_cycles.cycles.length}</p>
                    {analysisResult.wavelet_cycles.dominant_cycle && (
                      <div>
                        <p>主导周期：{analysisResult.wavelet_cycles.dominant_cycle.cycle_period_days} 天</p>
                        <p>周期显著性：{(analysisResult.wavelet_cycles.dominant_cycle.cycle_significance * 100).toFixed(2)}%</p>
                        <p>周期稳定性：{(analysisResult.wavelet_cycles.dominant_cycle.cycle_stability * 100).toFixed(2)}%</p>
                      </div>
                    )}
                  </div>
                )}

                {analysisResult.patterns && (
                  <div className="info-card">
                    <h3>形态识别概览</h3>
                    <p>识别到形态数：{analysisResult.patterns.total_patterns}</p>
                    {analysisResult.patterns.patterns.length > 0 && (
                      <div>
                        <p>最新形态：{analysisResult.patterns.patterns[0].pattern_type}</p>
                        <p>置信度：{(analysisResult.patterns.patterns[0].pattern_confidence * 100).toFixed(2)}%</p>
                      </div>
                    )}
                  </div>
                )}
              </div>
            )}

            {activeTab === 'pivot' && analysisResult.pivot_points && (
              <div className="pivot-content">
                <h3>动态支撑阻力位分析</h3>
                <div className="pivot-table-container">
                  <table>
                    <thead>
                      <tr>
                        <th>日期</th>
                        <th>基准点</th>
                        <th>阻力位1</th>
                        <th>阻力位2</th>
                        <th>支撑位1</th>
                        <th>支撑位2</th>
                        <th>Alpha因子</th>
                        <th>市场状态</th>
                      </tr>
                    </thead>
                    <tbody>
                      {analysisResult.pivot_points.levels.slice(-50).map((level, index) => (
                        <tr key={index}>
                          <td>{level.trade_date}</td>
                          <td>{level.pivot_base.toFixed(2)}</td>
                          <td>{level.resistance_1.toFixed(2)}</td>
                          <td>{level.resistance_2.toFixed(2)}</td>
                          <td>{level.support_1.toFixed(2)}</td>
                          <td>{level.support_2.toFixed(2)}</td>
                          <td>{level.alpha_factor.toFixed(4)}</td>
                          <td>{level.market_regime === 'trending' ? '趋势' : '震荡'}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {activeTab === 'cycles' && analysisResult.wavelet_cycles && (
              <div className="cycles-content">
                <h3>市场周期检测</h3>
                <div className="cycles-list">
                  {analysisResult.wavelet_cycles.cycles.map((cycle, index) => (
                    <div key={index} className="cycle-card">
                      <h4>周期 {index + 1}</h4>
                      <p>周期天数：{cycle.cycle_period_days} 天</p>
                      <p>小波尺度：{cycle.cycle_scale.toFixed(2)}</p>
                      <p>周期功率：{cycle.cycle_power.toFixed(4)}</p>
                      <p>显著性：{(cycle.cycle_significance * 100).toFixed(2)}%</p>
                      <p>稳定性：{(cycle.cycle_stability * 100).toFixed(2)}%</p>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {activeTab === 'patterns' && analysisResult.patterns && (
              <div className="patterns-content">
                <h3>价格形态识别</h3>
                <div className="patterns-list">
                  {analysisResult.patterns.patterns.map((pattern, index) => (
                    <div key={index} className="pattern-card">
                      <h4>{pattern.pattern_type}</h4>
                      <p>置信度：{(pattern.pattern_confidence * 100).toFixed(2)}%</p>
                      <p>时间范围：{pattern.pattern_start_date} 至 {pattern.pattern_end_date}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
          </>
        )}
      </div>
    </div>
  );
};

export default MultiDimensionalPriceAnalysisPage;

