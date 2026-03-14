import React, { createContext, useContext, useReducer, ReactNode } from 'react';

// 状态接口定义
export interface FinancialData {
  stock_code: string;
  stock_name: string;
  market_cap: number;
  net_profit: number;
  fixed_assets: number;
  accounts_receivable: number;
  other_receivables: number;
  prepaid_expenses: number;
  inventory: number;
  current_liabilities: number;
  short_term_debt: number;
  non_current_liabilities: number;
  notes_payable: number;
  long_term_debt: number;
  bonds_payable: number;
  cash_and_equivalents: number;
  trading_securities: number;
  closing_price: number;
  highest_price: number;
  lowest_price: number;
  trading_volume: number;
  
  // 数据质量信息
  data_source?: string;
  data_quality_score?: number;
  data_freshness?: string;
  industry?: string;
  timestamp?: string;
  updated_at?: string;
  
  // 验证信息
  validation_info?: {
    is_valid: boolean;
    anomalies?: string[];
  };
  
  // 计算字段
  roc_value?: number;
  roe_value?: number;
  
  // 兼容字段
  price?: number;
  volume?: number;
  symbol?: string;
  name?: string;
  high?: number;
  low?: number;
  open?: number;
  previousClose?: number;
  change_percent?: number;
}

export interface SortResult {
  sequence_number: number;
  stock_code: string;
  stock_name: string;
  value: number;
  // 神奇排序相关字段
  roc_value?: number;
  roe_value?: number;
  roc_rank?: number;
  roe_rank?: number;
  magic_rank?: number;
  magic_score?: number;
  total_stocks?: number;
  // 后端返回的额外字段
  id?: number;
  created_at?: string;
  updated_at?: string;
}

export interface AppState {
  // AI模型选择
  selectedModel: 'deepseek' | 'qwen';
  
  // 股票信息
  stockCode: string;
  stockName: string;
  
  // 财务数据
  financialData: FinancialData | null;
  
  // 排序结果
  sortResults: {
    magicSort: SortResult[];
    roc: SortResult[];
    roe: SortResult[];
  };
  
  // UI状态
  activeTab: 'magicSort' | 'roc' | 'roe';
  showAIAnalysis: boolean;
  aiAnalysisResult: string | null;
  
  // 加载状态
  loading: {
    financialData: boolean;
    magicSort: boolean;
    aiAnalysis: boolean;
  };
  
  // 错误状态
  error: {
    financialData: string | null;
    magicSort: string | null;
    aiAnalysis: string | null;
  };
}

// 动作类型
export type AppAction =
  | { type: 'SET_MODEL'; payload: 'deepseek' | 'qwen' }
  | { type: 'SET_STOCK_INFO'; payload: { code: string; name: string } }
  | { type: 'SET_FINANCIAL_DATA'; payload: FinancialData | null }
  | { type: 'SET_SORT_RESULTS'; payload: { magicSort: SortResult[]; roc: SortResult[]; roe: SortResult[] } }
  | { type: 'SET_ACTIVE_TAB'; payload: 'magicSort' | 'roc' | 'roe' }
  | { type: 'SET_AI_ANALYSIS'; payload: { show: boolean; result: string | null } }
  | { type: 'SET_LOADING'; payload: { type: keyof AppState['loading']; loading: boolean } }
  | { type: 'SET_ERROR'; payload: { type: keyof AppState['error']; error: string | null } }
  | { type: 'RESET_STATE' };

// 初始状态
const initialState: AppState = {
  selectedModel: 'deepseek', // 这个值现在会被ConfigContext覆盖
  stockCode: '',
  stockName: '',
  financialData: null,
  sortResults: {
    magicSort: [],
    roc: [],
    roe: [],
  },
  activeTab: 'magicSort',
  showAIAnalysis: false,
  aiAnalysisResult: null,
  loading: {
    financialData: false,
    magicSort: false,
    aiAnalysis: false,
  },
  error: {
    financialData: null,
    magicSort: null,
    aiAnalysis: null,
  },
};

// 状态 reducer
const appReducer = (state: AppState, action: AppAction): AppState => {
  switch (action.type) {
    case 'SET_MODEL':
      return {
        ...state,
        selectedModel: action.payload,
      };
    
    case 'SET_STOCK_INFO':
      return {
        ...state,
        stockCode: action.payload.code,
        stockName: action.payload.name,
      };
    
    case 'SET_FINANCIAL_DATA':
      return {
        ...state,
        financialData: action.payload,
        error: {
          ...state.error,
          financialData: null,
        },
      };
    
    case 'SET_SORT_RESULTS':
      return {
        ...state,
        sortResults: action.payload,
        error: {
          ...state.error,
          magicSort: null,
        },
      };
    
    case 'SET_ACTIVE_TAB':
      return {
        ...state,
        activeTab: action.payload,
      };
    
    case 'SET_AI_ANALYSIS':
      return {
        ...state,
        showAIAnalysis: action.payload.show,
        aiAnalysisResult: action.payload.result,
        error: {
          ...state.error,
          aiAnalysis: null,
        },
      };
    
    case 'SET_LOADING':
      return {
        ...state,
        loading: {
          ...state.loading,
          [action.payload.type]: action.payload.loading,
        },
      };
    
    case 'SET_ERROR':
      return {
        ...state,
        error: {
          ...state.error,
          [action.payload.type]: action.payload.error,
        },
      };
    
    case 'RESET_STATE':
      return initialState;
    
    default:
      return state;
  }
};

// Context 创建
const AppContext = createContext<{
  state: AppState;
  dispatch: React.Dispatch<AppAction>;
} | null>(null);

// Provider 组件
export const AppProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [state, dispatch] = useReducer(appReducer, initialState);

  return (
    <AppContext.Provider value={{ state, dispatch }}>
      {children}
    </AppContext.Provider>
  );
};

// Hook 使用
export const useAppContext = () => {
  const context = useContext(AppContext);
  if (!context) {
    throw new Error('useAppContext must be used within an AppProvider');
  }
  return context;
};

// 便捷的 action creators
export const useAppActions = () => {
  const { dispatch } = useAppContext();

  return {
    setModel: (model: 'deepseek' | 'qwen') => 
      dispatch({ type: 'SET_MODEL', payload: model }),
    
    setStockInfo: (code: string, name: string) => 
      dispatch({ type: 'SET_STOCK_INFO', payload: { code, name } }),
    
    setFinancialData: (data: FinancialData | null) => 
      dispatch({ type: 'SET_FINANCIAL_DATA', payload: data }),
    
    setSortResults: (results: { magicSort: SortResult[]; roc: SortResult[]; roe: SortResult[] }) => 
      dispatch({ type: 'SET_SORT_RESULTS', payload: results }),
    
    setActiveTab: (tab: 'magicSort' | 'roc' | 'roe') => 
      dispatch({ type: 'SET_ACTIVE_TAB', payload: tab }),
    
    setAIAnalysis: (show: boolean, result: string | null = null) => 
      dispatch({ type: 'SET_AI_ANALYSIS', payload: { show, result } }),
    
    setLoading: (type: keyof AppState['loading'], loading: boolean) => 
      dispatch({ type: 'SET_LOADING', payload: { type, loading } }),
    
    setError: (type: keyof AppState['error'], error: string | null) => 
      dispatch({ type: 'SET_ERROR', payload: { type, error } }),
    
    resetState: () => 
      dispatch({ type: 'RESET_STATE' }),
  };
};
