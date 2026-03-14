/**
 * 股票搜索输入组件
 * ================
 * 提供股票代码和名称的模糊搜索功能
 * 
 * 功能特性：
 * - 支持输入股票代码或名称
 * - 实时显示搜索结果下拉列表
 * - 点击选择或按Enter选择第一条
 * - 键盘导航支持
 */

import React, { useState, useEffect, useRef, useCallback } from 'react';
import { stockService } from '../services/stockService';
import '../styles/StockSearchInput.css';

interface StockOption {
  code: string;
  name: string;
  market: string;
  industry?: string;
}

interface StockSearchInputProps {
  value: string;
  onChange: (code: string) => void;
  placeholder?: string;
  className?: string;
  maxLength?: number;
  allowTextInput?: boolean;
}

const StockSearchInput: React.FC<StockSearchInputProps> = ({
  value,
  onChange,
  placeholder = '输入股票代码或名称',
  className = '',
  maxLength,
  allowTextInput = true,
}) => {
  const [searchValue, setSearchValue] = useState(value);
  const [searchResults, setSearchResults] = useState<StockOption[]>([]);
  const [isOpen, setIsOpen] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [highlightedIndex, setHighlightedIndex] = useState(-1);
  const searchTimeoutRef = useRef<NodeJS.Timeout>();
  const wrapperRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  // 同步外部 value 变化
  useEffect(() => {
    setSearchValue(value);
  }, [value]);

  // 点击外部关闭下拉
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (wrapperRef.current && !wrapperRef.current.contains(event.target as Node)) {
        setIsOpen(false);
        setHighlightedIndex(-1);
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
  const handleSearch = useCallback(async (query: string) => {
    if (!query || query.trim().length < 1) {
      setSearchResults([]);
      setIsOpen(false);
      return;
    }

    setIsLoading(true);
    try {
      const result = await stockService.searchStocks({ q: query.trim(), limit: 20 });
      setSearchResults(result.stocks);
      setIsOpen(result.stocks.length > 0);
      setHighlightedIndex(-1);
    } catch (error) {
      console.error('搜索股票失败:', error);
      setSearchResults([]);
      setIsOpen(false);
    } finally {
      setIsLoading(false);
    }
  }, []);

  // 处理输入变化
  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const newValue = e.target.value;
    
    // 如果不允许文本输入，只允许数字
    if (!allowTextInput) {
      const numericValue = newValue.replace(/\D/g, '');
      if (maxLength) {
        const limitedValue = numericValue.slice(0, maxLength);
        setSearchValue(limitedValue);
        onChange(limitedValue);
      } else {
        setSearchValue(numericValue);
        onChange(numericValue);
      }
    } else {
      if (maxLength && newValue.length > maxLength) {
        return;
      }
      setSearchValue(newValue);
      onChange(newValue);
    }

    setIsOpen(true);

    // 清除之前的定时器
    if (searchTimeoutRef.current) {
      clearTimeout(searchTimeoutRef.current);
    }

    // 防抖搜索 - 使用实际输入值进行搜索（允许文本输入时搜索文本，不允许时搜索数字）
    const searchQuery = allowTextInput ? newValue : (newValue.replace(/\D/g, ''));
    searchTimeoutRef.current = setTimeout(() => {
      handleSearch(searchQuery);
    }, 300);
  };

  // 选择股票
  const handleSelectStock = (stock: StockOption) => {
    setSearchValue(stock.code);
    onChange(stock.code);
    setIsOpen(false);
    setHighlightedIndex(-1);
    setSearchResults([]);
  };

  // 处理键盘事件
  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter') {
      e.preventDefault();
      
      // 如果有高亮的选项，选择它
      if (highlightedIndex >= 0 && highlightedIndex < searchResults.length) {
        handleSelectStock(searchResults[highlightedIndex]);
        return;
      }

      // 如果有搜索结果，选择第一条
      if (searchResults.length > 0) {
        handleSelectStock(searchResults[0]);
        return;
      }

      // 如果没有搜索结果，但输入是6位数字，直接使用
      if (searchValue.length === 6 && /^\d{6}$/.test(searchValue)) {
        setIsOpen(false);
        return;
      }
    }

    if (e.key === 'ArrowDown') {
      e.preventDefault();
      if (isOpen && searchResults.length > 0) {
        setHighlightedIndex((prev) => 
          prev < searchResults.length - 1 ? prev + 1 : prev
        );
      }
    }

    if (e.key === 'ArrowUp') {
      e.preventDefault();
      if (isOpen && searchResults.length > 0) {
        setHighlightedIndex((prev) => (prev > 0 ? prev - 1 : -1));
      }
    }

    if (e.key === 'Escape') {
      setIsOpen(false);
      setHighlightedIndex(-1);
    }
  };

  // 清空输入
  const handleClear = () => {
    setSearchValue('');
    onChange('');
    setSearchResults([]);
    setIsOpen(false);
    setHighlightedIndex(-1);
    inputRef.current?.focus();
  };

  return (
    <div className="stock-search-input-wrapper" ref={wrapperRef}>
      <div className="stock-search-input-container">
        <input
          ref={inputRef}
          type="text"
          className={`stock-search-input ${className}`}
          placeholder={placeholder}
          value={searchValue}
          onChange={handleInputChange}
          onKeyDown={handleKeyDown}
          onFocus={() => {
            if (searchResults.length > 0) {
              setIsOpen(true);
            }
          }}
          maxLength={maxLength}
        />
        {searchValue && (
          <button
            className="stock-search-clear-btn"
            onClick={handleClear}
            type="button"
            title="清空"
          >
            ✕
          </button>
        )}
      </div>

      {isOpen && (searchResults.length > 0 || isLoading) && (
        <div className="stock-search-dropdown">
          {isLoading ? (
            <div className="stock-search-dropdown-item">搜索中...</div>
          ) : searchResults.length === 0 ? (
            <div className="stock-search-dropdown-item">未找到匹配的股票</div>
          ) : (
            searchResults.map((stock, index) => (
              <div
                key={`${stock.code}-${index}`}
                className={`stock-search-dropdown-item ${
                  index === highlightedIndex ? 'highlighted' : ''
                }`}
                onClick={() => handleSelectStock(stock)}
                onMouseEnter={() => setHighlightedIndex(index)}
              >
                <span className="stock-search-code">{stock.code}</span>
                <span className="stock-search-name">{stock.name}</span>
                {stock.market && (
                  <span className="stock-search-market">{stock.market}</span>
                )}
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
};

export default StockSearchInput;

