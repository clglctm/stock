/**
 * 技术分析进度管理器
 * ==================
 * 
 * 功能特性：
 * - 6步操作逻辑的精确进度跟踪
 * - 基于历史数据的智能时间预估
 * - 实时进度更新和状态同步
 * - 错误处理和异常状态管理
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

// 错误类型枚举
export enum ErrorType {
  NETWORK_ERROR = 'network_error',
  VALIDATION_ERROR = 'validation_error', 
  BUSINESS_ERROR = 'business_error',
  UNKNOWN_ERROR = 'unknown_error'
}

// 错误信息接口
export interface ErrorInfo {
  type: ErrorType;
  message: string;
  retryable: boolean;
  originalError?: any;
}

// 进度步骤接口
export interface ProgressStep {
  id: string;
  name: string;
  description: string;
  estimatedTime: number; // 预估时间（秒）
  status: 'pending' | 'running' | 'completed' | 'failed' | 'partial_success';
  progress: number; // 0-100
  startTime?: number;
  endTime?: number;
  actualTime?: number; // 实际耗时
  errorInfo?: ErrorInfo; // 错误信息
  retryCount?: number; // 重试次数
}

// 进度更新接口
export interface ProgressUpdate {
  stepId: string;
  progress: number;
  status: ProgressStep['status'];
  message?: string;
  estimatedRemainingTime?: number;
}

// 进度管理器配置
export interface ProgressManagerConfig {
  enableTimeEstimation?: boolean;
  enableHistoryTracking?: boolean;
  maxHistorySize?: number;
  onProgressUpdate?: (update: ProgressUpdate) => void;
  onStepComplete?: (step: ProgressStep) => void;
  onAllComplete?: (totalTime: number) => void;
}

class TechnicalAnalysisProgressManager {
  private steps: ProgressStep[];
  private currentStepIndex: number;
  private config: ProgressManagerConfig;
  private startTime: number;
  private history: Map<string, number[]> = new Map(); // 历史耗时记录

  constructor(config: ProgressManagerConfig = {}) {
    this.config = {
      enableTimeEstimation: true,
      enableHistoryTracking: true,
      maxHistorySize: 10,
      ...config
    };
    
    this.steps = this.createProgressSteps();
    this.currentStepIndex = -1;
    this.startTime = 0;
    
    // 加载历史数据
    if (this.config.enableHistoryTracking) {
      this.loadHistory();
    }
  }

  /**
   * 创建6步操作进度步骤
   */
  private createProgressSteps(): ProgressStep[] {
    return [
      {
        id: 'clear-content',
        name: '清除报告内容',
        description: '清除分析报告展示区的内容',
        estimatedTime: 1,
        status: 'pending',
        progress: 0
      },
      {
        id: 'extract-data',
        name: '技术指标数据提取',
        description: '从数据库获取技术指标数据并计算最新值',
        estimatedTime: 3,
        status: 'pending',
        progress: 0
      },
      {
        id: 'build-prompt',
        name: '生成专业提示词',
        description: '根据提示词模板生成专业分析提示词',
        estimatedTime: 2,
        status: 'pending',
        progress: 0
      },
      {
        id: 'ai-analysis',
        name: 'AI模型分析',
        description: '发送提示词给AI模型进行专业分析',
        estimatedTime: 15,
        status: 'pending',
        progress: 0
      },
      {
        id: 'save-database',
        name: '保存到数据库',
        description: '将分析结果存入AI_Report表',
        estimatedTime: 2,
        status: 'pending',
        progress: 0
      },
      {
        id: 'update-display',
        name: '更新报告展示',
        description: '更新报告展示区显示最新分析报告',
        estimatedTime: 1,
        status: 'pending',
        progress: 0
      }
    ];
  }

  /**
   * 开始执行进度管理
   */
  start(): void {
    this.startTime = Date.now();
    this.currentStepIndex = 0;
    this.notifyProgressUpdate();
  }

  /**
   * 执行指定步骤（增强版，支持重试和细粒度错误处理）
   */
  async executeStep(stepId: string, stepFunction: () => Promise<void>, maxRetries: number = 3): Promise<void> {
    const stepIndex = this.steps.findIndex(step => step.id === stepId);
    if (stepIndex === -1) {
      throw new Error(`步骤 ${stepId} 不存在`);
    }

    const step = this.steps[stepIndex];
    this.currentStepIndex = stepIndex;
    
    // 初始化步骤状态
    step.status = 'running';
    step.startTime = Date.now();
    step.progress = 0;
    step.retryCount = 0;
    step.errorInfo = undefined;
    this.notifyProgressUpdate();

    let lastError: Error | null = null;
    
    // 重试循环
    for (let attempt = 0; attempt <= maxRetries; attempt++) {
      try {
        // 更新重试次数
        step.retryCount = attempt;
        
        // 如果不是第一次尝试，更新进度显示
        if (attempt > 0) {
          step.progress = Math.min(90, attempt * 30); // 重试时显示进度
          this.notifyProgressUpdate();
          
          // 重试前等待
          await new Promise(resolve => setTimeout(resolve, 1000 * attempt));
        }
        
        // 执行步骤函数
        await stepFunction();
        
        // 成功完成步骤
        step.status = 'completed';
        step.progress = 100;
        step.endTime = Date.now();
        step.actualTime = step.endTime - step.startTime!;
        step.errorInfo = undefined;
        
        // 记录历史数据
        if (this.config.enableHistoryTracking) {
          this.recordHistory(stepId, step.actualTime);
        }
        
        // 移动到下一步
        this.currentStepIndex = stepIndex + 1;
        
        // 通知步骤完成
        if (this.config.onStepComplete) {
          this.config.onStepComplete(step);
        }
        
        this.notifyProgressUpdate();
        return; // 成功完成，退出重试循环
        
      } catch (error) {
        lastError = error instanceof Error ? error : new Error(String(error));
        
        // 分析错误类型
        const errorInfo = this.analyzeError(lastError);
        
        // 更新步骤状态
        step.errorInfo = errorInfo;
        step.endTime = Date.now();
        step.actualTime = step.endTime - step.startTime!;
        
        // 如果是最后一次尝试或不可重试的错误，标记为失败
        if (attempt === maxRetries || !errorInfo.retryable) {
          step.status = 'failed';
          this.notifyProgressUpdate();
          throw lastError;
        }
        
        // 如果是可重试的错误且还有重试机会，继续重试
        console.warn(`步骤 ${stepId} 第 ${attempt + 1} 次尝试失败，准备重试:`, errorInfo.message);
      }
    }
  }

  /**
   * 分析错误类型和可重试性
   */
  private analyzeError(error: Error): ErrorInfo {
    const message = error.message.toLowerCase();
    
    // 网络相关错误 - 可重试
    if (message.includes('fetch') || message.includes('network') || 
        message.includes('timeout') || message.includes('connection')) {
      return {
        type: ErrorType.NETWORK_ERROR,
        message: error.message,
        retryable: true,
        originalError: error
      };
    }
    
    // 验证相关错误 - 不可重试
    if (message.includes('validation') || message.includes('invalid') || 
        message.includes('required') || message.includes('format')) {
      return {
        type: ErrorType.VALIDATION_ERROR,
        message: error.message,
        retryable: false,
        originalError: error
      };
    }
    
    // 业务逻辑错误 - 根据具体情况判断
    if (message.includes('not found') || message.includes('unauthorized') || 
        message.includes('forbidden')) {
      return {
        type: ErrorType.BUSINESS_ERROR,
        message: error.message,
        retryable: false,
        originalError: error
      };
    }
    
    // 其他未知错误 - 可重试
    return {
      type: ErrorType.UNKNOWN_ERROR,
      message: error.message,
      retryable: true,
      originalError: error
    };
  }

  /**
   * 更新步骤进度
   */
  updateStepProgress(stepId: string, progress: number, message?: string): void {
    const step = this.steps.find(s => s.id === stepId);
    if (!step) {
      console.warn(`步骤 ${stepId} 不存在`);
      return;
    }

    step.progress = Math.min(100, Math.max(0, progress));
    
    if (message) {
      console.log(`[${step.name}] ${message} (${progress}%)`);
    }
    
    this.notifyProgressUpdate();
  }

  /**
   * 完成步骤
   */
  completeStep(stepId: string): void {
    const step = this.steps.find(s => s.id === stepId);
    if (!step) {
      console.warn(`步骤 ${stepId} 不存在`);
      return;
    }

    step.status = 'completed';
    step.progress = 100;
    step.endTime = Date.now();
    
    if (step.startTime) {
      step.actualTime = step.endTime - step.startTime;
    }
    
    this.notifyProgressUpdate();
  }

  /**
   * 获取总体进度
   */
  getTotalProgress(): number {
    if (this.steps.length === 0) return 0;
    
    const totalWeight = this.steps.reduce((sum, step) => sum + step.estimatedTime, 0);
    const completedWeight = this.steps.reduce((sum, step) => {
      if (step.status === 'completed') {
        return sum + step.estimatedTime;
      } else if (step.status === 'running') {
        return sum + (step.estimatedTime * step.progress / 100);
      }
      return sum;
    }, 0);
    
    return Math.round((completedWeight / totalWeight) * 100);
  }

  /**
   * 预估剩余时间
   */
  estimateRemainingTime(): number {
    if (!this.config.enableTimeEstimation) return 0;
    
    const currentTime = Date.now();
    const elapsedTime = (currentTime - this.startTime) / 1000;
    const totalProgress = this.getTotalProgress();
    
    if (totalProgress === 0) {
      // 如果还没开始，返回预估总时间
      return this.steps.reduce((sum, step) => sum + step.estimatedTime, 0);
    }
    
    // 基于当前进度预估剩余时间
    const estimatedTotalTime = elapsedTime / (totalProgress / 100);
    const remainingTime = estimatedTotalTime - elapsedTime;
    
    return Math.max(0, Math.round(remainingTime));
  }

  /**
   * 获取当前步骤
   */
  getCurrentStep(): ProgressStep | null {
    if (this.currentStepIndex >= 0 && this.currentStepIndex < this.steps.length) {
      return this.steps[this.currentStepIndex];
    }
    return null;
  }

  /**
   * 获取所有步骤
   */
  getAllSteps(): ProgressStep[] {
    return [...this.steps];
  }

  /**
   * 检查是否所有步骤都完成
   */
  isAllCompleted(): boolean {
    return this.steps.every(step => step.status === 'completed');
  }

  /**
   * 重置进度
   */
  reset(): void {
    this.steps.forEach(step => {
      step.status = 'pending';
      step.progress = 0;
      step.startTime = undefined;
      step.endTime = undefined;
      step.actualTime = undefined;
    });
    this.currentStepIndex = -1;
    this.startTime = 0;
    this.notifyProgressUpdate();
  }

  /**
   * 记录历史数据
   */
  private recordHistory(stepId: string, actualTime: number): void {
    if (!this.history.has(stepId)) {
      this.history.set(stepId, []);
    }
    
    const history = this.history.get(stepId)!;
    history.push(actualTime);
    
    // 保持历史记录数量限制
    if (history.length > (this.config.maxHistorySize || 10)) {
      history.shift();
    }
    
    // 更新预估时间（使用历史平均值）
    const step = this.steps.find(s => s.id === stepId);
    if (step) {
      const avgTime = history.reduce((sum, time) => sum + time, 0) / history.length;
      step.estimatedTime = Math.round(avgTime / 1000); // 转换为秒
    }
  }

  /**
   * 加载历史数据
   */
  private loadHistory(): void {
    try {
      const savedHistory = localStorage.getItem('technical-analysis-progress-history');
      if (savedHistory) {
        const historyData = JSON.parse(savedHistory);
        this.history = new Map(historyData);
      }
    } catch (error) {
      console.warn('加载进度历史数据失败:', error);
    }
  }

  /**
   * 保存历史数据
   */
  private saveHistory(): void {
    try {
      const historyData = Array.from(this.history.entries());
      localStorage.setItem('technical-analysis-progress-history', JSON.stringify(historyData));
    } catch (error) {
      console.warn('保存进度历史数据失败:', error);
    }
  }

  /**
   * 通知进度更新
   */
  private notifyProgressUpdate(): void {
    if (this.config.onProgressUpdate) {
      const currentStep = this.getCurrentStep();
      const update: ProgressUpdate = {
        stepId: currentStep?.id || '',
        progress: this.getTotalProgress(),
        status: currentStep?.status || 'pending',
        message: currentStep?.description,
        estimatedRemainingTime: this.estimateRemainingTime()
      };
      
      this.config.onProgressUpdate(update);
    }
  }

  /**
   * 完成所有步骤
   */
  completeAll(): void {
    const totalTime = Date.now() - this.startTime;
    
    if (this.config.onAllComplete) {
      this.config.onAllComplete(totalTime);
    }
    
    // 保存历史数据
    if (this.config.enableHistoryTracking) {
      this.saveHistory();
    }
  }

  /**
   * 获取进度摘要
   */
  getProgressSummary(): {
    totalProgress: number;
    currentStep: ProgressStep | null;
    completedSteps: number;
    totalSteps: number;
    estimatedRemainingTime: number;
    isCompleted: boolean;
  } {
    return {
      totalProgress: this.getTotalProgress(),
      currentStep: this.getCurrentStep(),
      completedSteps: this.steps.filter(step => step.status === 'completed').length,
      totalSteps: this.steps.length,
      estimatedRemainingTime: this.estimateRemainingTime(),
      isCompleted: this.isAllCompleted()
    };
  }
}

export default TechnicalAnalysisProgressManager;
