/**
 * MCP (Model Context Protocol) 前端服务
 * ===================================
 * 
 * 提供实时网络信息搜索功能
 * 主要用于行业分析时获取最新的市场信息
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-15
 */

const API_BASE_URL = 'http://127.0.0.1:8000' || 'http://127.0.0.1:8000';

// MCP搜索结果接口
export interface MCPSearchResult {
  success: boolean;
  industry_name?: string;
  comprehensive_info?: {
    industry_name: string;
    search_summary: string;
    key_findings: string[];
    market_trends: string[];
    investment_opportunities: string[];
    risk_factors: string[];
    recent_news: Array<{
      title: string;
      url: string;
      content: string;
      score: number;
      published_date: string;
    }>;
    search_timestamp: string;
  };
  raw_results?: any[];
  error?: string;
  timestamp: string;
}

// MCP连接测试结果接口
export interface MCPTestResult {
  success: boolean;
  message: string;
  api_key?: string;
  base_url?: string;
  test_result?: any;
}

class MCPService {
  private baseURL: string;

  constructor(baseURL: string = API_BASE_URL) {
    this.baseURL = baseURL;
  }

  /**
   * 测试MCP连接
   */
  async testConnection(): Promise<MCPTestResult> {
    try {
      console.log('测试MCP连接...');
      
      const response = await fetch(`${this.baseURL}/api/v1/analysis/mcp/test`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const result = await response.json();
      console.log('MCP连接测试结果:', result);
      
      return result.data || result;
    } catch (error) {
      console.error('MCP连接测试失败:', error);
      return {
        success: false,
        message: `MCP连接测试失败: ${error instanceof Error ? error.message : '未知错误'}`
      };
    }
  }

  /**
   * 搜索行业信息
   */
  async searchIndustryInfo(
    industryName: string,
    searchDepth: 'basic' | 'advanced' = 'basic',
    maxResults: number = 10
  ): Promise<MCPSearchResult> {
    try {
      console.log(`搜索行业信息: ${industryName}`);
      
      const response = await fetch(`${this.baseURL}/api/v1/analysis/mcp/search-industry`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          industry_name: industryName,
          search_depth: searchDepth,
          max_results: maxResults
        }),
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const result = await response.json();
      console.log('行业信息搜索结果:', result);
      
      return result.data || result;
    } catch (error) {
      console.error('搜索行业信息失败:', error);
      return {
        success: false,
        error: `搜索行业信息失败: ${error instanceof Error ? error.message : '未知错误'}`,
        timestamp: new Date().toISOString()
      };
    }
  }

  /**
   * 格式化搜索结果用于显示
   */
  formatSearchResults(searchResult: MCPSearchResult): string {
    if (!searchResult.success || !searchResult.comprehensive_info) {
      return '暂无实时信息';
    }

    const info = searchResult.comprehensive_info;
    let formatted = '';

    // 市场概况
    if (info.search_summary) {
      formatted += `## 📊 市场概况\n${info.search_summary}\n\n`;
    }

    // 关键发现
    if (info.key_findings && info.key_findings.length > 0) {
      formatted += `## 🔍 关键发现\n`;
      info.key_findings.forEach(finding => {
        formatted += `- ${finding}\n`;
      });
      formatted += '\n';
    }

    // 市场趋势
    if (info.market_trends && info.market_trends.length > 0) {
      formatted += `## 📈 市场趋势\n`;
      info.market_trends.forEach(trend => {
        formatted += `- ${trend}\n`;
      });
      formatted += '\n';
    }

    // 投资机会
    if (info.investment_opportunities && info.investment_opportunities.length > 0) {
      formatted += `## 💡 投资机会\n`;
      info.investment_opportunities.forEach(opportunity => {
        formatted += `- ${opportunity}\n`;
      });
      formatted += '\n';
    }

    // 风险因素
    if (info.risk_factors && info.risk_factors.length > 0) {
      formatted += `## ⚠️ 风险因素\n`;
      info.risk_factors.forEach(risk => {
        formatted += `- ${risk}\n`;
      });
      formatted += '\n';
    }

    // 最新资讯
    if (info.recent_news && info.recent_news.length > 0) {
      formatted += `## 📰 最新资讯\n`;
      info.recent_news.slice(0, 3).forEach((news, index) => {
        formatted += `${index + 1}. **${news.title}**\n`;
        formatted += `   - ${news.content.substring(0, 100)}...\n`;
        formatted += `   - 来源: ${news.url}\n\n`;
      });
    }

    return formatted;
  }

  /**
   * 获取搜索状态信息
   */
  getSearchStatus(searchResult: MCPSearchResult): {
    status: 'success' | 'error' | 'loading';
    message: string;
    hasData: boolean;
  } {
    if (!searchResult.success) {
      return {
        status: 'error',
        message: searchResult.error || '搜索失败',
        hasData: false
      };
    }

    if (searchResult.comprehensive_info) {
      return {
        status: 'success',
        message: '实时信息获取成功',
        hasData: true
      };
    }

    return {
      status: 'loading',
      message: '正在搜索实时信息...',
      hasData: false
    };
  }
}

// 创建全局MCP服务实例
export const mcpService = new MCPService();

// 导出服务类
export default MCPService;
