import { useState, useCallback, useEffect } from 'react';
import { 
  sortResultsService, 
  SortResult,
} from '../services/sortResultsService';

// 排序类型
export type SortType = 'magicSort' | 'roc' | 'roe';

// 排序结果状态接口
export interface SortResultsState {
  // 数据状态
  magicSort: SortResult[];
  roc: SortResult[];
  roe: SortResult[];
  
  
  // 加载状态
  loading: boolean;
  loadingMagicSort: boolean;
  loadingRoc: boolean;
  loadingRoe: boolean;
  
  // 错误状态
  error: string | null;
  
  // 分页状态
  currentPage: Record<SortType, number>;
  pageSize: Record<SortType, number>;
  totalPages: Record<SortType, number>;
  
  // 搜索状态
  searchQuery: string;
  
  // 当前选中的股票
  selectedStock: SortResult | null;
  
  // 是否显示详情面板
  showDetailPanel: boolean;
}

// 排序结果Hook
export const useSortResults = () => {
  // 初始状态
  const [state, setState] = useState<SortResultsState>({
    magicSort: [],
    roc: [],
    roe: [],
    loading: false,
    loadingMagicSort: false,
    loadingRoc: false,
    loadingRoe: false,
    error: null,
    currentPage: {
      magicSort: 1,
      roc: 1,
      roe: 1,
    },
    pageSize: {
      magicSort: 50,
      roc: 50,
      roe: 50,
    },
    totalPages: {
      magicSort: 0,
      roc: 0,
      roe: 0,
    },
    searchQuery: '',
    selectedStock: null,
    showDetailPanel: false,
  });

  // 更新状态辅助函数
  const updateState = useCallback((updates: Partial<SortResultsState>) => {
    setState(prev => ({ ...prev, ...updates }));
  }, []);

  // 设置错误
  const setError = useCallback((error: string | null) => {
    updateState({ error });
  }, [updateState]);

  // 设置加载状态
  const setLoading = useCallback((loading: boolean, type?: SortType) => {
    if (type) {
      updateState({ [`loading${type.charAt(0).toUpperCase() + type.slice(1)}`]: loading });
    } else {
      updateState({ loading });
    }
  }, [updateState]);

  // 获取排序结果
  const fetchSortResults = useCallback(async (
    sortType: SortType,
    page: number = 1,
    limit: number = 50,
    search?: string,
    forceRefresh: boolean = false,
  ) => {
    try {
      setLoading(true, sortType);
      setError(null);

      const response = await sortResultsService.getSortResults(sortType, page, limit, search, forceRefresh);
      
      // 更新对应类型的数据
      const updates: Partial<SortResultsState> = {
        [sortType]: response.data,
        currentPage: {
          ...state.currentPage,
          [sortType]: response.statistics.page,
        },
        pageSize: {
          ...state.pageSize,
          [sortType]: response.statistics.limit,
        },
        totalPages: {
          ...state.totalPages,
          [sortType]: response.statistics.total_pages,
        },
      };

      updateState(updates);
      
      return response;
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : '获取排序结果失败';
      setError(errorMessage);
      console.error('获取排序结果错误:', error);
      throw error;
    } finally {
      setLoading(false, sortType);
    }
  }, [state.currentPage, state.pageSize, state.totalPages, setLoading, setError, updateState]);


  // 搜索股票
  const searchStocks = useCallback(async (query: string, sortType: SortType = 'magicSort') => {
    try {
      setLoading(true, sortType);
      setError(null);

      const results = await sortResultsService.searchStocks(query, sortType);
      
      updateState({
        [sortType]: results,
        searchQuery: query,
        currentPage: {
          ...state.currentPage,
          [sortType]: 1, // 重置到第一页
        },
      });
      
      return results;
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : '搜索股票失败';
      setError(errorMessage);
      console.error('搜索股票错误:', error);
      throw error;
    } finally {
      setLoading(false, sortType);
    }
  }, [state.currentPage, setLoading, setError, updateState]);

  // 刷新数据
  const refreshData = useCallback(async (sortType?: SortType, forceRefresh: boolean = true) => {
    try {
      if (sortType) {
        // 刷新特定类型的数据
        await fetchSortResults(sortType, state.currentPage[sortType], state.pageSize[sortType], state.searchQuery, forceRefresh);
        // 清除该类型的缓存
        sortResultsService.clearCacheForType(sortType);
      } else {
        // 刷新所有数据
        await Promise.all([
          fetchSortResults('magicSort', state.currentPage.magicSort, state.pageSize.magicSort, state.searchQuery, forceRefresh),
          fetchSortResults('roc', state.currentPage.roc, state.pageSize.roc, state.searchQuery, forceRefresh),
          fetchSortResults('roe', state.currentPage.roe, state.pageSize.roe, state.searchQuery, forceRefresh),
        ]);
        // 清除所有缓存
        sortResultsService.clearCache();
      }
    } catch (error) {
      console.error('刷新数据错误:', error);
    }
  }, [
    state.currentPage,
    state.pageSize,
    state.searchQuery,
    fetchSortResults,
  ]);

  // 分页操作
  const goToPage = useCallback(async (sortType: SortType, page: number) => {
    if (page < 1 || page > state.totalPages[sortType]) {
      return;
    }

    try {
      await fetchSortResults(sortType, page, state.pageSize[sortType], state.searchQuery);
    } catch (error) {
      console.error('分页操作错误:', error);
    }
  }, [state.totalPages, state.pageSize, state.searchQuery, fetchSortResults]);

  // 改变页面大小
  const changePageSize = useCallback(async (sortType: SortType, size: number) => {
    try {
      await fetchSortResults(sortType, 1, size, state.searchQuery);
    } catch (error) {
      console.error('改变页面大小错误:', error);
    }
  }, [state.searchQuery, fetchSortResults]);

  // 选择股票
  const selectStock = useCallback((stock: SortResult | null) => {
    updateState({
      selectedStock: stock,
      showDetailPanel: stock !== null,
    });
  }, [updateState]);

  // 关闭详情面板
  const closeDetailPanel = useCallback(() => {
    updateState({
      selectedStock: null,
      showDetailPanel: false,
    });
  }, [updateState]);

  // 清除搜索
  const clearSearch = useCallback(async (sortType: SortType = 'magicSort') => {
    try {
      await fetchSortResults(sortType, 1, state.pageSize[sortType]);
      updateState({ searchQuery: '' });
    } catch (error) {
      console.error('清除搜索错误:', error);
    }
  }, [state.pageSize, fetchSortResults, updateState]);

  // 获取排序摘要
  const getSortSummary = useCallback((sortType: SortType) => {
    const results = state[sortType];
    return sortResultsService.getSortSummary(results, sortType);
  }, [state]);

  // 检查是否有数据
  const hasData = useCallback((sortType?: SortType) => {
    if (sortType) {
      return state[sortType].length > 0;
    }
    return state.magicSort.length > 0 || state.roc.length > 0 || state.roe.length > 0;
  }, [state]);

  // 检查是否正在加载
  const isLoading = useCallback((sortType?: SortType) => {
    if (sortType) {
      return state[`loading${sortType.charAt(0).toUpperCase() + sortType.slice(1)}` as keyof SortResultsState] as boolean;
    }
    return state.loading;
  }, [state]);

  // 设置初始数据
  const setInitialData = useCallback((data: {
    magicSort: SortResult[];
    roc: SortResult[];
    roe: SortResult[];
  }) => {
    updateState({
      magicSort: data.magicSort || [],
      roc: data.roc || [],
      roe: data.roe || [],
      loading: false,
      loadingMagicSort: false,
      loadingRoc: false,
      loadingRoe: false,
      error: null,
    });
  }, [updateState]);

  // 重置状态
  const resetState = useCallback(() => {
    setState({
      magicSort: [],
      roc: [],
      roe: [],
      loading: false,
      loadingMagicSort: false,
      loadingRoc: false,
      loadingRoe: false,
      error: null,
      currentPage: {
        magicSort: 1,
        roc: 1,
        roe: 1,
      },
      pageSize: {
        magicSort: 50,
        roc: 50,
        roe: 50,
      },
      totalPages: {
        magicSort: 0,
        roc: 0,
        roe: 0,
      },
      searchQuery: '',
      selectedStock: null,
      showDetailPanel: false,
    });
    sortResultsService.clearCache();
  }, []);

  // 重置到加载状态
  const resetToLoadingState = useCallback(() => {
    setState(prev => ({
      ...prev,
      magicSort: [],
      roc: [],
      roe: [],
      loading: true,
      loadingMagicSort: true,
      loadingRoc: true,
      loadingRoe: true,
      error: null,
      selectedStock: null,
      showDetailPanel: false,
    }));
    sortResultsService.clearCache();
  }, []);

  // 清空所有数据
  const clearAllData = useCallback(() => {
    setState(prev => ({
      ...prev,
      magicSort: [],
      roc: [],
      roe: [],
      error: null,
      selectedStock: null,
      showDetailPanel: false,
    }));
    sortResultsService.clearCache();
  }, []);

  // 设置加载状态
  const setLoadingState = useCallback((loading: boolean, type?: SortType) => {
    if (type) {
      updateState({ [`loading${type.charAt(0).toUpperCase() + type.slice(1)}`]: loading });
    } else {
      updateState({ loading });
    }
  }, [updateState]);

  // 初始化加载 - 只有在没有数据时才自动获取
  useEffect(() => {
    const initializeData = async () => {
      // 只有在没有任何数据且不在加载状态时才自动获取所有排序数据
      if (state.magicSort.length === 0 && state.roc.length === 0 && state.roe.length === 0 && !state.loading) {
        try {
          // 并行加载所有三种排序数据
          await Promise.all([
            fetchSortResults('magicSort'),
            fetchSortResults('roc'),
            fetchSortResults('roe'),
          ]);
        } catch (error) {
          console.error('初始化数据错误:', error);
        }
      }
    };

    initializeData();
  }, [fetchSortResults, state.magicSort.length, state.roc.length, state.roe.length, state.loading]); // 添加loading状态依赖

  return {
    // 状态
    ...state,
    
    // 操作方法
    fetchSortResults,
    searchStocks,
    refreshData,
    goToPage,
    changePageSize,
    selectStock,
    closeDetailPanel,
    clearSearch,
    getSortSummary,
    hasData,
    isLoading,
    resetState,
    setInitialData,
    resetToLoadingState,
    clearAllData,
    setLoadingState,
    
    // 辅助方法
    setError,
    setLoading,
  };
};

export default useSortResults;
