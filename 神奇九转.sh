#!/usr/bin/env bash

set -euo pipefail

# Embedded database connection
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
    from app.services.lstm_new.magic_nine_turn_service import MagicNineTurnService
    from app.core.database import SessionLocal
    print("使用服务: LSTM-KNN 神奇九转计算")
except Exception as e:
    print(f"[FATAL] Import backend services failed: {e}")
    sys.exit(1)

# Optionally try to override database URL used by config manager, if present
try:
    from app.core.config_manager import config_manager
    db_url_env = os.environ.get("DB_URL_OVERRIDE")
    if db_url_env:
        os.environ["DATABASE_URL"] = db_url_env
except Exception:
    pass

async def run_magic_nine_turn():
    db = SessionLocal()
    try:
        print("========================================")
        print("神奇九转计算脚本")
        print("开始时间:", datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
        print("========================================")
        print("")

        # 创建服务实例
        service = MagicNineTurnService(db=db)

        # 检查是否有今日股票数据
        print("正在检查今日股票数据...")
        from sqlalchemy import text
        result = db.execute(text("SELECT COUNT(*) FROM today_stocks")).scalar()
        if result == 0:
            print("⚠️  没有找到今日股票数据！")
            print("请先通过 AI 分析或其他方式添加今日股票数据")
            return 1

        print(f"找到 {result} 条股票数据")
        print("")

        # 执行神奇九转计算
        print("正在执行神奇九转计算...")
        result = await service.filter_magic_nine_turn()

        # 显示结果
        print("")
        print("========================================")
        print("神奇九转计算结果")
        print("========================================")
        print(f"成功: {result.get('success')}")
        print(f"消息: {result.get('message')}")
        if result.get('filter_time'):
            print(f"计算时间: {result.get('filter_time')}")

        if result.get('success') and result.get('results'):
            print("")
            print("详细结果:")
            for r in result.get('results', []):
                stock_code = r.get('stock_code')
                stock_name = r.get('stock_name')
                signal = r.get('nine_turn_signal')
                print(f"  {stock_code} {stock_name}: {signal}")
            print("")

        if result.get('success'):
            print("✅ 神奇九转计算完成！")
        else:
            print("⚠️  神奇九转计算失败")

        print("========================================")

        return 0 if result.get('success') else 1
    except Exception as e:
        print(f"❌ 神奇九转计算执行失败: {e}")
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
        return asyncio.run(run_magic_nine_turn())
    except RuntimeError:
        # In case already in an event loop (rare when embedded), fallback
        loop = asyncio.get_event_loop()
        return loop.run_until_complete(run_magic_nine_turn())

if __name__ == "__main__":
    sys.exit(main())
PY
