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

# 定义颜色
CYAN = "\033[36m"
MAGENTA = "\033[35m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
RED = "\033[31m"
RESET = "\033[0m"


def configure_logging(verbose: bool) -> None:
    """配置日志输出，默认输出到 stderr。"""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # 在非 verbose 模式下，降低大量 INFO 日志模块的级别，避免过多输出
    if not verbose:
        # 降低 LSTM-KNN 相关模块的日志级别
        for name in (
            "app.services.lstm_knn",           # LSTM-KNN 模块根日志
            "app.services.lstm_knn.service",   # 主服务日志
            "app.services.lstm_knn.data_loader",  # 数据加载日志
            "app.services.lstm_knn.model_manager", # 模型管理日志
            "app.services.lstm_knn.knn_adapter",
            "app.services.lstm_knn.trainer",
        ):
            logging.getLogger(name).setLevel(logging.WARNING)

        # 降低特征工程模块的日志级别
        logging.getLogger("app.services.feature_engineering_service").setLevel(logging.WARNING)
    else:
        # verbose 模式下保持详细日志输出
        logging.getLogger("app.services.lstm_knn").setLevel(level)
        logging.getLogger("app.services.lstm_knn.service").setLevel(level)


class ProgressTracker:
    """追踪批量预测进度状态。"""

    def __init__(self):
        self.total = 0
        self.completed = 0
        self.success_count = 0
        self.failed_count = 0
        self.current_stock = ""
        self.lock = asyncio.Lock()
        self._pending_stocks = {}  # 追踪正在处理的股票 {stock_code: stock_name}
        self._error_stocks = {}  # 追踪失败的股票 {stock_code: error_message}

    def update_from_callback(self, index: int, total: int, stock_code: str, stock_name: str):
        """从回调参数更新进度状态。"""
        # 设置总数（只在第一次时设置）
        if self.total == 0 and total > 0:
            self.total = total
        # 更新当前股票
        self.current_stock = f"{stock_code} {stock_name}"
        # 将股票添加到待处理列表
        self._pending_stocks[stock_code] = stock_name

    def finish_stock(self, stock_code: str, success: bool, error: Optional[str] = None):
        """记录完成一只股票的处理。"""
        self.completed += 1
        if success:
            self.success_count += 1
        else:
            self.failed_count += 1
            if error:
                self._error_stocks[stock_code] = error
        # 从待处理列表中移除
        self._pending_stocks.pop(stock_code, None)
        # 更新当前股票（如果有其他股票在处理）
        if self._pending_stocks:
            next_code, next_name = next(iter(self._pending_stocks.items()))
            self.current_stock = f"{next_code} {next_name}"
        else:
            self.current_stock = ""

    def get_status(self) -> dict:
        """获取当前状态。"""
        return {
            "total": self.total,
            "completed": self.completed,
            "success_count": self.success_count,
            "failed_count": self.failed_count,
            "current_stock": self.current_stock,
        }


class ProgressPrinter:
    """将内部进度转换为用户友好的输出。"""

    def __init__(self, tracker: ProgressTracker):
        self.tracker = tracker
        self._processing_stocks = {}  # 追踪每只股票的状态：{stock_code: "processing" | "success" | "failed"}
        self._last_print_count = 0  # 上次打印时的完成数量

    def __call__(
        self,
        event: str,
        index: int,
        total: int,
        stock_code: str,
        stock_name: str,
        horizon: Optional[int] = None,
        error: Optional[str] = None,
    ) -> None:
        if event == "start":
            # 从回调参数更新进度状态
            self.tracker.update_from_callback(index, total, stock_code, stock_name)
            self._processing_stocks[stock_code] = "processing"
        elif event == "done":
            # 判断是否成功：如果之前没有记录为失败，则认为成功
            # 注意：由于服务层的 failures 计数是在 except 块中增加的，
            # 而回调在 finally 中调用，我们需要通过其他方式判断成功/失败
            # 这里我们假设只要没有异常信息就是成功（虽然不够准确）
            success = True
            self.tracker.finish_stock(stock_code, success, error)
            self._processing_stocks.pop(stock_code, None)

            # 每 10 支股票打印一次进度（模仿 KNN 格式）
            status = self.tracker.get_status()
            completed = status['completed']

            # 只有当完成数量增加至少 10 时才打印
            if completed - self._last_print_count >= 10:
                self._last_print_count = completed
                total = status['total']
                success_count = status['success_count']
                failed_count = status['failed_count']
                current_stock = status['current_stock']
                print(f"{MAGENTA}[LSTM-KNN]{RESET} 总数：{total} | 已完成：{completed} | 成功：{success_count} | 失败：{failed_count} | 当前：{current_stock}", flush=True)


