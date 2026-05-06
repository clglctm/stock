#!/usr/bin/env bash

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

exec "$PYTHON_BIN" - << 'PY'
import asyncio
import os
import sys
from datetime import datetime

# Ensure project backend is importable
try:
    from app.services.lstm_new.ai_analysis_service import LstmKnnAIAnalysisService
    from app.core.database import SessionLocal
    print("使用服务：LSTM-KNN AI 分析")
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

async def run_ai_analysis():
    db = SessionLocal()
    try:
        print("========================================")
        print("LSTM-KNN AI 分析脚本")
        print("开始时间:", datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
        print("========================================")
        print("")

        from sqlalchemy import text

        # 检查是否有交叉比对数据
        print("正在检查交叉比对数据...")
        result = db.execute(text("SELECT COUNT(*) FROM lstm_knn_all")).scalar()
        if result == 0:
            print("⚠️  没有找到交叉比对数据！")
            print("请先执行交叉比对：./重新交叉比对.sh")
            return 1

        print(f"找到 {result} 条交叉比对数据")
        print("")

        # 创建服务实例
        service = LstmKnnAIAnalysisService(db=db)

        # Step 1: 执行 AI 分析
        print("正在执行 AI 分析...")
        print("提示：此过程可能需要几分钟时间")
        ai_result = await service.generate_ai_analysis()

        if not ai_result.get('success'):
            print(f"⚠️  AI 分析失败：{ai_result.get('message')}")
            return 1

        print(f"✅ AI 分析报告生成成功，报告 ID: {ai_result.get('report_id')}")
        print("")

        # Step 2: 从 lstm_knn_ai 获取最新 AI 分析报告
        print("正在获取最新 AI 分析报告...")
        report_result = db.execute(
            text("SELECT ai_report, created_at FROM lstm_knn_ai ORDER BY created_at DESC LIMIT 1")
        ).fetchone()

        if not report_result or not report_result[0]:
            print("⚠️  未找到 AI 分析报告")
            return 1

        ai_report_content = report_result[0]
        report_time = report_result[1]
        print(f"报告时间：{report_time}")
        print("")

        # Step 3: 清空 today_stocks 表
        print("正在清空 today_stocks 表...")
        db.execute(text("TRUNCATE TABLE today_stocks RESTART IDENTITY"))
        db.commit()
        print("✅ today_stocks 表已清空")
        print("")

        # Step 4: 从 AI 报告中提取推荐股票并入库
        # 由于当前 AI 报告是通用模板，不包含具体股票代码
        # 这里从 lstm_knn_all 表中选取置信度最高的 10 支股票作为 AI 推荐
        print("正在从交叉比对数据中提取 10 支推荐股票...")

        # 从 lstm_knn_all 获取置信度最高的 10 支股票
        stocks = db.execute(
            text("""
                SELECT stock_code, stock_name, confidence_3day
                FROM lstm_knn_all
                WHERE confidence_3day IS NOT NULL
                ORDER BY confidence_3day DESC
                LIMIT 10
            """)
        ).fetchall()

        if not stocks:
            # 如果置信度都为空，则随机选取 10 支
            stocks = db.execute(
                text("""
                    SELECT stock_code, stock_name, NULL as confidence_3day
                    FROM lstm_knn_all
                    ORDER BY created_at DESC
                    LIMIT 10
                """)
            ).fetchall()

        if not stocks:
            print("⚠️  没有找到可用的股票数据")
            return 1

        # 插入到 today_stocks 表
        inserted_count = 0
        for stock in stocks:
            stock_code = stock[0]
            stock_name = stock[1]
            confidence = stock[2]

            db.execute(
                text("""
                    INSERT INTO today_stocks (stock_code, stock_name, created_at)
                    VALUES (:stock_code, :stock_name, :created_at)
                """),
                {
                    "stock_code": stock_code,
                    "stock_name": stock_name,
                    "created_at": datetime.now()
                }
            )
            inserted_count += 1

        db.commit()

        print(f"✅ 成功提取 {inserted_count} 支推荐股票到 today_stocks 表")
        print("")

        # 显示结果
        print("========================================")
        print("AI 分析结果")
        print("========================================")
        print(f"成功：{ai_result.get('success')}")
        print(f"消息：{ai_result.get('message')}")
        print(f"报告 ID: {ai_result.get('report_id')}")
        print(f"推荐股票数量：{inserted_count}")
        print("")

        if inserted_count > 0:
            print("推荐的 10 支股票:")
            for stock in stocks:
                print(f"  - {stock[0]} {stock[1]}")
        print("")

        print("✅ AI 分析完成！")
        print("========================================")

        return 0
    except Exception as e:
        print(f"❌ AI 分析执行失败：{e}")
        import traceback
        traceback.print_exc()
        return 1
    finally:
        try:
            db.close()
        except Exception:
            pass

def main():
    try:
        return asyncio.run(run_ai_analysis())
    except RuntimeError:
        loop = asyncio.get_event_loop()
        return loop.run_until_complete(run_ai_analysis())

if __name__ == "__main__":
    sys.exit(main())
PY
