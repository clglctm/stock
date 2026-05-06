"""
LSTM-KNN 交叉比对服务
=====================
功能：
1. 从 lstm_knn_yc（LSTM 强烈信号）和 knn_yc（KNN 强烈信号）表中读取数据
2. 进行交叉比对
3. 将结果写入 lstm_knn_all 表
4. P0-3：支持百分位归一化，基于历史预测分布筛选高置信度信号
"""

import logging
from datetime import datetime, timezone, timedelta
from typing import List, Optional, Dict, Any, Tuple
from dataclasses import dataclass
import numpy as np

from sqlalchemy.orm import Session
from sqlalchemy import and_, func

logger = logging.getLogger(__name__)


@dataclass
class CrossComparisonResult:
    """交叉比对结果"""
    success: bool
    total: int
    comparison_time: Optional[datetime] = None
    lstm_batch_time: Optional[datetime] = None
    knn_batch_date: Optional[datetime] = None
    # 统计分析字段（2026-04-15 新增）
    knn_total: int = 0
    lstm_total: int = 0
    overlap_rate: float = 0.0
    overlap_analysis: Optional[Dict[str, Any]] = None


class LstmKnnService:
    """LSTM-KNN 交叉比对服务"""

    def __init__(self, db: Session, use_percentile_normalization: bool = False, percentile_threshold: float = 50.0):
        """
        初始化服务
        
        Args:
            db: 数据库会话
            use_percentile_normalization: 是否启用百分位归一化（P0-3 优化）- 默认关闭，直接使用原始涨幅阈值
            percentile_threshold: 百分位阈值（默认 50%，即保留前 50% 的高预测股票；仅当启用百分位过滤时使用）
        """
        self.db = db
        self.use_percentile_normalization = use_percentile_normalization
        self.percentile_threshold = percentile_threshold

    async def cross_compare_signals(self) -> CrossComparisonResult:
        """
        执行交叉比对

        从 lstm_knn_yc 和 knn_batch_predict 表读取最新批次数据，进行比对后写入 lstm_knn_all 表
        修复：按批次时间匹配，确保比对的是同一批次的预测数据（BE-FIX-001）
        """
        try:
            # 导入模型
            from app.models.lstm import LstmAll
            from sqlalchemy import text

            # 获取最新的 KNN 批次日期（保持 date 类型）
            knn_batch_date = self.db.execute(
                text("SELECT MAX(batch_date) FROM knn_batch_predict WHERE status = 'success'")
            ).scalar()

            # 获取最新的 LSTM 批次时间
            lstm_batch_time = self.db.execute(
                text("SELECT MAX(batch_time) FROM lstm_knn_yc")
            ).scalar()

            if not lstm_batch_time:
                logger.warning("LSTM 预测数据为空")
                return CrossComparisonResult(
                    success=False,
                    total=0,
                    lstm_batch_time=lstm_batch_time,
                    knn_batch_date=knn_batch_date
                )

            # 修复 BE-FIX-002: 允许 KNN 和 LSTM 批次日期差 1 天
            # 原因：凌晨执行脚本时，KNN 使用数据日期（昨天），LSTM 使用当前时间（今天凌晨）
            # 但两者使用的数据都是昨天的，应该允许比对
            knn_data_available = bool(knn_batch_date)
            if knn_data_available and lstm_batch_time:
                from datetime import timedelta
                lstm_date = lstm_batch_time.date() if hasattr(lstm_batch_time, 'date') else datetime.fromisoformat(str(lstm_batch_time)).date()
                if abs((lstm_date - knn_batch_date).days) <= 1:
                    logger.info(f"KNN 批次日期 ({knn_batch_date}) 与 LSTM 批次日期 ({lstm_date}) 相差 1 天内，允许比对")
                    knn_data_available = True
                else:
                    logger.warning(f"KNN 批次日期 ({knn_batch_date}) 与 LSTM 批次日期 ({lstm_date}) 相差超过 1 天，可能不匹配")

            # 将数据库返回的值转换为 datetime（带时区）
            # LSTM batch_time 是 timestamp with time zone，直接可用
            if isinstance(lstm_batch_time, datetime):
                lstm_batch_time_dt = lstm_batch_time
            elif isinstance(lstm_batch_time, str):
                lstm_batch_time_dt = datetime.fromisoformat(lstm_batch_time.replace('Z', '+00:00'))
            else:
                lstm_batch_time_dt = None

            # KNN batch_date 是 date 类型，需要转换为 datetime
            if hasattr(knn_batch_date, 'year') and not isinstance(knn_batch_date, datetime):
                # date 对象转换为 datetime，添加 UTC+8 时区
                knn_batch_date_dt = datetime(knn_batch_date.year, knn_batch_date.month, knn_batch_date.day,
                                           tzinfo=timezone(timedelta(hours=8)))
            elif isinstance(knn_batch_date, datetime):
                # 如果已经是 datetime 但无时区，添加 UTC+8 时区
                if knn_batch_date.tzinfo is None:
                    knn_batch_date_dt = knn_batch_date.replace(tzinfo=timezone(timedelta(hours=8)))
                else:
                    knn_batch_date_dt = knn_batch_date
            elif isinstance(knn_batch_date, str):
                # 如果是字符串，尝试解析
                try:
                    knn_batch_date_dt = datetime.fromisoformat(knn_batch_date.replace('Z', '+00:00'))
                except ValueError:
                    knn_date = datetime.strptime(knn_batch_date, '%Y-%m-%d')
                    knn_batch_date_dt = knn_date.replace(tzinfo=timezone(timedelta(hours=8)))
            else:
                knn_batch_date_dt = None

            # 使用较新的批次时间作为预测时间
            if knn_data_available and lstm_batch_time_dt and knn_batch_date_dt:
                prediction_time = max(lstm_batch_time_dt, knn_batch_date_dt)
            elif lstm_batch_time_dt:
                prediction_time = lstm_batch_time_dt
            else:
                prediction_time = knn_batch_date_dt if knn_batch_date_dt else None

            # 获取 KNN 最新批次的所有预测数据（不需要涨幅筛选，入库时已筛选）
            knn_signals = []
            if knn_data_available:
                knn_signals = self.db.execute(
                    text("""
                        SELECT DISTINCT ON (stock_code)
                            stock_code, stock_name, current_price,
                            prediction_1day, prediction_2day, prediction_3day,
                            change_percent_1day, change_percent_2day, change_percent_3day,
                            confidence_3day,
                            batch_date
                        FROM knn_batch_predict
                        WHERE status = 'success'
                          AND batch_date = (SELECT MAX(batch_date) FROM knn_batch_predict WHERE status = 'success')
                        ORDER BY stock_code, created_at DESC
                    """)
                ).fetchall()

            # 获取 LSTM 最新批次的所有预测数据（不需要涨幅筛选，入库时已筛选）
            # 修复 BE-FIX-005: 按日期匹配而不是精确时间戳，因为每个股票的保存时间不同
            lstm_signals = self.db.execute(
                text("""
                    SELECT DISTINCT ON (stock_code)
                        stock_code, stock_name, current_price,
                        prediction_1d_price, prediction_2d_price, prediction_3d_price,
                        change_percent_1d, change_percent_2d, change_percent_3d,
                        batch_time
                    FROM lstm_knn_yc
                    WHERE DATE(batch_time) = (SELECT MAX(DATE(batch_time)) FROM lstm_knn_yc)
                    ORDER BY stock_code, created_at DESC
                """)
            ).fetchall()

            # 转换为字典便于查找
            knn_dict = {row[0]: row for row in knn_signals}  # stock_code -> row
            lstm_dict = {row[0]: row for row in lstm_signals}

            # 统计分析（2026-04-15 新增）
            knn_total = len(knn_dict)
            lstm_total = len(lstm_dict)

            # P0-3：百分位归一化（可选）
            # 基于历史预测分布，筛选出前 15% 的高预测股票
            if self.use_percentile_normalization and lstm_total > 0:
                lstm_dict = self._apply_percentile_filter(lstm_dict, self.percentile_threshold)
                lstm_total_filtered = len(lstm_dict)
                logger.info(f"百分位归一化：从 {lstm_total} 支股票筛选至 {lstm_total_filtered} 支 (前{100-self.percentile_threshold}%)")
            
            if self.use_percentile_normalization and knn_data_available and knn_total > 0:
                knn_dict = self._apply_percentile_filter_knn(knn_dict, self.percentile_threshold)
                knn_total_filtered = len(knn_dict)
                logger.info(f"KNN 百分位归一化：从 {knn_total} 支股票筛选至 {knn_total_filtered} 支 (前{100-self.percentile_threshold}%)")
                knn_total = knn_total_filtered

            # 最终统计（过滤后）
            knn_total_final = len(knn_dict)
            lstm_total_final = len(lstm_dict)

            # 找到共同的股票（如果 KNN 数据为空，则只使用 LSTM 数据）
            if knn_data_available:
                common_stocks = set(knn_dict.keys()) & set(lstm_dict.keys())
            else:
                common_stocks = set(lstm_dict.keys())

            # 计算重合率（2026-04-15 新增）
            overlap_rate = 0.0
            if knn_total_final > 0 and lstm_total_final > 0:
                overlap_rate = len(common_stocks) / min(knn_total_final, lstm_total_final) * 100

            # 重合率过低警告（2026-04-15 新增）
            if overlap_rate < 20.0 and knn_total_final > 50 and lstm_total_final > 50:
                logger.warning(f"重合率过低：{overlap_rate:.1f}%，预期应≥30%")
                logger.warning(f"KNN 信号数：{knn_total_final}, LSTM 信号数：{lstm_total_final}, 重合数：{len(common_stocks)}")

            if not common_stocks:
                logger.warning("没有找到共同的股票")
                return CrossComparisonResult(
                    success=False,
                    total=0,
                    lstm_batch_time=lstm_batch_time,
                    knn_batch_date=knn_batch_date,
                    knn_total=knn_total_final,
                    lstm_total=lstm_total_final,
                    overlap_rate=overlap_rate,
                    overlap_analysis={
                        "warning": "重合率过低，请检查两套算法的筛选阈值是否一致",
                        "expected_overlap_rate": "≥30%",
                        "actual_overlap_rate": f"{overlap_rate:.1f}%"
                    }
                )

            # 插入交叉比对结果 - 修复：确保所有重合股票都被插入
            inserted_count = 0
            insert_values = []
            
            for stock_code in common_stocks:
                knn_row = knn_dict.get(stock_code) if knn_data_available else None
                lstm_row = lstm_dict[stock_code]

                # 如果 KNN 数据不存在，使用 NULL 值
                if not knn_row:
                    knn_p1 = knn_p2 = knn_p3 = None
                    knn_c1 = knn_c2 = knn_c3 = None
                    knn_confidence = None
                    stock_name = lstm_row[1]
                    current_price = lstm_row[2]
                else:
                    # KNN 列索引：0=stock_code, 1=stock_name, 2=current_price,
                    # 3=prediction_1day, 4=prediction_2day, 5=prediction_3day,
                    # 6=change_percent_1day, 7=change_percent_2day, 8=change_percent_3day, 9=confidence_3day
                    stock_name = knn_row[1] or lstm_row[1]
                    current_price = knn_row[2] or lstm_row[2]
                    knn_p1 = knn_row[3]
                    knn_p2 = knn_row[4]
                    knn_p3 = knn_row[5]
                    knn_c1 = knn_row[6]
                    knn_c2 = knn_row[7]
                    knn_c3 = knn_row[8]
                    knn_confidence = knn_row[9] if len(knn_row) > 9 else None

                # 收集插入值
                insert_values.append({
                    "stock_code": stock_code,
                    "stock_name": stock_name,
                    "prediction_time": prediction_time,
                    "current_price": current_price,
                    "knn_p1": knn_p1,
                    "knn_c1": knn_c1,
                    "lstm_p1": lstm_row[3],
                    "lstm_c1": lstm_row[6],
                    "knn_p2": knn_p2,
                    "knn_c2": knn_c2,
                    "lstm_p2": lstm_row[4],
                    "lstm_c2": lstm_row[7],
                    "knn_p3": knn_p3,
                    "knn_c3": knn_c3,
                    "lstm_p3": lstm_row[5],
                    "lstm_c3": lstm_row[8],
                    "confidence": knn_confidence,
                    "created_at": datetime.now(timezone.utc)
                })
                inserted_count += 1
            
            # 批量插入所有重合股票到 lstm_knn_all 表
            if insert_values:
                self.db.execute(
                    text("""
                        INSERT INTO lstm_knn_all (
                            stock_code, stock_name, prediction_time, current_price,
                            knn_prediction_1d_price, knn_change_percent_1d,
                            lstm_prediction_1d_price, lstm_change_percent_1d,
                            knn_prediction_2d_price, knn_change_percent_2d,
                            lstm_prediction_2d_price, lstm_change_percent_2d,
                            knn_prediction_3d_price, knn_change_percent_3d,
                            lstm_prediction_3d_price, lstm_change_percent_3d,
                            confidence_3day, created_at
                        ) VALUES (
                            :stock_code, :stock_name, :prediction_time, :current_price,
                            :knn_p1, :knn_c1, :lstm_p1, :lstm_c1,
                            :knn_p2, :knn_c2, :lstm_p2, :lstm_c2,
                            :knn_p3, :knn_c3, :lstm_p3, :lstm_c3,
                            :confidence, :created_at
                        )
                    """),
                    insert_values
                )
                self.db.commit()
                logger.info(f"批量插入完成：共 {inserted_count} 只股票")
            else:
                logger.warning("没有数据需要插入")

            # 重合率分析（2026-04-15 新增）
            overlap_analysis = {
                "knn_signals_before_filter": knn_total if not self.use_percentile_normalization else knn_total + len(knn_signals) - knn_total_final,
                "knn_signals_after_filter": knn_total_final,
                "lstm_signals_before_filter": lstm_total if not self.use_percentile_normalization else lstm_total + len(lstm_signals) - lstm_total_final,
                "lstm_signals_after_filter": lstm_total_final,
                "overlap_count": len(common_stocks),
                "overlap_rate_knn": f"{len(common_stocks) / knn_total_final * 100:.1f}%" if knn_total_final > 0 else "N/A",
                "overlap_rate_lstm": f"{len(common_stocks) / lstm_total_final * 100:.1f}%" if lstm_total_final > 0 else "N/A",
                "overlap_rate_min": f"{overlap_rate:.1f}%",
                "evaluation": "良好" if overlap_rate >= 30 else "需优化" if overlap_rate >= 20 else "过低",
                "percentile_normalization": {
                    "enabled": self.use_percentile_normalization,
                    "threshold": self.percentile_threshold,
                    "knn_filtered": knn_total if not self.use_percentile_normalization else knn_total - knn_total_final,
                    "lstm_filtered": lstm_total if not self.use_percentile_normalization else lstm_total - lstm_total_final,
                }
            }

            logger.info(f"交叉比对完成：共 {inserted_count} 只股票")
            logger.info(f"统计分析：KNN={knn_total_final} 支，LSTM={lstm_total_final} 支，重合={len(common_stocks)} 支，重合率={overlap_rate:.1f}%")
            logger.info(f"评估结果：{overlap_analysis['evaluation']}")

            return CrossComparisonResult(
                success=True,
                total=inserted_count,
                comparison_time=datetime.now(timezone.utc),
                lstm_batch_time=lstm_batch_time,
                knn_batch_date=knn_batch_date,
                knn_total=knn_total_final,
                lstm_total=lstm_total_final,
                overlap_rate=overlap_rate,
                overlap_analysis=overlap_analysis
            )

        except Exception as e:
            logger.exception(f"交叉比对失败：{e}")
            self.db.rollback()
            # BE-FIX-001 修复：异常返回也包含完整的统计分析字段
            return CrossComparisonResult(
                success=False,
                total=0,
                lstm_batch_time=None,
                knn_batch_date=None,
                knn_total=0,
                lstm_total=0,
                overlap_rate=0.0,
                overlap_analysis={
                    "error": str(e),
                    "warning": "交叉比对执行失败，统计数据不可用"
                }
            )

    def _apply_percentile_filter(self, lstm_dict: Dict[str, Any], percentile: float = 85.0) -> Dict[str, Any]:
        """
        P0-3：对 LSTM 预测结果应用百分位过滤
        
        基于预测涨幅的百分位分布，只保留前 (100-percentile)% 的高预测股票
        例如：percentile=85 时，只保留预测涨幅前 15% 的股票
        
        Args:
            lstm_dict: LSTM 预测结果字典 {stock_code: row}
            percentile: 百分位阈值（0-100）
        
        Returns:
            过滤后的字典
        """
        if not lstm_dict:
            return lstm_dict
        
        # 提取所有股票的 1 天预测涨幅
        change_percents = []
        for stock_code, row in lstm_dict.items():
            # 列索引：5=change_percent_1d
            if len(row) > 5 and row[5] is not None:
                change_percents.append((stock_code, float(row[5])))
        
        if not change_percents:
            return lstm_dict
        
        # 计算百分位阈值
        values = [cp for _, cp in change_percents]
        threshold = np.percentile(values, percentile)
        
        # 过滤：只保留预测涨幅 >= 百分位阈值的股票
        filtered_dict = {
            stock_code: lstm_dict[stock_code]
            for stock_code, cp in change_percents
            if cp >= threshold
        }
        
        return filtered_dict

    def _apply_percentile_filter_knn(self, knn_dict: Dict[str, Any], percentile: float = 85.0) -> Dict[str, Any]:
        """
        P0-3：对 KNN 预测结果应用百分位过滤
        
        Args:
            knn_dict: KNN 预测结果字典 {stock_code: row}
            percentile: 百分位阈值（0-100）
        
        Returns:
            过滤后的字典
        """
        if not knn_dict:
            return knn_dict
        
        # 提取所有股票的 1 天预测涨幅
        change_percents = []
        for stock_code, row in knn_dict.items():
            # 列索引：6=change_percent_1day
            if len(row) > 6 and row[6] is not None:
                change_percents.append((stock_code, float(row[6])))
        
        if not change_percents:
            return knn_dict
        
        # 计算百分位阈值
        values = [cp for _, cp in change_percents]
        threshold = np.percentile(values, percentile)
        
        # 过滤：只保留预测涨幅 >= 百分位阈值的股票
        filtered_dict = {
            stock_code: knn_dict[stock_code]
            for stock_code, cp in change_percents
            if cp >= threshold
        }
        
        return filtered_dict
