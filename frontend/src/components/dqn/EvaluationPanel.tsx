/**
 * 评估面板组件
 * ============
 * DQN模型回测评估功能面板
 */

import React, { useState, useEffect, useCallback } from 'react';
import dqnService from '../../services/dqnService';
import StockSearchInput from '../StockSearchInput';
import ModelList from './ModelList';
import BacktestChart from './BacktestChart';
import { BacktestResponse, ModelVersion } from '../../types/dqn';

interface EvaluationPanelProps {
  stockCode: string;
  onStockCodeChange: (code: string) => void;
}

const EvaluationPanel: React.FC<EvaluationPanelProps> = ({ stockCode, onStockCodeChange }) => {
  const [availableModels, setAvailableModels] = useState<ModelVersion[]>([]);
  const [selectedModelVersion, setSelectedModelVersion] = useState<string>('');
  const [backtestStartDate, setBacktestStartDate] = useState<string>('');
  const [backtestEndDate, setBacktestEndDate] = useState<string>('');
  const [backtestResult, setBacktestResult] = useState<BacktestResponse | null>(null);
  const [isRunningBacktest, setIsRunningBacktest] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // 加载模型列表
  useEffect(() => {
    if (stockCode && stockCode.length === 6) {
      loadModelList();
    }
  }, [stockCode]);

  // 设置默认日期范围（最近3个月）
  useEffect(() => {
    const endDate = new Date();
    const startDate = new Date();
    startDate.setMonth(startDate.getMonth() - 3);

    setBacktestEndDate(endDate.toISOString().split('T')[0]);
    setBacktestStartDate(startDate.toISOString().split('T')[0]);
  }, []);

  const loadModelList = useCallback(async () => {
    try {
      const response = await dqnService.listModels(stockCode);
      if (response.success && response.data) {
        const completedModels = response.data.models.filter(m => m.status === 'completed');
        setAvailableModels(completedModels);
        if (completedModels.length > 0 && !selectedModelVersion) {
          setSelectedModelVersion(completedModels[0].version);
        }
      }
    } catch (err) {
      console.error('加载模型列表失败:', err);
    }
  }, [stockCode, selectedModelVersion]);

  // 执行回测
  const handleRunBacktest = useCallback(async () => {
    if (!stockCode || stockCode.length !== 6) {
      setError('请输入有效的股票代码（6位数字）');
      return;
    }

    if (!selectedModelVersion) {
      setError('请选择模型版本');
      return;
    }

    if (!backtestStartDate || !backtestEndDate) {
      setError('请选择回测日期范围');
      return;
    }

    setIsRunningBacktest(true);
    setError(null);
    setBacktestResult(null);

    try {
      const response = await dqnService.runBacktest({
        stock_code: stockCode,
        model_version: selectedModelVersion,
        start_date: backtestStartDate,
        end_date: backtestEndDate,
      });

      if (response.success && response.data) {
        setBacktestResult(response.data);
      } else {
        setError(typeof response.error === 'string' ? (response.error || '回测失败') : (response.error?.message || '回测失败'));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : '回测失败');
    } finally {
      setIsRunningBacktest(false);
    }
  }, [stockCode, selectedModelVersion, backtestStartDate, backtestEndDate]);

  const formatPercent = (value: number): string => {
    return `${(value * 100).toFixed(2)}%`;
  };

  return (
    <div className="evaluation-panel">
      {/* 模型列表 */}
      <div className="panel-section">
        <h2>📦 可用模型</h2>
        {stockCode && stockCode.length === 6 ? (
          <ModelList
            models={availableModels}
            selectedVersion={selectedModelVersion}
            onSelectVersion={setSelectedModelVersion}
          />
        ) : (
          <div style={{ padding: '20px', textAlign: 'center', color: '#b0bec5' }}>
            请输入股票代码查看可用模型
          </div>
        )}
      </div>

      {/* 回测配置 */}
      <div className="panel-section">
        <h2>📈 回测评估</h2>

        {error && (
          <div className="error-message">{error}</div>
        )}

        <div className="form-group">
          <label>股票代码</label>
          <StockSearchInput
            value={stockCode}
            onChange={onStockCodeChange}
            placeholder="输入6位股票代码"
            maxLength={6}
            allowTextInput={true}
          />
        </div>

        <div className="form-group">
          <label>模型版本</label>
          <select
            value={selectedModelVersion}
            onChange={(e) => setSelectedModelVersion(e.target.value)}
            disabled={availableModels.length === 0}
          >
            <option value="">请选择模型版本</option>
            {availableModels.map((model) => (
              <option key={model.id} value={model.version}>
                {model.version} {model.total_return ? `(${formatPercent(model.total_return)})` : ''}
              </option>
            ))}
          </select>
        </div>

        <div className="form-row">
          <div className="form-group" style={{ flex: 1 }}>
            <label>开始日期</label>
            <input
              type="date"
              value={backtestStartDate}
              onChange={(e) => setBacktestStartDate(e.target.value)}
            />
          </div>
          <div className="form-group" style={{ flex: 1 }}>
            <label>结束日期</label>
            <input
              type="date"
              value={backtestEndDate}
              onChange={(e) => setBacktestEndDate(e.target.value)}
            />
          </div>
        </div>

        <div className="form-row">
          <button
            className="btn btn-primary"
            onClick={handleRunBacktest}
            disabled={
              isRunningBacktest ||
              !stockCode ||
              stockCode.length !== 6 ||
              !selectedModelVersion ||
              !backtestStartDate ||
              !backtestEndDate
            }
          >
            {isRunningBacktest ? (
              <>
                <span className="loading-spinner" style={{ marginRight: '8px' }} />
                回测中...
              </>
            ) : (
              '执行回测'
            )}
          </button>
        </div>

        {/* 回测结果 */}
        {backtestResult && (
          <div style={{ marginTop: '32px' }}>
            <h2>回测结果</h2>

            {/* 指标卡片 */}
            <div className="metrics-grid">
              <div className="metric-card">
                <div className="metric-label">总收益率</div>
                <div className={`metric-value ${backtestResult.metrics.total_return >= 0 ? 'positive' : 'negative'}`}>
                  {formatPercent(backtestResult.metrics.total_return)}
                </div>
              </div>
              <div className="metric-card">
                <div className="metric-label">夏普比率</div>
                <div className="metric-value">
                  {backtestResult.metrics.sharpe_ratio.toFixed(4)}
                </div>
              </div>
              <div className="metric-card">
                <div className="metric-label">最大回撤</div>
                <div className="metric-value negative">
                  {formatPercent(backtestResult.metrics.max_drawdown)}
                </div>
              </div>
              <div className="metric-card">
                <div className="metric-label">最终资产</div>
                <div className="metric-value">
                  ¥{backtestResult.final_balance.toFixed(2)}
                </div>
              </div>
              <div className="metric-card">
                <div className="metric-label">总交易次数</div>
                <div className="metric-value">
                  {backtestResult.metrics.total_trades}
                </div>
              </div>
              <div className="metric-card">
                <div className="metric-label">买入次数</div>
                <div className="metric-value">
                  {backtestResult.metrics.buy_count}
                </div>
              </div>
              <div className="metric-card">
                <div className="metric-label">卖出次数</div>
                <div className="metric-value">
                  {backtestResult.metrics.sell_count}
                </div>
              </div>
              <div className="metric-card">
                <div className="metric-label">平均奖励</div>
                <div className="metric-value">
                  {backtestResult.metrics.avg_reward.toFixed(4)}
                </div>
              </div>
            </div>

            {/* 资产曲线图 */}
            <BacktestChart data={backtestResult.history} />

            {/* 指标说明 */}
            <div style={{
              marginTop: '32px',
              padding: '24px',
              backgroundColor: 'rgba(79, 195, 247, 0.05)',
              borderRadius: '8px',
              border: '1px solid rgba(79, 195, 247, 0.2)'
            }}>
              <h3 style={{ 
                marginBottom: '20px', 
                color: '#4fc3f7',
                fontSize: '18px',
                fontWeight: '600'
              }}>
                📊 指标说明
              </h3>
              
              <div style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))',
                gap: '20px'
              }}>
                {/* 总收益率 */}
                <div style={{
                  padding: '16px',
                  backgroundColor: 'rgba(10, 22, 40, 0.6)',
                  borderRadius: '6px',
                  border: '1px solid rgba(79, 195, 247, 0.1)'
                }}>
                  <div style={{ 
                    color: '#4fc3f7', 
                    fontWeight: '600', 
                    marginBottom: '8px',
                    fontSize: '14px'
                  }}>
                    总收益率
                  </div>
                  <div style={{ 
                    color: '#b0bec5', 
                    fontSize: '12px',
                    lineHeight: '1.6'
                  }}>
                    表示整个回测期间的累计收益率，计算公式为：(最终资产 - 初始资金) / 初始资金。
                    <br />
                    <strong style={{ color: '#fff' }}>影响：</strong>
                    正值越高表示策略盈利能力越强，负值表示亏损。但需要注意，过高的收益率可能伴随高风险。
                  </div>
                </div>

                {/* 夏普比率 */}
                <div style={{
                  padding: '16px',
                  backgroundColor: 'rgba(10, 22, 40, 0.6)',
                  borderRadius: '6px',
                  border: '1px solid rgba(79, 195, 247, 0.1)'
                }}>
                  <div style={{ 
                    color: '#4fc3f7', 
                    fontWeight: '600', 
                    marginBottom: '8px',
                    fontSize: '14px'
                  }}>
                    夏普比率
                  </div>
                  <div style={{ 
                    color: '#b0bec5', 
                    fontSize: '12px',
                    lineHeight: '1.6'
                  }}>
                    衡量策略的风险调整后收益，计算公式为：超额收益 / 收益标准差。
                    <br />
                    <strong style={{ color: '#fff' }}>影响：</strong>
                    通常 &gt;1 表示较好，&gt;2 表示优秀，&gt;3 表示卓越。越高说明在相同风险下获得更高收益，是评估策略质量的重要指标。
                  </div>
                </div>

                {/* 最大回撤 */}
                <div style={{
                  padding: '16px',
                  backgroundColor: 'rgba(10, 22, 40, 0.6)',
                  borderRadius: '6px',
                  border: '1px solid rgba(79, 195, 247, 0.1)'
                }}>
                  <div style={{ 
                    color: '#4fc3f7', 
                    fontWeight: '600', 
                    marginBottom: '8px',
                    fontSize: '14px'
                  }}>
                    最大回撤
                  </div>
                  <div style={{ 
                    color: '#b0bec5', 
                    fontSize: '12px',
                    lineHeight: '1.6'
                  }}>
                    表示从资产峰值到谷值的最大跌幅，反映策略的最大风险。
                    <br />
                    <strong style={{ color: '#fff' }}>影响：</strong>
                    绝对值越小越好，通常控制在 -20% 以内较为安全。回撤过大说明策略风险控制能力不足，可能导致资金大幅亏损。
                  </div>
                </div>

                {/* 最终资产 */}
                <div style={{
                  padding: '16px',
                  backgroundColor: 'rgba(10, 22, 40, 0.6)',
                  borderRadius: '6px',
                  border: '1px solid rgba(79, 195, 247, 0.1)'
                }}>
                  <div style={{ 
                    color: '#4fc3f7', 
                    fontWeight: '600', 
                    marginBottom: '8px',
                    fontSize: '14px'
                  }}>
                    最终资产
                  </div>
                  <div style={{ 
                    color: '#b0bec5', 
                    fontSize: '12px',
                    lineHeight: '1.6'
                  }}>
                    回测结束时的总资产价值，包括现金和持有的股票市值。
                    <br />
                    <strong style={{ color: '#fff' }}>影响：</strong>
                    与初始资金对比可以直观看出策略的盈利情况。结合总收益率可以全面评估策略表现。
                  </div>
                </div>

                {/* 总交易次数 */}
                <div style={{
                  padding: '16px',
                  backgroundColor: 'rgba(10, 22, 40, 0.6)',
                  borderRadius: '6px',
                  border: '1px solid rgba(79, 195, 247, 0.1)'
                }}>
                  <div style={{ 
                    color: '#4fc3f7', 
                    fontWeight: '600', 
                    marginBottom: '8px',
                    fontSize: '14px'
                  }}>
                    总交易次数
                  </div>
                  <div style={{ 
                    color: '#b0bec5', 
                    fontSize: '12px',
                    lineHeight: '1.6'
                  }}>
                    回测期间执行的买入和卖出操作的总次数。
                    <br />
                    <strong style={{ color: '#fff' }}>影响：</strong>
                    交易次数过多可能产生过多手续费，影响实际收益；过少可能错过机会。需要结合市场波动和策略特点来评估。
                  </div>
                </div>

                {/* 买入次数 */}
                <div style={{
                  padding: '16px',
                  backgroundColor: 'rgba(10, 22, 40, 0.6)',
                  borderRadius: '6px',
                  border: '1px solid rgba(79, 195, 247, 0.1)'
                }}>
                  <div style={{ 
                    color: '#4fc3f7', 
                    fontWeight: '600', 
                    marginBottom: '8px',
                    fontSize: '14px'
                  }}>
                    买入次数
                  </div>
                  <div style={{ 
                    color: '#b0bec5', 
                    fontSize: '12px',
                    lineHeight: '1.6'
                  }}>
                    模型在回测期间执行买入操作的次数。
                    <br />
                    <strong style={{ color: '#fff' }}>影响：</strong>
                    反映策略的主动性和仓位管理策略。买入次数与卖出次数应该保持合理比例，避免频繁交易。
                  </div>
                </div>

                {/* 卖出次数 */}
                <div style={{
                  padding: '16px',
                  backgroundColor: 'rgba(10, 22, 40, 0.6)',
                  borderRadius: '6px',
                  border: '1px solid rgba(79, 195, 247, 0.1)'
                }}>
                  <div style={{ 
                    color: '#4fc3f7', 
                    fontWeight: '600', 
                    marginBottom: '8px',
                    fontSize: '14px'
                  }}>
                    卖出次数
                  </div>
                  <div style={{ 
                    color: '#b0bec5', 
                    fontSize: '12px',
                    lineHeight: '1.6'
                  }}>
                    模型在回测期间执行卖出操作的次数。
                    <br />
                    <strong style={{ color: '#fff' }}>影响：</strong>
                    反映策略的止盈止损能力和风险控制。卖出次数过多可能说明策略过于保守，过少可能说明持仓时间过长。
                  </div>
                </div>

                {/* 平均奖励 */}
                <div style={{
                  padding: '16px',
                  backgroundColor: 'rgba(10, 22, 40, 0.6)',
                  borderRadius: '6px',
                  border: '1px solid rgba(79, 195, 247, 0.1)'
                }}>
                  <div style={{ 
                    color: '#4fc3f7', 
                    fontWeight: '600', 
                    marginBottom: '8px',
                    fontSize: '14px'
                  }}>
                    平均奖励
                  </div>
                  <div style={{ 
                    color: '#b0bec5', 
                    fontSize: '12px',
                    lineHeight: '1.6'
                  }}>
                    模型在每一步决策后获得的平均奖励值，反映单次决策的平均收益贡献。
                    <br />
                    <strong style={{ color: '#fff' }}>影响：</strong>
                    正值表示策略整体方向正确，负值表示需要优化。这个指标直接影响模型的训练效果和策略质量。
                  </div>
                </div>
              </div>

              {/* 综合评估提示 */}
              <div style={{
                marginTop: '24px',
                padding: '16px',
                backgroundColor: 'rgba(79, 195, 247, 0.1)',
                borderRadius: '6px',
                borderLeft: '4px solid #4fc3f7'
              }}>
                <div style={{ 
                  color: '#4fc3f7', 
                  fontWeight: '600', 
                  marginBottom: '8px',
                  fontSize: '14px'
                }}>
                  💡 综合评估建议
                </div>
                <div style={{ 
                  color: '#b0bec5', 
                  fontSize: '12px',
                  lineHeight: '1.8'
                }}>
                  回测结果基于历史数据模拟，不代表未来表现。建议综合考虑多个指标：
                  <ul style={{ marginTop: '8px', paddingLeft: '20px', lineHeight: '2' }}>
                    <li><strong>收益性：</strong>关注总收益率和最终资产，但需结合风险评估</li>
                    <li><strong>风险性：</strong>重点关注夏普比率和最大回撤，确保风险可控</li>
                    <li><strong>稳定性：</strong>观察交易次数和买卖比例，评估策略的稳定性</li>
                    <li><strong>实用性：</strong>考虑实际交易成本（手续费、滑点等）对收益的影响</li>
                  </ul>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default EvaluationPanel;

