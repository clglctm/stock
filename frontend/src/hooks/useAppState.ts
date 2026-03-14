import { useAppContext, useAppActions } from '../contexts/AppContext';

// 自定义 Hook 用于访问应用状态
export const useAppState = () => {
  const { state } = useAppContext();
  const actions = useAppActions();

  return {
    // 状态
    ...state,
    
    // 计算属性
    hasStockInfo: !!(state.stockCode || state.stockName),
    hasFinancialData: !!state.financialData,
    hasSortResults: state.sortResults.magicSort.length > 0,
    isLoading: Object.values(state.loading).some(loading => loading),
    hasError: Object.values(state.error).some(error => !!error),
    
    // 动作
    ...actions,
  };
};

// 特定状态 Hook
export const useModelSelection = () => {
  const { state } = useAppContext();
  const { setModel } = useAppActions();
  
  return {
    selectedModel: state.selectedModel,
    setModel,
  };
};

export const useStockInfo = () => {
  const { state } = useAppContext();
  const { setStockInfo } = useAppActions();
  
  return {
    stockCode: state.stockCode,
    stockName: state.stockName,
    setStockInfo,
  };
};

export const useFinancialData = () => {
  const { state } = useAppContext();
  const { setFinancialData, setLoading, setError } = useAppActions();
  
  return {
    financialData: state.financialData,
    loading: state.loading.financialData,
    error: state.error.financialData,
    setFinancialData,
    setLoading: (loading: boolean) => setLoading('financialData', loading),
    setError: (error: string | null) => setError('financialData', error),
  };
};

export const useSortResults = () => {
  const { state } = useAppContext();
  const { setSortResults, setLoading, setError } = useAppActions();
  
  return {
    sortResults: state.sortResults,
    loading: state.loading.magicSort,
    error: state.error.magicSort,
    setSortResults,
    setLoading: (loading: boolean) => setLoading('magicSort', loading),
    setError: (error: string | null) => setError('magicSort', error),
  };
};

export const useAIAnalysis = () => {
  const { state } = useAppContext();
  const { setAIAnalysis, setLoading, setError } = useAppActions();
  
  return {
    showAIAnalysis: state.showAIAnalysis,
    aiAnalysisResult: state.aiAnalysisResult,
    loading: state.loading.aiAnalysis,
    error: state.error.aiAnalysis,
    setAIAnalysis,
    setLoading: (loading: boolean) => setLoading('aiAnalysis', loading),
    setError: (error: string | null) => setError('aiAnalysis', error),
  };
};

export const useTabNavigation = () => {
  const { state } = useAppContext();
  const { setActiveTab } = useAppActions();
  
  return {
    activeTab: state.activeTab,
    setActiveTab,
  };
};
