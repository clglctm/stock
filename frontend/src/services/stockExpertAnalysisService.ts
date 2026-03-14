/**
 * 个股分析专家服务
 * ================
 * 
 * 提供个股分析专家页面的API调用功能
 */

const API_BASE_URL = 'http://127.0.0.1:8000/api/v1';

// 类型定义
export interface PredictionResult {
  price: number | null;
  change_percent: number | null;
  confidence?: number | null;
  error?: string | null;  // 错误信息（如果预测失败）
}

export interface PredictionsDict {
  '1d': PredictionResult;
  '2d': PredictionResult;
  '3d': PredictionResult;
}

export interface StockExpertAnalysisRequest {
  stock_code: string;
  stock_name?: string;
  force_query?: boolean;
  force_repredict?: boolean;
}

export interface StockExpertAnalysisResponse {
  stock_code: string;
  stock_name: string;
  analysis_date: string;
  current_price: number;
  current_trade_date: string | null;
  knn_predictions: PredictionsDict;
  lstm_predictions: PredictionsDict;
  is_cached: boolean;
}

export interface PredictionProgress {
  knn: {
    status: 'idle' | 'running' | 'completed' | 'error';
    progress: number; // 0-100
    message?: string;
  };
  lstm: {
    status: 'idle' | 'running' | 'completed' | 'error';
    progress: number; // 0-100
    message?: string;
  };
}

class StockExpertAnalysisService {
  /**
   * 获取或执行预测
   * 
   * @param stockCode 股票代码
   * @param stockName 股票名称（可选）
   * @returns 预测结果
   */
  async getOrPredict(
    stockCode: string,
    stockName?: string
  ): Promise<StockExpertAnalysisResponse> {
    try {
      const request: StockExpertAnalysisRequest = {
        stock_code: stockCode,
        stock_name: stockName,
      };

      const response = await fetch(`${API_BASE_URL}/stock-expert-analysis/predict`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(request),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        const errorMessage = errorData.detail || errorData.message || `HTTP error! status: ${response.status}`;
        throw new Error(errorMessage);
      }

      const data: StockExpertAnalysisResponse = await response.json();
      return data;
    } catch (error) {
      console.error('个股分析专家预测失败:', error);
      throw error;
    }
  }

  /**
   * 直接查询数据库，不判断日期
   * 
   * @param stockCode 股票代码
   * @returns 预测结果或null
   */
  async getByStockCode(
    stockCode: string
  ): Promise<StockExpertAnalysisResponse | null> {
    try {
      const request: StockExpertAnalysisRequest = {
        stock_code: stockCode,
        force_query: true,
      };

      const response = await fetch(`${API_BASE_URL}/stock-expert-analysis/predict`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(request),
      });

      if (!response.ok) {
        if (response.status === 404) {
          // 404表示未找到记录，返回null
          return null;
        }
        const errorData = await response.json().catch(() => ({}));
        const errorMessage = errorData.detail || errorData.message || `HTTP error! status: ${response.status}`;
        throw new Error(errorMessage);
      }

      const data: StockExpertAnalysisResponse = await response.json();
      return data;
    } catch (error) {
      console.error('查询预测结果失败:', error);
      throw error;
    }
  }

  /**
   * 重新预测（带进度回调）
   * 
   * @param stockCode 股票代码
   * @param stockName 股票名称（可选）
   * @param onProgress 进度回调函数
   * @returns 预测结果
   */
  async repredict(
    stockCode: string,
    stockName?: string,
    onProgress?: (progress: PredictionProgress) => void
  ): Promise<StockExpertAnalysisResponse> {
    try {
      // 初始化进度
      const progress: PredictionProgress = {
        knn: { status: 'idle', progress: 0 },
        lstm: { status: 'idle', progress: 0 },
      };

      // 更新KNN进度：开始
      progress.knn.status = 'running';
      progress.knn.progress = 0;
      progress.knn.message = '准备数据...';
      onProgress?.(progress);

      // 调用重新预测API
      const request: StockExpertAnalysisRequest = {
        stock_code: stockCode,
        stock_name: stockName,
        force_repredict: true,
      };

      const response = await fetch(`${API_BASE_URL}/stock-expert-analysis/repredict`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(request),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        const errorMessage = errorData.detail || errorData.message || `HTTP error! status: ${response.status}`;
        
        // 更新错误状态
        progress.knn.status = 'error';
        progress.knn.message = errorMessage;
        onProgress?.(progress);
        
        throw new Error(errorMessage);
      }

      // 模拟进度更新（实际应该通过WebSocket或轮询获取）
      progress.knn.progress = 50;
      progress.knn.message = '执行KNN预测...';
      onProgress?.(progress);

      await new Promise(resolve => setTimeout(resolve, 500));

      progress.knn.progress = 100;
      progress.knn.status = 'completed';
      progress.lstm.status = 'running';
      progress.lstm.progress = 50;
      progress.lstm.message = '执行LSTM-KNN预测...';
      onProgress?.(progress);

      await new Promise(resolve => setTimeout(resolve, 500));

      progress.lstm.progress = 100;
      progress.lstm.status = 'completed';
      onProgress?.(progress);

      const data: StockExpertAnalysisResponse = await response.json();
      return data;
    } catch (error) {
      console.error('重新预测失败:', error);
      throw error;
    }
  }
}

// 导出单例
export const stockExpertAnalysisService = new StockExpertAnalysisService();
export default stockExpertAnalysisService;
