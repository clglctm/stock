/**
 * DQN API服务
 * ===========
 * 提供DQN交易策略相关的API调用方法
 */

import {
  TrainingRequest,
  TrainingRequestWithAutoConfig,
  TrainingResponse,
  TrainingStatus,
  TrainingConfigRequest,
  TrainingConfigResponse,
  PredictionRequest,
  PredictionResponse,
  PredictionHistoryResponse,
  BacktestRequest,
  BacktestResponse,
  ModelListResponse,
  CleanupResponse,
  ApiResponse,
} from '../types/dqn';

const API_BASE_URL = 'http://127.0.0.1:8000/api/v1/dqn';

/**
 * DQN服务类
 */
class DQNService {
  private baseURL: string;

  constructor(baseURL: string = API_BASE_URL) {
    this.baseURL = baseURL;
  }

  /**
   * 自动创建配置并启动训练
   */
  async startTrainingWithAutoConfig(
    request: TrainingRequestWithAutoConfig,
    clientId?: string
  ): Promise<ApiResponse<TrainingResponse>> {
    try {
      const url = new URL(`${this.baseURL}/training/start-with-auto-config`);
      if (clientId) {
        url.searchParams.append('client_id', clientId);
      }

      console.log('发送DQN训练请求:', { url: url.toString(), request, clientId });

      let response: Response;
      // 创建超时控制器
      const controller = new AbortController();
      const timeoutId = setTimeout(() => {
        controller.abort();
      }, 30000); // 30秒超时

      try {
        // 尝试多次请求，处理浏览器网络进程崩溃问题
        let lastError: Error | null = null;
        const maxRetries = 3;
        
        for (let attempt = 0; attempt < maxRetries; attempt++) {
          try {
            if (attempt > 0) {
              // 重试前等待一段时间
              await new Promise(resolve => setTimeout(resolve, 1000 * attempt));
              console.log(`DQN训练请求重试 ${attempt}/${maxRetries - 1}`);
            }
            
            response = await fetch(url.toString(), {
              method: 'POST',
              headers: {
                'Content-Type': 'application/json',
              },
              body: JSON.stringify(request),
              signal: controller.signal,
            });
            
            // 清除超时定时器
            clearTimeout(timeoutId);
            lastError = null;
            break; // 成功，退出重试循环
          } catch (retryError) {
            lastError = retryError instanceof Error ? retryError : new Error(String(retryError));
            console.warn(`DQN训练请求尝试 ${attempt + 1} 失败:`, lastError.message);
            
            // 如果是最后一次尝试，抛出错误
            if (attempt === maxRetries - 1) {
              throw lastError;
            }
          }
        }
        
        if (lastError) {
          throw lastError;
        }
      } catch (fetchError) {
        // 清除超时定时器（如果还在运行）
        clearTimeout(timeoutId);
        
        // 网络错误（连接失败、超时等）
        console.error('DQN训练请求网络错误:', fetchError);
        const errorMessage = fetchError instanceof Error 
          ? fetchError.message 
          : '网络请求失败';
        
        // 检查是否是连接失败或浏览器网络进程崩溃
        if (errorMessage.includes('Load failed') || 
            errorMessage.includes('Failed to fetch') ||
            errorMessage.includes('NetworkError') ||
            errorMessage.includes('network error') ||
            errorMessage.includes('Network process crashed') ||
            errorMessage.includes('WebKit遇到内部错误')) {
          return {
            success: false,
            error: '网络请求失败，可能是浏览器问题。请尝试：\n1. 刷新页面后重试\n2. 检查后端服务是否运行（http://127.0.0.1:8000/api/v1/health）\n3. 清除浏览器缓存\n4. 使用其他浏览器测试',
          };
        }
        
        // 超时错误或取消错误
        if (errorMessage.includes('timeout') || 
            errorMessage.includes('aborted') ||
            (fetchError instanceof Error && fetchError.name === 'AbortError')) {
          return {
            success: false,
            error: '请求超时，后端服务可能响应缓慢或无法访问，请稍后重试',
          };
        }
        
        return {
          success: false,
          error: `网络请求失败: ${errorMessage}`,
        };
      }

      console.log('DQN训练请求响应状态:', response.status, response.statusText);

      if (!response.ok) {
        let errorMessage: string | undefined;
        try {
          const errorData = await response.json();
          console.error('DQN训练请求错误响应:', errorData);
          
          const detail = (errorData as { detail?: unknown })?.detail;
          if (typeof detail === 'string') {
            errorMessage = detail;
          } else if (Array.isArray(detail) && detail.length > 0) {
            const firstDetail = detail[0] as { msg?: string; detail?: string };
            errorMessage = firstDetail?.msg || firstDetail?.detail;
          }
          if (!errorMessage && typeof (errorData as { message?: unknown })?.message === 'string') {
            errorMessage = (errorData as { message: string }).message;
          }
        } catch (parseError) {
          console.error('解析错误响应失败:', parseError);
        }
        
        const finalErrorMessage = errorMessage || `请求失败 (${response.status}: ${response.statusText})`;
        console.error('DQN训练请求失败:', finalErrorMessage);
        return {
          success: false,
          error: finalErrorMessage,
        };
      }

      const data: TrainingResponse = await response.json();
      console.log('DQN训练请求成功:', data);
      return {
        success: true,
        data,
      };
    } catch (error) {
      console.error('启动训练异常:', error);
      let errorMessage = '启动训练失败';
      
      if (error instanceof Error) {
        errorMessage = error.message;
        
        // 网络错误特殊处理
        if (error.message.includes('Load failed') ||
            error.message.includes('Failed to fetch') || 
            error.message.includes('NetworkError') ||
            error.message.includes('network error') ||
            error.message.includes('Network process crashed')) {
          errorMessage = '无法连接到后端服务，请检查：\n1. 后端服务是否正在运行（http://127.0.0.1:8000）\n2. 网络连接是否正常\n3. 防火墙设置是否正确';
        } else if (error.message.includes('timeout') || error.message.includes('aborted')) {
          errorMessage = '请求超时，后端服务可能响应缓慢或无法访问，请稍后重试';
        } else if (error.name === 'AbortError') {
          errorMessage = '请求被取消或超时，请稍后重试';
        }
      } else if (typeof error === 'string') {
        errorMessage = error;
      }
      
      return {
        success: false,
        error: errorMessage,
      };
    }
  }

