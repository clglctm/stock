#!/usr/bin/env bash

set -euo pipefail

# Embedded database connection (as requested)
DB_URL="postgresql://chenli:011235@127.0.0.1:5432/stock_analysis"

# 参数：是否使用混合集成服务（默认False，保持向后兼容）
USE_HYBRID="${USE_HYBRID:-false}"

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

exec "$PYTHON_BIN" - << 'PY'
import asyncio
import os
import sys
import time
from datetime import date

# 根据环境变量选择服务
use_hybrid = os.environ.get("USE_HYBRID", "false").lower() == "true"

# Ensure project backend is importable
try:
    if use_hybrid:
        from app.services.knn_batch_predict_service import knn_batch_predict_hybrid_service as knn_service
        service_name = "KNN混合集成批量预测"
        service_desc = "KNN + Transformer + TCN"
    else:
        from app.services.knn_batch_predict_service import knn_batch_predict_service as knn_service
        service_name = "KNN批量预测"
        service_desc = "增强KNN"

    from app.core.database import SessionLocal
    print(f"使用服务: {service_name} ({service_desc})")
except Exception as e:
    print(f"[FATAL] Import backend services failed: {e}")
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
        # Initialize progress display
        print(f"开始执行{service_name} (force=True) …")

        # Start background task
        task = asyncio.create_task(knn_service.execute_batch_prediction(db, force=True))

        last_print = 0.0
        # While running, poll progress and print dynamic stats
        while not task.done():
            progress = knn_service.get_progress()
            now = time.time()
            if now - last_print >= 0.5:
                total = progress.get('total', 0)
                current = progress.get('current', 0)
                success = progress.get('success_count', 0)
                failed = progress.get('failed_count', 0)
                current_stock = progress.get('current_stock', '')
                print(f"总数: {total} | 已完成: {current} | 成功: {success} | 失败: {failed} | 当前: {current_stock}")
                last_print = now
            await asyncio.sleep(0.25)

        # Await result and compute skipped count from results list
        result = await task
        total = int(result.get('total', 0))
        success = int(result.get('success', 0))
        failed = int(result.get('failed', 0))
        results = result.get('results', []) or []
        skipped = sum(1 for r in results if r.get('status') == 'skipped')

        print("—— 执行完成 ——")
        print(f"全部股票数量: {total}")
        print(f"已完成预测的股票数量: {success}")
        print(f"样本数量不足的股票数量: {skipped}")
        # 说明：failed 包含 skipped 与其他失败，两者之和应等于 failed
        other_failed = max(failed - skipped, 0)
        if other_failed:
            print(f"其他失败数量: {other_failed}")

        return 0
    except Exception as e:
        print(f"[ERROR] 执行批量预测失败: {e}")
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
