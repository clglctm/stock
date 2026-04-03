#!/usr/bin/env bash

set -euo pipefail

# Embedded database connection (as requested)
DB_URL="postgresql://chenli:011235@127.0.0.1:5432/stock_analysis"

# 参数：是否使用混合集成服务（默认False，保持向后兼容）
USE_HYBRID="${USE_HYBRID:-false}"

# 参数：是否使用v2增强服务（默认true，使用最新的优化方案）
USE_V2_ENHANCED="${USE_V2_ENHANCED:-true}"

# Prefer project Python in backend/venv_clean if available
ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
PYTHON_BIN="python3"
if [ -x "$ROOT_DIR/backend/venv_clean/bin/python" ]; then
  PYTHON_BIN="$ROOT_DIR/backend/venv_clean/bin/python"
elif [ -x "$ROOT_DIR/venv_clean/bin/python" ]; then
  PYTHON_BIN="$ROOT_DIR/venv_clean/bin/python"
fi

# Ensure backend is importable
export PYTHONPATH="$ROOT_DIR/backend${PYTHONPATH:+:$PYTHONPATH}"

# Force downstream code to use embedded DB URL where supported
export DB_URL_OVERRIDE="$DB_URL"

# 导出v2增强服务开关
export USE_V2_ENHANCED="$USE_V2_ENHANCED"

# 使用 Python 解释器执行脚本（不使用 exec，避免信号处理失效）
"$PYTHON_BIN" - << 'PY'
import asyncio
import os
import sys
import time
import signal
from datetime import date

# 定义颜色
CYAN = "\033[36m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
RED = "\033[31m"
RESET = "\033[0m"

# 信号处理
def signal_handler(signum, frame):
    print(f"\n{CYAN}[KNN]{RESET} {YELLOW}[用户中断] 预测已停止{RESET}")
    sys.exit(130)  # 130 是 Ctrl+C 的标准退出码

signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

# 根据环境变量选择服务
use_hybrid = os.environ.get("USE_HYBRID", "false").lower() == "true"
use_v2_enhanced = os.environ.get("USE_V2_ENHANCED", "true").lower() == "true"

# Ensure project backend is importable
try:
    if use_v2_enhanced:
        from app.services.knn_batch_predict_service import knn_batch_predict_service as knn_service
        service_name = "KNN v2增强批量预测"
        service_desc = "高级特征 + 多距离度量 + 自适应算法"
    elif use_hybrid:
        from app.services.knn_batch_predict_service import knn_batch_predict_hybrid_service as knn_service
        service_name = "KNN混合集成批量预测"
        service_desc = "KNN + Transformer + TCN"
    else:
        from app.services.knn_batch_predict_service import knn_batch_predict_service as knn_service
        service_name = "KNN批量预测"
        service_desc = "增强KNN"

    from app.core.database import SessionLocal
    print(f"{CYAN}[KNN]{RESET} 使用服务: {service_name} ({service_desc})")
except Exception as e:
    print(f"{RED}[KNN][FATAL]{RESET} Import backend services failed: {e}")
    sys.exit(1)

# Optionally try to override database URL used by config manager, if present
try:
    from app.core.config_manager import config_manager
    db_url_env = os.environ.get("DB_URL_OVERRIDE")
    if db_url_env:
        # Some config managers read env internally; if not, try setting explicitly
        os.environ["DATABASE_URL"] = db_url_env
except Exception:
    pass

async def run_prediction():
    # Create a disposable session (service will spawn independent sessions internally)
    db = SessionLocal()
    try:
        # ========== Step 1: 验证功能已禁用 ==========
        # 注意：验证系统已废弃（依赖的 knn_predictions 表已删除）
        # 如需验证功能，请使用 knn_enhanced_predictions 表
        print(f"{CYAN}[KNN]{RESET} {YELLOW}验证功能已禁用（废弃的表已删除）{RESET}")

        # ========== Step 2: 执行当天预测 ==========
        # Initialize progress display
        print(f"{CYAN}[KNN]{RESET} 开始执行{service_name} (force=True) …")

        # Start background task
        task = asyncio.create_task(knn_service.execute_batch_prediction(db, force=True))

        last_print = 0.0
        # While running, poll progress and print dynamic stats
        while not task.done():
            progress = knn_service.get_progress()
            # 只在 is_running=True 时才开始打印进度（避免显示总数：0）
            if not progress.get('is_running', False):
                await asyncio.sleep(0.25)
                continue
            now = time.time()
            if now - last_print >= 0.5:
                total = progress.get('total', 0)
                current = progress.get('current', 0)
                success = progress.get('success_count', 0)
                failed = progress.get('failed_count', 0)
                skipped = progress.get('skipped_count', 0)
                current_stock = progress.get('current_stock', '')
                print(f"{CYAN}[KNN]{RESET} 总数：{total} | 已完成:{current} | 成功:{success} | 失败:{failed}(跳过:{skipped}) | 当前：{current_stock}")
                last_print = now
            await asyncio.sleep(0.25)

        # Await result and compute skipped count from results list
        result = await task
        total = int(result.get('total', 0))
        success = int(result.get('success', 0))
        failed = int(result.get('failed', 0))
        results = result.get('results', []) or []
        skipped = sum(1 for r in results if r.get('status') == 'skipped')
        filtered = progress.get('filtered_count', 0)

        print(f"{GREEN}[KNN]{RESET} —— 执行完成 ——")
        print(f"{CYAN}[KNN]{RESET} 全部股票数量: {total}")
        print(f"{CYAN}[KNN]{RESET} 已完成预测的股票数量: {success}")
        print(f"{CYAN}[KNN]{RESET} 样本数量不足的股票数量: {skipped}")
        print(f"{CYAN}[KNN]{RESET} 涨幅不足 5% 的股票数量：{filtered}")
        # 说明：failed 包含 skipped 与其他失败，两者之和应等于 failed
        other_failed = max(failed - skipped, 0)
        if other_failed:
            print(f"{CYAN}[KNN]{RESET} 其他失败数量: {other_failed}")

        return 0
    except Exception as e:
        print(f"{RED}[KNN][ERROR]{RESET} 执行批量预测失败: {e}")
        return 1
    finally:
        try:
            db.close()
        except Exception:
            pass

def main():
    # Run within fresh asyncio loop
    try:
        return asyncio.run(run_prediction())
    except RuntimeError:
        # In case already in an event loop (rare when embedded), fallback
        loop = asyncio.get_event_loop()
        return loop.run_until_complete(run_prediction())

if __name__ == "__main__":
    sys.exit(main())
PY
