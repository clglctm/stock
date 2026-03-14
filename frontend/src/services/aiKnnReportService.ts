/**
 * AI KNN报告服务
 * ===============
 * 
 * 提供AI KNN分析报告的API调用服务
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-10-27
 */

import axios, { AxiosError } from 'axios';
import { 
  AIKNNReportResponse, 
  AIKNNReportCreateRequest 
} from '../types/aiKnnReport';

// API基础路径
const API_BASE_URL = '/api/v1/ai-knn-report';

/**
 * AI KNN报告服务类
 */
class AIKNNReportService {
  /**
   * 获取最新的AI KNN分析报告
   * 
   * @returns 最新报告数据
   */
  async getLatestReport(): Promise<AIKNNReportResponse> {
    try {
      const response = await axios.get<AIKNNReportResponse>(
        `${API_BASE_URL}/latest`
      );
      return response.data;
    } catch (error) {
      console.error('获取最新AI KNN报告失败:', error);
      return this.handleError(error);
    }
  }

  /**
   * 根据ID获取AI KNN分析报告
   * 
   * @param id 报告ID
   * @returns 指定报告数据
   */
  async getReportById(id: number): Promise<AIKNNReportResponse> {
    try {
      const response = await axios.get<AIKNNReportResponse>(
        `${API_BASE_URL}/${id}`
      );
      return response.data;
    } catch (error) {
      console.error(`获取AI KNN报告失败，ID: ${id}`, error);
      return this.handleError(error);
    }
  }

  /**
   * 生成新的AI KNN分析报告
   * 
   * @param request 报告创建请求
   * @returns 创建的报告数据
   */
  async generateReport(
    request: AIKNNReportCreateRequest
  ): Promise<AIKNNReportResponse> {
    try {
      const response = await axios.post<AIKNNReportResponse>(
        `${API_BASE_URL}/generate`,
        request
      );
      return response.data;
    } catch (error) {
      console.error('生成AI KNN报告失败:', error);
      return this.handleError(error);
    }
  }

  /**
   * 获取AI分析任务状态
   * 
   * 用于轮询查询AI分析进度
   * 
   * @returns AI分析任务状态
   */
  async getAIAnalysisStatus(): Promise<{
    is_running: boolean;
    progress: number;
    total_stocks: number;
    current_step: string;
    error: string | null;
    report_id: number | null;
    start_time: string | null;
    prompt: string | null;
  }> {
    try {
      const response = await axios.get(
        `${API_BASE_URL}/status`
      );
      return response.data;
    } catch (error) {
      console.error('获取AI分析状态失败:', error);
      // 返回默认状态
      return {
        is_running: false,
        progress: 0,
        total_stocks: 0,
        current_step: '',
        error: '获取状态失败',
        report_id: null,
        start_time: null,
        prompt: null
      };
    }
  }

  /**
   * 生成AI分析提示词（不调用AI）
   * 
   * @returns 提示词结果
   */
  async generatePrompt(): Promise<{
    success: boolean;
    prompt: string;
    total_stocks: number;
    message: string;
  }> {
    try {
      const response = await axios.post(
        `${API_BASE_URL}/generate-prompt`
      );
      return response.data;
    } catch (error) {
      console.error('生成提示词失败:', error);
      if (axios.isAxiosError(error)) {
        const axiosError = error as any;
        return {
          success: false,
          prompt: '',
          total_stocks: 0,
          message: axiosError.response?.data?.detail 
            || axiosError.response?.data?.message
            || axiosError.message
            || '网络请求失败'
        };
      }
      return {
        success: false,
        prompt: '',
        total_stocks: 0,
        message: '未知错误，请稍后重试'
      };
    }
  }

  /**
   * 启动AI KNN分析任务
   * 
   * @returns 任务启动结果
   */
  async startAIAnalysis(): Promise<{
    success: boolean;
    message: string;
    task_started?: boolean;
  }> {
    try {
      const response = await axios.post(
        `${API_BASE_URL}/start-analysis`
      );
      return response.data;
    } catch (error) {
      console.error('启动AI分析任务失败:', error);
      return this.handleError(error);
    }
  }

  /**
   * 统一错误处理
   * 
   * @param error 错误对象
   * @returns 错误响应
   */
  private handleError(error: unknown): AIKNNReportResponse {
    if (axios.isAxiosError(error)) {
      const axiosError = error as AxiosError<any>;
      const errorMessage = axiosError.response?.data?.detail 
        || axiosError.response?.data?.message
        || axiosError.message
        || '网络请求失败';
      
      return {
        success: false,
        data: null,
        message: errorMessage
      };
    }
    
    return {
      success: false,
      data: null,
      message: '未知错误，请稍后重试'
    };
  }
}

// 导出单例实例
const aiKnnReportService = new AIKNNReportService();
export default aiKnnReportService;

