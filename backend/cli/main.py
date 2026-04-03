"""
股票分析 CLI 工具
=================

提供命令行接口用于股票分析、预测和模型管理

安装:
    pip install -r requirements.txt

使用:
    stock-cli --help
    stock-cli server start
    stock-cli predict knn --stock 000001 --days 3
    stock-cli train lstm --stock 000001
    stock-cli data update --stock 000001

作者：CLI 开发团队
版本：v1.0
创建时间：2026-04-03
"""

import typer
import asyncio
from typing import Optional, List

app = typer.Typer(
    name="stock-cli",
    help="股票分析 CLI 工具 - 提供预测、训练、数据管理等功能",
    add_completion=True
)


@app.command()
def version():
    """显示版本号"""
    typer.echo("股票分析 CLI v1.0.0")


# ==================== 服务器管理 ====================

server_app = typer.Typer()
app.add_typer(server_app, name="server", help="服务器管理")


@server_app.command("start")
def server_start(
    host: str = typer.Option("0.0.0.0", "--host", "-h", help="监听主机"),
    port: int = typer.Option(8000, "--port", "-p", help="监听端口"),
    reload: bool = typer.Option(True, "--reload", "-r", help="自动重载")
):
    """启动后端服务器"""
    import uvicorn
    typer.echo(f"启动服务器：http://{host}:{port}")
    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=reload
    )


@server_app.command("status")
def server_status():
    """检查服务器状态"""
    import httpx
    try:
        response = httpx.get("http://localhost:8000/health", timeout=5)
        if response.status_code == 200:
            typer.echo("✓ 服务器运行正常")
        else:
            typer.echo(f"✗ 服务器异常：{response.status_code}")
    except Exception as e:
        typer.echo(f"✗ 服务器未启动：{e}")


# ==================== 预测命令 ====================

predict_app = typer.Typer()
app.add_typer(predict_app, name="predict", help="股票预测")


@predict_app.command("knn")
def predict_knn(
    stock: str = typer.Option(..., "--stock", "-s", help="股票代码"),
    days: int = typer.Option(1, "--days", "-d", help="预测天数"),
    model: str = typer.Option("auto", "--model", "-m", help="模型类型"),
    use_gpu: bool = typer.Option(False, "--gpu", "-g", help="使用 GPU 加速")
):
    """执行 KNN 预测"""
    import httpx

    url = f"http://localhost:8000/api/v1/knn-new/predict"
    params = {
        "stock_code": stock,
        "prediction_days": days,
        "model_type": model,
        "use_gpu": use_gpu
    }

    try:
        response = httpx.get(url, params=params, timeout=30)
        if response.status_code == 200:
            result = response.json()
            typer.echo(f"\n=== KNN 预测结果 ===")
            typer.echo(f"股票代码：{result.get('stock_code', 'N/A')}")
            typer.echo(f"股票名称：{result.get('stock_name', 'N/A')}")
            typer.echo(f"模型类型：{result.get('model_type', 'N/A')}")
            typer.echo(f"执行时间：{result.get('execution_time_ms', 0):.2f}ms")
            typer.echo(f"\n预测详情:")
            for pred in result.get('predictions', []):
                typer.echo(f"  第{pred['day']}天：¥{pred['price']:.2f} ({pred['change_percent']:+.2f}%)")
        else:
            typer.echo(f"✗ 预测失败：{response.status_code}")
            typer.echo(response.text)
    except Exception as e:
        typer.echo(f"✗ 请求失败：{e}")


