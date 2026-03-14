"""
TuShare 数据源服务
===================

封装 TuShare Pro 接口，提供获取实时行情和核心财务数据的能力，
并将结果映射到系统所需的 19 项指标。
"""

from __future__ import annotations

import asyncio
import logging
import os
from dataclasses import dataclass
from typing import Dict, Any, Optional

import pandas as pd
import tushare as ts

from app.services.network_rate_limiter import get_network_rate_limiter
from app.core.config_manager import config_manager


class TushareTokenMissingError(RuntimeError):
    """Raised when TuShare token is not configured."""


class TushareServiceError(RuntimeError):
    """Generic TuShare service error."""


logger = logging.getLogger(__name__)


@dataclass
class TushareFieldMapping:
    target: str
    columns: tuple[str, ...]


class TushareService:
    """TuShare 数据源服务。"""

    def __init__(self) -> None:
        token = os.getenv("TUSHARE_TOKEN") or config_manager.get_config("TUSHARE_TOKEN")
        if not token:
            raise TushareTokenMissingError("TuShare 未配置 token，请在环境变量或 config.json 中设置 TUSHARE_TOKEN")

        self._pro = ts.pro_api(token)
        self._rate_limiter = get_network_rate_limiter()
        self._loop = asyncio.get_event_loop()
        self._value_multiplier = 10000.0  # TuShare财务数据单位通常为“万元”，转换为“元”

        # 字段映射表
        self._balance_sheet_mapping = [
            TushareFieldMapping("cash_and_equivalents", ("monetaryfund", "money_cap", "cash_and_cash_equivalents")),
            TushareFieldMapping("trading_securities", ("tradable_fnncl_assets", "tradable_fin_assets", "trad_fin_assets", "trad_fin_asset")),
            TushareFieldMapping("accounts_receivable", ("accounts_receiv", "acct_receiv", "accounts_receivable", "note_accounts_receivable")),
            TushareFieldMapping("other_receivables", ("oth_receiv", "oth_receivables", "other_receivables", "oth_receiv_total", "oth_rece_total")),
            TushareFieldMapping("prepaid_expenses", ("prepayment", "prepay", "prepaid_expenses")),
            TushareFieldMapping("inventory", ("inventories", "inventory")),
            TushareFieldMapping("notes_payable", ("notes_payable", "bill_payable")),
            TushareFieldMapping("short_term_debt", ("short_term_loan", "st_borrow")),
            TushareFieldMapping("long_term_debt", ("lt_borrow", "long_term_loan")),
            TushareFieldMapping("bonds_payable", ("bonds_payable", "bond_payable")),
            TushareFieldMapping("current_liabilities", ("total_cur_liab", "total_current_liabilities", "total_curr_liab")),
            TushareFieldMapping("non_current_liabilities", ("ncl_due_in1y", "non_cur_liab_due_1y", "noncurrent_liab_due1y")),
            TushareFieldMapping("fixed_assets", ("fix_assets", "fixed_assets")),
        ]

        self._indicator_mapping = []

        logger.info("TuShareService 初始化完成")

    async def fetch_realtime_trade(self, stock_code: str) -> Dict[str, Any]:
        """获取实时交易数据。"""
        async with RateGuard(self._rate_limiter):
            df = await self._run_in_executor(
                ts.pro_bar,
                ts_code=self._convert_code(stock_code),
                adj="qfq",
                start_date=None,
                end_date=None,
                limit=1,
                asset="E"
            )

        if df is None or df.empty:
            return {}

        latest = df.iloc[0]
        return {
            "closing_price": self._safe_float(latest.get("close")),
            "highest_price": self._safe_float(latest.get("high")),
            "lowest_price": self._safe_float(latest.get("low")),
            "trading_volume": self._safe_float(latest.get("vol")) * 100 if latest.get("vol") is not None else None,
        }

    async def fetch_market_cap(self, stock_code: str) -> Optional[float]:
        """获取总市值（元）。"""
        async with RateGuard(self._rate_limiter):
            df = await self._run_in_executor(
                self._pro.daily_basic,
                ts_code=self._convert_code(stock_code),
                limit=1,
                fields="ts_code,trade_date,total_mv"
            )

        if df is None or df.empty:
            return None

        total_mv = df.iloc[0].get("total_mv")
        return self._safe_float(total_mv) * 1e4 if total_mv is not None else None

    async def fetch_financials(self, stock_code: str) -> Dict[str, Any]:
        """获取 19 项中涉及的资产负债表及利润表数据。"""
        balance = await self._fetch_balance_sheet(stock_code)
        indicator = await self._fetch_indicator(stock_code)
        income = await self._fetch_income(stock_code)

        result = {**balance, **indicator}
        if income.get("net_profit") is not None:
            result["net_profit"] = income["net_profit"]
        return result

    async def _fetch_balance_sheet(self, stock_code: str) -> Dict[str, Any]:
        async with RateGuard(self._rate_limiter):
            df = await self._run_in_executor(
                self._pro.balancesheet,
                ts_code=self._convert_code(stock_code),
                report_type=1,
                limit=1,
                fields="ts_code,ann_date,monetaryfund,money_cap,tradable_fnncl_assets,tradable_fin_assets,accounts_receiv,acct_receiv,oth_receiv,oth_receivables,prepayment,prepay,inventories,total_cur_liab,total_current_liabilities,short_term_loan,st_borrow,ncl_due_in1y,non_cur_liab_due_1y,notes_payable,bill_payable,lt_borrow,long_term_loan,bonds_payable,fix_assets,fixed_assets,trad_fin_assets"
            )

        if df is None or df.empty:
            return {}

        row = self._latest_row(df)
        mapped: Dict[str, Any] = {}
        for mapping in self._balance_sheet_mapping:
            mapped[mapping.target] = self._extract_value(row, mapping.columns)

        return mapped

    async def _fetch_indicator(self, stock_code: str) -> Dict[str, Any]:
        async with RateGuard(self._rate_limiter):
            df = await self._run_in_executor(
                self._pro.fina_indicator,
                ts_code=self._convert_code(stock_code),
                limit=1
            )

        if df is None or df.empty:
            return {}

        row = self._latest_row(df)
        mapped: Dict[str, Any] = {}
        for mapping in self._indicator_mapping:
            mapped[mapping.target] = self._extract_value(row, mapping.columns)
        return mapped

    async def _fetch_income(self, stock_code: str) -> Dict[str, Any]:
        async with RateGuard(self._rate_limiter):
            df = await self._run_in_executor(
                self._pro.income,
                ts_code=self._convert_code(stock_code),
                report_type=1,
                limit=1
            )

        if df is None or df.empty:
            return {}

        row = self._latest_row(df)
        for field in ("n_income_attr_p", "parent_netprofit", "netprofit", "net_profit", "net_profit_parent_company"):
            if field in row and row[field] not in (None, "", "--"):
                return {"net_profit": self._scale_value(row[field])}
        return {}

    async def _run_in_executor(self, func, *args, **kwargs):
        return await self._loop.run_in_executor(None, lambda: func(*args, **kwargs))

    def _convert_code(self, stock_code: str) -> str:
        return f"{stock_code}.SZ" if stock_code.startswith(("000", "001", "002", "003", "300")) else f"{stock_code}.SH"

    def _extract_value(self, row: pd.Series, columns: tuple[str, ...]) -> Optional[float]:
        for column in columns:
            if column in row and row[column] not in (None, "", "--") and not pd.isna(row[column]):
                return self._scale_value(row[column])
        return None

    @staticmethod
    def _safe_float(value: Any) -> Optional[float]:
        try:
            if value is None:
                return None
            return float(value)
        except (TypeError, ValueError):
            return None

    def _scale_value(self, value: Any) -> Optional[float]:
        number = self._safe_float(value)
        if number is None:
            return None
        return number * self._value_multiplier

    @staticmethod
    def _latest_row(df: pd.DataFrame) -> pd.Series:
        for column in ("ann_date", "end_date", "trade_date", "update_flag"):
            if column in df.columns:
                df = df.sort_values(by=column, ascending=False)
                break
        return df.iloc[0]


class RateGuard:
    """限速上下文管理器。"""

    def __init__(self, limiter):
        self._limiter = limiter

    async def __aenter__(self):
        await self._limiter.acquire()

    async def __aexit__(self, exc_type, exc, tb):
        await asyncio.sleep(0)
        self._limiter.release()

