import React from 'react';

interface SimpleDataSourceSelectorProps {
  selectedSource: string;
  onSourceChange: (source: string) => void;
  disabled?: boolean;
  className?: string;
}

const SimpleDataSourceSelector: React.FC<SimpleDataSourceSelectorProps> = ({
  selectedSource,
  onSourceChange,
  disabled = false,
  className = '',
}) => {
  return (
    <div className={`space-y-2 ${className}`}>
      <label className="block text-sm font-medium text-white/80">
        数据源选择
      </label>
      <select
        value={selectedSource}
        onChange={(e) => onSourceChange(e.target.value)}
        disabled={disabled}
        className="w-full px-3 py-2 bg-white/20 border border-white/30 rounded-lg text-white focus:outline-none focus:border-blue-500 text-sm"
      >
        <option value="akshare" className="bg-gray-800 text-white">
          AkShare
        </option>
        <option value="alpha_vantage" className="bg-gray-800 text-white">
          Alpha Vantage
        </option>
      </select>
    </div>
  );
};

export default SimpleDataSourceSelector;