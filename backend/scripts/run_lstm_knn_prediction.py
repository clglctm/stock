#!/usr/bin/env python3
"""
离线运行 LSTM-KNN 混合模型的批量训练与预测流程。

功能：
1. 从数据库读取 `stock_kline_data` 数据集，通过 LstmKnnService 自动训练并预测。
2. 将最新批次的强烈买入信号写入 `lstm_knn_yc` 表。
3. 输出执行统计信息（JSON），供外层脚本解析。
"""

import argparse
import asyncio
import json
import logging
import os
import sys
import warnings
from datetime import datetime, timezone
from typing import Callable, List, Optional


# 解析项目根目录，确保可以导入 FastAPI 应用内部模块
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.dirname(SCRIPT_DIR)
PROJECT_ROOT = os.path.dirname(BACKEND_DIR)

sys.path.insert(0, BACKEND_DIR)
os.environ.setdefault("PROJECT_ROOT", PROJECT_ROOT)


from app.core.database import SessionLocal  # noqa: E402
from app.services.lstm_knn.service import LstmKnnService  # noqa: E402


logger = logging.getLogger("run_lstm_knn_prediction")


def configure_logging(verbose: bool) -> None:
    """配置日志输出，默认输出到 stderr。"""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    # 确保 LSTM-KNN 服务的日志能够输出
    logging.getLogger("app.services.lstm_knn").setLevel(level)
    logging.getLogger("app.services.lstm_knn.service").setLevel(level)
    # 降低某些模块的日志级别，避免过多输出
    for name in (
        "app.services.lstm_knn.knn_adapter",
        "app.services.lstm_knn.trainer",
    ):
        logging.getLogger(name).setLevel(logging.WARNING)


class ProgressPrinter:
    """将内部进度转换为用户友好的输出。"""

    def __call__(
        self,
        event: str,
        index: int,
        total: int,
        stock_code: str,
        stock_name: str,
        horizon: Optional[int],
    ) -> None:
        prefix = f"[{index}/{total}] {stock_code} {stock_name}"
        if event == "start":
            message = f"{prefix} ▶️ 开始建模"
        elif event == "predict" and horizon is not None:
            message = f"{prefix} 🔮 预测 {horizon} 日后走势"
        elif event == "done":
            message = f"{prefix} ✅ 完成"
        else:
            message = prefix
        print(message, flush=True)


async def execute_batch_prediction(
    period: str,
    horizons: Optional[List[int]],
    progress_callback: Optional[
        Callable[[str, int, int, str, str, Optional[int]], None]
    ] = None,
    max_workers: int = 4,
) -> dict:
    """执行批量训练与预测，并返回统计信息。"""
    session = SessionLocal()
    service = LstmKnnService(session)

    try:
        logger.info("启动批量预测: period=%s horizons=%s", period, horizons)
        batch_response = await service.run_batch_prediction(
            period=period,
            horizons=horizons,
            progress_callback=progress_callback,
            max_workers=max_workers,
        )

        logger.info(
            "批量预测完成: 总数=%s 成功=%s 失败=%s 强烈信号=%s 耗时=%ss",
            batch_response.total_stocks,
            batch_response.completed,
            batch_response.failures,
            batch_response.strong_signals,
            batch_response.duration_seconds,
        )

        signals = await service.get_latest_signals()

        logger.info(
            "最新强烈信号批次: %s 条目数=%s",
            signals.batch_time.isoformat() if signals.signals else "无记录",
            signals.total,
        )

        result = {
            "success": batch_response.success,
            "period": period,
            "batch_time": batch_response.batch_time.isoformat(),
            "total_stocks": batch_response.total_stocks,
            "completed": batch_response.completed,
            "failures": batch_response.failures,
            "strong_signals": batch_response.strong_signals,
            "duration_seconds": batch_response.duration_seconds,
            "signals": [
                {
                    "stock_code": item.stock_code,
                    "stock_name": item.stock_name,
                    "change_percent_1d": float(item.change_percent_1d),
                    "change_percent_2d": float(item.change_percent_2d),
                    "change_percent_3d": float(item.change_percent_3d),
                    "current_price": float(item.current_price),
                    "prediction_1d_price": float(item.prediction_1d_price),
                    "prediction_2d_price": float(item.prediction_2d_price),
                    "prediction_3d_price": float(item.prediction_3d_price),
                }
                for item in signals.signals
            ],
        }
        return result
    finally:
        session.close()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="运行 LSTM-KNN 混合模型的批量训练与预测",
    )
    parser.add_argument(
        "--period",
        default="daily",
        help="股票数据周期（默认：daily）",
    )
    parser.add_argument(
        "--horizons",
        default="1,2,3",
        help="预测天数列表，逗号分隔（默认：1,2,3）",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="启用详细日志输出",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="结果 JSON 输出文件路径，若未指定则仅打印到标准输出",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=4,
        help="并行预测的最大工作线程数（默认：4）",
    )
    return parser.parse_args()


def parse_horizons(value: str) -> List[int]:
    horizons: List[int] = []
    for segment in value.split(","):
        segment = segment.strip()
        if not segment:
            continue
        try:
            horizons.append(int(segment))
        except ValueError:
            raise ValueError(f"无效的预测周期: {segment}") from None
    if not horizons:
        raise ValueError("至少需要一个预测周期")
    return sorted(set(horizons))


def main() -> None:
    args = parse_args()
    configure_logging(args.verbose)
    warnings.filterwarnings(
        "ignore",
        message="DataFrame.fillna with 'method' is deprecated",
        category=FutureWarning,
    )
    warnings.filterwarnings(
        "ignore",
        message="datetime.datetime.utcnow() is deprecated",
        category=DeprecationWarning,
    )
    try:
        horizons = parse_horizons(args.horizons)
    except ValueError as exc:
        logger.error("参数解析失败: %s", exc)
        print(
            json.dumps(
                {
                    "success": False,
                    "error": str(exc),
                },
                ensure_ascii=False,
            )
        )
        sys.exit(1)

    start = datetime.now(timezone.utc)
    try:
        progress = ProgressPrinter()
        result = asyncio.run(
            execute_batch_prediction(
                period=args.period,
                horizons=horizons,
                progress_callback=progress,
                max_workers=max(1, args.workers),
            )
        )
    except KeyboardInterrupt:
        logger.warning("用户中断了批量预测执行（Ctrl+C）")
        logger.info("提示: 已识别的强烈买入信号已分批保存到数据库，不会丢失")
        print(
            json.dumps(
                {
                    "success": False,
                    "error": "用户中断执行",
                    "interrupted": True,
                    "message": "已识别的强烈买入信号已分批保存到数据库",
                },
                ensure_ascii=False,
            )
        )
        sys.exit(130)  # 130 是标准的 SIGINT 退出码
    except Exception as exc:
        logger.exception("批量预测执行失败")
        print(
            json.dumps(
                {
                    "success": False,
                    "error": str(exc),
                },
                ensure_ascii=False,
            )
        )
        sys.exit(1)

    end = datetime.now(timezone.utc)
    result["started_at"] = start.isoformat()
    result["finished_at"] = end.isoformat()
    result["total_seconds"] = int((end - start).total_seconds())

    if args.output:
        output_path = os.path.abspath(args.output)
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as file:
            json.dump(result, file, ensure_ascii=False, indent=2)
        logger.info("结果已写入: %s", output_path)

    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()

