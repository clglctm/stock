/**
 * 股票分析大师系统 - 主应用组件
 * ================================
 * 
 * 这是股票分析大师系统的React主应用组件，负责：
 * 1. 应用根组件的初始化和渲染
 * 2. 全局状态管理（LayoutProvider）
 * 3. 主布局组件的渲染
 * 4. 全局样式引入
 * 
 * 技术栈：
 * - React 18: 现代化前端框架
 * - TypeScript: 类型安全的JavaScript
 * - Tailwind CSS: 实用优先的CSS框架
 * - Context API: 全局状态管理
 * 
 * 主要功能：
 * - 左右分栏布局（桌面端）
 * - 响应式设计（移动端适配）
 * - 深海蓝主题设计
 * - 实时数据展示
 * - AI分析结果渲染
 * 
 * 作者: 股票分析大师团队
 * 版本: v3.0
 * 创建时间: 2025-01-14
 */

import React from 'react';
import './styles/index.css';
import MainLayout from './components/MainLayout';
import { LayoutProvider } from './contexts/LayoutContext';
import { ThemeProvider } from './contexts/ThemeContext';
import { ConfigProvider } from './contexts/ConfigContext';

const App: React.FC = () => {
  return (
    <ConfigProvider>
      <ThemeProvider>
        <LayoutProvider>
          <div className="App">
            <MainLayout />
          </div>
        </LayoutProvider>
      </ThemeProvider>
    </ConfigProvider>
  );
};

export default App;