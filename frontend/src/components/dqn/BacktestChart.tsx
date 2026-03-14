/**
 * 回测图表组件
 * ============
 * 使用Recharts展示回测资产变化曲线
 */

import React from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import { BacktestHistoryItem } from '../../types/dqn';

interface BacktestChartProps {
  data: BacktestHistoryItem[];
}

const BacktestChart: React.FC<BacktestChartProps> = ({ data }) => {
  if (!data || data.length === 0) {
    return (
      <div style={{ padding: '40px', textAlign: 'center', color: '#b0bec5' }}>
        暂无回测数据
      </div>
    );
  }

  // 准备图表数据
  const chartData = data.map((item, index) => ({
    step: item.step,
    date: item.date || `步骤 ${item.step}`,
    total_asset: item.total_asset,
    cash: item.cash,
    return_pct: item.return_pct * 100,
  }));

  return (
    <div style={{ width: '100%', height: '400px', marginTop: '20px' }}>
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={chartData} margin={{ top: 5, right: 50, left: 20, bottom: 5 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(255, 255, 255, 0.1)" />
          <XAxis
            dataKey="step"
            stroke="#b0bec5"
            style={{ fontSize: '12px' }}
          />
          {/* 左侧Y轴：总资产 */}
          <YAxis
            yAxisId="left"
            stroke="#42a5f5"
            style={{ fontSize: '12px' }}
            tickFormatter={(value) => `${(value / 1000).toFixed(0)}k`}
          />
          {/* 右侧Y轴：收益率 */}
          <YAxis
            yAxisId="right"
            orientation="right"
            stroke="#52c41a"
            style={{ fontSize: '12px' }}
            tickFormatter={(value) => `${value.toFixed(1)}%`}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: 'rgba(10, 22, 40, 0.95)',
              border: '1px solid rgba(79, 195, 247, 0.3)',
              borderRadius: '8px',
              color: '#ffffff',
            }}
            formatter={(value: any, name: string) => {
              if (name === 'total_asset' || name === 'cash') {
                return [`¥${value.toFixed(2)}`, name === 'total_asset' ? '总资产' : '现金'];
              }
              if (name === 'return_pct') {
                return [`${value.toFixed(2)}%`, '收益率'];
              }
              return [value, name];
            }}
          />
          <Legend
            wrapperStyle={{ color: '#b0bec5' }}
            iconType="line"
          />
          <Line
            yAxisId="left"
            type="monotone"
            dataKey="total_asset"
            stroke="#42a5f5"
            strokeWidth={2}
            dot={false}
            name="总资产"
          />
          <Line
            yAxisId="right"
            type="monotone"
            dataKey="return_pct"
            stroke="#52c41a"
            strokeWidth={2}
            dot={false}
            name="收益率"
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
};

export default BacktestChart;

