/**
 * 股票代码输入组件
 * ================
 * 
 * 用于个股分析专家页面的股票代码输入框
 * 支持动态检索股票代码+股票名称
 */

import React from 'react';
import StockSearchSelect from '../StockSearchSelect';
import './StockCodeInput.css';

interface StockCodeInputProps {
  value: string;
  onChange: (code: string, name: string) => void;
  placeholder?: string;
}

const StockCodeInput: React.FC<StockCodeInputProps> = ({
  value,
  onChange,
  placeholder = '输入股票代码或名称',
}) => {
  const handleStockSelect = (code: string, name: string) => {
    onChange(code, name);
  };

  return (
    <div className="stock-code-input-container">
      <StockSearchSelect
        value={value}
        onChange={(code) => {
          // StockSearchSelect的onChange只返回代码，我们需要通过onMatch获取名称
        }}
        onMatch={(stock) => {
          handleStockSelect(stock.code, stock.name);
        }}
        placeholder={placeholder}
        type="code"
      />
    </div>
  );
};

export default StockCodeInput;
