"""
股票分析 CLI 工具
=================

提供命令行接口用于股票分析、预测和模型管理

安装:
    cd backend
    pip install -e .

使用:
    stock-cli --help
    stock-cli server start
    stock-cli predict knn --stock 000001 --days 3
    stock-cli train lstm --stock 000001
    stock-cli data update --stock 000001
    stock-cli model list --stock 000001 --type knn

作者：CLI 开发团队
版本：v1.1
创建时间：2026-04-03
更新时间：2026-04-08
"""

import typer
import asyncio
from typing import Optional, List
from enum import Enum

app = typer.Typer(
    name="stock-cli",
    help="股票分析 CLI 工具 - 提供预测、训练、数据管理等功能",
    add_completion=True,
    context_settings={"help_option_names": ["-h", "--help"]}
)


class ModelType(str, Enum):
    """模型类型枚举"""
    KNN = "knn"
    LSTM = "lstm"
    DQN = "dqn"
    ENSEMBLE = "ensemble"


@app.command()
def version():
    """显示版本号"""
    typer.echo("股票分析 CLI v1.1.0")


@app.command()
def config(
    show_url: bool = typer.Option(True, "--url", help="显示 API 地址"),
    show_timeout: bool = typer.Option(True, "--timeout", help="显示超时设置")
):
    """显示 CLI 配置信息"""
    typer.echo("\n=== CLI 配置 ===")
    typer.echo(f"API 基础地址：http://localhost:8000/api/v1")
    typer.echo(f"默认超时：30 秒")
    typer.echo(f"版本：v1.1.0\n")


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
    days: int = typer.Option(1, "--days", "-d", help="预测天数", ge=1, le=30),
    model: str = typer.Option("auto", "--model", "-m", help="模型类型：auto/base_knn/faiss_knn/mahalanobis_knn/lightweight_knn"),
    use_gpu: bool = typer.Option(False, "--gpu", "-g", help="使用 GPU 加速"),
    optimization: bool = typer.Option(False, "--opt", help="启用算法优化（Phase 1 + Phase 2）"),
    profile: str = typer.Option("balanced", "--profile", "-p", help="配置模式：performance/accuracy/balanced")
):
    """
    执行 KNN 预测

    支持 Phase 1 特征工程优化和 Phase 2 样本选择优化
    """
    import httpx

    url = f"http://localhost:8000/api/v1/knn-new/predict"
    params = {
        "stock_code": stock,
        "prediction_days": days,
        "model_type": model,
        "use_gpu": use_gpu,
        "use_optimization": optimization,
        "profile": profile
    }

    try:
        typer.echo(f"\n正在执行 KNN 预测：{stock}...")
        response = httpx.get(url, params=params, timeout=60)
        if response.status_code == 200:
            result = response.json()
            typer.echo(f"\n{'='*50}")
            typer.echo(f"KNN 预测结果")
            typer.echo(f"{'='*50}")
            typer.echo(f"股票代码：{result.get('stock_code', 'N/A')}")
            typer.echo(f"股票名称：{result.get('stock_name', 'N/A')}")
            typer.echo(f"模型类型：{result.get('model_type', 'N/A')}")
            typer.echo(f"配置模式：{result.get('profile', 'N/A')}")
            typer.echo(f"执行时间：{result.get('execution_time_ms', 0):.2f}ms")
            typer.echo(f"优化启用：{'是' if result.get('optimization_enabled') else '否'}")
            typer.echo(f"\n预测详情:")
            typer.echo(f"{'-'*50}")
            for pred in result.get('predictions', []):
                typer.echo(f"  第{pred['day']}天：¥{pred['price']:.2f} ({pred['change_percent']:+.2f}%)")
            typer.echo(f"{'='*50}\n")
        else:
            typer.echo(f"✗ 预测失败：HTTP {response.status_code}")
            typer.echo(response.text)
    except httpx.TimeoutException:
        typer.echo("✗ 请求超时，请稍后重试")
    except httpx.ConnectError as e:
        typer.echo(f"✗ 无法连接到服务器，请确保后端服务已启动：{e}")
    except Exception as e:
        typer.echo(f"✗ 请求失败：{e}")


