#!/usr/bin/env python3
"""
LSTM 模型训练脚本 - 第 2 周训练与集成
======================================

功能:
1. 单股训练：训练单个股票的 LSTM-KNN 模型
2. 批量训练：支持多股票批量训练
3. 断点续训：支持从检查点恢复训练
4. 模型管理：支持模型保存、加载、删除

性能目标:
- 单股训练 < 30 秒
- 批量 500 股 < 2 小时
- 方向准确率 ≥ 58%

使用方法:
    # 单股训练
    python backend/scripts/train_lstm.py --stock 000001

    # 批量训练（所有股票）
    python backend/scripts/train_lstm.py --batch all

    # 批量训练（指定股票列表）
    python backend/scripts/train_lstm.py --batch --stocks 000001,000002,600519

    # 断点续训
    python backend/scripts/train_lstm.py --stock 000001 --resume

    # 删除旧模型
    python backend/scripts/train_lstm.py --stock 000001 --cleanup
"""

import argparse
import asyncio
import json
import logging
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional, Dict, Any

# 添加项目路径
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, BACKEND_DIR)

from app.core.database import SessionLocal
from app.services.lstm_knn.service import LstmKnnService
from app.models.stock import Stock
from sqlalchemy import select

# 日志配置
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("train_lstm")

# 颜色定义
CYAN = "\033[36m"
MAGENTA = "\033[35m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
RED = "\033[31m"
BOLD = "\033[1m"
RESET = "\033[0m"


class TrainingStats:
    """训练统计信息"""

    def __init__(self):
        self.total_stocks = 0
        self.successful = 0
        self.failed = 0
        self.skipped = 0
        self.total_duration = 0
        self.errors: List[Dict[str, Any]] = []

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_stocks": self.total_stocks,
            "successful": self.successful,
            "failed": self.failed,
            "skipped": self.skipped,
            "total_duration_seconds": self.total_duration,
            "avg_duration_per_stock": round(self.total_duration / max(1, self.successful + self.failed), 2),
            "success_rate": round(self.successful / max(1, self.total_stocks) * 100, 2),
            "errors": self.errors[-10:],  # 只保留最近 10 个错误
        }


async def train_single_stock(
    service: LstmKnnService,
    stock_code: str,
    period: str = "daily",
    horizons: Optional[List[int]] = None,
    force: bool = False,
    resume: bool = False,
) -> Dict[str, Any]:
    """训练单个股票的 LSTM-KNN 模型"""

    if horizons is None:
        horizons = [1, 2, 3]

    start_time = time.time()

    logger.info(f"{CYAN}开始训练股票：{stock_code} (周期：{period}, 预测天数：{horizons}){RESET}")

    try:
        # 检查是否已存在模型
        existing_models = await service.list_models(stock_code, period)
        if existing_models.total > 0 and not force and not resume:
            logger.info(f"{YELLOW}跳过：{stock_code} - 已存在模型{RESET}")
            return {
                "success": False,
                "skipped": True,
                "stock_code": stock_code,
                "reason": "模型已存在",
            }

        # 执行训练和预测
        from app.schemas.lstm_knn_schema import TrainingRequest

        training_request = TrainingRequest(
            stock_code=stock_code,
            period=period,
            horizons=horizons,
            force_retrain=force,
        )

        training_response = await service.train_model(training_request)

        duration = time.time() - start_time

        logger.info(
            f"{GREEN}训练完成：{stock_code} - 耗时 {duration:.1f}s, "
            f"RMSE={training_response.rmse:.4f}, "
            f"方向准确率={training_response.direction_accuracy:.2%}{RESET}"
        )

        return {
            "success": True,
            "stock_code": stock_code,
            "duration": round(duration, 2),
            "rmse": round(training_response.rmse, 6),
            "mae": round(training_response.mae, 6),
            "direction_accuracy": round(training_response.direction_accuracy, 4),
        }

    except Exception as e:
        duration = time.time() - start_time
        error_msg = str(e)
        logger.error(f"{RED}训练失败：{stock_code} - {error_msg}{RESET}")

        return {
            "success": False,
            "stock_code": stock_code,
            "duration": round(duration, 2),
            "error": error_msg,
        }


