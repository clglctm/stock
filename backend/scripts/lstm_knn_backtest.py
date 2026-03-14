#!/usr/bin/env python3
"""
离线运行 LSTM-KNN 回测流程。

功能：
1. 针对指定股票与预测天数，执行 LSTM-KNN 训练（包含验证）并记录回测指标。
2. 自动写入 `lstm_knn_backtest_results` 表，便于后续分析。
3. 输出统计信息（JSON），可供外部脚本解析。
"""

import argparse
import asyncio
import json
import logging
import os
import sys
from datetime import datetime, timezone
from typing import Dict, List, Optional, Sequence

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.dirname(SCRIPT_DIR)
PROJECT_ROOT = os.path.dirname(BACKEND_DIR)

sys.path.insert(0, BACKEND_DIR)
os.environ.setdefault("PROJECT_ROOT", PROJECT_ROOT)

from app.core.database import SessionLocal  # noqa: E402
from app.services.lstm_knn.service import LstmKnnService  # noqa: E402
from app.schemas.lstm_knn_schema import TrainingRequest  # noqa: E402

logger = logging.getLogger("run_lstm_knn_backtest")


def configure_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


async def run_backtest(
    period: str,
    horizons: Sequence[int],
    stock_codes: Optional[Sequence[str]],
    limit: Optional[int],
) -> Dict[str, object]:
    session = SessionLocal()
    service = LstmKnnService(session)

    summary: Dict[str, object] = {
        "period": period,
        "horizons": list(horizons),
        "stocks": [],
        "totals": {"processed": 0, "success": 0, "failed": 0},
    }

    try:
        if stock_codes:
            targets = [(code, code) for code in stock_codes]
        else:
            targets = service._fetch_stock_list(period)  # noqa: SLF001
            if limit:
                targets = targets[:limit]

        if not targets:
            logger.warning("未找到可用股票，结束回测。")
            return summary

        for index, (stock_code, stock_name) in enumerate(targets, start=1):
            summary["totals"]["processed"] += 1
            logger.info("[%d/%d] 回测股票 %s (%s)", index, len(targets), stock_code, stock_name)

            if not stock_code or not stock_code.strip():
                logger.warning("股票代码为空，跳过")
                summary["totals"]["failed"] += 1
                continue

            if not stock_code.isdigit():
                logger.warning("股票代码 %s 非数字格式，当前脚本暂不支持，跳过", stock_code)
                summary["totals"]["failed"] += 1
                continue

            per_stock_results: List[Dict[str, object]] = []
            stock_success = True

            for horizon in horizons:
                try:
                    config = service._ensure_default_config(stock_code, period)  # noqa: SLF001
                    if config.lookahead_days != horizon:
                        config.lookahead_days = horizon
                        config.updated_at = datetime.utcnow()
                        session.commit()

                    response = await service.train_model(
                        TrainingRequest(
                            stock_code=stock_code,
                            period=period,
                            config_id=config.id,
                            client_id=None,
                        )
                    )

                    per_stock_results.append(
                        {
                            "horizon": horizon,
                            "model_version": response.version,
                            "rmse": response.rmse,
                            "mae": response.mae,
                            "direction_accuracy": response.direction_accuracy,
                            "training_duration": response.training_duration,
                        }
                    )
                except Exception as exc:  # noqa: BLE001
                    logger.error(
                        "回测股票 %s (%s) horizon=%s 失败: %s",
                        stock_code,
                        stock_name,
                        horizon,
                        exc,
                        exc_info=True,
                    )
                    stock_success = False

            if per_stock_results:
                summary["stocks"].append(
                    {
                        "stock_code": stock_code,
                        "stock_name": stock_name,
                        "results": per_stock_results,
                    }
                )

            if stock_success:
                summary["totals"]["success"] += 1
            else:
                summary["totals"]["failed"] += 1

        return summary
    finally:
        session.close()


def parse_horizons(value: str) -> List[int]:
    horizons: List[int] = []
    for segment in value.split(","):
        segment = segment.strip()
        if not segment:
            continue
        try:
            horizons.append(int(segment))
        except ValueError as exc:
            raise ValueError(f"无效的预测周期: {segment}") from exc
    if not horizons:
        raise ValueError("至少需要一个预测周期")
    return sorted(set(horizons))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="运行 LSTM-KNN 回测流程并记录指标",
    )
    parser.add_argument("--period", default="daily", help="股票数据周期（默认：daily）")
    parser.add_argument(
        "--horizons",
        default="3",
        help="预测天数列表，逗号分隔（默认：3）",
    )
    parser.add_argument(
        "--stocks",
        default=None,
        help="股票代码列表，逗号分隔（默认：全部股票）",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="限制回测股票数量（默认：全部）",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="结果 JSON 输出文件路径，若未指定则仅打印到标准输出",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="启用详细日志输出",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    configure_logging(args.verbose)

    try:
        horizons = parse_horizons(args.horizons)
    except ValueError as exc:
        logger.error("参数解析失败: %s", exc)
        sys.exit(1)

    stocks = None
    if args.stocks:
        stocks = [code.strip() for code in args.stocks.split(",") if code.strip()]

    start = datetime.now(timezone.utc)
    try:
        result = asyncio.run(
            run_backtest(
                period=args.period,
                horizons=horizons,
                stock_codes=stocks,
                limit=args.limit,
            )
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("回测执行失败")
        print(
            json.dumps(
                {"success": False, "error": str(exc)},
                ensure_ascii=False,
            )
        )
        sys.exit(1)

    end = datetime.now(timezone.utc)
    result["success"] = True
    result["started_at"] = start.isoformat()
    result["finished_at"] = end.isoformat()
    result["total_seconds"] = int((end - start).total_seconds())

    if args.output:
        output_path = os.path.abspath(args.output)
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as file:
            json.dump(result, file, ensure_ascii=False, indent=2)
        logger.info("结果已写入: %s", output_path)

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()