@predict_app.command("lstm")
def predict_lstm(
    stock: str = typer.Option(..., "--stock", "-s", help="股票代码"),
    use_cache: bool = typer.Option(True, "--cache", help="使用缓存结果"),
    force: bool = typer.Option(False, "--force", "-f", help="强制重新预测")
):
    """
    执行 LSTM 预测（标准模型）

    使用 Attention-GRU 模型进行 1/2/3 天预测
    """
    import httpx

    url = f"http://localhost:8000/api/v1/lstm/predict/{stock}"
    params = {
        "use_cache": use_cache,
        "force_repredict": force,
    }

    try:
        typer.echo(f"\n正在执行 LSTM 预测：{stock}...")
        response = httpx.post(url, params=params, timeout=60)
        if response.status_code == 200:
            result = response.json()
            data = result.get('data', {})
            typer.echo(f"\n{'='*50}")
            typer.echo(f"LSTM 预测结果")
            typer.echo(f"{'='*50}")
            typer.echo(f"股票代码：{data.get('stock_code', 'N/A')}")
            typer.echo(f"股票名称：{data.get('stock_name', 'N/A')}")
            typer.echo(f"当前价格：¥{data.get('current_price', 0):.2f}")
            typer.echo(f"缓存使用：{'是' if data.get('is_cached') else '否'}")
            typer.echo(f"\n预测详情:")
            typer.echo(f"{'-'*50}")
            predictions = data.get('lstm_predictions', {})
            for key, value in predictions.items():
                if isinstance(value, dict):
                    price = value.get('price', 0)
                    change = value.get('change_percent', 0) * 100
                    typer.echo(f"  {key}: ¥{price:.2f} ({change:+.2f}%)")
            typer.echo(f"{'='*50}\n")
        else:
            typer.echo(f"✗ 预测失败：HTTP {response.status_code}")
            typer.echo(response.text)
    except httpx.TimeoutException:
        typer.echo("✗ 请求超时，请稍后重试")
    except httpx.ConnectError as e:
        typer.echo(f"✗ 无法连接到服务器，请确保后端服务已启动：{e}")
    except Exception as e:
        typer.echo(f"✗ 请求失败：{e}")


@predict_app.command("lstm-distill")
def predict_lstm_distill(
    stock: str = typer.Option(..., "--stock", "-s", help="股票代码"),
    use_cache: bool = typer.Option(True, "--cache", help="使用缓存结果")
):
    """
    执行 LSTM 蒸馏模型预测（Phase3 轻量化模型）

    模型压缩率 89%，推理速度提升 5-8 倍
    """
    import httpx

    url = f"http://localhost:8000/api/v1/lstm/predict-distill"
    params = {
        "stock_code": stock,
        "use_cache": use_cache,
    }

    try:
        typer.echo(f"\n正在执行蒸馏模型预测：{stock}...")
        response = httpx.post(url, params=params, timeout=60)
        if response.status_code == 200:
            result = response.json()
            data = result.get('data', {})
            typer.echo(f"\n{'='*50}")
            typer.echo(f"LSTM 蒸馏模型预测结果")
            typer.echo(f"{'='*50}")
            typer.echo(f"股票代码：{data.get('stock_code', 'N/A')}")
            typer.echo(f"股票名称：{data.get('stock_name', 'N/A')}")
            typer.echo(f"模型类型：{data.get('model_type', 'N/A')}")
            typer.echo(f"推理时间：{data.get('inference_time_ms', 0):.2f}ms")
            typer.echo(f"\n预测详情:")
            typer.echo(f"{'-'*50}")
            predictions = data.get('predictions', {})
            for key, value in predictions.items():
                if isinstance(value, dict):
                    price = value.get('price', 0)
                    change = value.get('change_percent', 0) * 100
                    typer.echo(f"  {key}: ¥{price:.2f} ({change:+.2f}%)")
            typer.echo(f"{'='*50}\n")
        else:
            typer.echo(f"✗ 预测失败：HTTP {response.status_code}")
            typer.echo(response.text)
    except httpx.TimeoutException:
        typer.echo("✗ 请求超时，请稍后重试")
    except httpx.ConnectError as e:
        typer.echo(f"✗ 无法连接到服务器，请确保后端服务已启动：{e}")
    except Exception as e:
        typer.echo(f"✗ 请求失败：{e}")


@predict_app.command("lstm-quant")
def predict_lstm_quant(
    stock: str = typer.Option(..., "--stock", "-s", help="股票代码"),
    quant_type: str = typer.Option("dynamic", "--quant", "-q", help="量化类型：dynamic/static/qat"),
    use_cache: bool = typer.Option(True, "--cache", help="使用缓存结果")
):
    """
    执行 LSTM 量化模型预测（Phase3 INT8 量化）

    模型大小减少 75%，推理速度提升 2-4 倍
    """
    import httpx

    url = f"http://localhost:8000/api/v1/lstm/predict-quant"
    params = {
        "stock_code": stock,
        "quantization_type": quant_type,
        "use_cache": use_cache,
    }

    try:
        typer.echo(f"\n正在执行量化模型预测：{stock}...")
        response = httpx.post(url, params=params, timeout=60)
        if response.status_code == 200:
            result = response.json()
            data = result.get('data', {})
            typer.echo(f"\n{'='*50}")
            typer.echo(f"LSTM 量化模型预测结果")
            typer.echo(f"{'='*50}")
            typer.echo(f"股票代码：{data.get('stock_code', 'N/A')}")
            typer.echo(f"股票名称：{data.get('stock_name', 'N/A')}")
            typer.echo(f"量化类型：{data.get('quantization_type', 'N/A')}")
            typer.echo(f"模型大小：{data.get('model_size_kb', 0)}KB")
            typer.echo(f"推理时间：{data.get('inference_time_ms', 0):.2f}ms")
            typer.echo(f"\n预测详情:")
            typer.echo(f"{'-'*50}")
            predictions = data.get('predictions', {})
            for key, value in predictions.items():
                if isinstance(value, dict):
                    price = value.get('price', 0)
                    change = value.get('change_percent', 0) * 100
                    typer.echo(f"  {key}: ¥{price:.2f} ({change:+.2f}%)")
            typer.echo(f"{'='*50}\n")
        else:
            typer.echo(f"✗ 预测失败：HTTP {response.status_code}")
            typer.echo(response.text)
    except httpx.TimeoutException:
        typer.echo("✗ 请求超时，请稍后重试")
    except httpx.ConnectError as e:
        typer.echo(f"✗ 无法连接到服务器，请确保后端服务已启动：{e}")
    except Exception as e:
        typer.echo(f"✗ 请求失败：{e}")