@predict_app.command("lstm")
def predict_lstm(
    stock: str = typer.Option(..., "--stock", "-s", help="股票代码"),
    days: str = typer.Option("1,2,3", "--days", "-d", help="预测天数，逗号分隔"),
    model_version: Optional[str] = typer.Option(None, "--version", "-v", help="模型版本")
):
    """执行 LSTM 预测"""
    import httpx

    url = f"http://localhost:8000/api/v1/lstm-new/predict"
    params = {
        "stock_code": stock,
        "horizons": days,
    }
    if model_version:
        params["model_version"] = model_version

    try:
        response = httpx.get(url, params=params, timeout=60)
        if response.status_code == 200:
            result = response.json()
            typer.echo(f"\n=== LSTM 预测结果 ===")
            typer.echo(f"股票代码：{result.get('stock_code', 'N/A')}")
            typer.echo(f"股票名称：{result.get('stock_name', 'N/A')}")
            typer.echo(f"模型版本：{result.get('model_version', 'N/A')}")
            typer.echo(f"\n预测详情:")
            for pred in result.get('predictions', []):
                typer.echo(f"  第{pred['horizon']}天：¥{pred['predicted_price']:.2f}")
        else:
            typer.echo(f"✗ 预测失败：{response.status_code}")
    except Exception as e:
        typer.echo(f"✗ 请求失败：{e}")


@predict_app.command("dqn")
def predict_dqn(
    stock: str = typer.Option(..., "--stock", "-s", help="股票代码"),
    model_version: Optional[str] = typer.Option(None, "--version", "-v", help="模型版本")
):
    """执行 DQN 交易动作预测"""
    import httpx

    url = f"http://localhost:8000/api/v1/dqn-new/predict/{stock}"
    params = {}
    if model_version:
        params["model_version"] = model_version

    try:
        response = httpx.get(url, params=params, timeout=30)
        if response.status_code == 200:
            result = response.json()
            typer.echo(f"\n=== DQN 预测结果 ===")
            typer.echo(f"股票代码：{result.get('stock_code', 'N/A')}")
            typer.echo(f"预测动作：{result.get('action_name', 'N/A')}")
            typer.echo(f"置信度：{result.get('confidence', 0):.2%}")
            typer.echo(f"缓存：{'是' if result.get('from_cache') else '否'}")
        else:
            typer.echo(f"✗ 预测失败：{response.status_code}")
    except Exception as e:
        typer.echo(f"✗ 请求失败：{e}")


# ==================== 训练命令 ====================

train_app = typer.Typer()
app.add_typer(train_app, name="train", help="模型训练")


@train_app.command("lstm")
def train_lstm(
    stock: str = typer.Option(..., "--stock", "-s", help="股票代码"),
    period: str = typer.Option("daily", "--period", "-p", help="数据周期"),
    epochs: int = typer.Option(50, "--epochs", "-e", help="训练轮数")
):
    """训练 LSTM 模型"""
    import httpx

    url = f"http://localhost:8000/api/v1/lstm-new/train"
    params = {
        "stock_code": stock,
        "period": period,
        "epochs": epochs
    }

    typer.echo(f"开始训练 LSTM 模型：{stock}")
    try:
        response = httpx.post(url, params=params, timeout=300)
        if response.status_code == 200:
            result = response.json()
            typer.echo(f"✓ 训练完成")
            typer.echo(f"  模型版本：{result.get('version', 'N/A')}")
            typer.echo(f"  训练时间：{result.get('training_time', 0):.2f}秒")
        else:
            typer.echo(f"✗ 训练失败：{response.status_code}")
    except Exception as e:
        typer.echo(f"✗ 请求失败：{e}")


@train_app.command("dqn")
def train_dqn(
    stock: str = typer.Option(..., "--stock", "-s", help="股票代码"),
    timesteps: int = typer.Option(100000, "--timesteps", "-t", help="训练步数")
):
    """训练 DQN 模型"""
    import httpx

    url = f"http://localhost:8000/api/v1/dqn-new/train"
    params = {
        "stock_code": stock,
        "total_timesteps": timesteps
    }

    typer.echo(f"开始训练 DQN 模型：{stock}")
    try:
        response = httpx.post(url, params=params, timeout=600)
        if response.status_code == 200:
            result = response.json()
            typer.echo(f"✓ 数据准备完成")
            typer.echo(f"  训练集大小：{result.get('train_size', 0)}")
            typer.echo(f"  特征数量：{result.get('feature_count', 0)}")
        else:
            typer.echo(f"✗ 训练失败：{response.status_code}")
    except Exception as e:
        typer.echo(f"✗ 请求失败：{e}")


# ==================== 数据管理命令 ====================

data_app = typer.Typer()
app.add_typer(data_app, name="data", help="数据管理")