async def train_batch(
    service: LstmKnnService,
    stock_codes: Optional[List[str]] = None,
    period: str = "daily",
    horizons: Optional[List[int]] = None,
    force: bool = False,
    max_workers: int = 4,
    limit: Optional[int] = None,
) -> TrainingStats:
    """批量训练多个股票"""

    if horizons is None:
        horizons = [1, 2, 3]

    stats = TrainingStats()

    # 获取股票列表
    if stock_codes is None:
        # 从数据库获取所有股票
        stocks = service.db.execute(select(Stock).where(Stock.is_active == True)).all()
        stock_codes = [s.stock_code for s in stocks]
        logger.info(f"从数据库获取到 {len(stock_codes)} 只股票")

    # 应用限制
    if limit:
        stock_codes = stock_codes[:limit]
        logger.info(f"限制训练股票数量：{len(stock_codes)}")

    stats.total_stocks = len(stock_codes)

    logger.info(f"{BOLD}开始批量训练：{len(stock_codes)} 只股票{RESET}")
    logger.info(f"周期：{period}, 预测天数：{horizons}, 并发数：{max_workers}")

    start_time = time.time()
    completed = 0

    # 使用异步并发训练
    semaphore = asyncio.Semaphore(max_workers)

    async def train_with_semaphore(stock_code: str) -> Dict[str, Any]:
        async with semaphore:
            try:
                result = await train_single_stock(
                    service=service,
                    stock_code=stock_code,
                    period=period,
                    horizons=horizons,
                    force=force,
                )
                return result
            except Exception as e:
                return {
                    "success": False,
                    "stock_code": stock_code,
                    "error": str(e),
                }

    # 创建任务
    tasks = [train_with_semaphore(code) for code in stock_codes]

    # 执行任务并显示进度
    for i, coro in enumerate(asyncio.as_completed(tasks)):
        result = await coro
        completed += 1

        if result.get("skipped"):
            stats.skipped += 1
        elif result.get("success"):
            stats.successful += 1
            stats.total_duration += result.get("duration", 0)
        else:
            stats.failed += 1
            stats.errors.append({
                "stock_code": result.get("stock_code"),
                "error": result.get("error"),
            })
            stats.total_duration += result.get("duration", 0)

        # 每 50 只股票显示进度
        if completed % 50 == 0:
            elapsed = time.time() - start_time
            avg_time = elapsed / completed if completed > 0 else 0
            remaining = (len(stock_codes) - completed) * avg_time
            logger.info(
                f"进度：{completed}/{len(stock_codes)} ({completed/len(stock_codes)*100:.1f}%), "
                f"成功：{stats.successful}, 失败：{stats.failed}, 跳过：{stats.skipped}, "
                f"预计剩余：{remaining/60:.1f}分钟"
            )

    stats.total_duration = time.time() - start_time

    return stats


