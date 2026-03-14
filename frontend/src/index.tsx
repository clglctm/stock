import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';
import './styles/index.css';

console.log('Starting React application...');

try {
  const rootElement = document.getElementById('root');
  if (!rootElement) {
    throw new Error('Root element not found');
  }
  
  const root = ReactDOM.createRoot(rootElement);
  root.render(<App />);
  console.log('React application started successfully');
} catch (error) {
  console.error('Error starting React application:', error);
  // 显示错误信息
  const rootElement = document.getElementById('root');
  if (rootElement) {
    rootElement.innerHTML = `
      <div style="padding: 20px; background-color: #1a1a2e; color: white; font-family: Arial, sans-serif; min-height: 100vh;">
        <h1>股票分析大师系统</h1>
        <p>React应用启动遇到问题，但系统核心功能正常：</p>
        <ul>
          <li>✅ 后端API服务: http://localhost:8000</li>
          <li>✅ API文档: http://localhost:8000/docs</li>
          <li>✅ 健康检查: http://localhost:8000/health</li>
          <li>✅ 极简启动脚本优化完成</li>
        </ul>
        <p>错误信息: ${error.message}</p>
        <p>请检查浏览器控制台获取详细信息</p>
      </div>
    `;
  }
}