@predict_app.command("dqn")
def predict_dqn(
    stock: str = typer.Option(..., "--stock", "-s", help="股票代码"),
    model_version: Optional[str] = typer.Option(None, "--version", "-v", help="模型版本")
):
    """
    执行 DQN 交易动作预测

    返回买入/持有/卖出信号及置信度
    """
    import httpx

    url = f"http://localhost:8000/api/v1/dqn-new/predict/{stock}"
    params = {}
    if model_version:
        params["model_version"] = model_version

    try:
        typer.echo(f"\n正在执行 DQN 预测：{stock}...")
        response = httpx.get(url, params=params, timeout=30)
        if response.status_code == 200:
            result = response.json()
            typer.echo(f"\n{'='*50}")
            typer.echo(f"DQN 交易动作预测结果")
            typer.echo(f"{'='*50}")
            typer.echo(f"股票代码：{result.get('stock_code', 'N/A')}")
            typer.echo(f"预测动作：{result.get('action_name', 'N/A')}")
            typer.echo(f"动作代码：{result.get('action', 'N/A')}")
            typer.echo(f"置信度：{result.get('confidence', 0):.2%}")
            typer.echo(f"\nQ 值分布:")
            q_values = result.get('q_values', {})
            typer.echo(f"  买入：{q_values.get('buy', 0):.4f}")
            typer.echo(f"  持有：{q_values.get('hold', 0):.4f}")
            typer.echo(f"  卖出：{q_values.get('sell', 0):.4f}")
            typer.echo(f"\n预测时间：{result.get('prediction_time', 'N/A')}")
            typer.echo(f"{'='*50}\n")
        else:
            typer.echo(f"✗ 预测失败：HTTP {response.status_code}")
            typer.echo(response.text)
    except httpx.TimeoutException:
        typer.echo("✗ 请求超时，请稍后重试")
    except httpx.ConnectError as e:
        typer.echo(f"✗ 无法连接到服务器，请确保后端服务已启动：{e}")
    except Exception as e:
        typer.echo(f"✗ 请求失败：{e}")


@predict_app.command("ensemble")
def predict_ensemble(
    stock: str = typer.Option(..., "--stock", "-s", help="股票代码"),
    days: int = typer.Option(3, "--days", "-d", help="预测天数", ge=1, le=5),
    dl_weight: Optional[float] = typer.Option(None, "--dl-weight", "-w", help="深度学习权重（0-1）", ge=0, le=1)
):
    """
    执行集成模型预测

    整合深度学习（GRU）和机器学习（KNN+RF+XGBoost）
    """
    import httpx

    url = f"http://localhost:8000/api/v1/ensemble/predict/{stock}"
    params = {
        "prediction_days": days,
        "use_ensemble": True,
    }
    if dl_weight:
        params["dl_weight"] = dl_weight

    try:
        typer.echo(f"\n正在执行集成模型预测：{stock}...")
        response = httpx.get(url, params=params, timeout=60)
        if response.status_code == 200:
            result = response.json()
            data = result.get('data', {})
            typer.echo(f"\n{'='*50}")
            typer.echo(f"集成模型预测结果")
            typer.echo(f"{'='*50}")
            typer.echo(f"股票代码：{data.get('stock_code', 'N/A')}")
            typer.echo(f"股票名称：{data.get('stock_name', 'N/A')}")
            typer.echo(f"当前价格：¥{data.get('current_price', 0):.2f}")
            typer.echo(f"预测价格：¥{data.get('predicted_price', 0):.2f}")
            typer.echo(f"预测变化：{data.get('predicted_change_percent', 0):+.2f}%")
            typer.echo(f"预测方向：{data.get('predicted_direction', 'N/A')}")
            typer.echo(f"置信度：{data.get('confidence_score', 0):.2%}")
            typer.echo(f"\n模型权重:")
            typer.echo(f"  深度学习：{data.get('dl_weight', 0):.1%}")
            typer.echo(f"  机器学习：{data.get('ml_weight', 0):.1%}")
            typer.echo(f"\n独立预测:")
            typer.echo(f"  DL 预测：¥{data.get('dl_prediction', 0):.2f}")
            typer.echo(f"  ML 预测：¥{data.get('ml_prediction', 0):.2f}")
            typer.echo(f"\n一致性评分：{data.get('consistency_score', 0):.2f}")
            typer.echo(f"不确定性评分：{data.get('uncertainty_score', 0):.2f}")
            typer.echo(f"执行时间：{data.get('execution_time_ms', 0):.2f}ms")
            typer.echo(f"{'='*50}\n")
        else:
            typer.echo(f"✗ 预测失败：HTTP {response.status_code}")
            typer.echo(response.text)
    except httpx.TimeoutException:
        typer.echo("✗ 请求超时，请稍后重试")
    except httpx.ConnectError as e:
        typer.echo(f"✗ 无法连接到服务器，请确保后端服务已启动：{e}")
    except Exception as e:
        typer.echo(f"✗ 请求失败：{e}")


