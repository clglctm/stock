#!/usr/bin/env bash

# 全自动股票分析脚本
# ==================
# 依次执行完整的股票分析流程：
# 1. 数据下载
# 2. KNN预测 + LSTM-KNN预测（并行）
# 3. 交叉比对
# 4. AI分析
# 5. 神奇九转计算
# 6. DQN训练（10个终端并行）
#
# 使用方法：
# ./全自动股票分析.sh
#
# 或指定数据下载选项：
# ./全自动股票分析.sh [1|2|3]
#   1: 全量下载（2022-01-01 到今天）
#   2: 本年下载
#   3: 最近7天（默认）
#
# 作者: 股票分析系统
# 版本: v1.0

set -euo pipefail

# ================================
# 配置
# ================================
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

# 数据库连接
DB_URL="postgresql://chenli:011235@127.0.0.1:5432/stock_analysis"

# 数据下载选项（默认：3-最近7天）
DOWNLOAD_OPTION="${1:-3}"

# Python路径配置
PYTHON_BIN="python3"
if [ -x "$SCRIPT_DIR/backend/venv_clean/bin/python" ]; then
    PYTHON_BIN="$SCRIPT_DIR/backend/venv_clean/bin/python"
elif [ -x "$SCRIPT_DIR/venv_clean/bin/python" ]; then
    PYTHON_BIN="$SCRIPT_DIR/venv_clean/bin/python"
fi

# 后端目录
BACKEND_DIR="$SCRIPT_DIR/backend"
VENV_DIR="$BACKEND_DIR/venv_clean"

# ================================
# 工具函数
# ================================

# 打印带时间戳的消息
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1"
}

# 打印分隔线
separator() {
    echo "========================================"
}

# 打印步骤标题
step_title() {
    echo ""
    separator
    echo "$1"
    separator
    echo ""
}

# 打印成功消息
log_success() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] ✅ $1"
}

# 打印警告消息
log_warn() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] ⚠️  $1"
}

# 打印错误消息
log_error() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] ❌ $1" >&2
}

# 在新终端中打开脚本
run_in_new_terminal() {
    local script_name="$1"
    local title="${2:-$script_name}"
    osascript -e "tell application \"Terminal\" to do script \"cd '$SCRIPT_DIR' && ./'$script_name'\"" 2>/dev/null || true
}

# ================================
# 执行流程
# ================================

separator
echo "全自动股票分析流程"
echo "开始时间: $(date '+%Y-%m-%d %H:%M:%S')"
separator

# 设置环境变量
export PYTHONPATH="$SCRIPT_DIR/backend${PYTHONPATH:+:$PYTHONPATH}"
export DB_URL_OVERRIDE="$DB_URL"
export DATABASE_URL="$DB_URL"

# ============================================================================
# Step 1: 数据下载
# ============================================================================
step_title "Step 1/6: 数据下载"

log "开始数据下载..."
log "下载选项: $DOWNLOAD_OPTION (1=全量, 2=本年, 3=最近7天)"

# 计算日期范围
if [ "$DOWNLOAD_OPTION" = "1" ]; then
    START_DATE="2022-01-01"
    log "使用全量下载: 2022-01-01 到今天"
elif [ "$DOWNLOAD_OPTION" = "2" ]; then
    START_DATE="$("$PYTHON_BIN" -c 'from datetime import date; print(f"{date.today().year}-01-01")')"
    log "使用本年下载: ${START_DATE} 到今天"
else
    START_DATE="$("$PYTHON_BIN" -c 'from datetime import date, timedelta; print((date.today() - timedelta(days=6)).isoformat())')"
    log "使用最近7天下载: ${START_DATE} 到今天"
fi

END_DATE="$("$PYTHON_BIN" -c 'from datetime import date; print(date.today().isoformat())')"

export WINDOW_START="$START_DATE"
export WINDOW_END="$END_DATE"

# 执行数据下载
log "正在下载数据（${START_DATE} 至 ${END_DATE}）..."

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

if [ $DOWNLOAD_EXIT_CODE -ne 0 ]; then
    log_error "数据下载失败（退出码: $DOWNLOAD_EXIT_CODE），流程终止"
    exit 1
fi
log_success "数据下载完成"

