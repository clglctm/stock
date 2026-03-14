import React from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { X } from 'lucide-react';

interface StockDataDialogProps {
  isOpen: boolean;
  onClose: () => void;
  stockCode: string;
  stockName: string;
  data: any;
  loading: boolean;
}

const StockDataDialog: React.FC<StockDataDialogProps> = ({
  isOpen,
  onClose,
  stockCode,
  stockName,
  data,
  loading,
}) => {
  if (!isOpen) return null;

  return (
    <AnimatePresence>
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4"
        onClick={onClose}
      >
        <motion.div
          initial={{ scale: 0.9, opacity: 0 }}
          animate={{ scale: 1, opacity: 1 }}
          exit={{ scale: 0.9, opacity: 0 }}
          className="bg-white/10 backdrop-blur-md border border-white/20 rounded-lg max-w-4xl w-full max-h-[80vh] overflow-hidden"
          onClick={(e) => e.stopPropagation()}
        >
          {/* 头部 */}
          <div className="flex items-center justify-between p-6 border-b border-white/20">
            <div>
              <h2 className="text-xl font-semibold text-white">
                {stockName} ({stockCode})
              </h2>
              <p className="text-white/70 text-sm">股票详细信息</p>
            </div>
            <button
              onClick={onClose}
              className="text-white/70 hover:text-white transition-colors"
            >
              <X className="w-6 h-6" />
            </button>
          </div>

          {/* 内容 */}
          <div className="p-6 overflow-y-auto max-h-[60vh]">
            {loading ? (
              <div className="flex items-center justify-center py-8">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-white" />
                <span className="ml-3 text-white/70">加载中...</span>
              </div>
            ) : data ? (
              <div className="space-y-6">
                {/* 基本信息 */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="bg-white/10 rounded-lg p-4">
                    <h3 className="text-lg font-semibold text-white mb-3">基本信息</h3>
                    <div className="space-y-2 text-sm">
                      <div className="flex justify-between">
                        <span className="text-white/70">股票代码:</span>
                        <span className="text-white">{stockCode}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-white/70">股票名称:</span>
                        <span className="text-white">{stockName}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-white/70">当前价格:</span>
                        <span className="text-white">¥{data.price?.toFixed(2) || '--'}</span>
                      </div>
                    </div>
                  </div>
                  
                  <div className="bg-white/10 rounded-lg p-4">
                    <h3 className="text-lg font-semibold text-white mb-3">交易信息</h3>
                    <div className="space-y-2 text-sm">
                      <div className="flex justify-between">
                        <span className="text-white/70">开盘价:</span>
                        <span className="text-white">¥{data.open?.toFixed(2) || '--'}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-white/70">最高价:</span>
                        <span className="text-white">¥{data.high?.toFixed(2) || '--'}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-white/70">最低价:</span>
                        <span className="text-white">¥{data.low?.toFixed(2) || '--'}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-white/70">成交量:</span>
                        <span className="text-white">{data.volume ? `${(data.volume / 10000).toFixed(1)}万手` : '--'}</span>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            ) : (
              <div className="text-center py-8">
                <p className="text-white/70">暂无数据</p>
              </div>
            )}
          </div>
        </motion.div>
      </motion.div>
    </AnimatePresence>
  );
};

export default StockDataDialog;