# ==================== 训练命令 ====================

train_app = typer.Typer()
app.add_typer(train_app, name="train", help="模型训练")


@train_app.command("lstm")
def train_lstm(
    stock: str = typer.Option(..., "--stock", "-s", help="股票代码"),
    model_type: str = typer.Option("gru", "--type", "-t", help="模型类型：gru/lstm/transformer_lstm"),
    use_gpu: bool = typer.Option(True, "--gpu", "-g", help="使用 GPU 加速")
):
    """
    训练 LSTM/GRU 模型

    支持标准 LSTM、GRU 和 Transformer-LSTM 混合模型
    """
    import httpx

    # 注意：实际训练通过脚本执行，这里仅提供 API 接口调用
    typer.echo(f"\n{'='*50}")
    typer.echo(f"LSTM 模型训练")
    typer.echo(f"{'='*50}")
    typer.echo(f"股票代码：{stock}")
    typer.echo(f"模型类型：{model_type}")
    typer.echo(f"使用 GPU：{'是' if use_gpu else '否'}")
    typer.echo(f"\n提示：模型训练请运行以下脚本：")
    typer.echo(f"  cd backend && python scripts/train_{model_type}.py --stock {stock}")
    typer.echo(f"{'='*50}\n")


@train_app.command("dqn")
def train_dqn(
    stock: str = typer.Option(..., "--stock", "-s", help="股票代码"),
    timesteps: int = typer.Option(100000, "--timesteps", "-t", help="训练步数"),
    model_type: str = typer.Option("standard", "--type", help="模型类型：standard/dueling_per")
):
    """
    训练 DQN 交易模型

    支持标准 DQN 和 Dueling DQN + PER 模型
    """
    import httpx

    url = f"http://localhost:8000/api/v1/dqn-new/train"
    params = {
        "stock_code": stock,
        "total_timesteps": timesteps,
    }

    typer.echo(f"\n{'='*50}")
    typer.echo(f"DQN 模型训练")
    typer.echo(f"{'='*50}")
    typer.echo(f"股票代码：{stock}")
    typer.echo(f"训练步数：{timesteps:,}")
    typer.echo(f"模型类型：{model_type}")
    typer.echo(f"\n正在启动训练...")

    try:
        response = httpx.post(url, params=params, timeout=600)
        if response.status_code == 200:
            result = response.json()
            typer.echo(f"\n✓ 训练启动成功")
            typer.echo(f"  模型版本：{result.get('version', 'N/A')}")
            typer.echo(f"  模型路径：{result.get('model_path', 'N/A')}")
            typer.echo(f"  预计训练时间：{result.get('training_time', 0):.0f}秒")
        else:
            typer.echo(f"✗ 训练失败：HTTP {response.status_code}")
            typer.echo(response.text)
    except httpx.TimeoutException:
        typer.echo("✗ 请求超时，训练可能需要较长时间")
    except httpx.ConnectError as e:
        typer.echo(f"✗ 无法连接到服务器，请确保后端服务已启动：{e}")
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
            typer.echo(f"\n{'='*50}")
            typer.echo(f"数据摘要 - {stock}")
            typer.echo(f"{'='*50}")
            typer.echo(f"股票代码：{result.get('stock_code', 'N/A')}")
            typer.echo(f"数据周期：{result.get('period', 'N/A')}")
            typer.echo(f"记录数量：{result.get('total_records', 0)}")
            stats = result.get('price_stats', {})
            typer.echo(f"当前价格：¥{stats.get('current', 0):.2f}")
            typer.echo(f"价格范围：¥{stats.get('min', 0):.2f} - ¥{stats.get('max', 0):.2f}")
            typer.echo(f"波动率：{result.get('volatility', 0):.2%}")
            typer.echo(f"{'='*50}\n")
        else:
            typer.echo(f"✗ 获取失败：HTTP {response.status_code}")
    except httpx.ConnectError as e:
        typer.echo(f"✗ 无法连接到服务器：{e}")
    except Exception as e:
        typer.echo(f"✗ 请求失败：{e}")