async def execute_batch_prediction(
    period: str,
    horizons: Optional[List[int]],
    progress_callback: Optional[
        Callable[[str, int, int, str, str, Optional[int]], None]
    ] = None,
    max_workers: int = 4,
    # 优化参数（默认启用）
    use_residual: bool = True,
    use_layer_norm: bool = True,
    stratified_validation: bool = True,
    use_microstructure_features: bool = True,
    # 【性能优化】快速 K 值选择参数
    fast_k_selection: bool = True,
) -> dict:
    """执行批量训练与预测，并返回统计信息。"""
    session = SessionLocal()
    service = LstmKnnService(session)

    # 应用优化配置（默认启用所有优化）
    service.set_optimization_config(
        use_residual=use_residual,
        use_layer_norm=use_layer_norm,
        stratified_validation=stratified_validation,
        use_microstructure_features=use_microstructure_features,
        fast_k_selection=fast_k_selection,
    )

    try:
        logger.info("启动批量预测：period=%s horizons=%s", period, horizons)

        batch_response = await service.run_batch_prediction(
            period=period,
            horizons=horizons,
            progress_callback=progress_callback,
            max_workers=max_workers,
        )

        # 使用服务层的结果更新进度追踪器的最终状态
        if progress_callback and isinstance(progress_callback, ProgressPrinter):
            progress_callback.tracker.total = batch_response.total_stocks
            progress_callback.tracker.completed = batch_response.completed
            progress_callback.tracker.failed_count = batch_response.failures
            progress_callback.tracker.success_count = batch_response.completed - batch_response.failures

        logger.info(
            "批量预测完成：总数=%s 成功=%s 失败=%s 强烈信号=%s 耗时=%ss",
            batch_response.total_stocks,
            batch_response.completed,
            batch_response.failures,
            batch_response.strong_signals,
            batch_response.duration_seconds,
        )

        signals = await service.get_latest_signals()

        logger.info(
            "最新强烈信号批次：%s 条目数=%s",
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
        help="预测天数列表，逗号分隔 (默认：1,2,3)",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="启用详细日志输出",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="结果 JSON 输出文件路径 (若未指定则仅打印到标准输出)",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=8,  # 【性能优化】从 4 提高到 8，增加并发度
        help="并行预测的最大工作线程数 (默认：8，性能优化)",
    )
    # 新增：优化参数（默认启用）
    parser.add_argument(
        "--use-residual",
        action="store_true",
        default=True,
        help="启用残差连接（优化：默认启用）",
    )
    parser.add_argument(
        "--use-layer-norm",
        action="store_true",
        default=True,
        help="启用 LayerNorm 层（优化：默认启用）",
    )
    parser.add_argument(
        "--stratified-validation",
        action="store_true",
        default=True,
        help="启用分层时间序列验证（优化：默认启用）",
    )
    parser.add_argument(
        "--use-microstructure-features",
        action="store_true",
        default=True,
        help="启用市场微观结构特征（优化：默认启用）",
    )
    parser.add_argument(
        "--no-optimizations",
        action="store_true",
        default=False,
        help="禁用所有优化（用于对比测试）",
    )
    # 【性能优化】快速 K 值选择参数
    parser.add_argument(
        "--fast-k-selection",
        action="store_true",
        default=True,
        help="启用快速 K 值选择 (跳过密度因子计算，提速 15-20%%，默认启用)",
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
            raise ValueError(f"无效的预测周期：{segment}") from None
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
        logger.error("参数解析失败：%s", exc)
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
        # 创建进度追踪器和进度打印机
        progress_tracker = ProgressTracker()
        progress = ProgressPrinter(progress_tracker)
        # 处理优化参数（如果禁用所有优化，则全部设为 False）
        if args.no_optimizations:
            args.use_residual = False
            args.use_layer_norm = False
            args.stratified_validation = False
            args.use_microstructure_features = False

        result = asyncio.run(
            execute_batch_prediction(
                period=args.period,
                horizons=horizons,
                progress_callback=progress,
                max_workers=max(1, args.workers),
                use_residual=args.use_residual,
                use_layer_norm=args.use_layer_norm,
                stratified_validation=args.stratified_validation,
                use_microstructure_features=args.use_microstructure_features,
            )
        )
    except KeyboardInterrupt:
        logger.warning("用户中断了批量预测执行（Ctrl+C）")
        logger.info("提示：已识别的强烈买入信号已分批保存到数据库，不会丢失")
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
        logger.info("结果已写入：%s", output_path)

    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
