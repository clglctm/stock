import sys
import time
from typing import Dict, List

import numpy as np
import pandas as pd

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker


def _create_session_from_env() -> sessionmaker:
    """Create DB session using project's default DATABASE_URL env or fallback local DSN.

    Note: read-only usage; no schema changes.
    """
    import os

    # Prefer project's DATABASE_URL; fallback to common local DSN
    database_url = (
        os.getenv("DATABASE_URL")
        or os.getenv("POSTGRES_DSN")
        or "postgresql+psycopg2://postgres:postgres@127.0.0.1:5432/stock"
    )

    engine = create_engine(database_url, pool_pre_ping=True)
    return sessionmaker(bind=engine)


def fetch_distinct_stock_codes(db) -> List[str]:
    query = text(
        """
        SELECT DISTINCT stock_code
        FROM stock_kline_data
        WHERE period = 'daily'
        ORDER BY stock_code
        """
    )
    rows = db.execute(query).fetchall()
    return [r[0] for r in rows]


def fetch_full_history_kline(db, stock_code: str) -> pd.DataFrame:
    query = text(
        """
        SELECT trade_date, open_price, close_price, high_price, low_price, volume, turnover
        FROM stock_kline_data
        WHERE stock_code = :stock_code
          AND period = 'daily'
        ORDER BY trade_date ASC
        """
    )
    rows = db.execute(query, {"stock_code": stock_code}).fetchall()
    if not rows:
        return pd.DataFrame(columns=["trade_date", "open", "close", "high", "low", "volume", "turnover"]) 

    df = pd.DataFrame(rows, columns=[
        "trade_date", "open_price", "close_price", "high_price", "low_price", "volume", "turnover"
    ])

    # Normalize column names to match feature pipeline expectations
    df = df.rename(columns={
        "open_price": "open",
        "close_price": "close",
        "high_price": "high",
        "low_price": "low",
    })

    # Ensure dtypes
    df["trade_date"] = pd.to_datetime(df["trade_date"], errors="coerce")
    numeric_cols = ["open", "close", "high", "low", "volume", "turnover"]
    for c in numeric_cols:
        # keep NaN if null; convert to float for later numeric ops
        df[c] = pd.to_numeric(df[c], errors="coerce")

    df = df.sort_values("trade_date").reset_index(drop=True)
    return df


def create_classification_target(df: pd.DataFrame, prediction_days: int = 3) -> pd.DataFrame:
    """Add target columns similar to enhanced KNN service.

    Thresholds (-0.05, -0.02, 0.02, 0.05) for 3-day classification buckets.
    """
    if df.empty:
        return df

    future_close = df["close"].shift(-prediction_days)
    future_return = (future_close - df["close"]) / df["close"]

    thresholds = (-0.05, -0.02, 0.02, 0.05)
    conditions = [
        future_return < thresholds[0],
        (future_return >= thresholds[0]) & (future_return < thresholds[1]),
        (future_return >= thresholds[1]) & (future_return < thresholds[2]),
        (future_return >= thresholds[2]) & (future_return < thresholds[3]),
        future_return >= thresholds[3],
    ]
    labels = ["strong_down", "down", "neutral", "up", "strong_up"]

    df = df.copy()
    df["target_class"] = np.select(conditions, labels, default="neutral")
    df["target_direction"] = np.where(future_return > 0, "up", "down")
    df["target_return"] = future_return
    return df


def accurate_sample_count_from_full_history(df: pd.DataFrame, prediction_days: int = 3) -> int:
    """Reproduce accurate sample cleaning logic on full history input.

    Steps mirror enhanced_knn_service._accurate_check_sample_count, except we
    skip enhanced feature extraction and operate on base kline features.
    """
    if df is None or df.empty:
        return 0

    # Training set excludes last N days (no future target)
    if len(df) <= prediction_days:
        return 0

    training_df = df.iloc[:-prediction_days].copy()

    # Step 1: drop critical NaNs
    critical_columns = ["close", "high", "low", "open", "volume"]
    available_critical = [c for c in critical_columns if c in training_df.columns]
    if available_critical:
        training_df = training_df.dropna(subset=available_critical)
    if training_df.empty:
        return 0

    # Step 2: remove early rows for rolling features (max window = 30)
    max_window = 30
    if len(training_df) > max_window:
        training_df = training_df.iloc[max_window:].copy()
    if training_df.empty:
        return 0

    # Step 3: median fill for non-rolling numeric columns
    numeric_columns = training_df.select_dtypes(include=[np.number]).columns.tolist()
    non_rolling_columns = [col for col in numeric_columns if "rolling" not in col.lower()]
    if non_rolling_columns:
        medians = training_df[non_rolling_columns].median()
        training_df[non_rolling_columns] = training_df[non_rolling_columns].fillna(medians)

    # Step 4: final dropna
    training_df = training_df.dropna()

    return int(len(training_df))


def aggregate_threshold_counts(code_to_samples: Dict[str, int], thresholds: List[int]) -> Dict[int, int]:
    counts: Dict[int, int] = {}
    for t in thresholds:
        counts[t] = sum(1 for v in code_to_samples.values() if v >= t)
    return counts


def main(argv: List[str]) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Count eligible stocks by accurate KNN samples on full history.")
    parser.add_argument("--limit-codes", type=int, default=None, help="Limit number of stock codes for testing.")
    parser.add_argument("--log-every", type=int, default=200, help="Progress log frequency.")
    args = parser.parse_args(argv)

    SessionLocal = _create_session_from_env()
    db = SessionLocal()

    start_ts = time.time()
    try:
        codes = fetch_distinct_stock_codes(db)
        if args.limit_codes:
            codes = codes[: args.limit_codes]

        code_to_samples: Dict[str, int] = {}
        prediction_days = 3

        for i, code in enumerate(codes, 1):
            try:
                df = fetch_full_history_kline(db, code)
                if df.empty:
                    code_to_samples[code] = 0
                    continue

                # Create targets first (aligns with pipeline expectations)
                df = create_classification_target(df, prediction_days=prediction_days)

                samples = accurate_sample_count_from_full_history(df, prediction_days=prediction_days)
                code_to_samples[code] = samples
            except Exception as e:
                # Robust to per-code errors; treat as 0
                code_to_samples[code] = 0

            if args.log_every and i % args.log_every == 0:
                elapsed = time.time() - start_ts
                print(f"Processed {i}/{len(codes)} codes in {elapsed:.1f}s", flush=True)

        thresholds = [1000, 900, 800, 700, 600, 500, 400, 300]
        counts = aggregate_threshold_counts(code_to_samples, thresholds)

        # Output summary
        print("")
        print(f"Total distinct codes (daily): {len(codes)}")
        for t in thresholds:
            print(f"样本数≥{t} 的标的数量: {counts[t]}")

        elapsed = time.time() - start_ts
        print(f"Elapsed: {elapsed:.2f}s")

        return 0
    finally:
        try:
            db.close()
        except Exception:
            pass


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))


