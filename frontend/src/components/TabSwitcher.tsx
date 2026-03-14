import React from 'react';
import DataTable from './DataTable';

interface SortResult {
  sequence_number: number;
  stock_code: string;
  stock_name: string;
  value: number;
}

interface TabSwitcherProps {
  activeTab: 'magicSort' | 'roc' | 'roe';
  onTabChange: (tab: 'magicSort' | 'roc' | 'roe') => void;
  data: {
    magicSort: SortResult[];
    roc: SortResult[];
    roe: SortResult[];
  };
}

const TabSwitcher: React.FC<TabSwitcherProps> = ({ activeTab, onTabChange, data }) => {
  const tabs = [
    {
      id: 'magicSort' as const,
      label: '神奇得分',
      icon: '✨',
      description: '综合排序得分',
    },
    {
      id: 'roc' as const,
      label: 'ROC排序',
      icon: '📈',
      description: '有形资本回报率',
    },
    {
      id: 'roe' as const,
      label: 'ROE排序',
      icon: '💰',
      description: '企业收益率',
    },
  ];

  const getCurrentData = () => {
    return data[activeTab] || [];
  };

  const getValueLabel = (tab: string) => {
    switch (tab) {
      case 'magicSort': return '神奇得分';
      case 'roc': return 'ROC值';
      case 'roe': return 'ROE值';
      default: return '数值';
    }
  };

  const getValueUnit = (tab: string) => {
    switch (tab) {
      case 'magicSort': return '';
      case 'roc': return '%';
      case 'roe': return '%';
      default: return '';
    }
  };

  const formatValue = (value: number, tab: string) => {
    const unit = getValueUnit(tab);
    if (tab === 'magicSort') {
      return value.toString();
    }
    return `${value.toFixed(2)}${unit}`;
  };

  return (
    <div className="tab-switcher">
      <div className="tab-nav">
        {tabs.map((tab) => (
          <div
            key={tab.id}
            className={`tab-item ${activeTab === tab.id ? 'active' : ''}`}
            onClick={() => onTabChange(tab.id)}
          >
            <span className="tab-icon">{tab.icon}</span>
            <span className="tab-label">{tab.label}</span>
            <span className="tab-desc">{tab.description}</span>
          </div>
        ))}
      </div>

      <div className="tab-content">
        <div className="tab-header">
          <h3 className="tab-title">
            {tabs.find(tab => tab.id === activeTab)?.label} 排序结果
          </h3>
          <p className="tab-subtitle">
            {tabs.find(tab => tab.id === activeTab)?.description}
          </p>
        </div>

        <DataTable
          data={getCurrentData()}
          columns={[
            {
              key: 'sequence_number',
              label: '序号',
              render: (value) => (
                <span className="sequence-number">{value}</span>
              ),
            },
            {
              key: 'stock_code',
              label: '股票代码',
              render: (value) => (
                <span className="stock-code">{value}</span>
              ),
            },
            {
              key: 'stock_name',
              label: '股票名称',
              render: (value) => (
                <span className="stock-name">{value}</span>
              ),
            },
            {
              key: 'value',
              label: getValueLabel(activeTab),
              render: (value) => (
                <span className={`value-cell ${value > 0 ? 'value-positive' : 'value-negative'}`}>
                  {formatValue(value, activeTab)}
                </span>
              ),
            },
          ]}
        />

        {getCurrentData().length === 0 && (
          <div className="empty-state">
            <div className="empty-state-icon">📊</div>
            <div className="empty-state-text">暂无数据</div>
            <div className="empty-state-desc">
              请先执行&ldquo;读取数据&rdquo;和&ldquo;神奇排序&rdquo;操作
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default TabSwitcher;
