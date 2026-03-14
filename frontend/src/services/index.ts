// API基础服务
import { httpClient, ApiError, withRetry } from './api';

// 股票服务
import { stockService, StockService } from './stockService';

// 分析服务
import { analysisService, AnalysisService } from './analysisService';
export type { ApiResponse } from './api';
export type {
  Stock,
  StockDetail,
  HistoryData,
  SearchResult,
  SearchParams,
  HistoryParams,
} from './stockService';
export type {
  IndicatorResult,
  TechnicalAnalysisRequest,
  TechnicalAnalysisResponse,
  BatchOperation,
  BatchOperationResult,
  BatchAnalysisResponse,
  AIAnalysisRequest,
  AIAnalysisResponse,
} from './analysisService';

// 服务健康检查
export const checkApiHealth = async (): Promise<{
  api: boolean;
  stocks: boolean;
  timestamp: string;
}> => {
  const timestamp = new Date().toISOString();
  
  try {
    // 检查基础API健康状态
    const apiResponse = await httpClient.get('/health');
    const apiHealthy = apiResponse.status === 200;
    
    // 检查股票服务健康状态
    const stocksResponse = await stockService.healthCheck();
    const stocksHealthy = stocksResponse.status === 'healthy';
    
    return {
      api: apiHealthy,
      stocks: stocksHealthy,
      timestamp,
    };
  } catch (error) {
    console.error('Health check failed:', error);
    return {
      api: false,
      stocks: false,
      timestamp,
    };
  }
};

// 导出所有服务实例
export const apiServices = {
  stock: stockService,
  analysis: analysisService,
  healthCheck: checkApiHealth,
};