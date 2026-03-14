/**
 * MACD指标使用详解卡片组件
 * ======================
 * 
 * 功能特性：
 * - 展示MACD指标使用详解文档
 * - 集成Editor.md预览模式
 * - 响应式设计
 * - 可折叠/展开
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import React, { useState, useRef, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import './MACDGuideCard.css';

// MACD指标使用详解文档内容
const MACD_GUIDE_CONTENT = `---

## 一、 MACD 是什么？理解它的三个核心组件

MACD的全称是**指数平滑异同移动平均线**。名字很复杂，但不用怕，你只需要理解它由三部分组成：

1.  **DIF线（快线）**： 这是MACD的核心。它是一根短期（通常为12日）的指数移动平均线（EMA）减去一根长期（通常为26日）的指数移动平均线（EMA）得到的。**DIF线代表短期和长期趋势的差价，对价格变化非常敏感。**
    *   \`DIF = EMA(12) - EMA(26)\`

2.  **DEA线（慢线/信号线）**： 这是DIF线的（通常为9日）的移动平均线。因为它是对DIF的再次平滑，所以走势比DIF更平缓，反应更"慢"。**DEA线可以看作是DIF线的"趋势线"，用于确认买卖信号。**
    *   \`DEA = EMA(9) of DIF\`

3.  **MACD柱状图（Histogram）**： 这是DIF线和DEA线之间的差值，用柱状图表示。
    *   \`MACD柱 = (DIF - DEA) * 2\` （乘以2是为了让柱子更明显）
    *   **柱子的长短和正负代表了上涨或下跌动能的强弱。**

在图表上，你会看到一个围绕"0轴"波动的图形：
*   **零轴（Zero Line）**： 多空分界线。当DIF和DEA在零轴上方时，通常认为市场处于**多头（上涨）趋势**；在下方时，处于**空头（下跌）趋势**。

---

## 二、 MACD 的三大核心用法

MACD的用法可以归结为三种主要信号：**金叉/死叉、背离、和零轴穿越**。

### 用法一：金叉与死叉 - 买卖信号

这是MACD最经典的用法。

*   **金叉（买入信号）**：
    *   **标准金叉**： **DIF线从下向上穿越DEA线**。这是一个看涨信号。
    *   **零轴上方金叉**： 当金叉发生在**零轴之上**时，表示市场处于多头行情中的一次回调结束，是**较强的买入信号**。
    *   **零轴下方金叉**： 当金叉发生在**零轴之下**时，通常视为下跌趋势中的反弹，信号强度较弱，可能只是短期反弹，需要谨慎对待。

*   **死叉（卖出信号）**：
    *   **标准死叉**： **DIF线从上向下穿越DEA线**。这是一个看跌信号。
    *   **零轴下方死叉**： 当死叉发生在**零轴之下**时，表示市场处于空头行情中的再次下跌开始，是**较强的卖出信号**。
    *   **零轴上方死叉**： 当死叉发生在**零轴之上**时，表示上涨趋势中的一次回调，可能是获利了结的机会，但不一定代表趋势反转。

**简单总结：零轴上的金叉最强，零轴下的死叉最弱。**

### 用法二：背离 - 趋势反转的预警信号

背离是MACD最强大、也最受交易者重视的功能，它能提前预示趋势可能即将反转。

*   **顶背离（看跌信号）**：
    *   **形态**： 股价K线图创出**新高**，但对应的MACD指标（通常看DIF线的高点或MACD柱的高点）却没有创出新高，反而走低。
    *   **含义**： 价格虽然还在涨，但上涨的动能（力度）已经跟不上，出现了"虚高"，是趋势可能见顶反转的强烈信号。

*   **底背离（看涨信号）**：
    *   **形态**： 股价K线图创出**新低**，但对应的MACD指标却没有创出新低，反而抬高。
    *   **含义**： 价格虽然还在跌，但下跌的动能已经衰竭，出现了"虚跌"，是趋势可能见底反弹的强烈信号。

**注意：背离信号非常灵敏，但有时会出现多次背离（价格继续沿原方向走一段时间），所以需要结合其他信号（如支撑/阻力位、K线形态）来确认。**

### 用法三：零轴 - 判断多空趋势

零轴是判断市场大趋势的重要工具。

*   **DIF和DEA在零轴上方**： 市场处于**多头市场**，应以**逢低做多**为主。
*   **DIF和DEA在零轴下方**： 市场处于**空头市场**，应以**逢高做空**为主。
*   **DIF线穿越零轴**： 有时也被用作买卖信号。DIF由下向上穿越零轴，可视作中期买入信号；反之则为卖出信号。

---

## 三、 实战应用技巧与口诀

为了帮助你记忆，可以记住以下口诀：

*   **金叉买，死叉卖** （基本操作）
*   **零上金叉劲头足，零下死叉赶快跑** （强调位置的重要性）
*   **顶背离，要小心，股价可能会见顶**
*   **底背离，准备好，股价可能会反弹**
*   **水上（零轴之上）强势，水下（零轴之下）弱势** （判断大势）

**一个典型的强势股走势中的MACD表现：**
1.  股价在底部出现**底背离**，预示可能见底。
2.  随后MACD在零轴下方出现**金叉**，开始反弹。
3.  DIF线**上穿零轴**，确认进入多头趋势。
4.  股价回调时，MACD在**零轴上方再次金叉**，是绝佳的加仓点。
5.  股价持续上涨，MACD在高位出现**顶背离**，提醒风险。
6.  随后出现**死叉**，特别是下穿零轴后的死叉，确认上涨趋势结束。

---

## 四、 重要注意事项（避免踩坑）

1.  **滞后性**： MACD是基于移动平均线的指标，天然具有滞后性。它更适合用于**趋势跟踪**，而不是预测顶部和底部。背离信号在一定程度上可以弥补这个缺点。
2.  **震荡市无效**： 在股价没有明确趋势、横盘整理（箱体震荡）时，MACD的金叉死叉会非常频繁，产生大量无效的"噪音"信号，容易导致连续亏损。
3.  **结合使用**： **永远不要单独使用MACD一个指标！** 必须结合其他分析工具来提高成功率。例如：
    *   **与K线形态结合**： 看金叉/死叉或背离时，是否出现在关键的支撑位或阻力位，是否有看涨/看跌的K线组合（如曙光初现、乌云盖顶等）确认。
    *   **与成交量结合**： 金叉时如果伴随放量，信号更可靠。顶背离时如果出现放量下跌，见顶可能性更大。
    *   **与其他指标结合**： 可以搭配RSI、KDJ等动量指标，或者布林带等趋势通道指标进行综合判断。
4.  **参数调整**： 默认参数（12, 26, 9）适用于日线图。对于不同的时间周期（如5分钟图、周线图）或不同的交易品种（如期货、外汇），可以适当调整参数以适应其波动性，但这需要一定的经验。

## 总结

MACD是一个集趋势判断、动量分析和买卖点提示于一体的全能指标。

*   **对于新手**： 先从"零轴上方金叉买，零轴下方死叉卖"这个核心思路开始，结合股价的整体趋势（是上涨、下跌还是盘整）来使用。
*   **对于有经验的交易者**： 重点挖掘"背离"信号的价值，并结合其他技术分析方法进行多重验证。

---

## AI增强MACD指标分析模块中AI的作用

### 1. **智能信号增强与置信度评估**
AI在MACD分析中的核心作用是**信号智能增强**：

- **置信度计算**：AI为每个MACD信号计算置信度（0-1），基于信号类型、位置（零轴上方/下方）和历史表现
- **信号强度评估**：量化信号强度，区分强信号（0.8+）、中等信号（0.6-0.8）、弱信号（0.4-0.6）
- **智能建议生成**：为每个信号提供个性化的AI交易建议


# AI信号增强示例
if "金叉" in signal.signal_type and "零轴上方" in signal.position:
    signal.confidence = min(0.9, base_confidence + 0.2)
    signal.ai_advice = "强烈看涨信号，建议关注买入机会"


### 2. **市场环境智能分析**
AI提供**市场环境适配**功能：

- **趋势判断**：基于近期MACD数据判断市场是"多头市场"、"空头市场"还是"震荡市场"
- **环境适配**：根据市场环境调整信号解读和交易建议
- **风险评估**：提供"低风险"、"中等风险"、"高风险"的风险评估

### 3. **模式识别与背离检测**
AI实现**高级模式识别**：

- **背离检测**：自动识别顶背离和底背离模式
- **多重确认**：结合价格、成交量等多重因素确认信号有效性
- **噪音过滤**：过滤虚假信号和噪音，提高信号质量

### 4. **综合分析与决策支持**
AI生成**综合投资建议**：

- **整体推荐**：基于多个信号生成"偏多"、"偏空"或"观望"的整体建议
- **置信度评分**：为整个分析结果提供置信度评分
- **个性化建议**：结合股票特性和市场环境提供个性化投资建议

## 与传统MACD分析的区别

### 1. **计算层面的区别**

**传统MACD**：

# 传统MACD计算（technical_service.py）
def _calculate_macd(self, data: pd.DataFrame, config: Dict[str, Any]):
    exp1 = close_prices.ewm(span=fast).mean()
    exp2 = close_prices.ewm(span=slow).mean()
    macd_line = exp1 - exp2
    signal_line = macd_line.ewm(span=signal).mean()
    histogram = macd_line - signal_line
    # 简单的买卖信号：bullish/bearish/neutral


**AI增强MACD**：

# AI增强MACD分析（ai_macd_service.py）
async def analyze_macd_with_ai(self, stock_code, stock_name, kline_data, macd_params):
    # 1. 计算MACD指标（与传统相同）
    macd_data = await self._calculate_macd(kline_data, macd_params)
    
    # 2. 检测技术信号（更详细）
    technical_signals = self._detect_technical_signals(macd_data, kline_data)
    
    # 3. AI模式识别和信号增强（新增）
    ai_enhanced_signals = await self._enhance_signals_with_ai(...)
    
    # 4. 市场环境分析（新增）
    market_environment = await self._analyze_market_environment(...)
    
    # 5. 生成综合分析结果（新增）
    analysis_result = await self._generate_comprehensive_analysis(...)


### 2. **信号检测的区别**

**传统MACD信号**：
- 简单的金叉/死叉检测
- 基础的零轴穿越识别
- 静态的信号判断（bullish/bearish/neutral）

**AI增强信号**：
- **详细信号分类**：金叉、死叉、零轴上穿、零轴下穿
- **位置感知**：区分零轴上方/下方的信号强度
- **置信度评估**：每个信号都有AI计算的置信度
- **智能建议**：每个信号都有个性化的AI建议

### 3. **分析深度的区别**

**传统MACD**：
- 仅提供MACD线、信号线、柱状图数据
- 简单的买卖信号
- 无市场环境分析

**AI增强MACD**：
- **模式分析**：检测到X个MACD信号，包含多种类型的技术信号
- **市场环境**：多头市场/空头市场/震荡市场的智能判断
- **整体推荐**：基于多个信号的综合投资建议
- **风险评估**：低/中/高风险评估
- **置信度评分**：整个分析的可信度量化

### 4. **用户体验的区别**

**传统MACD**：
- 静态图表显示
- 需要用户自行解读信号
- 无智能建议

**AI增强MACD**：
- **交互式图表**：可点击信号查看详细信息
- **实时AI分析**：显示AI分析过程和结果
- **智能建议**：每个信号都有AI生成的交易建议
- **可视化增强**：信号标记、悬停提示、弹窗详情

### 5. **技术架构的区别**

**传统MACD**：
- 单一的技术指标计算服务
- 简单的数据处理
- 无AI模型集成

**AI增强MACD**：
- **多服务集成**：AI服务、技术指标引擎、信号处理器
- **异步处理**：支持流式分析和实时更新
- **AI模型集成**：集成DeepSeek、QWEN等AI模型
- **智能缓存**：计算结果缓存和性能优化

## 总结

## AI增强MACD指标分析模块中AI的作用
### 1. 智能信号增强与置信度评估
AI在MACD分析中的核心作用是信号智能增强：
- 置信度计算：AI为每个MACD信号计算置信度（0-1），基于信号类型、位置（零轴上方/下方）和历史表现
- 信号强度评估：量化信号强度，区分强信号（0.8+）、中等信号（0.6-0.8）、弱信号（0.4-0.6）
- 智能建议生成：为每个信号提供个性化的AI交易建议


# AI信号增强示例
if "金叉" in signal.signal_type and "零轴上方" in signal.position:
    signal.confidence = min(0.9, base_confidence + 0.2)
    signal.ai_advice = "强烈看涨信号，建议关注买入机会"


### 2. 市场环境智能分析
AI提供市场环境适配功能：
- 趋势判断：基于近期MACD数据判断市场是"多头市场"、"空头市场"还是"震荡市场"
- 环境适配：根据市场环境调整信号解读和交易建议
- 风险评估：提供"低风险"、"中等风险"、"高风险"的风险评估

### 3. 模式识别与背离检测
AI实现高级模式识别：
- 背离检测：自动识别顶背离和底背离模式
- 多重确认：结合价格、成交量等多重因素确认信号有效性
- 噪音过滤：过滤虚假信号和噪音，提高信号质量

### 4. 综合分析与决策支持
AI生成综合投资建议：
- 整体推荐：基于多个信号生成"偏多"、"偏空"或"观望"的整体建议
- 置信度评分：为整个分析结果提供置信度评分
- 个性化建议：结合股票特性和市场环境提供个性化投资建议

## 与传统MACD分析的区别

### 1. 计算层面的区别

传统MACD：

\`\`\`python
# 传统MACD计算（technical_service.py）
def _calculate_macd(self, data: pd.DataFrame, config: Dict[str, Any]):
    exp1 = close_prices.ewm(span=fast).mean()
    exp2 = close_prices.ewm(span=slow).mean()
    macd_line = exp1 - exp2
    signal_line = macd_line.ewm(span=signal).mean()
    histogram = macd_line - signal_line
    # 简单的买卖信号：bullish/bearish/neutral
\`\`\`

AI增强MACD：

\`\`\`python
# AI增强MACD分析（ai_macd_service.py）
async def analyze_macd_with_ai(self, stock_code, stock_name, kline_data, macd_params):
    # 1. 计算MACD指标（与传统相同）
    macd_data = await self._calculate_macd(kline_data, macd_params)
    
    # 2. 检测技术信号（更详细）
    technical_signals = self._detect_technical_signals(macd_data, kline_data)
    
    # 3. AI模式识别和信号增强（新增）
    ai_enhanced_signals = await self._enhance_signals_with_ai(...)
    
    # 4. 市场环境分析（新增）
    market_environment = await self._analyze_market_environment(...)
    
    # 5. 生成综合分析结果（新增）
    analysis_result = await self._generate_comprehensive_analysis(...)
\`\`\`


### 2. 信号检测的区别
传统MACD信号：
- 简单的金叉/死叉检测
- 基础的零轴穿越识别
- 静态的信号判断（bullish/bearish/neutral）

AI增强信号：
- 详细信号分类：金叉、死叉、零轴上穿、零轴下穿
- 位置感知：区分零轴上方/下方的信号强度
- 置信度评估：每个信号都有AI计算的置信度
- 智能建议：每个信号都有个性化的AI建议

### 3. 分析深度的区别
传统MACD：
- 仅提供MACD线、信号线、柱状图数据
- 简单的买卖信号
- 无市场环境分析

AI增强MACD：
- 模式分析：检测到X个MACD信号，包含多种类型的技术信号
- 市场环境：多头市场/空头市场/震荡市场的智能判断
- 整体推荐：基于多个信号的综合投资建议
- 风险评估：低/中/高风险评估
- 置信度评分：整个分析的可信度量化

### 4. 用户体验的区别
传统MACD：
- 静态图表显示
- 需要用户自行解读信号
- 无智能建议

AI增强MACD：
- 交互式图表：可点击信号查看详细信息
- 实时AI分析：显示AI分析过程和结果
- 智能建议：每个信号都有AI生成的交易建议
- 可视化增强：信号标记、悬停提示、弹窗详情

### 5. 技术架构的区别
传统MACD：
- 单一的技术指标计算服务
- 简单的数据处理
- 无AI模型集成

AI增强MACD：
- 多服务集成：AI服务、技术指标引擎、信号处理器
- 异步处理：支持流式分析和实时更新
- AI模型集成：集成DeepSeek、QWEN等AI模型
- 智能缓存：计算结果缓存和性能优化

总结
AI增强MACD分析模块通过集成人工智能技术，将传统的静态技术指标计算升级为智能化的投资决策支持系统。AI不仅保留了传统MACD的所有功能，还增加了智能信号增强、市场环境分析、风险评估、个性化建议等高级功能，为用户提供更加全面、准确、个性化的股票分析服务。
这种AI增强的方式使得MACD指标从简单的技术工具升级为智能投资助手，大大提升了分析的专业性和实用性。

---`;

// 组件属性接口
export interface MACDGuideCardProps {
  className?: string;
  defaultExpanded?: boolean;
}

// 主组件
const MACDGuideCard: React.FC<MACDGuideCardProps> = ({
  className = '',
  defaultExpanded = false
}) => {
  const [isExpanded, setIsExpanded] = useState(defaultExpanded);
  const [isEditorReady, setIsEditorReady] = useState(false);
  const iframeRef = useRef<HTMLIFrameElement>(null);
  const editorInitialized = useRef(false);

  // 初始化Editor.md
  useEffect(() => {
    if (isExpanded && !editorInitialized.current) {
      const timer = setTimeout(() => {
        initializeEditor();
        editorInitialized.current = true;
      }, 100);
      
      return () => clearTimeout(timer);
    }
  }, [isExpanded]);

  const initializeEditor = () => {
    if (!iframeRef.current) return;

    const iframe = iframeRef.current;
    const iframeDoc = iframe.contentDocument || iframe.contentWindow?.document;
    
    if (!iframeDoc) return;

    // 设置iframe文档的基本结构
    iframeDoc.documentElement.innerHTML = `
      <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>MACD指标使用详解</title>
        <link rel="stylesheet" href="/editor.md/css/editormd.preview.min.css" />
        <style>
          body {
            margin: 0;
            padding: 20px;
            background: #fff;
            font-size: 22px !important;
            line-height: 1.6;
          }
          .markdown-body {
            font-size: 22px !important;
          }
          .markdown-body h1 {
            font-size: 32px !important;
          }
          .markdown-body h2 {
            font-size: 28px !important;
          }
          .markdown-body h3 {
            font-size: 24px !important;
          }
          .markdown-body h4 {
            font-size: 22px !important;
          }
          .markdown-body p {
            font-size: 22px !important;
          }
          .markdown-body li {
            font-size: 22px !important;
          }
          .markdown-body code {
            font-size: 20px !important;
          }
          .editormd-preview-container {
            font-size: 22px !important;
          }
        </style>
      </head>
      <body>
        <div id="markdown-editor">
          <textarea style="display:none;" id="editor-content">${MACD_GUIDE_CONTENT}</textarea>
        </div>
      </body>
    `;

    // 加载Editor.md资源
    const loadScript = (src: string) => {
      return new Promise((resolve, reject) => {
        const script = iframeDoc.createElement('script');
        script.src = src;
        script.onload = resolve;
        script.onerror = (error) => {
          console.error(`Failed to load script: ${src}`, error);
          reject(error);
        };
        iframeDoc.head.appendChild(script);
      });
    };

    const loadStyle = (href: string) => {
      return new Promise((resolve, reject) => {
        const link = iframeDoc.createElement('link');
        link.rel = 'stylesheet';
        link.href = href;
        link.onload = resolve;
        link.onerror = (error) => {
          console.error(`Failed to load style: ${href}`, error);
          reject(error);
        };
        iframeDoc.head.appendChild(link);
      });
    };

    // 先加载jQuery和其他依赖
    Promise.all([
      loadScript('https://cdn.jsdelivr.net/npm/jquery@3.6.0/dist/jquery.min.js'),
      loadScript('/editor.md/lib/marked.min.js'),
      loadScript('/editor.md/lib/prettify.min.js'),
      loadStyle('/editor.md/css/editormd.preview.min.css')
    ]).then(() => {
      // 然后加载Editor.md主文件
      return loadScript('/editor.md/editormd.min.js');
    }).then(() => {
      // 初始化Editor.md预览模式
      const editormd = (iframe.contentWindow as any).editormd;
      if (editormd && editormd.markdownToHTML) {
        const editor = editormd.markdownToHTML('markdown-editor', {
          htmlDecode: true,
          emoji: true,
          taskList: true,
          tex: false,
          flowChart: false,
          sequenceDiagram: false,
          markdown: MACD_GUIDE_CONTENT,
          markdownSourceCode: true,
          previewCodeHighlight: true
        });
        
        console.log('MACD指南Editor.md预览模式加载完成');
        setIsEditorReady(true);
      } else {
        console.error('Editor.md未正确加载或markdownToHTML方法不存在');
        // 降级处理
        fallbackRender();
      }
    }).catch((error) => {
      console.error('Editor.md加载失败，使用降级方案:', error);
      fallbackRender();
    });

    // 降级渲染函数
    const fallbackRender = () => {
      const contentDiv = iframeDoc.getElementById('markdown-editor');
      if (contentDiv) {
        // 简单的Markdown解析
        const parseMarkdown = (content: string) => {
          return content
            .replace(/^### (.*$)/gim, '<h3>$1</h3>')
            .replace(/^## (.*$)/gim, '<h2>$1</h2>')
            .replace(/^# (.*$)/gim, '<h1>$1</h1>')
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/\*(.*?)\*/g, '<em>$1</em>')
            .replace(/`(.*?)`/g, '<code>$1</code>')
            .replace(/^\- (.*$)/gim, '<li>$1</li>')
            .replace(/(<li>.*<\/li>)/s, '<ul>$1</ul>')
            .replace(/\n\n/g, '</p><p>')
            .replace(/^(?!<[h|u|l])/gm, '<p>')
            .replace(/(<p>.*<\/p>)/s, '$1')
            .replace(/---/g, '<hr>');
        };

        contentDiv.innerHTML = `
          <div class="markdown-body" style="font-size: 22px;">
            ${parseMarkdown(MACD_GUIDE_CONTENT)}
          </div>
        `;
      }
      setIsEditorReady(true);
    };
  };

  const toggleExpanded = () => {
    setIsExpanded(!isExpanded);
  };

  return (
    <div className={`macd-guide-card ${className}`}>
      {/* 卡片头部 */}
      <div className="guide-card-header" onClick={toggleExpanded}>
        <div className="header-left">
          <span className="guide-icon">📚</span>
          <h3 className="guide-title">MACD指标使用详解</h3>
          <span className="guide-subtitle">技术分析基础指南</span>
        </div>
        
        <div className="header-right">
          <motion.button
            className={`expand-button ${isExpanded ? 'expanded' : ''}`}
            whileHover={{ scale: 1.1 }}
            whileTap={{ scale: 0.9 }}
          >
            <motion.span
              animate={{ rotate: isExpanded ? 180 : 0 }}
              transition={{ duration: 0.3 }}
            >
              ▼
            </motion.span>
          </motion.button>
        </div>
      </div>

      {/* 卡片内容 */}
      <AnimatePresence>
        {isExpanded && (
          <motion.div
            className="guide-card-content"
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.3, ease: 'easeInOut' }}
          >
            <div className="guide-content-wrapper">
              {/* Editor.md预览容器 */}
              <div className="markdown-preview-container">
                <iframe
                  ref={iframeRef}
                  className="markdown-preview-iframe"
                  title="MACD指标使用详解"
                  style={{
                    width: '100%',
                    height: '1000px',
                    border: 'none',
                    borderRadius: '8px',
                    backgroundColor: '#ffffff'
                  }}
                />
                
                {!isEditorReady && (
                  <div className="editor-loading">
                    <div className="loading-spinner" />
                    <p>正在加载文档...</p>
                  </div>
                )}
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
};

export default MACDGuideCard;
