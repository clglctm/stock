/**
 * 混合格式技术分析报告渲染测试
 * ============================
 * 
 * 用于验证混合格式渲染系统的效果
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import React from 'react';
import HybridTechnicalReportRenderer from '../components/HybridTechnicalReportRenderer';

// 测试用的混合格式技术分析报告内容
const testMixedContent = `# 英诺特(688253)技术分析报告

## 一、技术指标深度分析

### 1. MACD指标分析
- **DIF (快线)**: 0.15
- **DEA (慢线)**: 0.08  
- **MACD (柱状线)**: 0.07

<span class="trading-signal">MACD指标显示DIF在零轴上方下穿DEA形成死叉，表明短期趋势转弱。</span>

### 2. RSI指标分析
- **6日RSI**: 65.2
- **12日RSI**: 58.7
- **24日RSI**: 52.1

<div class="analysis-result">RSI指标显示6日RSI位于70超买区下方，三线均处于40-60的平衡区域。</div>

### 3. KDJ指标分析
- **K值**: 78.5
- **D值**: 72.3
- **J值**: 90.9

<strong>KDJ指标显示K、D、J三线均高于80，进入超买区域。</strong>

### 4. BOLL指标分析
- **上轨**: 12.45
- **中轨**: 11.80
- **下轨**: 11.15
- **当前价格**: 12.20

股价紧贴上轨运行，布林带开口极度扩张。

## 二、综合趋势判断

综合以上所有指标，**短期强势震荡**，**中期上升趋势面临考验**。

## 三、关键买卖信号

当前技术面上出现的信号：
- **买入**信号强度：中等
- **持有**建议：适合
- **观望**策略：谨慎

## 四、专业操作建议与风险提示

### 操作建议
现价可轻仓试多，突破12.50元加仓。建议持有者逢高减仓，将止损位设于11.80元。

### 结论概率
基于当前技术面，**上涨概率约65%**，**下跌概率约35%**。

### 关键位置
- **支撑位**: 11.80元
- **阻力位**: 12.50元
- **关键位置**: 12.00元

### 风险提示
技术分析的局限性提醒：若股价跌破11.80元，当前结论将失效。

---

**注意**: 以上分析仅供参考，投资有风险，入市需谨慎。`;

const MarkdownRenderingTest: React.FC = () => {
  return (
    <div style={{ padding: '20px', maxWidth: '1200px', margin: '0 auto' }}>
      <h1>混合格式技术分析报告渲染测试</h1>
      
      <div style={{ marginTop: '20px' }}>
        <h2>混合格式渲染器 (HybridTechnicalReportRenderer)</h2>
        <p style={{ color: '#666', marginBottom: '20px' }}>
          测试包含HTML标签和Markdown语法的混合格式内容
        </p>
        <div style={{ border: '1px solid #ccc', padding: '15px', borderRadius: '8px' }}>
          <HybridTechnicalReportRenderer
            content={testMixedContent}
            enableContentProcessing={true}
            enableFallbackRendering={true}
            enablePerformanceOptimization={true}
            onRenderComplete={(analysis) => {
              console.log('混合格式渲染完成:', analysis);
            }}
            onRenderError={(error) => {
              console.error('混合格式渲染失败:', error);
            }}
            onContentProcessed={(processed) => {
              console.log('内容处理完成:', processed);
            }}
          />
        </div>
      </div>

      {/* 原始内容对比 */}
      <div style={{ marginTop: '40px' }}>
        <h2>原始混合格式内容</h2>
        <div style={{ 
          background: '#f5f5f5', 
          padding: '15px', 
          borderRadius: '8px',
          fontFamily: 'monospace',
          fontSize: '12px',
          overflow: 'auto',
          maxHeight: '300px'
        }}>
          <pre>{testMixedContent}</pre>
        </div>
      </div>
    </div>
  );
};

export default MarkdownRenderingTest;