/**
 * AI KNN报告类型定义
 * ====================
 * 
 * 定义AI KNN分析报告相关的TypeScript类型
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-10-27
 */

/**
 * AI KNN报告数据结构
 */
export interface AIKNNReport {
  /** 报告ID */
  id: number;
  /** 创建时间 */
  created_at: string;
  /** AI分析报告内容（Markdown格式） */
  ai_report: string;
}

/**
 * AI KNN报告API响应结构
 */
export interface AIKNNReportResponse {
  /** 请求是否成功 */
  success: boolean;
  /** 报告数据 */
  data: AIKNNReport | null;
  /** 响应消息 */
  message: string;
}

/**
 * AI KNN报告创建请求
 */
export interface AIKNNReportCreateRequest {
  /** AI分析报告内容（Markdown格式） */
  ai_report: string;
}

/**
 * 报告加载状态
 */
export type ReportLoadingState = 'idle' | 'loading' | 'success' | 'error';

