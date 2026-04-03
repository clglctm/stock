#!/usr/bin/env python3
"""
优化版数据下载脚本
- 单线程顺序处理（Baostock 不支持多线程并发）
- 跳过已存在的数据（关键优化！）
- 批量数据库操作（INSERT ON CONFLICT）
- 低延迟（0.05秒）+ 实时进度显示
"""
import os
import sys
import time
import random
from datetime import date, datetime, timedelta
from typing import Tuple, Optional

from sqlalchemy import create_engine, and_, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.dialects.postgresql import insert

# Project models
from app.models.stock import Stock, StockKlineData

# Use baostock as the only data source
try:
    import baostock as bs
except Exception as e:
    print(f"[FATAL] baostock import failed: {e}")
    sys.exit(1)

# 配置
DB_URL = os.environ.get("DB_URL_OVERRIDE", "postgresql://chenli:011235@127.0.0.1:5432/stock_analysis")

# 注意：START_DATE 和 END_DATE 现在由 calculate_date_range() 根据当前时间动态计算
# 不再依赖环境变量，实现智能下载逻辑

# SQLAlchemy session
engine = create_engine(DB_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

# 进度统计
progress_stats = {
    'total_stocks': 0,
    'processed_stocks': 0,
    'successful_stocks': 0,
    'skipped_stocks': 0,
    'failed_stocks': 0,
    'new_records': 0,
    'start_time': time.time(),
    'last_print_time': 0.0
}
failed_stocks_list = []

# Baostock 登录状态
_bs_logged_in = False

# 延迟配置
BASE_DELAY = 0.05  # 基础延迟 0.05 秒（更快）

# 市场收盘时间配置
MARKET_CLOSE_HOUR = 17
MARKET_CLOSE_MINUTE = 30

# 下载窗口配置
AFTER_CLOSE_WINDOW_DAYS = 2  # 17:30 之后下载 3 天内数据（今天 -2 到今天）
BEFORE_CLOSE_WINDOW_DAYS = 6  # 17:30 之前下载 7 天内数据（今天 -6 到昨天）


def is_after_market_close() -> bool:
    """
    判断当前时间是否在 17:30 之后

    Baostock 数据发布规则：每天 17:30 后才更新当天数据
    """
    now = datetime.now()
    market_close_time = now.replace(hour=MARKET_CLOSE_HOUR, minute=MARKET_CLOSE_MINUTE, second=0, microsecond=0)
    return now >= market_close_time


def calculate_date_range() -> Tuple[date, date]:
    """
    根据当前时间计算下载日期范围

    Returns:
        (start_date, end_date): 下载起止日期
    """
    today = date.today()

    if is_after_market_close():
        # 17:30 之后：下载 3 天内数据（今天 -2 到今天）
        start_date = today - timedelta(days=AFTER_CLOSE_WINDOW_DAYS)
        end_date = today
        print(f"[时间判断] 当前时间在 17:30 之后，使用 3 天内下载模式：{start_date} 至 {end_date}", flush=True)
    else:
        # 17:30 之前：下载 7 天内数据（用于检查缺失，截止到前一天）
        start_date = today - timedelta(days=BEFORE_CLOSE_WINDOW_DAYS)
        end_date = today - timedelta(days=1)  # 截止到前一天
        print(f"[时间判断] 当前时间在 17:30 之前，使用 7 天内检查模式：{start_date} 至 {end_date}", flush=True)

    return start_date, end_date


def check_data_complete(session, code: str, expected_end_date: date) -> Tuple[bool, Optional[str]]:
    """
    检查股票数据是否完整

    Args:
        session: 数据库会话
        code: 股票代码
        expected_end_date: 期望的最新日期（前一天或今天）

    Returns:
        (is_complete, missing_start_date):
        - is_complete: 数据是否完整（True=可跳过，False=需要下载）
        - missing_start_date: 缺失数据的起始日期（如果需要补充，Baostock 格式）
    """
    check_start = expected_end_date - timedelta(days=6)  # 7 天窗口

    try:
        # 查询该股票在 7 天窗口内的最新日期
        result = session.execute(text("""
            SELECT MAX(trade_date) FROM stock_kline_data
            WHERE stock_code = :code
            AND period = 'daily'
            AND trade_date >= :start_date
        """), {
            'code': code,
            'start_date': check_start
        }).scalar()

        if result is None:
            # 没有任何数据，需要下载完整 7 天
            return False, check_start.strftime('%Y%m%d')

        if isinstance(result, str):
            latest_date = datetime.strptime(result, '%Y-%m-%d').date()
        else:
            latest_date = result

        # 检查最新数据是否是预期日期
        if latest_date >= expected_end_date:
            return True, None  # 数据完整，可跳过

        # 数据不完整，需要从 latest_date + 1 开始补充
        missing_start = latest_date + timedelta(days=1)
        return False, missing_start.strftime('%Y%m%d')

    except Exception as e:
        print(f"[WARNING] 检查股票 {code} 数据完整性失败：{e}", flush=True)
        return False, check_start.strftime('%Y%m%d')


def format_stock_code_for_baostock(code: str) -> str:
    """将股票代码转换为Baostock需要的格式"""
    if not code:
        return code
    code = code.strip()
    if '.' in code:
        parts = code.split('.')
        if len(parts) == 2:
            return f"{parts[1].lower()}.{parts[0]}"
    if code.startswith('6'):
        return f"sh.{code}"
    elif code.startswith('0') or code.startswith('3'):
        return f"sz.{code}"
    return f"sh.{code}"


def check_data_exists(session, code: str) -> bool:
    """检查该股票是否已有最新交易日的数据

    逻辑：如果数据库中最新数据的日期 >= 请求范围的结束日期（今天），
    则认为数据已存在，可以跳过下载。

    原因：Baostock 只在交易日返回数据，且每天 17:30 后更新当日数据。
    只有当数据库中已经有今天的数据时，才应该跳过下载。
    """
    try:
        # 查询该股票在数据库中的最新日期
        result = session.execute(text("""
            SELECT MAX(trade_date) FROM stock_kline_data
            WHERE stock_code = :code
            AND period = 'daily'
        """), {
            'code': code
        }).scalar()

        if result is None:
            # 没有任何数据，需要下载
            return False

        # 将结果转换为日期进行比较
        if isinstance(result, str):
            latest_date = datetime.strptime(result, '%Y-%m-%d').date()
        else:
            latest_date = result

        # 只有当最新数据日期 >= 结束日期（今天）时才跳过
        # 这意味着数据库中已经有今天的数据
        return latest_date >= END_DATE_DT

    except Exception:
        return False


def fetch_kline_baostock(code: str, start_date: str, end_date: str):
    """使用Baostock获取K线数据"""
    global _bs_logged_in

    if not _bs_logged_in:
        try:
            result = bs.login()
            if result.error_code == '0':
                _bs_logged_in = True
            else:
                return [], False
        except Exception:
            return [], False

    try:
        baostock_symbol = format_stock_code_for_baostock(code)
        rs = bs.query_history_k_data_plus(
            baostock_symbol,
            "date,code,open,high,low,close,volume,amount",
            start_date=start_date,
            end_date=end_date,
            frequency="d",
            adjustflag="3"
        )

        if rs.error_code != '0':
            return [], False

        records = []
        data_list = []
        while (rs.error_code == '0') & rs.next():
            data_list.append(rs.get_row_data())

        if not data_list:
            return [], True

        for row_data in data_list:
            try:
                trade_date = row_data[0] if len(row_data) > 0 else None
                open_price = float(row_data[2]) if len(row_data) > 2 and row_data[2] else 0.0
                high_price = float(row_data[3]) if len(row_data) > 3 and row_data[3] else 0.0
                low_price = float(row_data[4]) if len(row_data) > 4 and row_data[4] else 0.0
                close_price = float(row_data[5]) if len(row_data) > 5 and row_data[5] else 0.0
                volume = int(float(row_data[6])) if len(row_data) > 6 and row_data[6] else 0
                turnover = float(row_data[7]) if len(row_data) > 7 and row_data[7] else 0.0

                if not trade_date:
                    continue
                if high_price < max(open_price, close_price):
                    continue
                if low_price > min(open_price, close_price):
                    continue
                if high_price <= 0 or low_price <= 0:
                    continue

                records.append({
                    'stock_code': code,
                    'period': 'daily',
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

    except Exception:
        return [], False


def upsert_kline_batch(session, records):
    """批量插入/更新 K线数据"""
    if not records:
        return 0

    try:
        stmt = insert(StockKlineData).values(records)
        stmt = stmt.on_conflict_do_update(
            index_elements=['stock_code', 'period', 'trade_date'],
            set_={
                'open_price': stmt.excluded.open_price,
                'close_price': stmt.excluded.close_price,
                'high_price': stmt.excluded.high_price,
                'low_price': stmt.excluded.low_price,
                'volume': stmt.excluded.volume,
                'turnover': stmt.excluded.turnover,
                'updated_at': datetime.now(),
            }
        )
        session.execute(stmt)
        session.commit()
        return len(records)
    except Exception:
        session.rollback()
        return 0


def update_progress():
    """打印进度"""
    now = time.time()
    # 每 3 秒打印一次
    if now - progress_stats['last_print_time'] >= 3.0:
        progress_stats['last_print_time'] = now
        elapsed = now - progress_stats['start_time']
        processed = progress_stats['processed_stocks']
        total = progress_stats['total_stocks']
        rate = processed / elapsed if elapsed > 0 else 0
        eta = (total - processed) / rate if rate > 0 else 0

        print(
            f"全部: {total} | 已处理: {processed} | "
            f"成功: {progress_stats['successful_stocks']} | "
            f"跳过: {progress_stats['skipped_stocks']} | "
            f"失败: {progress_stats['failed_stocks']} | "
            f"新增: {progress_stats['new_records']} | "
            f"速度: {rate:.1f}股/秒 | "
            f"剩余: {eta:.0f}秒",
            flush=True
        )


def main():
    global _bs_logged_in, progress_stats, failed_stocks_list

    # 初始化 Baostock 登录
    try:
        result = bs.login()
        if result.error_code == '0':
            _bs_logged_in = True
            print("[Baostock] 登录成功", flush=True)
        else:
            print(f"[WARNING] Baostock登录失败: {result.error_msg}", flush=True)
    except Exception as e:
        print(f"[WARNING] Baostock登录异常: {e}", flush=True)

    session = SessionLocal()
    try:
        # 获取所有股票代码
        codes = [r[0] for r in session.query(Stock.code).order_by(Stock.code.asc()).all()]
        progress_stats['total_stocks'] = len(codes)

        if not codes:
            print("No stocks found.")
            return 0

        # 根据当前时间计算下载日期范围（新逻辑：遵循 Baostock 17:30 发布规则）
        download_start, download_end = calculate_date_range()

        print(f"[开始] 共 {len(codes)} 支股票", flush=True)
        print(f"[下载范围] {download_start.strftime('%Y-%m-%d')} 至 {download_end.strftime('%Y-%m-%d')}", flush=True)
        print(f"[模式] 智能检查 + 按需补充下载", flush=True)
        print("", flush=True)

        start_ts = time.time()

        # 单线程顺序处理
        for idx, code in enumerate(codes, 1):
            try:
                # 检查数据完整性（新逻辑：只检查 7 天内数据，智能判断是否需要补充）
                is_complete, missing_start = check_data_complete(session, code, download_end)

                if is_complete:
                    progress_stats['skipped_stocks'] += 1
                    progress_stats['successful_stocks'] += 1
                    update_progress()
                    continue  # 数据完整，跳过下载

                # 数据不完整，需要补充下载缺失的日期范围
                time.sleep(BASE_DELAY)

                # 计算下载结束日期（Baostock 格式：YYYY-MM-DD）
                download_end_str = download_end.strftime('%Y-%m-%d')

                # missing_start 需要转换为 Baostock 格式（YYYY-MM-DD）
                missing_start_formatted = missing_start  # 已经是 YYYYMMDD 格式
                # 将 YYYYMMDD 转换为 YYYY-MM-DD
                if len(missing_start) == 8:
                    missing_start_formatted = f"{missing_start[0:4]}-{missing_start[4:6]}-{missing_start[6:8]}"

                records, success = fetch_kline_baostock(code, missing_start_formatted, download_end_str)

                if success:
                    new_count = 0
                    if records:
                        new_count = upsert_kline_batch(session, records)
                    progress_stats['successful_stocks'] += 1
                    progress_stats['new_records'] += new_count
                else:
                    progress_stats['failed_stocks'] += 1
                    failed_stocks_list.append((code, "下载失败"))

            except Exception as e:
                progress_stats['failed_stocks'] += 1
                failed_stocks_list.append((code, str(e)))

            finally:
                progress_stats['processed_stocks'] += 1
                update_progress()

        duration = time.time() - start_ts

        # 输出最终统计
        print("")
        print("=" * 50, flush=True)
        print("完成统计", flush=True)
        print("=" * 50, flush=True)
        print(f"成功: {progress_stats['successful_stocks']}", flush=True)
        print(f"跳过: {progress_stats['skipped_stocks']}", flush=True)
        print(f"失败: {progress_stats['failed_stocks']}", flush=True)
        print(f"新增数据: {progress_stats['new_records']}", flush=True)
        print(f"耗时: {duration:.1f}秒", flush=True)
        print(f"平均速度: {len(codes) / duration:.1f}股/秒", flush=True)

        if failed_stocks_list:
            print("")
            print("失败股票（前20个）:", flush=True)
            for code, error in failed_stocks_list[:20]:
                print(f"  {code}: {error}", flush=True)

        return 0
    finally:
        session.close()
        try:
            bs.logout()
            print("[Baostock] 登出成功", flush=True)
        except Exception:
            pass


if __name__ == "__main__":
    sys.exit(main())