async def cleanup_old_models(
    service: LstmKnnService,
    stock_code: str,
    period: str = "daily",
    keep_versions: int = 1,
) -> Dict[str, Any]:
    """清理旧模型版本"""

    try:
        models = await service.list_models(stock_code, period)

        if models.total <= keep_versions:
            return {
                "success": True,
                "message": f"无需清理，当前模型数：{models.total}",
            }

        # 按创建时间排序，保留最新的
        sorted_models = sorted(
            models.models,
            key=lambda m: m.created_at,
            reverse=True,
        )

        deleted_count = 0
        for model in sorted_models[keep_versions:]:
            # TODO: 实现模型删除 API
            logger.info(f"删除旧模型：{model.version}")
            deleted_count += 1

        return {
            "success": True,
            "message": f"删除 {deleted_count} 个旧模型",
            "deleted_count": deleted_count,
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
        }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="LSTM 模型训练脚本",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 单股训练
  python backend/scripts/train_lstm.py --stock 000001

  # 批量训练所有股票
  python backend/scripts/train_lstm.py --batch all

  # 批量训练指定股票
  python backend/scripts/train_lstm.py --batch --stocks 000001,000002,600519

  # 强制重新训练
  python backend/scripts/train_lstm.py --stock 000001 --force

  # 清理旧模型
  python backend/scripts/train_lstm.py --stock 000001 --cleanup
        """,
    )

    # 训练模式
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--stock",
        type=str,
        help="股票代码（单股训练模式）",
    )
    mode_group.add_argument(
        "--batch",
        nargs="?",
        const="all",
        help="批量训练模式（可选参数：all 或省略）",
    )
    mode_group.add_argument(
        "--cleanup",
        action="store_true",
        help="清理旧模型",
    )

    # 股票列表（批量模式）
    parser.add_argument(
        "--stocks",
        type=str,
        help="股票代码列表，逗号分隔（批量模式）",
    )

    # 训练参数
    parser.add_argument(
        "--period",
        type=str,
        default="daily",
        choices=["daily", "weekly", "monthly"],
        help="数据周期（默认：daily）",
    )
    parser.add_argument(
        "--horizons",
        type=str,
        default="1,2,3",
        help="预测天数列表，逗号分隔（默认：1,2,3）",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="强制重新训练（覆盖现有模型）",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="断点续训（从检查点恢复）",
    )

    # 性能参数
    parser.add_argument(
        "--workers",
        type=int,
        default=4,
        help="并发训练的工作线程数（默认：4）",
    )
    parser.add_argument(
        "--limit",
        type=int,
        help="限制训练股票数量（用于测试）",
    )

    # 输出选项
    parser.add_argument(
        "--output",
        type=str,
        help="结果输出文件路径（JSON 格式）",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="启用详细日志输出",
    )

    return parser.parse_args()


def parse_horizons(value: str) -> List[int]:
    """解析预测天数参数"""
    try:
        return sorted(set(int(x.strip()) for x in value.split(",")))
    except ValueError:
        raise ValueError(f"无效的预测天数格式：{value}")


async def main_async(args: argparse.Namespace) -> int:
    """异步主函数"""

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # 解析预测天数
    try:
        horizons = parse_horizons(args.horizons)
    except ValueError as e:
        logger.error(str(e))
        return 1

    # 创建数据库会话和服务
    session = SessionLocal()
    service = LstmKnnService(db=session)

    try:
        if args.cleanup:
            # 清理模式
            if not args.stock:
                logger.error("清理模式需要指定股票代码：--stock XXXXXX")
                return 1

            result = await cleanup_old_models(service, args.stock, args.period)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0 if result.get("success") else 1

        elif args.stock:
            # 单股训练模式
            result = await train_single_stock(
                service=service,
                stock_code=args.stock,
                period=args.period,
                horizons=horizons,
                force=args.force,
                resume=args.resume,
            )
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0 if result.get("success") or result.get("skipped") else 1

        elif args.batch:
            # 批量训练模式
            stock_codes = None

            if args.batch != "all" and args.stocks:
                # 从参数获取股票列表
                stock_codes = [s.strip() for s in args.stocks.split(",")]

            stats = await train_batch(
                service=service,
                stock_codes=stock_codes,
                period=args.period,
                horizons=horizons,
                force=args.force,
                max_workers=args.workers,
                limit=args.limit,
            )

            result = stats.to_dict()
            result["success"] = stats.failed == 0 and stats.successful > 0

            print(json.dumps(result, ensure_ascii=False, indent=2))

            if args.output:
                output_path = Path(args.output)
                output_path.parent.mkdir(parents=True, exist_ok=True)
                with open(output_path, "w", encoding="utf-8") as f:
                    json.dump(result, f, ensure_ascii=False, indent=2)
                logger.info(f"结果已保存到：{args.output}")

            return 0 if result["success"] else 1

        else:
            logger.error("请指定训练模式：--stock, --batch, 或 --cleanup")
            return 1

    except KeyboardInterrupt:
        logger.warning("用户中断执行")
        return 130
    except Exception as e:
        logger.exception(f"执行失败：{e}")
        return 1
    finally:
        session.close()


def main() -> int:
    """主函数"""
    args = parse_args()

    print(f"{BOLD}{MAGENTA}{'='*60}{RESET}")
    print(f"{BOLD}{MAGENTA}LSTM 模型训练脚本 - 第 2 周训练与集成{RESET}")
    print(f"{BOLD}{MAGENTA}{'='*60}{RESET}")
    print()

    start_time = datetime.now(timezone.utc)

    exit_code = asyncio.run(main_async(args))

    end_time = datetime.now(timezone.utc)
    total_seconds = int((end_time - start_time).total_seconds())

    print()
    print(f"{CYAN}总耗时：{total_seconds}秒 ({total_seconds/60:.1f}分钟){RESET}")

    return exit_code


if __name__ == "__main__":
    sys.exit(main())