# ============================================================================
# Step 2: KNN预测 + LSTM-KNN预测（并行）
# ============================================================================
step_title "Step 2/6: KNN预测 + LSTM-KNN预测（并行）"

log "启动 KNN预测..."
./KNN预测.sh &
KNN_PID=$!

log "启动 LSTM-KNN预测..."
./LSTM-KNN.sh &
LSTM_PID=$!

log "等待两个预测脚本完成..."

# 等待两个进程完成
wait $KNN_PID
KNN_EXIT_CODE=$?
wait $LSTM_PID
LSTM_EXIT_CODE=$?

if [ $KNN_EXIT_CODE -ne 0 ]; then
    log_warn "KNN预测失败（退出码: $KNN_EXIT_CODE）"
fi

if [ $LSTM_EXIT_CODE -ne 0 ]; then
    log_warn "LSTM-KNN预测失败（退出码: $LSTM_EXIT_CODE）"
fi

if [ $KNN_EXIT_CODE -ne 0 ] || [ $LSTM_EXIT_CODE -ne 0 ]; then
    log_error "至少一个预测脚本失败，流程终止"
    exit 1
fi

log_success "KNN预测 + LSTM-KNN预测完成"

# ============================================================================
# Step 3: 交叉比对
# ============================================================================
step_title "Step 3/6: 交叉比对"

log "运行 重新交叉比对.sh..."
./重新交叉比对.sh
if [ $? -ne 0 ]; then
    log_error "交叉比对失败，流程终止"
    exit 1
fi
log_success "交叉比对完成"

# ============================================================================
# Step 4: AI分析
# ============================================================================
step_title "Step 4/6: AI分析"

log "运行 重新 AI 分析.sh..."
./"重新 AI 分析.sh"
if [ $? -ne 0 ]; then
    log_error "AI分析失败，流程终止"
    exit 1
fi
log_success "AI分析完成"

# ============================================================================
# Step 5: 神奇九转计算
# ============================================================================
step_title "Step 5/6: 神奇九转计算"

log "运行 神奇九转.sh..."
./神奇九转.sh
if [ $? -ne 0 ]; then
    log_error "神奇九转计算失败，流程终止"
    exit 1
fi
log_success "神奇九转计算完成"

# ============================================================================
# Step 6: DQN训练（10个终端并行）
# ============================================================================
step_title "Step 6/6: DQN训练（10个终端并行）"

# 获取股票代码
log "从 today_stocks 表获取最新10支股票代码..."

STOCK_CODES=$(
"$PYTHON_BIN" - << 'PY'
import os
import sys
from sqlalchemy import create_engine, text

DB_URL = os.environ.get("DB_URL_OVERRIDE", "postgresql://chenli:011235@127.0.0.1:5432/stock_analysis")
engine = create_engine(DB_URL)

with engine.connect() as conn:
    result = conn.execute(text("SELECT stock_code FROM today_stocks ORDER BY created_at DESC LIMIT 10"))
    codes = [row[0] for row in result]
    print(" ".join(codes))
PY
)

if [ -z "$STOCK_CODES" ]; then
    log_warn "未找到股票代码，跳过DQN训练步骤"
    log_warn "可以稍后手动执行 DQN_Training.sh 进行训练"
else
    log "找到股票代码: $STOCK_CODES"
    log "正在打开10个新终端执行DQN训练..."

    # 为每个股票代码打开一个新终端
    INDEX=1
    for STOCK_CODE in $STOCK_CODES; do
        log "  [$INDEX/10] 打开终端训练股票: $STOCK_CODE"
        osascript -e "tell application \"Terminal\" to do script \"cd '$SCRIPT_DIR' && ./'DQN_Training.sh' '$STOCK_CODE'\"" &
        sleep 0.5  # 避免同时打开太多终端
        INDEX=$((INDEX + 1))
    done

    log_success "DQN训练终端已启动（共10个）"
fi

# ================================
# 完成
# ================================

echo ""
separator
log "全自动股票分析流程完成！"
log "结束时间: $(date '+%Y-%m-%d %H:%M:%S')"
if [ -n "$STOCK_CODES" ]; then
    log "注意: DQN训练正在10个独立终端中运行，请等待其完成"
fi
separator
