#!/usr/bin/env bash

set -euo pipefail

# Embedded database connection (as requested)
DB_URL="postgresql://chenli:011235@127.0.0.1:5432/stock_analysis"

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

# 加载环境变量（如果.env 文件存在）
if [ -f "$ROOT_DIR/backend/.env" ]; then
    export $(grep -v '^#' "$ROOT_DIR/backend/.env" | xargs)
    echo "✅ 已加载环境变量：$ROOT_DIR/backend/.env"
fi

# 清理 Python 缓存（确保使用最新代码）
echo "🧹 清理 Python 缓存..."
find "$ROOT_DIR/backend/app/services/lstm_new" -name "*.pyc" -delete 2>/dev/null || true
find "$ROOT_DIR/backend/app/services/lstm_new" -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true
echo "✅ Python 缓存已清理"

exec "$PYTHON_BIN" - << 'PY'
import asyncio
import os
import sys
from datetime import datetime

# Ensure project backend is importable
try:
    from app.services.lstm_new.cross_compare import LstmKnnService
    from app.core.database import SessionLocal
    print("使用服务: LSTM-KNN交叉比对")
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

async def run_cross_compare():
    db = SessionLocal()
    try:
        print("========================================")
        print("LSTM-KNN 交叉比对脚本")
        print("开始时间:", datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
        print("========================================")
        print("")

        # 清空 lstm_knn_all 表的历史数据
        from sqlalchemy import text
        db.execute(text("TRUNCATE TABLE lstm_knn_all RESTART IDENTITY"))
        db.commit()
        print("已清空 lstm_knn_all 表历史数据")
        print("")

        # 创建服务实例
        service = LstmKnnService(db=db)

        # 执行交叉比对
        print("正在执行交叉比对...")
        result = await service.cross_compare_signals()

        # 显示结果
        print("")
        print("========================================")
        print("交叉比对结果")
        print("========================================")
        print(f"LSTM批次时间: {result.lstm_batch_time}")
        print(f"KNN批次日期: {result.knn_batch_date}")
        print(f"比对时间: {result.comparison_time}")
        print(f"成功比对数量: {result.total}")
        print("")

        if result.success:
            print("✅ 交叉比对完成！")
        else:
            print("⚠️  交叉比对失败")
            print("可能原因:")
            print("  - LSTM-KNN 数据不存在")
            print("  - KNN 批量预测数据不存在")
            print("  - 没有找到共同股票")

        print("========================================")

        return 0 if result.success else 1
    except Exception as e:
        print(f"❌ 交叉比对执行失败: {e}")
        import traceback
        traceback.print_exc()
        return 1
    finally:
        try:
            db.close()
        except Exception:
            pass

def main():
    # Run within fresh asyncio loop
    try:
        return asyncio.run(run_cross_compare())
    except RuntimeError:
        # In case already in an event loop (rare when embedded), fallback
        loop = asyncio.get_event_loop()
        return loop.run_until_complete(run_cross_compare())

if __name__ == "__main__":
    sys.exit(main())
PY