@data_app.command("update")
def data_update(
    stock: str = typer.Option(..., "--stock", "-s", help="股票代码"),
    period: str = typer.Option("daily", "--period", "-p", help="数据周期"),
    limit: int = typer.Option(500, "--limit", "-l", help="获取条数")
):
    """更新股票数据"""
    typer.echo(f"更新数据：{stock} {period} x {limit}")
    # TODO: 实现数据更新逻辑


@data_app.command("summary")
def data_summary(
    stock: str = typer.Option(..., "--stock", "-s", help="股票代码")
):
    """获取数据摘要"""
    import httpx

    url = f"http://localhost:8000/api/v1/dqn-new/data-summary/{stock}"

    try:
        response = httpx.get(url, timeout=30)
        if response.status_code == 200:
            result = response.json()
            typer.echo(f"\n=== 数据摘要 ===")
            typer.echo(f"股票代码：{result.get('stock_code', 'N/A')}")
            typer.echo(f"数据周期：{result.get('period', 'N/A')}")
            typer.echo(f"记录数量：{result.get('total_records', 0)}")
            stats = result.get('price_stats', {})
            typer.echo(f"当前价格：¥{stats.get('current', 0):.2f}")
            typer.echo(f"价格范围：¥{stats.get('min', 0):.2f} - ¥{stats.get('max', 0):.2f}")
            typer.echo(f"波动率：{result.get('volatility', 0):.2%}")
        else:
            typer.echo(f"✗ 获取失败：{response.status_code}")
    except Exception as e:
        typer.echo(f"✗ 请求失败：{e}")


# ==================== 模型管理命令 ====================

model_app = typer.Typer()
app.add_typer(model_app, name="model", help="模型管理")


@model_app.command("list")
def model_list(
    stock: str = typer.Option(..., "--stock", "-s", help="股票代码"),
    model_type: str = typer.Option("lstm", "--type", "-t", help="模型类型")
):
    """列出模型"""
    import httpx

    if model_type == "lstm":
        url = f"http://localhost:8000/api/v1/lstm-new/models/{stock}/daily"
    elif model_type == "dqn":
        url = f"http://localhost:8000/api/v1/dqn-new/models/{stock}"
    else:
        typer.echo(f"✗ 不支持的模型类型：{model_type}")
        return

    try:
        response = httpx.get(url, timeout=30)
        if response.status_code == 200:
            result = response.json()
            typer.echo(f"\n=== {model_type.upper()} 模型列表 ===")
            typer.echo(f"股票代码：{result.get('stock_code', 'N/A')}")
            typer.echo(f"模型数量：{result.get('total_models', 0)}")
            for model in result.get('models', []):
                typer.echo(f"  - {model.get('version', 'N/A')} ({model.get('status', 'N/A')})")
        else:
            typer.echo(f"✗ 获取失败：{response.status_code}")
    except Exception as e:
        typer.echo(f"✗ 请求失败：{e}")


@model_app.command("delete")
def model_delete(
    stock: str = typer.Option(..., "--stock", "-s", help="股票代码"),
    version: str = typer.Option(..., "--version", "-v", help="模型版本"),
    model_type: str = typer.Option("lstm", "--type", "-t", help="模型类型")
):
    """删除模型"""
    import httpx

    if model_type == "lstm":
        url = f"http://localhost:8000/api/v1/lstm-new/models/{stock}/daily/{version}"
        method = httpx.delete
    elif model_type == "dqn":
        url = f"http://localhost:8000/api/v1/dqn-new/models/{stock}/{version}"
        method = httpx.delete
    else:
        typer.echo(f"✗ 不支持的模型类型：{model_type}")
        return

    typer.echo(f"删除模型：{stock} {version} ({model_type})")
    try:
        response = method(url, timeout=30)
        if response.status_code == 200:
            typer.echo(f"✓ 模型已删除")
        else:
            typer.echo(f"✗ 删除失败：{response.status_code}")
    except Exception as e:
        typer.echo(f"✗ 请求失败：{e}")


# ==================== 主入口 ====================

def main():
    """CLI 主入口"""
    app()


if __name__ == "__main__":
    main()