# ==================== 批量预测命令 ====================

batch_app = typer.Typer()
app.add_typer(batch_app, name="batch", help="批量预测")


@batch_app.command("knn")
def batch_knn(
    stocks: Optional[str] = typer.Option(None, "--stocks", help="股票代码列表，逗号分隔"),
    all_stocks: bool = typer.Option(False, "--all", help="预测所有股票"),
    days: int = typer.Option(1, "--days", "-d", help="预测天数")
):
    """
    KNN 批量预测

    支持指定股票列表或预测所有股票
    """
    import httpx

    url = f"http://localhost:8000/api/v1/knn-batch-predict/latest"

    try:
        typer.echo(f"\n正在获取 KNN 批量预测结果...")
        response = httpx.get(url, timeout=60)
        if response.status_code == 200:
            predictions = response.json()
            typer.echo(f"\n{'='*60}")
            typer.echo(f"KNN 批量预测结果")
            typer.echo(f"{'='*60}")
            typer.echo(f"返回数量：{len(predictions)}")
            typer.echo(f"\n{'股票代码':<10} {'股票名称':<15} {'当前价':>10} {'1 天预测':>12} {'变化%':>10}")
            typer.echo(f"{'-'*60}")
            for p in predictions[:20]:  # 限制显示 20 条
                stock_code = p.get('stock_code', 'N/A')
                stock_name = p.get('stock_name', 'N/A')[:12] if p.get('stock_name') else 'N/A'
                current = p.get('current_price', 0)
                pred_1d = p.get('prediction_1d_price', 0)
                change = p.get('change_percent_1d', 0) * 100 if p.get('change_percent_1d') else 0
                typer.echo(f"{stock_code:<10} {stock_name:<15} {current:>10.2f} {pred_1d:>12.2f} {change:>+10.2f}%")
            if len(predictions) > 20:
                typer.echo(f"... 还有 {len(predictions) - 20} 条记录")
            typer.echo(f"{'='*60}\n")
        else:
            typer.echo(f"✗ 获取失败：HTTP {response.status_code}")
    except httpx.ConnectError as e:
        typer.echo(f"✗ 无法连接到服务器：{e}")
    except Exception as e:
        typer.echo(f"✗ 请求失败：{e}")


@batch_app.command("lstm-signals")
def batch_lstm_signals(
    limit: int = typer.Option(50, "--limit", "-l", help="返回信号数量", ge=1, le=500)
):
    """
    获取 LSTM 强烈信号（涨幅>3%）

    快速筛选潜力股票
    """
    import httpx

    url = f"http://localhost:8000/api/v1/lstm/signals/latest"
    params = {"limit": limit}

    try:
        typer.echo(f"\n正在获取 LSTM 强烈信号...")
        response = httpx.get(url, params=params, timeout=60)
        if response.status_code == 200:
            result = response.json()
            signals = result.get('data', [])
            typer.echo(f"\n{'='*70}")
            typer.echo(f"LSTM 强烈信号列表 (涨幅>3%)")
            typer.echo(f"{'='*70}")
            typer.echo(f"信号数量：{len(signals)} / {result.get('total', 0)}")
            typer.echo(f"\n{'股票代码':<10} {'股票名称':<15} {'当前价':>10} {'1 天%':>8} {'2 天%':>8} {'3 天%':>8}")
            typer.echo(f"{'-'*70}")
            for s in signals[:30]:  # 限制显示 30 条
                stock_code = s.get('stock_code', 'N/A')
                stock_name = s.get('stock_name', 'N/A')[:12] if s.get('stock_name') else 'N/A'
                current = s.get('current_price', 0)
                change_1d = s.get('change_percent_1d', 0) * 100 if s.get('change_percent_1d') else 0
                change_2d = s.get('change_percent_2d', 0) * 100 if s.get('change_percent_2d') else 0
                change_3d = s.get('change_percent_3d', 0) * 100 if s.get('change_percent_3d') else 0
                typer.echo(f"{stock_code:<10} {stock_name:<15} {current:>10.2f} {change_1d:>+8.2f}% {change_2d:>+8.2f}% {change_3d:>+8.2f}%")
            if len(signals) > 30:
                typer.echo(f"... 还有 {len(signals) - 30} 条记录")
            typer.echo(f"{'='*70}\n")
        else:
            typer.echo(f"✗ 获取失败：HTTP {response.status_code}")
    except httpx.ConnectError as e:
        typer.echo(f"✗ 无法连接到服务器：{e}")
    except Exception as e:
        typer.echo(f"✗ 请求失败：{e}")


# ==================== 模型管理命令 ====================

model_app = typer.Typer()
app.add_typer(model_app, name="model", help="模型管理")


