---
name: 对外接口专家记忆
description: CLI 工具、MCP 接口、外部对接记录
type: project
---

# 对外接口专家记忆

## 职责范围

- CLI 工具开发
- MCP 接口开发
- 外部系统对接
- API 文档编写

## 当前状态

**阶段**: 待启动（2026-04-03）

## 计划工作

### 第一阶段：CLI 工具开发

**功能设计**:
1. **股票预测 CLI**
   ```bash
   # KNN 预测
   stock-cli knn predict --stock 000001 --days 3

   # LSTM 预测
   stock-cli lstm predict --stock 000001 --days 3

   # DQN 预测
   stock-cli dqn predict --stock 000001
   ```

2. **批量预测 CLI**
   ```bash
   # KNN 批量预测
   stock-cli knn batch --stocks 000001,000002,600519

   # LSTM 批量预测
   stock-cli lstm batch --all
   ```

3. **模型管理 CLI**
   ```bash
   # 列出模型
   stock-cli lstm models --stock 000001

   # 删除模型
   stock-cli lstm delete --stock 000001 --version v20260403
   ```

### 第二阶段：MCP 接口开发

**MCP Server 设计**:
1. **股票数据 MCP**
   - 获取股票基本信息
   - 获取 K 线数据
   - 获取技术指标

2. **预测服务 MCP**
   - KNN 预测接口
   - LSTM 预测接口
   - DQN 预测接口

3. **模型管理 MCP**
   - 训练模型
   - 查询模型状态
   - 删除模型

### 第三阶段：外部系统对接

**对接目标**:
1. **OpenClaw**
   - 提供股票数据 API
   - 提供预测结果 API

2. **其他 AI 工具**
   - MCP 协议支持
   - REST API 支持

### 第四阶段：API 文档编写

**文档内容**:
1. API 端点说明
2. 请求/响应格式
3. 错误码说明
4. 使用示例

**文档格式**:
- OpenAPI/Swagger 规范
- Markdown 文档
- Postman 集合

## 技术要点

### CLI 工具框架

```python
# backend/cli/main.py
import typer

app = typer.Typer()

@app.command()
def predict(stock_code: str, days: int = 3):
    """执行预测"""
    pass

@app.command()
def batch(stocks: List[str]):
    """批量预测"""
    pass

if __name__ == "__main__":
    app()
```

### MCP Server 框架

```python
# backend/mcp_server/main.py
from mcp.server import Server

server = Server("stock-analysis")

@server.tool("predict_knn")
async def predict_knn(stock_code: str, days: int):
    """KNN 预测"""
    pass

@server.tool("predict_lstm")
async def predict_lstm(stock_code: str, days: int):
    """LSTM 预测"""
    pass
```

## 待办事项

1. [ ] CLI 工具框架搭建
2. [ ] MCP Server 框架搭建
3. [ ] 外部系统对接需求分析
4. [ ] API 文档编写

## 相关文档

- 待创建

---
**最后更新**: 2026-04-03
**下次更新**: CLI 工具完成后
