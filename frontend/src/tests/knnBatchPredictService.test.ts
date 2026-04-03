/**
 * KNN批量预测服务前端测试
 * ======================
 *
 * 测试前端KNN批量预测服务的相关功能：
 * - 相关预测结果获取
 * - 缓存机制
 * - 错误处理
 *
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import { describe, it, expect, beforeEach, vi, Mock } from 'vitest';
import knnBatchPredictService from '../services/knnBatchPredictService';

// Mock fetch
global.fetch = vi.fn();

describe('KNNBatchPredictService', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    knnBatchPredictService.clearCache();
  });

  describe('getRelevantPredictions', () => {
    it('应该成功获取相关预测结果', async () => {
      const mockData = [
        {
          stock_code: '600036',
          stock_name: '招商银行',
          sequence_number: 1,
          magic_score: 10,
          current_price: 35.5,
          prediction_1day: 36.2,
          prediction_2day: 37.0,
          prediction_3day: 37.8,
          change_percent_1day: 1.97,
          change_percent_2day: 4.23,
          change_percent_3day: 6.48,
          confidence_3day: 0.85,
          recommendation: '买入',
        },
      ];

      (fetch as Mock).mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData),
      });

      const result = await knnBatchPredictService.getRelevantPredictions(
        'index',
        '000016'
      );

      expect(result.success).toBe(true);
      expect(result.data).toEqual(mockData);
      expect(result.data).toHaveLength(1);
      expect(result.data[0].stock_code).toBe('600036');
    });

    it('应该处理网络错误', async () => {
      (fetch as Mock).mockRejectedValueOnce(new Error('Network error'));

      const result = await knnBatchPredictService.getRelevantPredictions(
        'index',
        '000016'
      );

      expect(result.success).toBe(false);
      expect(result.data).toEqual([]);
      expect(result.error).toBe('Network error');
    });

    it('应该处理HTTP错误', async () => {
      (fetch as Mock).mockResolvedValueOnce({
        ok: false,
        status: 404,
        statusText: 'Not Found',
      });

      const result = await knnBatchPredictService.getRelevantPredictions(
        'index',
        '000016'
      );

      expect(result.success).toBe(false);
      expect(result.data).toEqual([]);
      expect(result.error).toBe('HTTP 404: Not Found');
    });
  });

  describe('缓存机制', () => {
    it('应该使用缓存数据', async () => {
      const mockData = [
        {
          stock_code: '600036',
          stock_name: '招商银行',
          sequence_number: 1,
          magic_score: 10,
          current_price: 35.5,
          prediction_1day: 36.2,
          prediction_2day: 37.0,
          prediction_3day: 37.8,
          change_percent_1day: 1.97,
          change_percent_2day: 4.23,
          change_percent_3day: 6.48,
          confidence_3day: 0.85,
          recommendation: '买入',
        },
      ];

      (fetch as Mock).mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData),
      });

      // 第一次调用
      const result1 = await knnBatchPredictService.getRelevantPredictions(
        'index',
        '000016'
      );
      expect(result1.success).toBe(true);
      expect(fetch).toHaveBeenCalledTimes(1);

      // 第二次调用应该使用缓存
      const result2 = await knnBatchPredictService.getRelevantPredictions(
        'index',
        '000016'
      );
      expect(result2.success).toBe(true);
      expect(fetch).toHaveBeenCalledTimes(1); // 不应该再次调用fetch
    });

    it('应该清除缓存', () => {
      // 这个测试主要验证clearCache方法不会抛出异常
      expect(() => knnBatchPredictService.clearCache()).not.toThrow();
    });
  });

  describe('refreshPredictions', () => {
    it('应该成功刷新预测结果', async () => {
      const mockExecuteResult = {
        success: true,
        data: {
          success: true,
          message: '执行成功',
          data: {
            total: 10,
            success: 8,
            failed: 2,
          },
        },
      };

      const mockRelevantData = [
        {
          stock_code: '600036',
          stock_name: '招商银行',
          sequence_number: 1,
          magic_score: 10,
          current_price: 35.5,
          prediction_1day: 36.2,
          prediction_2day: 37.0,
          prediction_3day: 37.8,
          change_percent_1day: 1.97,
          change_percent_2day: 4.23,
          change_percent_3day: 6.48,
          confidence_3day: 0.85,
          recommendation: '买入',
          recommendation_color: 'red',
          status: 'success' as const,
        },
      ];

      // Mock executeBatchPrediction
      vi.spyOn(
        knnBatchPredictService,
        'executeBatchPrediction'
      ).mockResolvedValueOnce(mockExecuteResult);

      // Mock getRelevantPredictions
      vi.spyOn(
        knnBatchPredictService,
        'getRelevantPredictions'
      ).mockResolvedValueOnce({
        success: true,
        data: mockRelevantData,
      });

      const result = await knnBatchPredictService.refreshPredictions(
        'index',
        '000016'
      );

      expect(result.success).toBe(true);
      expect(result.data.executeResult).toEqual(mockExecuteResult.data);
      expect(result.data.relevantPredictions).toEqual(mockRelevantData);
    });

    it('应该处理刷新失败', async () => {
      const mockExecuteResult = {
        success: false,
        error: 'Batch prediction failed',
        data: null,
      };

      vi.spyOn(
        knnBatchPredictService,
        'executeBatchPrediction'
      ).mockResolvedValueOnce(mockExecuteResult);

      const result = await knnBatchPredictService.refreshPredictions(
        'index',
        '000016'
      );

      expect(result.success).toBe(false);
      expect(result.error).toBe('Batch prediction failed');
    });
  });

  describe('getTodayPredictions', () => {
    it('应该成功获取当日预测结果', async () => {
      const mockData = [
        {
          stock_code: '600036',
          stock_name: '招商银行',
          sequence_number: 1,
          magic_score: 10,
          current_price: 35.5,
          prediction_1day: 36.2,
          prediction_2day: 37.0,
          prediction_3day: 37.8,
          change_percent_1day: 1.97,
          change_percent_2day: 4.23,
          change_percent_3day: 6.48,
          confidence_3day: 0.85,
          recommendation: '买入',
        },
      ];

      (fetch as Mock).mockResolvedValueOnce({
        ok: true,
        text: () => Promise.resolve(JSON.stringify(mockData)),
      });

      const result = await knnBatchPredictService.getTodayPredictions();

      expect(result.success).toBe(true);
      expect(result.data).toEqual(mockData);
      expect(result.data).toHaveLength(1);
    });

    it('应该处理JSON解析错误', async () => {
      (fetch as Mock).mockResolvedValueOnce({
        ok: true,
        text: () => Promise.resolve('invalid json'),
      });

      const result = await knnBatchPredictService.getTodayPredictions();

      expect(result.success).toBe(false);
      expect(result.data).toEqual([]);
      expect(result.error).toContain('Unexpected token');
    });
  });
});