@model_app.command("list")
def model_list(
    stock: str = typer.Option(..., "--stock", "-s", help="股票代码"),
    model_type: str = typer.Option("all", "--type", "-t", help="模型类型：all/knn/lstm/dqn")
):
    """
    列出指定股票的所有模型

    支持同时查看多种模型类型
    """
    import httpx

    model_endpoints = {
        "knn": f"http://localhost:8000/api/v1/knn-new/models/{stock}",
        "lstm": f"http://localhost:8000/api/v1/lstm/models/{stock}",
        "dqn": f"http://localhost:8000/api/v1/dqn-new/models/{stock}",
    }

    types_to_query = model_type.split(",") if model_type != "all" else ["knn", "lstm", "dqn"]

    typer.echo(f"\n{'='*60}")
    typer.echo(f"模型列表 - {stock}")
    typer.echo(f"{'='*60}")

    for mtype in types_to_query:
        mtype = mtype.strip().lower()
        if mtype not in model_endpoints:
            typer.echo(f"\n✗ 不支持的模型类型：{mtype}")
            continue

        url = model_endpoints.get(mtype)
        try:
            response = httpx.get(url, timeout=30)
            if response.status_code == 200:
                result = response.json()
                models = result.get('models', [])
                typer.echo(f"\n{mtype.upper()} 模型 ({len(models)} 个):")
                typer.echo(f"{'-'*40}")
                for mdl in models:
                    version = mdl.get('version', mdl.get('file_name', 'N/A'))
                    status = mdl.get('status', 'N/A')
                    created = mdl.get('created_at', mdl.get('created_at', ''))[:10] if mdl.get('created_at') else ''
                    typer.echo(f"  [{status}] {version} {created}")
            else:
                typer.echo(f"\n{mtype.upper()} 模型：获取失败 (HTTP {response.status_code})")
        except httpx.ConnectError:
            typer.echo(f"\n{mtype.upper()} 模型：无法连接服务器")
        except Exception as e:
            typer.echo(f"\n{mtype.upper()} 模型：错误 - {e}")

    typer.echo(f"\n{'='*60}\n")


@model_app.command("delete")
def model_delete(
    stock: str = typer.Option(..., "--stock", "-s", help="股票代码"),
    version: str = typer.Option(..., "--version", "-v", help="模型版本"),
    model_type: str = typer.Option("lstm", "--type", "-t", help="模型类型：knn/lstm/dqn")
):
    """
    删除指定模型

    注意：此操作不可逆，请谨慎使用
    """
    import httpx

    model_endpoints = {
        "knn": f"http://localhost:8000/api/v1/knn-new/models/knn_{stock}_base_knn",
        "lstm": f"http://localhost:8000/api/v1/lstm/models/{stock}/{version}",
        "dqn": f"http://localhost:8000/api/v1/dqn-new/models/{stock}/{version}",
    }

    if model_type not in model_endpoints:
        typer.echo(f"✗ 不支持的模型类型：{model_type}")
        typer.echo(f"支持的类型：knn, lstm, dqn")
        raise typer.Exit(1)

    url = model_endpoints.get(model_type)
    confirm = typer.confirm(f"确定要删除 {model_type.upper()} 模型 {stock} {version} 吗？此操作不可逆！")
    if not confirm:
        typer.echo("已取消删除操作")
        raise typer.Exit(0)

    try:
        response = httpx.delete(url, timeout=30)
        if response.status_code == 200:
            result = response.json()
            typer.echo(f"\n✓ {result.get('message', '模型已删除')}\n")
        else:
            typer.echo(f"✗ 删除失败：HTTP {response.status_code}")
            typer.echo(response.text)
    except httpx.ConnectError as e:
        typer.echo(f"✗ 无法连接到服务器：{e}")
    except Exception as e:
        typer.echo(f"✗ 请求失败：{e}")


@model_app.command("cleanup")
def model_cleanup(
    stock: str = typer.Option(..., "--stock", "-s", help="股票代码"),
    model_type: str = typer.Option("dqn", "--type", "-t", help="模型类型：dqn/lstm"),
    keep_count: int = typer.Option(3, "--keep", "-k", help="保留最新 N 个模型", ge=1, le=10)
):
    """
    清理旧模型版本

    保留最新的 N 个模型，删除其余旧模型
    """
    import httpx

    if model_type == "dqn":
        url = f"http://localhost:8000/api/v1/dqn-new/models/{stock}/cleanup"
        params = {"keep_count": keep_count}
        typer.echo(f"\n正在清理 DQN 旧模型：{stock} (保留最新 {keep_count} 个)...")
    elif model_type == "lstm":
        # LSTM 暂不支持批量清理，需手动删除
        typer.echo(f"\nLSTM 模型清理需要手动执行:")
        typer.echo(f"  stock-cli model delete --stock {stock} --version <版本> --type lstm")
        raise typer.Exit(0)
    else:
        typer.echo(f"✗ 不支持的模型类型：{model_type}")
        raise typer.Exit(1)

    try:
        response = httpx.post(url, params=params, timeout=30)
        if response.status_code == 200:
            result = response.json()
            typer.echo(f"\n{'='*50}")
            typer.echo(f"模型清理完成")
            typer.echo(f"{'='*50}")
            typer.echo(f"删除数量：{result.get('deleted_count', 0)}")
            if result.get('deleted_versions'):
                typer.echo(f"已删除版本：{', '.join(result.get('deleted_versions', []))}")
            typer.echo(f"{'='*50}\n")
        else:
            typer.echo(f"✗ 清理失败：HTTP {response.status_code}")
            typer.echo(response.text)
    except httpx.ConnectError as e:
        typer.echo(f"✗ 无法连接到服务器：{e}")
    except Exception as e:
        typer.echo(f"✗ 请求失败：{e}")


