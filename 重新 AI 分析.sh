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

exec "$PYTHON_BIN" - << 'PY'
import asyncio
import os
import sys
from datetime import datetime

# Ensure project backend is importable
try:
    from app.services.lstm_knn_ai_analysis_service import LstmKnnAIAnalysisService
    from app.core.database import SessionLocal
    print("使用服务: LSTM-KNN AI 分析")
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

async def run_ai_analysis():
    db = SessionLocal()
    try:
        print("========================================")
        print("LSTM-KNN AI 分析脚本")
        print("开始时间:", datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
        print("========================================")
        print("")

        # 创建服务实例
        service = LstmKnnAIAnalysisService(db=db)

        # 检查是否有交叉比对数据
        print("正在检查交叉比对数据...")
        from sqlalchemy import text
        result = db.execute(text("SELECT COUNT(*) FROM lstm_knn_all")).scalar()
        if result == 0:
            print("⚠️  没有找到交叉比对数据！")
            print("请先执行交叉比对：./重新交叉比对.sh")
            return 1

        print(f"找到 {result} 条交叉比对数据")
        print("")

        # 执行 AI 分析
        print("正在执行 AI 分析...")
        print("提示: 此过程可能需要几分钟时间")
        result = await service.generate_ai_analysis()

        # 显示结果
        print("")
        print("========================================")
        print("AI 分析结果")
        print("========================================")
        print(f"成功: {result.get('success')}")
        print(f"消息: {result.get('message')}")
        if result.get('report_id'):
            print(f"报告ID: {result.get('report_id')}")
        if result.get('created_at'):
            print(f"创建时间: {result.get('created_at')}")
        print("")

        if result.get('success'):
            print("✅ AI 分析完成！")
        else:
            print("⚠️  AI 分析失败")

        print("========================================")

        return 0 if result.get('success') else 1
    except Exception as e:
        print(f"❌ AI 分析执行失败: {e}")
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
        return asyncio.run(run_ai_analysis())
    except RuntimeError:
        # In case already in an event loop (rare when embedded), fallback
        loop = asyncio.get_event_loop()
        return loop.run_until_complete(run_ai_analysis())

if __name__ == "__main__":
    sys.exit(main())
PY
