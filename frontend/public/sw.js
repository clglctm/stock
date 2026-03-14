/**
 * Service Worker
 * ===============
 * 
 * 功能特性：
 * - 离线缓存管理
 * - 后台同步
 * - 推送通知
 * - 缓存策略
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.4
 * 创建时间: 2025-01-14
 * 更新时间: 2025-10-20 - 强制清除所有缓存，修复批量更新超时问题
 */

const CACHE_NAME = 'stock-analysis-v1.4.0';
const OFFLINE_URL = '/offline.html';

// 需要缓存的资源
const STATIC_ASSETS = [
  '/',
  '/index.html',
  '/static/css/main.css',
  '/static/js/main.js',
  '/manifest.json',
  '/favicon.ico',
];

// 需要缓存的API端点
const API_ENDPOINTS = [
  '/api/health',
  '/api/stock',
  '/api/technical',
];

// 安装事件
self.addEventListener('install', (event) => {
  console.log('🔧 Service Worker 安装中...');
  
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then((cache) => {
        console.log('📦 缓存静态资源...');
        return cache.addAll(STATIC_ASSETS);
      })
      .then(() => {
        console.log('✅ Service Worker 安装完成');
        return self.skipWaiting();
      })
      .catch((error) => {
        console.error('❌ Service Worker 安装失败:', error);
      })
  );
});

// 激活事件
self.addEventListener('activate', (event) => {
  console.log('🚀 Service Worker 激活中...');
  
  event.waitUntil(
    caches.keys()
      .then((cacheNames) => {
        console.log('🔍 发现缓存:', cacheNames);
        return Promise.all(
          cacheNames.map((cacheName) => {
            console.log('🗑️ 强制删除所有缓存:', cacheName);
            return caches.delete(cacheName);
          })
        );
      })
      .then(() => {
        console.log('✅ Service Worker 激活完成 - 所有缓存已清除');
        return self.clients.claim();
      })
      .catch((error) => {
        console.error('❌ Service Worker 激活失败:', error);
      })
  );
});

// 拦截网络请求
self.addEventListener('fetch', (event) => {
  const { request } = event;
  const url = new URL(request.url);
  
  // 只处理同源请求
  if (url.origin !== location.origin) {
    return;
  }
  
  // 根据请求类型选择缓存策略
  if (isStaticAsset(request)) {
    event.respondWith(cacheFirst(request));
  } else if (isAPIRequest(request)) {
    event.respondWith(networkFirst(request));
  } else if (isNavigationRequest(request)) {
    event.respondWith(navigationHandler(request));
  }
});

// 后台同步事件
self.addEventListener('sync', (event) => {
  console.log('🔄 后台同步事件:', event.tag);
  
  if (event.tag === 'background-sync') {
    event.waitUntil(doBackgroundSync());
  }
});

// 推送事件
self.addEventListener('push', (event) => {
  console.log('📱 收到推送消息');
  
  const options = {
    body: '您有新的股票分析报告',
    icon: '/favicon.ico',
    badge: '/favicon.ico',
    vibrate: [100, 50, 100],
    data: {
      dateOfArrival: Date.now(),
      primaryKey: 1
    },
    actions: [
      {
        action: 'explore',
        title: '查看详情',
        icon: '/favicon.ico'
      },
      {
        action: 'close',
        title: '关闭',
        icon: '/favicon.ico'
      }
    ]
  };
  
  event.waitUntil(
    self.registration.showNotification('股票分析系统', options)
  );
});

// 通知点击事件
self.addEventListener('notificationclick', (event) => {
  console.log('🔔 通知被点击:', event.action);
  
  event.notification.close();
  
  if (event.action === 'explore') {
    event.waitUntil(
      clients.openWindow('/')
    );
  }
});

// 消息事件
self.addEventListener('message', (event) => {
  console.log('📨 收到消息:', event.data);
  
  const { type, data } = event.data;
  
  switch (type) {
    case 'SKIP_WAITING':
      self.skipWaiting();
      break;
    case 'GET_CACHE_SIZE':
      getCacheSize().then(size => {
        event.ports[0].postMessage({ type: 'CACHE_SIZE', size });
      });
      break;
    case 'CLEAR_CACHE':
      clearCache().then(() => {
        event.ports[0].postMessage({ type: 'CACHE_CLEARED' });
      });
      break;
  }
});

