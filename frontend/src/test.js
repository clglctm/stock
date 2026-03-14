console.log('Test script loading...');

// 简单的DOM操作测试
document.addEventListener('DOMContentLoaded', function() {
  console.log('DOM loaded');
  
  const root = document.getElementById('root');
  if (root) {
    console.log('Root element found');
    root.innerHTML = `
      <div style="padding: 20px; background-color: #1a1a2e; color: white; min-height: 100vh; font-family: Arial, sans-serif;">
        <h1>股票分析大师系统</h1>
        <p>JavaScript测试 - 如果你看到这个，说明JavaScript正常工作</p>
        <p>当前时间: ${new Date().toLocaleString()}</p>
        <p>测试状态: JavaScript模块加载成功</p>
      </div>
    `;
    console.log('Content inserted into root');
  } else {
    console.error('Root element not found');
  }
});
