import React from 'react';

const SortFormulaSection: React.FC = () => {
  return (
    <div className="sort-formula-section">
      <h4 className="formula-title">计算公式说明</h4>
      <div className="formula-grid">
        <div className="formula-item">
          <div className="formula-item-title">ROC (有形资本回报率)</div>
          <div className="formula-item-text">
            净利润 / (固定资产 + 应收账款 + 其他应收款 + 预付账款 + 存货 - 流动负债) × 100%
            <br />
            <strong>意义：</strong>衡量企业使用有形资本创造利润的效率，数值越高表示资本利用效率越好。
          </div>
        </div>
        
        <div className="formula-item">
          <div className="formula-item-title">ROE (企业收益率)</div>
          <div className="formula-item-text">
            净利润 / (股票总市值 + 短期借款 + 一年内到期非流动负债 + 应付票据 + 长期借款 + 应付债券 - 货币资金 - 交易性金融资产) × 100%
            <br />
            <strong>意义：</strong>衡量企业为股东创造价值的能力，数值越高表示股东回报越好。
          </div>
        </div>
        
        <div className="formula-item">
          <div className="formula-item-title">神奇得分</div>
          <div className="formula-item-text">
            ROC排名序号 + ROE排名序号
            <br />
            <strong>意义：</strong>综合两个指标的综合排名，数值越小排名越靠前，表示该股票在ROC和ROE两个维度都有良好表现。
          </div>
        </div>
      </div>
      
      <div className="formula-note">
        <p>
          <strong>投资提示：</strong>神奇排序结合了企业的盈利能力和资本效率，是价值投资的重要参考指标。
          建议关注排名靠前的股票，但投资前请结合其他财务指标和市场情况进行综合分析。
        </p>
      </div>
    </div>
  );
};

export default SortFormulaSection;