// 判断是否为静态资源
function isStaticAsset(request) {
  return STATIC_ASSETS.includes(request.url) ||
         request.url.includes('/static/') ||
         /\.(css|js|png|jpg|jpeg|gif|svg|woff|woff2|ttf|eot)$/.test(request.url);
}

// 判断是否为API请求
function isAPIRequest(request) {
  return API_ENDPOINTS.some(endpoint => request.url.includes(endpoint)) ||
         request.url.includes('/api/');
}

// 判断是否为导航请求
function isNavigationRequest(request) {
  return request.mode === 'navigate';
}

// 缓存优先策略
async function cacheFirst(request) {
  try {
    const cachedResponse = await caches.match(request);
    if (cachedResponse) {
      return cachedResponse;
    }
    
    const networkResponse = await fetch(request);
    
    if (networkResponse.ok) {
      const cache = await caches.open(CACHE_NAME);
      await cache.put(request, networkResponse.clone());
    }
    
    return networkResponse;
  } catch (error) {
    console.error('❌ 缓存优先策略失败:', error);
    return new Response('离线模式', { status: 503 });
  }
}

// 网络优先策略
async function networkFirst(request) {
  try {
    const networkResponse = await fetch(request);
    
    if (networkResponse.ok) {
      const cache = await caches.open(CACHE_NAME);
      await cache.put(request, networkResponse.clone());
    }
    
    return networkResponse;
  } catch (error) {
    const cachedResponse = await caches.match(request);
    if (cachedResponse) {
      return cachedResponse;
    }
    
    throw error;
  }
}

// 导航请求处理
async function navigationHandler(request) {
  try {
    const networkResponse = await fetch(request);
    return networkResponse;
  } catch (error) {
    const cachedResponse = await caches.match(request);
    if (cachedResponse) {
      return cachedResponse;
    }
    
    // 返回离线页面
    const offlineResponse = await caches.match(OFFLINE_URL);
    if (offlineResponse) {
      return offlineResponse;
    }
    
    return new Response('离线模式', { status: 503 });
  }
}

// 后台同步
async function doBackgroundSync() {
  try {
    console.log('🔄 执行后台同步...');
    
    // 这里可以实现具体的同步逻辑
    // 例如同步离线数据到服务器
    
    const response = await fetch('/api/sync', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        timestamp: Date.now(),
        type: 'background-sync'
      })
    });
    
    if (response.ok) {
      console.log('✅ 后台同步成功');
      
      // 通知主线程同步完成
      self.clients.matchAll().then(clients => {
        clients.forEach(client => {
          client.postMessage({
            type: 'sync-completed',
            data: { timestamp: Date.now() }
          });
        });
      });
    } else {
      throw new Error(`同步失败: ${response.status}`);
    }
    
  } catch (error) {
    console.error('❌ 后台同步失败:', error);
    
    // 通知主线程同步失败
    self.clients.matchAll().then(clients => {
      clients.forEach(client => {
        client.postMessage({
          type: 'sync-failed',
          data: { error: error.message }
        });
      });
    });
    
    throw error;
  }
}

// 获取缓存大小
async function getCacheSize() {
  try {
    const cache = await caches.open(CACHE_NAME);
    const keys = await cache.keys();
    let totalSize = 0;
    
    for (const key of keys) {
      const response = await cache.match(key);
      if (response) {
        const blob = await response.blob();
        totalSize += blob.size;
      }
    }
    
    return totalSize;
  } catch (error) {
    console.error('❌ 获取缓存大小失败:', error);
    return 0;
  }
}

// 清理缓存
async function clearCache() {
  try {
    const cacheNames = await caches.keys();
    await Promise.all(cacheNames.map(name => caches.delete(name)));
    console.log('✅ 缓存已清理');
  } catch (error) {
    console.error('❌ 清理缓存失败:', error);
    throw error;
  }
}

console.log('🚀 Service Worker 已加载');
