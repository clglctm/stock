import sys
import argparse
from pathlib import Path

import pandas as pd
from sqlalchemy import text

from app.core.database import engine


def export_stock_kline_data_to_excel(output_path: str) -> int:
    """Export stock_kline_data into a single Excel file with multiple yearly sheets.

    - Exports all columns
    - Sorted within each sheet by stock_code ASC, trade_date ASC
    - One sheet per year; if a single year exceeds the row limit, split into parts
    - Overwrites the target Excel file if it exists
    """
    try:
        # Query distinct years from trade_date
        years_sql = text(
            "SELECT DISTINCT EXTRACT(YEAR FROM trade_date)::int AS y "
            "FROM stock_kline_data ORDER BY y"
        )
        years_df = pd.read_sql_query(years_sql, con=engine)
        years: list[int] = [int(y) for y in years_df['y'].tolist()]

        if not years:
            # No data, create an empty file with a placeholder sheet
            target = Path(output_path)
            target.parent.mkdir(parents=True, exist_ok=True)
            with pd.ExcelWriter(target, engine="openpyxl", mode="w") as writer:
                empty_df = pd.DataFrame(columns=[
                    "id","stock_code","period","trade_date","open_price","close_price",
                    "high_price","low_price","volume","turnover","source","created_at","updated_at"
                ])
                empty_df.to_excel(writer, index=False, sheet_name="empty")
            print(f"✅ 无数据，已创建空文件: {target}")
            return 0

        target = Path(output_path)
        target.parent.mkdir(parents=True, exist_ok=True)

        # Excel constraints
        # Excel最大行数为1048576（包含表头），pandas的to_excel会写入1行表头+N行数据
        # 因此最大数据行数应为1048575（1048576 - 1）
        max_rows_per_sheet = 1048575

        first_sheet = True
        writer = None
        try:
            for year in years:
                # Pull one year data ordered by stock_code, trade_date
                data_sql = text(
                    "SELECT id, stock_code, period, trade_date, "
                    "open_price, close_price, high_price, low_price, "
                    "volume, turnover, source, created_at, updated_at "
                    "FROM stock_kline_data "
                    "WHERE trade_date >= :start AND trade_date < :end "
                    "ORDER BY stock_code ASC, trade_date ASC"
                )
                params = {"start": f"{year}-01-01", "end": f"{year+1}-01-01"}
                df_year = pd.read_sql_query(data_sql, con=engine, params=params)
                # Normalize timezone-aware datetime columns to timezone-unaware for Excel
                try:
                    tz_cols = df_year.select_dtypes(include=["datetimetz"]).columns.tolist()
                    for c in tz_cols:
                        df_year[c] = df_year[c].dt.tz_convert("UTC").dt.tz_localize(None)
                except Exception:
                    # Fallback: attempt tz_localize(None) directly if tz_convert fails
                    try:
                        tz_cols = df_year.select_dtypes(include=["datetimetz"]).columns.tolist()
                        for c in tz_cols:
                            df_year[c] = df_year[c].dt.tz_localize(None)
                    except Exception:
                        pass

                # Initialize writer (overwrite existing file on first write)
                if first_sheet:
                    writer = pd.ExcelWriter(target, engine="openpyxl", mode="w")
                    first_sheet = False
                else:
                    # Append subsequent sheets
                    # Re-open writer in append mode for each new year to conserve memory
                    writer.close()
                    writer = pd.ExcelWriter(target, engine="openpyxl", mode="a", if_sheet_exists="overlay")

                # If within sheet row limit, write directly; otherwise split into parts
                if len(df_year) <= max_rows_per_sheet:
                    sheet_name = str(year)
                    df_year.to_excel(writer, index=False, sheet_name=sheet_name)
                else:
                    # Split the year's dataframe into <= max_rows_per_sheet chunks
                    num_parts = (len(df_year) + max_rows_per_sheet - 1) // max_rows_per_sheet
                    for part_idx in range(num_parts):
                        start_row = part_idx * max_rows_per_sheet
                        end_row = min((part_idx + 1) * max_rows_per_sheet, len(df_year))
                        chunk = df_year.iloc[start_row:end_row]
                        # Normalize timezone-aware datetime columns in chunk as well (safety)
                        try:
                            tz_cols = chunk.select_dtypes(include=["datetimetz"]).columns.tolist()
                            for c in tz_cols:
                                chunk[c] = chunk[c].dt.tz_convert("UTC").dt.tz_localize(None)
                        except Exception:
                            try:
                                tz_cols = chunk.select_dtypes(include=["datetimetz"]).columns.tolist()
                                for c in tz_cols:
                                    chunk[c] = chunk[c].dt.tz_localize(None)
                            except Exception:
                                pass
                        sheet_name = f"{year}_{part_idx + 1}"
                        chunk.to_excel(writer, index=False, sheet_name=sheet_name)

            if writer is not None:
                writer.close()

            print(f"✅ 导出完成: {target}")
            return 0

        finally:
            try:
                if writer is not None:
                    writer.close()
            except Exception:
                pass

    except Exception as e:
        print(f"❌ 导出失败: {e}", file=sys.stderr)
        return 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Export stock_kline_data to stock.xlsx")
    parser.add_argument(
        "--output",
        default=str(Path.cwd() / "stock.xlsx"),
        help="Output Excel file path (default: ./stock.xlsx)",
    )
    args = parser.parse_args()
    return export_stock_kline_data_to_excel(args.output)


if __name__ == "__main__":
    sys.exit(main())