  /**
   * 启动训练
   */
  async startTraining(request: TrainingRequest): Promise<ApiResponse<TrainingResponse>> {
    try {
      const response = await fetch(`${this.baseURL}/training/start`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(request),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        let errorMessage: string | undefined;
        const detail = (errorData as { detail?: unknown })?.detail;
        if (typeof detail === 'string') {
          errorMessage = detail;
        } else if (Array.isArray(detail) && detail.length > 0) {
          const firstDetail = detail[0] as { msg?: string; detail?: string };
          errorMessage = firstDetail?.msg || firstDetail?.detail;
        }
        if (!errorMessage && typeof (errorData as { message?: unknown })?.message === 'string') {
          errorMessage = (errorData as { message: string }).message;
        }
        throw new Error(errorMessage || `HTTP error! status: ${response.status}`);
      }

      const data: TrainingResponse = await response.json();
      return {
        success: true,
        data,
      };
    } catch (error) {
      console.error('启动训练失败:', error);
      return {
        success: false,
        error: error instanceof Error ? error.message : '启动训练失败',
      };
    }
  }

  /**
   * 查询训练状态
   */
  async getTrainingStatus(trainingId: number): Promise<ApiResponse<TrainingStatus>> {
    try {
      const response = await fetch(`${this.baseURL}/training/status/${trainingId}`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        let errorMessage: string | undefined;
        
        const detail = (errorData as { detail?: unknown })?.detail;
        if (typeof detail === 'string') {
          errorMessage = detail;
        } else if (Array.isArray(detail) && detail.length > 0) {
          const firstDetail = detail[0] as { msg?: string; detail?: string };
          errorMessage = firstDetail?.msg || firstDetail?.detail;
        }
        if (!errorMessage && typeof (errorData as { message?: unknown })?.message === 'string') {
          errorMessage = (errorData as { message: string }).message;
        }
        
        const finalErrorMessage = errorMessage || `HTTP error! status: ${response.status}`;
        console.error('查询训练状态失败:', {
          status: response.status,
          statusText: response.statusText,
          error: finalErrorMessage,
          errorData
        });
        
        return {
          success: false,
          error: finalErrorMessage,
        };
      }

      const data: TrainingStatus = await response.json();
      
      // 验证返回数据的完整性
      if (!data || typeof data.status !== 'string') {
        console.error('训练状态响应数据格式错误:', data);
        return {
          success: false,
          error: '训练状态响应数据格式错误',
        };
      }
      
      return {
        success: true,
        data,
      };
    } catch (error) {
      console.error('查询训练状态异常:', error);
      const errorMessage = error instanceof Error 
        ? error.message 
        : '查询训练状态失败';
      
      return {
        success: false,
        error: errorMessage,
      };
    }
  }

