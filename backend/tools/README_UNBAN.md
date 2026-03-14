# AkShare IP封禁解除指南

## 概述

当AkShare API返回错误或空数据时，可能是IP被封禁。本指南提供了诊断和解除封禁的方法。

## 快速诊断

### 方法1: 使用诊断工具（推荐）

```bash
cd backend
python tools/unban_akshare.py
```

这个工具会：
1. 检查当前封禁状态
2. 测试多个AkShare API的可用性
3. 提供解除封禁的建议
4. 可选：重置封禁检测器状态

### 方法2: 快速恢复测试

```bash
cd backend
python tools/test_akshare_recovery.py
```

这个脚本会快速测试AkShare是否已恢复正常。

## 解除封禁的方法

### 方法1: 等待自动恢复（最简单）

**适用情况**: 临时封禁（最常见）

**操作步骤**:
1. 停止所有对AkShare的请求
2. 等待 2-24 小时
3. 使用 `test_akshare_recovery.py` 测试是否恢复

**优点**: 
- 无需任何操作
- 系统会自动切换到备用数据源（TuShare）

**缺点**: 
- 需要等待时间

### 方法2: 更换网络/IP地址

**适用情况**: 家庭网络或移动网络

**操作步骤**:

#### 家庭网络（路由器）
```bash
# 1. 重启路由器（拔掉电源，等待30秒后重新插上）
# 2. 等待路由器重新分配IP地址（通常需要几分钟）
# 3. 测试是否恢复
python tools/test_akshare_recovery.py
```

#### 移动网络
- 关闭WiFi，使用手机移动数据
- 或使用手机热点连接

#### VPN/代理
- 更换VPN节点
- 使用不同的代理服务器

### 方法3: 使用代理（高级）

**适用情况**: 需要持续使用AkShare且无法更换IP

**配置步骤**:

1. 创建代理配置文件 `backend/config/proxy_config.json`:
```json
{
  "proxies": [
    {
      "http": "http://proxy1.example.com:8080",
      "https": "http://proxy1.example.com:8080",
      "username": "your_username",
      "password": "your_password"
    },
    {
      "http": "http://proxy2.example.com:8080",
      "https": "http://proxy2.example.com:8080"
    }
  ],
  "rotation": true,
  "health_check": true
}
```

2. 修改 `backend/config.json`:
```json
{
  "akshare_anti_ban": {
    "proxy_enabled": true,
    "proxy_config_file": "config/proxy_config.json"
  }
}
```

3. 重启服务

**注意**: 
- 代理需要稳定可靠
- 免费代理可能不稳定
- 建议使用付费代理服务

### 方法4: 使用备用数据源（临时方案）

**适用情况**: 需要立即获取数据，不等待恢复

**操作步骤**:

1. 确保已配置TuShare Token:
```json
{
  "TUSHARE_TOKEN": "your_tushare_token"
}
```

2. 系统会自动切换到TuShare（如果AkShare被封禁）

3. 手动指定使用TuShare:
```python
from app.services.tushare_service import TushareService

service = TushareService()
data = await service.fetch_financials("000063")
```

### 方法5: 降低请求频率

**适用情况**: 频繁请求导致封禁

**操作步骤**:

1. 启用缓存（已默认启用）:
```json
{
  "akshare_anti_ban": {
    "cache_enabled": true,
    "cache_ttl_financial": 86400  // 财务数据缓存24小时
  }
}
```

2. 增加请求间隔:
```json
{
  "akshare_anti_ban": {
    "adaptive_rate_limit": true,
    "min_requests_per_window": 1,  // 降低最小请求数
    "max_requests_per_window": 3   // 降低最大请求数
  }
}
```

3. 检查是否有其他程序在频繁请求AkShare

## 重置封禁检测器

如果系统误判了封禁状态，可以重置检测器：

```python
from app.services.ip_ban_detector import IPBanDetector

detector = IPBanDetector()
detector._mark_recovered()  # 重置为未封禁状态
```

或使用诊断工具：
```bash
python tools/unban_akshare.py
# 选择 "y" 重置检测器状态
```

## 预防封禁的最佳实践

1. **启用缓存**: 减少实时请求次数
2. **使用自适应限流**: 根据成功率动态调整请求频率
3. **避免频繁请求**: 批量操作时增加延迟
4. **使用备用数据源**: 在AkShare不稳定时自动切换
5. **监控请求频率**: 避免超过AkShare的限制

## 检查当前配置

查看当前反封禁配置：

```python
from app.core.config_manager import config_manager

anti_ban_config = config_manager.get_config('akshare_anti_ban', {})
print(anti_ban_config)
```

## 常见问题

### Q: 如何判断是否真的被封禁？

A: 运行诊断工具：
```bash
python tools/unban_akshare.py
```

如果所有API测试都失败，且错误信息包含 "invalid literal" 或 "int()"，很可能是被封禁。

### Q: 封禁会持续多久？

A: 通常几小时到几天不等，取决于：
- 封禁原因（请求频率、违规操作等）
- AkShare的封禁策略
- 建议等待 2-24 小时

### Q: 可以使用多个IP吗？

A: 可以，但需要：
- 配置代理池
- 或使用多个网络环境
- 注意不要同时使用，避免关联封禁

### Q: 系统会自动恢复吗？

A: 系统会：
- 自动检测封禁状态
- 自动切换到备用数据源
- 定期尝试恢复检测
- 但IP封禁本身需要等待或更换IP才能解除

## 技术支持

如果以上方法都无法解决问题，可以：
1. 检查AkShare官方文档和社区
2. 联系AkShare技术支持
3. 考虑使用其他数据源（TuShare、Baostock等）

## 相关文件

- `backend/tools/unban_akshare.py` - 完整诊断工具
- `backend/tools/test_akshare_recovery.py` - 快速恢复测试
- `backend/app/services/ip_ban_detector.py` - IP封禁检测器
- `backend/app/services/akshare_service.py` - AkShare服务（包含反封禁机制）
- `backend/config.json` - 配置文件
