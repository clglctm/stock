#!/usr/bin/env bash

set -euo pipefail

# Fixed DB connection string (embedded as required)
DB_URL="postgresql://chenli:011235@127.0.0.1:5432/stock_analysis"

# Date calculation functions
compute_full_range_start() {
  echo "2022-01-01"
}

compute_year_start() {
  python3 - <<'PY'
from datetime import date
today = date.today()
print(f"{today.year}-01-01")
PY
}

compute_recent_7days_start() {
  python3 - <<'PY'
from datetime import date, timedelta
print((date.today() - timedelta(days=6)).isoformat())
PY
}

compute_window_end() {
  python3 - <<'PY'
from datetime import date
print(date.today().isoformat())
PY
}

# Optional: limit number of stocks for quick verification (export LIMIT_STOCKS=20 to use)
LIMIT_STOCKS="${LIMIT_STOCKS:-}"

# Prefer project venv if available
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

PYTHON_BIN="python3"
if [ -x "$SCRIPT_DIR/backend/venv_clean/bin/python" ]; then
  PYTHON_BIN="$SCRIPT_DIR/backend/venv_clean/bin/python"
elif [ -x "$SCRIPT_DIR/venv_clean/bin/python" ]; then
  PYTHON_BIN="$SCRIPT_DIR/venv_clean/bin/python"
fi

# Safely extend PYTHONPATH even if it was previously unset (set -u safe)
export PYTHONPATH="$SCRIPT_DIR/backend${PYTHONPATH:+:$PYTHONPATH}"

# Pass DB URL to Python explicitly
export DB_URL_OVERRIDE="$DB_URL"

# User menu for date range selection
show_date_range_menu() {
    echo ""
    echo "=========================================="
    echo "请选择下载时间范围："
    echo "1) 全量下载（2022-01-01 到今天）"
    echo "2) 本年下载（今年1月1日到今天）"
    echo "3) 最近7天"
    echo "=========================================="
}

get_user_date_range() {
    local max_attempts=3
    local attempt=0
    
    while [ $attempt -lt $max_attempts ]; do
        show_date_range_menu
        read -p "请输入选项 [1-3]: " choice
        
        case "$choice" in
            1)
                START_DATE="$(compute_full_range_start)"
                END_DATE="$(compute_window_end)"
                echo "已选择：全量下载（${START_DATE} 至 ${END_DATE}）"
                return 0
                ;;
            2)
                START_DATE="$(compute_year_start)"
                END_DATE="$(compute_window_end)"
                echo "已选择：本年下载（${START_DATE} 至 ${END_DATE}）"
                return 0
                ;;
            3)
                START_DATE="$(compute_recent_7days_start)"
                END_DATE="$(compute_window_end)"
                echo "已选择：最近7天（${START_DATE} 至 ${END_DATE}）"
                return 0
                ;;
            *)
                attempt=$((attempt + 1))
                if [ $attempt -lt $max_attempts ]; then
                    echo "无效选项，请重新输入（剩余尝试次数: $((max_attempts - attempt))）"
                else
                    echo "错误：输入无效次数过多，退出"
                    return 1
                fi
                ;;
        esac
    done
    
    return 1
}

# Get user date range selection
if ! get_user_date_range; then
    echo "获取用户选择失败，退出"
    exit 1
fi

echo ""
echo "=========================================="
echo "开始数据下载"
echo "日期范围: ${START_DATE} 至 ${END_DATE}"
echo "=========================================="

# Pass date range to Python
export WINDOW_START="${START_DATE}"
export WINDOW_END="${END_DATE}"

# Execute download (temporarily disable -e to continue on error)
set +e
"$PYTHON_BIN" - << 'PY'
import os
import sys
import time
import math
import random
from datetime import date, datetime, timedelta

from sqlalchemy import create_engine, func, and_, text
from sqlalchemy.orm import sessionmaker

# Project models/services
from app.models.stock import Stock, StockKlineData
from app.services.stock_date_service import stock_date_service

# Use baostock as the only data source
try:
    import baostock as bs
except Exception as e:
    print(f"[FATAL] baostock import failed: {e}")
    sys.exit(1)

# Global Baostock login status
_bs_logged_in = False