  /**
   * 创建训练配置
   */
  async createTrainingConfig(request: TrainingConfigRequest): Promise<ApiResponse<TrainingConfigResponse>> {
    try {
      const response = await fetch(`${this.baseURL}/training/config`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(request),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || errorData.message || `HTTP error! status: ${response.status}`);
      }

      const data: TrainingConfigResponse = await response.json();
      return {
        success: true,
        data,
      };
    } catch (error) {
      console.error('创建训练配置失败:', error);
      return {
        success: false,
        error: error instanceof Error ? error.message : '创建训练配置失败',
      };
    }
  }

  /**
   * 预测交易动作
   */
  async predictAction(request: PredictionRequest): Promise<ApiResponse<PredictionResponse>> {
    try {
      const response = await fetch(`${this.baseURL}/prediction/predict`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(request),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || errorData.message || `HTTP error! status: ${response.status}`);
      }

      const data: PredictionResponse = await response.json();
      return {
        success: true,
        data,
      };
    } catch (error) {
      console.error('预测失败:', error);
      return {
        success: false,
        error: error instanceof Error ? error.message : '预测失败',
      };
    }
  }

  /**
   * 获取最新预测结果
   */
  async getLatestPrediction(stockCode: string): Promise<ApiResponse<PredictionResponse>> {
    try {
      const response = await fetch(`${this.baseURL}/prediction/latest/${stockCode}`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        // 404表示没有数据，这是正常情况，不抛出错误
        if (response.status === 404) {
          return {
            success: false,
            error: '没有找到预测结果',
          };
        }
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || errorData.message || `HTTP error! status: ${response.status}`);
      }

      const data: PredictionResponse = await response.json();
      return {
        success: true,
        data,
      };
    } catch (error) {
      console.error('获取最新预测结果失败:', error);
      return {
        success: false,
        error: error instanceof Error ? error.message : '获取最新预测结果失败',
      };
    }
  }

  /**
   * 获取预测历史
   */
  async getPredictionHistory(
    stockCode: string,
    startDate?: string,
    endDate?: string,
    limit: number = 100
  ): Promise<ApiResponse<PredictionHistoryResponse>> {
    try {
      const params = new URLSearchParams();
      if (startDate) params.append('start_date', startDate);
      if (endDate) params.append('end_date', endDate);
      params.append('limit', limit.toString());

      const response = await fetch(
        `${this.baseURL}/prediction/history/${stockCode}?${params.toString()}`,
        {
          method: 'GET',
          headers: {
            'Content-Type': 'application/json',
          },
        }
      );

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || errorData.message || `HTTP error! status: ${response.status}`);
      }

      const data: PredictionHistoryResponse = await response.json();
      return {
        success: true,
        data,
      };
    } catch (error) {
      console.error('获取预测历史失败:', error);
      return {
        success: false,
        error: error instanceof Error ? error.message : '获取预测历史失败',
      };
    }
  }

  /**
   * 清除所有数据
   */
  async clearAllData(stockCode: string): Promise<ApiResponse<CleanupResponse>> {
    try {
      const response = await fetch(`${this.baseURL}/cleanup/clear-all/${stockCode}`, {
        method: 'DELETE',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || errorData.message || `HTTP error! status: ${response.status}`);
      }

      const data: CleanupResponse = await response.json();
      return {
        success: true,
        data,
      };
    } catch (error) {
      console.error('清除数据失败:', error);
      return {
        success: false,
        error: error instanceof Error ? error.message : '清除数据失败',
      };
    }
  }

  /**
   * 执行回测
   */
  async runBacktest(request: BacktestRequest): Promise<ApiResponse<BacktestResponse>> {
    try {
      const response = await fetch(`${this.baseURL}/evaluation/backtest`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(request),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || errorData.message || `HTTP error! status: ${response.status}`);
      }

      const data: BacktestResponse = await response.json();
      return {
        success: true,
        data,
      };
    } catch (error) {
      console.error('回测失败:', error);
      return {
        success: false,
        error: error instanceof Error ? error.message : '回测失败',
      };
    }
  }

  /**
   * 获取模型列表
   */
  async listModels(stockCode: string): Promise<ApiResponse<ModelListResponse>> {
    try {
      const response = await fetch(`${this.baseURL}/evaluation/models/${stockCode}`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || errorData.message || `HTTP error! status: ${response.status}`);
      }

      const data: ModelListResponse = await response.json();
      return {
        success: true,
        data,
      };
    } catch (error) {
      console.error('获取模型列表失败:', error);
      return {
        success: false,
        error: error instanceof Error ? error.message : '获取模型列表失败',
      };
    }
  }
}

// 导出单例
const dqnService = new DQNService();
export default dqnService;