# ==================== 状态查询命令 ====================

status_app = typer.Typer()
app.add_typer(status_app, name="status", help="服务状态查询")


@status_app.command("server")
def status_server():
    """检查服务器状态"""
    import httpx

    try:
        response = httpx.get("http://localhost:8000/health", timeout=5)
        if response.status_code == 200:
            data = response.json()
            typer.echo(f"\n{'='*50}")
            typer.echo(f"服务器状态")
            typer.echo(f"{'='*50}")
            typer.echo(f"状态：✓ 运行正常")
            typer.echo(f"系统：{data.get('system', 'N/A')}")
            typer.echo(f"版本：{data.get('version', 'N/A')}")
            typer.echo(f"环境：{data.get('environment', 'N/A')}")
            typer.echo(f"{'='*50}\n")
        else:
            typer.echo(f"✗ 服务器异常：HTTP {response.status_code}")
    except httpx.ConnectError:
        typer.echo(f"\n✗ 服务器未启动")
        typer.echo(f"提示：运行以下命令启动服务器:\n")
        typer.echo(f"  stock-cli server start\n")
    except Exception as e:
        typer.echo(f"✗ 检查失败：{e}")


@status_app.command("lstm")
def status_lstm():
    """获取 LSTM 服务状态"""
    import httpx

    try:
        response = httpx.get("http://localhost:8000/api/v1/lstm/status", timeout=30)
        if response.status_code == 200:
            result = response.json()
            data = result.get('data', {})
            typer.echo(f"\n{'='*50}")
            typer.echo(f"LSTM 服务状态")
            typer.echo(f"{'='*50}")
            typer.echo(f"服务名称：{data.get('service', 'N/A')}")
            typer.echo(f"版本：{data.get('version', 'N/A')}")
            typer.echo(f"状态：{data.get('status', 'N/A')}")
            typer.echo(f"{'='*50}\n")
        else:
            typer.echo(f"✗ 获取失败：HTTP {response.status_code}")
    except httpx.ConnectError as e:
        typer.echo(f"✗ 无法连接到服务器：{e}")
    except Exception as e:
        typer.echo(f"✗ 请求失败：{e}")


@status_app.command("ensemble")
def status_ensemble():
    """获取集成服务状态"""
    import httpx

    try:
        response = httpx.get("http://localhost:8000/api/v1/ensemble/status", timeout=30)
        if response.status_code == 200:
            result = response.json()
            data = result.get('data', {})
            typer.echo(f"\n{'='*50}")
            typer.echo(f"集成服务状态")
            typer.echo(f"{'='*50}")
            typer.echo(f"DL 模型加载：{'✓ 是' if data.get('dl_model_loaded') else '✗ 否'} ({data.get('dl_model_type', 'N/A')})")
            typer.echo(f"ML 模型拟合：{'✓ 是' if data.get('ml_model_fitted') else '✗ 否'}")
            typer.echo(f"ML 模型列表：{', '.join(data.get('ml_models_enabled', []))}")
            typer.echo(f"\n权重配置:")
            config = data.get('config', {})
            typer.echo(f"  深度学习：{config.get('dl_weight', 0):.1%}")
            typer.echo(f"  机器学习：{config.get('ml_weight', 0):.1%}")
            typer.echo(f"{'='*50}\n")
        else:
            typer.echo(f"✗ 获取失败：HTTP {response.status_code}")
    except httpx.ConnectError as e:
        typer.echo(f"✗ 无法连接到服务器：{e}")
    except Exception as e:
        typer.echo(f"✗ 请求失败：{e}")


@status_app.command("quantization")
def status_quantization():
    """获取 LSTM 量化模型状态"""
    import httpx

    try:
        response = httpx.get("http://localhost:8000/api/v1/lstm/quantization/status", timeout=30)
        if response.status_code == 200:
            result = response.json()
            data = result.get('data', {})
            typer.echo(f"\n{'='*50}")
            typer.echo(f"量化模型状态")
            typer.echo(f"{'='*50}")
            typer.echo(f"总模型数：{data.get('total_models', 0)}")
            typer.echo(f"已量化：{data.get('quantized_models', 0)} ({data.get('quantization_rate', 0):.1%})")
            typer.echo(f"\n量化类型分布:")
            typer.echo(f"  动态量化：{data.get('dynamic_quantized', 0)}")
            typer.echo(f"  静态量化：{data.get('static_quantized', 0)}")
            typer.echo(f"  QAT 量化：{data.get('qat_quantized', 0)}")
            typer.echo(f"  FP32 模型：{data.get('fp32_models', 0)}")
            typer.echo(f"{'='*50}\n")
        else:
            typer.echo(f"✗ 获取失败：HTTP {response.status_code}")
    except httpx.ConnectError as e:
        typer.echo(f"✗ 无法连接到服务器：{e}")
    except Exception as e:
        typer.echo(f"✗ 请求失败：{e}")