DB_URL = os.environ.get("DB_URL_OVERRIDE", "postgresql://chenli:011235@127.0.0.1:5432/stock_analysis")
START_DATE = os.environ.get("WINDOW_START")
END_DATE = os.environ.get("WINDOW_END")
if not START_DATE or not END_DATE:
    print("[FATAL] WINDOW_START/WINDOW_END 未设置，无法继续")
    sys.exit(1)
START_DATE_DT = datetime.strptime(START_DATE, '%Y-%m-%d').date()
END_DATE_DT = datetime.strptime(END_DATE, '%Y-%m-%d').date()
LIMIT_STOCKS = os.environ.get("LIMIT_STOCKS", "").strip()

# SQLAlchemy session
engine = create_engine(DB_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class DynamicRateController:
    """动态防封禁限流控制器 - 基于成功率的自适应延迟调整"""
    
    def __init__(self):
        # 基础延迟（秒）
        self.base_delay = 0.4
        # 随机抖动范围（秒）
        self.jitter_range = 0.3
        # 成功率历史记录（最大30条）
        self.success_history = []
        self.history_size = 30
        # 连续失败计数
        self.consecutive_failures = 0
        # 成功率阈值
        self.success_rate_threshold_high = 0.8  # 80%
        self.success_rate_threshold_low = 0.6   # 60%
        # 延迟调整因子
        self.delay_multiplier_medium = 1.5
        self.delay_multiplier_high = 2.0
        # 连续失败阈值
        self.consecutive_failure_threshold_1 = 3  # 3次失败后延迟×3
        self.consecutive_failure_threshold_2 = 5  # 5次失败后暂停10秒
    
    def record_success(self):
        """记录成功请求"""
        self.success_history.append(True)
        if len(self.success_history) > self.history_size:
            self.success_history.pop(0)
        self.consecutive_failures = 0
    
    def record_failure(self):
        """记录失败请求"""
        self.success_history.append(False)
        if len(self.success_history) > self.history_size:
            self.success_history.pop(0)
        self.consecutive_failures += 1
    
    def get_success_rate(self) -> float:
        """计算当前成功率"""
        if not self.success_history:
            return 1.0
        success_count = sum(1 for s in self.success_history if s)
        return success_count / len(self.success_history)
    
    def calculate_delay(self) -> float:
        """计算当前应该使用的延迟时间"""
        # 基础延迟
        delay = self.base_delay
        
        # 根据成功率调整延迟
        success_rate = self.get_success_rate()
        if success_rate < self.success_rate_threshold_low:
            # 成功率 < 60%，延迟 × 2.0
            delay *= self.delay_multiplier_high
        elif success_rate < self.success_rate_threshold_high:
            # 成功率 < 80%，延迟 × 1.5
            delay *= self.delay_multiplier_medium
        
        # 根据连续失败次数调整
        if self.consecutive_failures >= self.consecutive_failure_threshold_2:
            # 连续失败 >= 5次，暂停10秒
            delay = 10.0
            self.consecutive_failures = 0  # 重置计数
        elif self.consecutive_failures >= self.consecutive_failure_threshold_1:
            # 连续失败 >= 3次，延迟 × 3
            delay *= 3.0
        
        # 添加随机抖动
        jitter = random.uniform(-self.jitter_range, self.jitter_range)
        final_delay = max(0.1, delay + jitter)  # 确保最小延迟0.1秒
        
        return final_delay


def format_stock_code_for_baostock(code: str) -> str:
    """将股票代码转换为Baostock需要的格式"""
    if not code:
        return code
    
    # 移除可能的空格和特殊字符
    code = code.strip()
    
    # 如果已经包含点，转换为Baostock格式（如 600519.SH -> sh.600519）
    if '.' in code:
        parts = code.split('.')
        if len(parts) == 2:
            exchange = parts[1].lower()  # SH -> sh, SZ -> sz
            return f"{exchange}.{parts[0]}"
    
    # 根据股票代码判断交易所
    if code.startswith('6'):
        return f"sh.{code}"  # 上海证券交易所
    elif code.startswith('0') or code.startswith('3'):
        return f"sz.{code}"  # 深圳证券交易所
    else:
        # 默认使用上海证券交易所
        return f"sh.{code}"


def estimate_total_expected_records(start_date: str, end_date: str, total_stocks: int) -> int:
    s = datetime.strptime(start_date, '%Y-%m-%d').date()
    e = datetime.strptime(end_date, '%Y-%m-%d').date()
    days = (e - s).days + 1
    trading_days_est = int(days * 0.7)
    return trading_days_est * max(total_stocks, 0)


def get_all_stocks(session):
    q = session.query(Stock.code).order_by(Stock.code.asc())
    if LIMIT_STOCKS:
        try:
            limit_n = int(LIMIT_STOCKS)
            q = q.limit(limit_n)
        except Exception:
            pass
    return [r[0] for r in q.all()]


def find_missing_ranges(session, code: str, start_date: str, end_date: str):
    try:
        s = datetime.strptime(start_date, '%Y-%m-%d').date()
        e = datetime.strptime(end_date, '%Y-%m-%d').date()
        ranges = stock_date_service.find_missing_ranges(
            stock_code=code,
            period='daily',
            target_start=s,
            target_end=e,
            db=session
        )
        clipped = []
        for r_start, r_end in (ranges or []):
            start_clipped = max(r_start, START_DATE_DT)
            end_clipped = min(r_end, END_DATE_DT)
            if start_clipped <= end_clipped:
                clipped.append((start_clipped, end_clipped))
        return clipped
    except Exception:
        # fallback to full range if service fails
        s = datetime.strptime(start_date, '%Y-%m-%d').date()
        e = datetime.strptime(end_date, '%Y-%m-%d').date()
        return [(s, e)]


def fetch_kline_baostock(code: str, start_date: str, end_date: str):
    """使用Baostock获取K线数据，返回(records, success_flag)"""
    global _bs_logged_in
    
    # 检查登录状态，如果未登录则尝试登录
    if not _bs_logged_in:
        try:
            result = bs.login()
            if result.error_code == '0':
                _bs_logged_in = True
                print(f"[Baostock] 登录成功")
            else:
                error_msg = f"Baostock登录失败: {result.error_msg}"
                print(f"[WARNING] {error_msg}")
                return [], False
        except Exception as e:
            error_msg = f"Baostock登录异常: {e}"
            print(f"[WARNING] {error_msg}")
            return [], False
    
    try:
        # 转换股票代码格式
        baostock_symbol = format_stock_code_for_baostock(code)
        
        # Baostock使用YYYY-MM-DD格式
        rs = bs.query_history_k_data_plus(
            baostock_symbol,
            "date,code,open,high,low,close,volume,amount",
            start_date=start_date,
            end_date=end_date,
            frequency="d",
            adjustflag="3"  # 不复权
        )
        
        if rs.error_code != '0':
            error_msg = f"Baostock查询失败: {rs.error_msg}"
            return [], False
        
        # 转换数据格式
        records = []
        data_list = []
        while (rs.error_code == '0') & rs.next():
            data_list.append(rs.get_row_data())
        
        if not data_list:
            # 没有数据不算失败，返回空列表和成功标志
            return [], True
        
        # 解析数据
        for row_data in data_list:
            try:
                # row_data格式: ['date', 'code', 'open', 'high', 'low', 'close', 'volume', 'amount']
                trade_date = row_data[0] if len(row_data) > 0 else None
                open_price = float(row_data[2]) if len(row_data) > 2 and row_data[2] else 0.0
                high_price = float(row_data[3]) if len(row_data) > 3 and row_data[3] else 0.0
                low_price = float(row_data[4]) if len(row_data) > 4 and row_data[4] else 0.0
                close_price = float(row_data[5]) if len(row_data) > 5 and row_data[5] else 0.0
                volume = int(float(row_data[6])) if len(row_data) > 6 and row_data[6] else 0
                turnover = float(row_data[7]) if len(row_data) > 7 and row_data[7] else 0.0
                
                # 数据验证
                if not trade_date:
                    continue
                if high_price < max(open_price, close_price):
                    continue
                if low_price > min(open_price, close_price):
                    continue
                if high_price <= 0 or low_price <= 0:
                    continue
                
                records.append({
                    'trade_date': trade_date,
                    'open_price': open_price,
                    'close_price': close_price,
                    'high_price': high_price,
                    'low_price': low_price,
                    'volume': volume,
                    'turnover': turnover,
                })
            except Exception:
                continue
        
        return records, True
        
    except Exception as e:
        error_msg = f"Baostock抓取失败: {e}"
        return [], False


def fetch_kline_data(code: str, start_date: str, end_date: str):
    """统一的数据获取接口：仅使用Baostock"""
    records, success = fetch_kline_baostock(code, start_date, end_date)
    return records, success


def upsert_kline_batch(session, code: str, period: str, records):
    new_count = 0
    updated_count = 0
    batch_size = 100
    for i in range(0, len(records), batch_size):
        batch = records[i:i+batch_size]
        try:
            for item in batch:
                existing = session.query(StockKlineData).filter(and_(
                    StockKlineData.stock_code == code,
                    StockKlineData.period == period,
                    StockKlineData.trade_date == item['trade_date']
                )).first()
                if existing:
                    existing.open_price = item['open_price']
                    existing.close_price = item['close_price']
                    existing.high_price = item['high_price']
                    existing.low_price = item['low_price']
                    existing.volume = item['volume']
                    existing.turnover = item['turnover']
                    existing.updated_at = datetime.now()
                    updated_count += 1
                else:
                    session.add(StockKlineData(
                        stock_code=code,
                        period=period,
                        trade_date=item['trade_date'],
                        open_price=item['open_price'],
                        close_price=item['close_price'],
                        high_price=item['high_price'],
                        low_price=item['low_price'],
                        volume=item['volume'],
                        turnover=item['turnover'],
                        created_at=datetime.now(),
                        updated_at=datetime.now(),
                    ))
                    new_count += 1
            session.commit()
        except Exception:
            session.rollback()
            # skip this batch on error
    return new_count, updated_count


def current_total_kline_records(session) -> int:
    """Try a fast exact COUNT(*) with short timeout; fallback to approximate reltuples."""
    try:
        # set short statement timeout (2s) for this transaction
        session.execute(text("SET LOCAL statement_timeout = 2000"))
        val = session.execute(text("SELECT COUNT(*) FROM stock_kline_data")).scalar()
        return int(val or 0)
    except Exception:
        try:
            # approximate row count from pg_class (may be stale but fast)
            val = session.execute(text(
                "SELECT reltuples::bigint FROM pg_class WHERE oid = 'public.stock_kline_data'::regclass"
            )).scalar()
            return int(val or 0)
        except Exception:
            return 0


def main():
    global _bs_logged_in
    
    # 初始化Baostock全局登录
    try:
        result = bs.login()
        if result.error_code == '0':
            _bs_logged_in = True
            print("[Baostock] 全局登录成功")
        else:
            print(f"[WARNING] Baostock全局登录失败: {result.error_msg}")
            _bs_logged_in = False
    except Exception as e:
        print(f"[WARNING] Baostock全局登录异常: {e}")
        _bs_logged_in = False
    
    # 创建动态限流控制器
    rate_controller = DynamicRateController()
    
    # 失败股票列表
    failed_stocks = []
    successful_stocks = 0
    
    session = SessionLocal()
    try:
        # total stocks
        codes = get_all_stocks(session)
        total_stocks = len(codes)
        if total_stocks == 0:
            print("No stocks found.")
            return 0

        total_expected_records = estimate_total_expected_records(START_DATE, END_DATE, total_stocks)

        processed_stocks = 0
        new_records_count = 0
        last_print = 0.0

        start_ts = time.time()

        # compute initial total once to avoid heavy COUNT(*) in the loop
        initial_total_kline = current_total_kline_records(session)

        for idx, code in enumerate(codes, 1):
            stock_success = False
            stock_error = None
            total_new_this_stock = 0
            
            try:
                # determine missing ranges (no retry)
                ranges = find_missing_ranges(session, code, START_DATE, END_DATE)

                any_success = False
                range_failures = []

                for (r_start, r_end) in ranges:
                    r_start_s = r_start.strftime('%Y-%m-%d') if hasattr(r_start, 'strftime') else str(r_start)
                    r_end_s = r_end.strftime('%Y-%m-%d') if hasattr(r_end, 'strftime') else str(r_end)

                    # 动态延迟
                    delay = rate_controller.calculate_delay()
                    time.sleep(delay)

                    # 获取数据
                    data, success = fetch_kline_data(code, r_start_s, r_end_s)
                    
                    if success:
                        rate_controller.record_success()
                        if data:
                            new_c, upd_c = upsert_kline_batch(session, code, 'daily', data)
                            total_new_this_stock += new_c
                            if new_c > 0 or upd_c > 0:
                                any_success = True
                                stock_success = True
                    else:
                        rate_controller.record_failure()
                        range_failures.append(f"{r_start_s}~{r_end_s}")

                # 判断股票整体状态
                if stock_success:
                    successful_stocks += 1
                    if total_new_this_stock > 0:
                        print(f"[成功] 股票代码 {code}: 下载 {total_new_this_stock} 条新数据")
                    else:
                        print(f"[成功] 股票代码 {code}: 数据已完整，无需下载")
                elif range_failures:
                    error_msg = f"部分时间段下载失败: {', '.join(range_failures)}"
                    failed_stocks.append((code, error_msg))
                    print(f"[失败] 股票代码 {code}: {error_msg}")
                else:
                    error_msg = "未找到需要下载的数据"
                    failed_stocks.append((code, error_msg))
                    print(f"[失败] 股票代码 {code}: {error_msg}")

            except Exception as e:
                # 股票级别异常
                error_msg = f"处理异常: {str(e)}"
                failed_stocks.append((code, error_msg))
                rate_controller.record_failure()
                print(f"[失败] 股票代码 {code}: {error_msg}")

            # finalize this stock
            new_records_count += total_new_this_stock
            processed_stocks += 1

            # periodic stats print (every 10s)
            now = time.time()
            if now - last_print >= 10.0 or processed_stocks == total_stocks:
                # use estimated total to avoid blocking COUNT(*) in tight loops
                total_kline_est = initial_total_kline + new_records_count
                existing_records = max(total_kline_est - new_records_count, 0)
                completeness = (total_kline_est / total_expected_records) if total_expected_records > 0 else 0.0
                completeness = min(max(completeness, 0.0), 1.0)

                print(
                    f"全部股票数量: {total_stocks} | 已处理股票数量: {processed_stocks} | 新增数据总量: {new_records_count} | 已有数据总量: {existing_records} | 数据完整度: {completeness:.2%}"
                )
                last_print = now

            # stop when processed == total
            if processed_stocks >= total_stocks:
                break

        # final accurate stats (best effort)
        try:
            final_total_kline = current_total_kline_records(session)
        except Exception:
            final_total_kline = initial_total_kline + new_records_count
        duration = time.time() - start_ts
        
        # 输出最终统计
        print("")
        print("==========================================")
        print("完成统计")
        print("==========================================")
        print(f"成功股票数量: {successful_stocks}")
        print(f"失败股票数量: {len(failed_stocks)}")
        print(f"新增数据总量: {new_records_count}")
        print(f"耗时: {duration:.1f}秒")
        
        if failed_stocks:
            print("")
            print("失败股票列表：")
            for code, error in failed_stocks:
                print(f"  {code}: {error}")
        
        return 0
    finally:
        session.close()
        
        # Baostock全局登出
        if _bs_logged_in:
            try:
                bs.logout()
                print("[Baostock] 全局登出成功")
            except Exception as e:
                print(f"[WARNING] Baostock全局登出异常: {e}")


if __name__ == "__main__":
    sys.exit(main())
PY
    DOWNLOAD_EXIT_CODE=$?
    set -e
    
    echo ""
    if [ $DOWNLOAD_EXIT_CODE -eq 0 ]; then
        echo "=========================================="
        echo "数据下载完成"
        echo "=========================================="
        # 创建下载完成标记文件
        MARKER_FILE="$(cd "$(dirname "$0")" && pwd)/.download_complete"
        echo "$(date '+%Y-%m-%d %H:%M:%S')" > "$MARKER_FILE"
        echo "数据下载标记文件已创建: $MARKER_FILE"
    else
        echo "=========================================="
        echo "数据下载遇到错误（退出码: ${DOWNLOAD_EXIT_CODE}）"
        echo "=========================================="
    fi

    exit $DOWNLOAD_EXIT_CODE


