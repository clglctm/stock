/**
 * 股票搜索选择组件
 * ================
 *
 * 提供可搜索的股票代码/名称选择功能
 *
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-10-27
 */

import React, { useState, useEffect, useRef } from 'react';
import { stockService } from '../services/stockService';
import '../styles/StockSearchSelect.css';

interface StockSearchSelectProps {
  value?: string;
  onChange: (value: string) => void;
  onMatch?: (stock: { code: string; name: string }) => void;
  placeholder?: string;
  label?: string;
  type: 'code' | 'name'; // 'code': 搜索代码, 'name': 搜索名称
}

interface StockOption {
  code: string;
  name: string;
  market: string;
  industry?: string;
}

const StockSearchSelect: React.FC<StockSearchSelectProps> = ({
  value = '',
  onChange,
  onMatch,
  placeholder = '输入股票代码或名称',
  label = '',
  type,
}) => {
  const [options, setOptions] = useState<StockOption[]>([]);
  const [filteredOptions, setFilteredOptions] = useState<StockOption[]>([]);
  const [isOpen, setIsOpen] = useState(false);
  const [searchValue, setSearchValue] = useState(value);
  const [isLoading, setIsLoading] = useState(false);
  const searchTimeoutRef = useRef<NodeJS.Timeout>();
  const wrapperRef = useRef<HTMLDivElement>(null);

  // 当 value 属性变化时，同步更新 searchValue（仅在非空时）
  useEffect(() => {
    if (value) {
      setSearchValue(value);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [value]);

  // 点击外部关闭下拉框
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (
        wrapperRef.current &&
        !wrapperRef.current.contains(event.target as Node)
      ) {
        setIsOpen(false);
      }
    };

    if (isOpen) {
      document.addEventListener('mousedown', handleClickOutside);
    }

    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, [isOpen]);

  // 搜索股票
  const handleSearch = async (query: string) => {
    if (!query || query.trim().length < 1) {
      setOptions([]);
      setFilteredOptions([]);
      return;
    }

    setIsLoading(true);
    try {
      const result = await stockService.searchStocks({ q: query, limit: 10 });
      setOptions(result.stocks);
      setFilteredOptions(result.stocks);
    } catch (error) {
      console.error('搜索股票失败:', error);
      setOptions([]);
      setFilteredOptions([]);
    } finally {
      setIsLoading(false);
    }
  };

  // 防抖搜索
  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const newValue = e.target.value;
    setSearchValue(newValue);
    onChange(newValue);

    setIsOpen(true);

    // 清除之前的定时器
    if (searchTimeoutRef.current) {
      clearTimeout(searchTimeoutRef.current);
    }

    // 设置新的定时器（150ms 延迟）
    searchTimeoutRef.current = setTimeout(() => {
      handleSearch(newValue);
    }, 150);
  };

  // 选择股票
  const handleSelectStock = (stock: StockOption) => {
    const selectedValue = type === 'code' ? stock.code : stock.name;
    const matchedValue = type === 'code' ? stock.name : stock.code;

    console.log('选择股票:', { stock, type, selectedValue, matchedValue });

    // 更新输入框的值
    setSearchValue(selectedValue);

    // 如果有匹配回调，触发它（这会更新完整表单）
    if (onMatch) {
      console.log('触发 onMatch 回调:', { code: stock.code, name: stock.name });
      onMatch({
        code: stock.code,
        name: stock.name,
      });
    } else {
      // 没有匹配回调时，才调用 onChange
      onChange(selectedValue);
    }

    setIsOpen(false);
  };

  // 清除选择
  const handleClear = () => {
    setSearchValue('');
    onChange('');
    setOptions([]);
    setFilteredOptions([]);
    setIsOpen(false);
  };

  return (
    <div className='stock-search-select' ref={wrapperRef}>
      {label && <label className='select-label'>{label}</label>}
      <div className='select-container'>
        <div className='input-wrapper'>
          <input
            type='text'
            className='search-input'
            placeholder={placeholder}
            value={searchValue}
            onChange={handleInputChange}
            onFocus={() => setIsOpen(true)}
          />
          {searchValue && (
            <button
              className='clear-button'
              onClick={handleClear}
              type='button'
            >
              ✕
            </button>
          )}
        </div>

        {isOpen && (options.length > 0 || isLoading) && (
          <div className='dropdown-menu'>
            {isLoading ? (
              <div className='dropdown-item'>搜索中...</div>
            ) : options.length === 0 ? (
              <div className='dropdown-item'>未找到匹配的股票</div>
            ) : (
              options.map((stock, index) => (
                <div
                  key={index}
                  className='dropdown-item'
                  onClick={() => handleSelectStock(stock)}
                >
                  <span className='stock-code'>{stock.code}</span>
                  <span className='stock-name'>{stock.name}</span>
                  {stock.market && (
                    <span className='stock-market'>{stock.market}</span>
                  )}
                </div>
              ))
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export default StockSearchSelect;
