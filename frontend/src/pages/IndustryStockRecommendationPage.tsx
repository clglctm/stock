/**
 * 行业股票推荐页面
 * ==================
 * 
 * 嵌入Editor.md编辑器的iframe页面，集成AI行业分析功能
 * 
 * 作者: 股票分析大师团队
 * 版本: v2.0
 * 创建时间: 2025-01-14
 * 更新时间: 2025-01-14
 */

import React, { useEffect, useRef, useState, useCallback, forwardRef, useImperativeHandle } from 'react';
import { mcpService, MCPSearchResult } from '../services/mcpService';
import { useAIConfig } from '../hooks/useConfig';

interface IndustryStockRecommendationPageProps {
  industryName?: string;
  industryId?: string;
  onStreamingStateChange?: (isStreaming: boolean) => void;
}

export interface IndustryStockRecommendationPageRef {
  stopStreaming: () => Promise<void>;
  isStreaming: boolean;
}

const IndustryStockRecommendationPage = forwardRef<IndustryStockRecommendationPageRef, IndustryStockRecommendationPageProps>(({
  industryName = '科技',
  industryId = 'technology',
  onStreamingStateChange
}, ref) => {
  const iframeRef = useRef<HTMLIFrameElement>(null);
  const { selectedModel } = useAIConfig();
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisError, setAnalysisError] = useState<string | null>(null);
  const [analysisComplete, setAnalysisComplete] = useState(false);
  const [isStreaming, setIsStreaming] = useState(false);
  const [streamingStopped, setStreamingStopped] = useState(false);
  const [isSearchingRealtimeInfo, setIsSearchingRealtimeInfo] = useState(false);
  const [realtimeSearchResult, setRealtimeSearchResult] = useState<MCPSearchResult | null>(null);

  // 停止流式输出方法
  const stopStreaming = useCallback(async () => {
    if (isStreaming) {
      
      // 发送停止命令给编辑器
      if (iframeRef.current?.contentWindow) {
        iframeRef.current.contentWindow.postMessage({
          type: 'stop-streaming',
          data: { timestamp: Date.now() }
        }, '*');
      }
      
      // 停止EnhancedStreamingService - 已移除
      // enhancedStreamingService.current.abortStreaming();
      
      setIsStreaming(false);
      setStreamingStopped(true);
      setIsAnalyzing(false);
      
      // 通知父组件状态变化
      onStreamingStateChange?.(false);
      
    }
  }, [isStreaming, onStreamingStateChange]);

  // 暴露方法给父组件
  useImperativeHandle(ref, () => ({
    stopStreaming,
    isStreaming
  }), [stopStreaming, isStreaming]);

  // 启动AI行业分析
  const startIndustryAnalysis = useCallback(async (forceStart: boolean = false) => {
    if (!forceStart && (isAnalyzing || analysisComplete)) return;
    
    try {
      setIsAnalyzing(true);
      setAnalysisError(null);
      setIsStreaming(true);
      setStreamingStopped(false);
      
      // 通知父组件状态变化
      onStreamingStateChange?.(true);
      
      // 先搜索实时信息
      setIsSearchingRealtimeInfo(true);
      setRealtimeSearchResult(null);
      
      // 更新页头状态为搜索中
      if (iframeRef.current?.contentWindow) {
        iframeRef.current.contentWindow.postMessage({
          type: 'update-analysis-status',
          data: { 
            status: 'searching',
            industryName: industryName,
            message: '正在搜索最新行业信息...'
          }
        }, '*');
      }
      
      try {
        console.log('🔍 开始搜索实时行业信息:', industryName);
        const searchResult = await mcpService.searchIndustryInfo(industryName);
        setRealtimeSearchResult(searchResult);
        
        if (searchResult.success) {
          console.log('✅ 实时信息搜索成功');
          // 更新页头状态为搜索完成
          if (iframeRef.current?.contentWindow) {
            iframeRef.current.contentWindow.postMessage({
              type: 'update-analysis-status',
              data: { 
                status: 'search-completed',
                industryName: industryName,
                message: '最新信息获取完成，开始AI分析...'
              }
            }, '*');
          }
        } else {
          console.warn('⚠️ 实时信息搜索失败:', searchResult.error);
          // 更新页头状态为搜索失败
          if (iframeRef.current?.contentWindow) {
            iframeRef.current.contentWindow.postMessage({
              type: 'update-analysis-status',
              data: { 
                status: 'search-failed',
                industryName: industryName,
                message: '信息搜索失败，继续AI分析...'
              }
            }, '*');
          }
        }
      } catch (searchError) {
        console.error('❌ 实时信息搜索异常:', searchError);
        // 更新页头状态为搜索异常
        if (iframeRef.current?.contentWindow) {
          iframeRef.current.contentWindow.postMessage({
            type: 'update-analysis-status',
            data: { 
              status: 'search-error',
              industryName: industryName,
              message: '信息搜索异常，继续AI分析...'
            }
          }, '*');
        }
      } finally {
        setIsSearchingRealtimeInfo(false);
      }
      
      // 设置编辑器初始内容 - 只显示AI分析部分
      if (iframeRef.current?.contentWindow) {
        iframeRef.current.contentWindow.postMessage({
          type: 'set-content',
          data: { 
            content: `# ${industryName}行业分析报告\n\n**🤖 AI分析模型：${selectedModel === 'deepseek' ? 'DeepSeek' : 'QWEN'}**\n\n正在生成AI分析报告，请稍候...\n\n` 
          }
        }, '*');
      }
      
      // 简化的行业分析替代方案
      try {
        // 模拟分析完成
        setIsAnalyzing(false);
        setAnalysisComplete(true);
        setIsStreaming(false);
        onStreamingStateChange?.(false);
        
        // 在编辑器中显示简单的分析结果
        if (iframeRef.current?.contentWindow) {
          iframeRef.current.contentWindow.postMessage({
            type: 'set-content',
            data: { 
              content: `# ${industryName}行业分析报告\n\n## 分析状态\n\n由于系统升级，流式分析功能暂时不可用。\n\n**行业:** ${industryName}\n**分析模型:** ${selectedModel}\n**分析时间:** ${new Date().toLocaleString()}\n\n请稍后重试或联系技术支持。` 
            }
          }, '*');
        }
      } catch (error) {
        throw error;
      }
      
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : '行业分析失败';
      console.error('行业分析异常:', errorMessage);
      setAnalysisError(errorMessage);
      setIsAnalyzing(false);
      setIsStreaming(false);
      
      // 通知父组件状态变化
      onStreamingStateChange?.(false);
    }
  }, [industryName, industryId, isAnalyzing, analysisComplete]);

  useEffect(() => {
    // 监听来自iframe的消息
    const handleMessage = (event: MessageEvent) => {
      if (event.source === iframeRef.current?.contentWindow) {
        
        if (event.data.type === 'ready') {
          
          // 初始化分析状态
          if (iframeRef.current?.contentWindow) {
            iframeRef.current.contentWindow.postMessage({
              type: 'update-analysis-status',
              data: { 
                status: 'idle',
                industryName: industryName,
                message: '等待开始'
              }
            }, '*');
          }
          
          // 编辑器准备就绪后，自动开始行业分析
          setTimeout(() => {
            startIndustryAnalysis();
          }, 500);
        } else if (event.data.type === 'height-change') {
          // 处理高度变化消息
          const { height } = event.data.data;
          console.log('📏 收到iframe高度变化通知:', height);
          
          // 设置固定高度为4000px
          if (iframeRef.current) {
            const fixedHeight = 4000; // 固定高度4000px
            const newHeight = fixedHeight;
            
            iframeRef.current.style.height = `${newHeight}px`;
            console.log('📏 iframe高度已调整为:', newHeight, '原始高度:', height);
            
            // 验证高度调整是否生效
            setTimeout(() => {
              const actualHeight = iframeRef.current?.offsetHeight;
              if (actualHeight !== undefined) {
                if (Math.abs(actualHeight - newHeight) > 5) {
                  console.warn('⚠️ 高度调整可能未生效，实际高度:', actualHeight, '期望高度:', newHeight);
                } else {
                  console.log('✅ 高度调整验证成功，实际高度:', actualHeight);
                }
              } else {
                console.warn('⚠️ 无法获取iframe实际高度，验证跳过');
              }
            }, 100);
          }
        } else if (event.data.type === 'streaming-stopped') {
          setIsStreaming(false);
          setStreamingStopped(true);
          setIsAnalyzing(false);
          
          // 通知父组件状态变化
          onStreamingStateChange?.(false);
        } else if (event.data.type === 'error') {
          console.error('❌ Editor.md 编辑器加载失败:', event.data.data);
          setAnalysisError('编辑器加载失败');
        } else if (event.data.type === 'industry-input-select') {
          // 处理来自页头输入框的行业选择
          console.log('🔍 收到页头输入框的行业选择:', event.data.data);
          handleIndustryInputSelect(event.data.data.industryName);
        }
      }
    };

    window.addEventListener('message', handleMessage);
    
    return () => {
      window.removeEventListener('message', handleMessage);
    };
  }, [startIndustryAnalysis]);

  // 监听industryId变化，重新开始分析
  useEffect(() => {
    
    // 重置所有分析状态
    setIsAnalyzing(false);
    setAnalysisComplete(false);
    setAnalysisError(null);
    setIsStreaming(false);
    setStreamingStopped(false);
    setIsSearchingRealtimeInfo(false);
    setRealtimeSearchResult(null);
    
    // 通知父组件状态变化
    onStreamingStateChange?.(false);
    
    // 清空编辑器内容并重置流式输出状态
    if (iframeRef.current?.contentWindow) {
      // 先清空编辑器内容
      iframeRef.current.contentWindow.postMessage({
        type: 'clear-content',
        data: { timestamp: Date.now() }
      }, '*');
      
      // 重置流式输出状态，允许接收新内容
      iframeRef.current.contentWindow.postMessage({
        type: 'resume-receiving',
        data: { timestamp: Date.now() }
      }, '*');
    }
    
    // 延迟重新开始分析，确保清空操作完成
    setTimeout(() => {
      startIndustryAnalysis(true); // 强制开始新分析
    }, 150);
  }, [industryId, industryName]); // 移除startIndustryAnalysis和onStreamingStateChange依赖

  // 重新分析函数
  const handleRetryAnalysis = useCallback(() => {
    setAnalysisComplete(false);
    setAnalysisError(null);
    setRealtimeSearchResult(null);
    startIndustryAnalysis();
  }, [startIndustryAnalysis]);

  // 处理页头输入框的行业选择
  const handleIndustryInputSelect = useCallback((inputIndustryName: string) => {
    console.log('🔍 处理页头输入框的行业选择:', inputIndustryName);
    
    // 将行业名称转换为行业ID（这里可以根据需要扩展映射关系）
    const industryNameToIdMap: Record<string, string> = {
      '科技': 'technology',
      '军工': 'military',
      '能源': 'energy',
      '证券': 'securities',
      '旅游及酒店': 'tourism',
      '旅游': 'tourism',
      '酒店': 'tourism',
      '银行': 'banking',
      '半导体': 'semiconductor',
      '电池': 'battery',
      '房地产': 'real_estate',
      '白酒': 'liquor',
      '汽车零部件': 'auto_parts',
      '汽车服务': 'auto_service',
      '零售': 'retail',
      '医药': 'pharmaceutical',
      '通信设备': 'communication',
      '影视院线': 'entertainment',
      '游戏': 'gaming',
      '电机': 'motor',
      '消费电子': 'consumer_electronics',
      '光伏设备': 'photovoltaic',
      '保险': 'insurance',
      '有色金属': 'nonferrous_metals',
      '文化传媒': 'media'
    };
    
    // 尝试匹配行业名称，支持模糊匹配
    let matchedIndustryId = '';
    let matchedIndustryName = inputIndustryName;
    
    // 精确匹配
    if (industryNameToIdMap[inputIndustryName]) {
      matchedIndustryId = industryNameToIdMap[inputIndustryName];
      matchedIndustryName = inputIndustryName;
    } else {
      // 模糊匹配
      for (const [name, id] of Object.entries(industryNameToIdMap)) {
        if (name.includes(inputIndustryName) || inputIndustryName.includes(name)) {
          matchedIndustryId = id;
          matchedIndustryName = name;
          break;
        }
      }
    }
    
    // 如果没有匹配到，使用输入的名称作为ID
    if (!matchedIndustryId) {
      matchedIndustryId = inputIndustryName.toLowerCase().replace(/\s+/g, '_');
      matchedIndustryName = inputIndustryName;
    }
    
    console.log('📝 行业匹配结果:', {
      input: inputIndustryName,
      matchedId: matchedIndustryId,
      matchedName: matchedIndustryName
    });
    
    // 通知父组件更新行业信息
    // 这里需要通过props或者回调函数来通知父组件
    // 由于当前组件没有直接的方法来更新父组件的状态，
    // 我们需要通过其他方式来实现这个功能
    
    // 暂时使用当前组件的状态来更新分析
    // 注意：这种方式不会更新父组件的selectedIndustrySector和selectedIndustryName
    // 但会触发当前组件的重新分析
    
    // 重置分析状态
    setIsAnalyzing(false);
    setAnalysisComplete(false);
    setAnalysisError(null);
    setIsStreaming(false);
    setStreamingStopped(false);
    setIsSearchingRealtimeInfo(false);
    setRealtimeSearchResult(null);
    
    // 通知父组件状态变化
    onStreamingStateChange?.(false);
    
    // 清空编辑器内容
    if (iframeRef.current?.contentWindow) {
      iframeRef.current.contentWindow.postMessage({
        type: 'clear-content',
        data: { timestamp: Date.now() }
      }, '*');
      
      // 更新页头状态
      iframeRef.current.contentWindow.postMessage({
        type: 'update-analysis-status',
        data: { 
          status: 'idle',
          industryName: matchedIndustryName,
          message: '准备分析新行业'
        }
      }, '*');
    }
    
    // 延迟开始新的分析
    setTimeout(() => {
      // 这里需要重新调用startIndustryAnalysis，但使用新的行业信息
      // 由于我们无法直接修改props，我们需要通过其他方式来实现
      console.log('🚀 准备开始新行业分析:', matchedIndustryName);
      
      // 发送消息给父组件，请求更新行业信息
      // 这是一个临时解决方案，理想情况下应该通过props或回调函数来处理
      window.parent.postMessage({
        type: 'update-industry-from-input',
        data: {
          industryName: matchedIndustryName,
          industryId: matchedIndustryId,
          source: 'header-input'
        }
      }, '*');
      
    }, 100);
    
  }, [onStreamingStateChange]);

  return (
    <div style={{
      width: '100%',
      height: '100%',
      padding: '0',
      boxSizing: 'border-box',
      display: 'flex',
      flexDirection: 'column',
      overflow: 'hidden'
    }}>
      {/* Markdown编辑器iframe */}
      <iframe
        ref={iframeRef}
        src="/markdown-editor.html"
        style={{
          width: '100%',
          height: '100%',
          border: 'none',
          borderRadius: '0',
          overflow: 'hidden'
        }}
        title={`${industryName}行业板块推荐 - Markdown 编辑器`}
        allow="fullscreen"
      />
    </div>
  );
});

IndustryStockRecommendationPage.displayName = 'IndustryStockRecommendationPage';

export default IndustryStockRecommendationPage;