@status_app.command("distillation")
def status_distillation():
    """获取 LSTM 蒸馏模型状态"""
    import httpx

    try:
        response = httpx.get("http://localhost:8000/api/v1/lstm/distillation/status", timeout=30)
        if response.status_code == 200:
            result = response.json()
            data = result.get('data', {})
            typer.echo(f"\n{'='*50}")
            typer.echo(f"蒸馏模型状态")
            typer.echo(f"{'='*50}")
            typer.echo(f"总模型数：{data.get('total_models', 0)}")
            typer.echo(f"已蒸馏：{data.get('distilled_models', 0)}")
            typer.echo(f"教师模型：{data.get('teacher_models', 0)}")
            typer.echo(f"\n性能指标:")
            typer.echo(f"  平均压缩率：{data.get('avg_compression_ratio', 0):.1%}")
            typer.echo(f"  平均加速比：{data.get('avg_speedup_ratio', 0):.1f}x")
            typer.echo(f"  平均精度保持：{data.get('avg_accuracy_retention', 0):.1%}")
            typer.echo(f"{'='*50}\n")
        else:
            typer.echo(f"✗ 获取失败：HTTP {response.status_code}")
    except httpx.ConnectError as e:
        typer.echo(f"✗ 无法连接到服务器：{e}")
    except Exception as e:
        typer.echo(f"✗ 请求失败：{e}")


# ==================== 回测命令 ====================

backtest_app = typer.Typer()
app.add_typer(backtest_app, name="backtest", help="模型回测")


@backtest_app.command("dqn")
def backtest_dqn(
    stock: str = typer.Option(..., "--stock", "-s", help="股票代码"),
    version: Optional[str] = typer.Option(None, "--version", "-v", help="模型版本"),
    start_date: Optional[str] = typer.Option(None, "--start", help="开始日期 YYYY-MM-DD"),
    end_date: Optional[str] = typer.Option(None, "--end", help="结束日期 YYYY-MM-DD"),
    initial_balance: float = typer.Option(100000, "--balance", "-b", help="初始资金")
):
    """
    执行 DQN 模型回测

    评估模型在历史数据上的表现
    """
    import httpx

    url = f"http://localhost:8000/api/v1/dqn-new/backtest"
    params = {
        "stock_code": stock,
        "initial_balance": initial_balance,
    }
    if version:
        params["model_version"] = version
    if start_date:
        params["start_date"] = start_date
    if end_date:
        params["end_date"] = end_date

    typer.echo(f"\n{'='*50}")
    typer.echo(f"DQN 模型回测")
    typer.echo(f"{'='*50}")
    typer.echo(f"股票代码：{stock}")
    typer.echo(f"初始资金：¥{initial_balance:,.2f}")
    if version:
        typer.echo(f"模型版本：{version}")
    if start_date:
        typer.echo(f"回测区间：{start_date} ~ {end_date or '至今'}")
    typer.echo(f"\n正在执行回测...\n")

    try:
        response = httpx.post(url, params=params, timeout=120)
        if response.status_code == 200:
            result = response.json()
            data = result.get('backtest_result', {})
            typer.echo(f"{'='*50}")
            typer.echo(f"回测结果")
            typer.echo(f"{'='*50}")
            typer.echo(f"最终资金：¥{data.get('final_balance', 0):,.2f}")
            typer.echo(f"总收益率：{data.get('total_return', 0):+.2%}")
            typer.echo(f"夏普比率：{data.get('sharpe_ratio', 0):.2f}")
            typer.echo(f"最大回撤：{data.get('max_drawdown', 0):+.2%}")
            typer.echo(f"交易次数：{data.get('num_trades', 0)}")
            typer.echo(f"胜率：{data.get('win_rate', 0):.1%}")
            typer.echo(f"{'='*50}\n")
        else:
            typer.echo(f"✗ 回测失败：HTTP {response.status_code}")
            typer.echo(response.text)
    except httpx.TimeoutException:
        typer.echo("✗ 请求超时，回测可能需要较长时间")
    except httpx.ConnectError as e:
        typer.echo(f"✗ 无法连接到服务器：{e}")
    except Exception as e:
        typer.echo(f"✗ 请求失败：{e}")


# ==================== 主入口 ====================

def main():
    """CLI 主入口"""
    app()


if __name__ == "__main__":
    main()
