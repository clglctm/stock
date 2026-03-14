"""
神奇排序批量更新执行器
======================

负责执行四阶段批量更新的核心业务逻辑：
1. 第一阶段：获取最新数据并更新stockdatadetail表
2. 第二阶段：计算ROC并更新ROC表
3. 第三阶段：计算ROE并更新ROE表
4. 第四阶段：更新Magic_sort表

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-10-11
"""

import logging
import random
import time
from typing import Dict, Any, List, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert
from dataclasses import dataclass, field

from app.models.financial import StockDataDetail, ROC, ROE, MagicSort
from app.services.adaptive_request_throttler import AdaptiveRequestThrottler
from app.services.stock_query_service import StockQueryService
from app.services.calculation_engine import calculation_engine
from app.services.sorting_manager import SortingManager

logger = logging.getLogger(__name__)


@dataclass
class StageResult:
    """阶段执行结果"""
    stage_name: str
    status: str  # 'completed' | 'failed' | 'running'
    total_stocks: int
    processed_stocks: int
    success_count: int
    error_count: int
    execution_time: float
    errors: List[Dict[str, Any]] = field(default_factory=list)


class SortingBatchUpdateExecutor:
    """神奇排序批量更新执行器"""
    
    def __init__(self, db: Session, task_id: str, task_storage: Dict):
        """
        初始化执行器
        
        Args:
            db: 数据库会话
            task_id: 任务ID
            task_storage: 任务状态存储（引用传递，用于更新进度）
        """
        self.db = db
        self.task_id = task_id
        self.task_storage = task_storage
        self.stock_query_service = StockQueryService(db)
        self.sorting_manager = SortingManager()
        self.logger = logging.getLogger(__name__)
        self.logger.info(f"批量更新执行器初始化完成: {task_id}")
    
    async def execute_stage_1_data_update(
        self, 
        stock_codes: List[str]
    ) -> StageResult:
        """
        第一阶段：获取最新数据并更新stockdatadetail表
        
        流程：
        1. 从stockdatadetail表获取所有股票代码
        2. 对每支股票调用StockQueryService.query_stock_data()
        3. 将获取的19项数据UPSERT到stockdatadetail表
        4. 更新任务进度
        
        Args:
            stock_codes: 股票代码列表
            
        Returns:
            StageResult: 阶段执行结果
        """
        start_time = time.time()

        shuffled_codes = list(stock_codes)
        random.shuffle(shuffled_codes)

        total_stocks = len(shuffled_codes)
        processed_stocks = 0
        success_count = 0
        error_count = 0
        data_records_count = 0
        errors = []
        initial_failures = set()

        throttler = AdaptiveRequestThrottler()
        
        self.logger.info(f"[阶段1] 开始获取最新数据并更新stockdatadetail表，共 {total_stocks} 支股票")
        
        # 更新初始状态
        self._update_stage_progress("data_update", {
            "status": "running",
            "total_stocks": total_stocks,
            "processed_stocks": 0,
            "success_count": 0,
            "error_count": 0,
            "current_stock": ""
        })
        
        # 循环处理每支股票
        last_update_time = time.time()
        retry_round = 1
        pending_codes = shuffled_codes
        retry_codes: List[str] = []

        while pending_codes:
            self.logger.info(f"[阶段1] 开始第 {retry_round} 轮处理，共 {len(pending_codes)} 支股票")

            for idx, stock_code in enumerate(pending_codes, 1):
                try:
                    self.logger.info(f"[阶段1][轮次{retry_round}] 处理股票 {idx}/{len(pending_codes)}: {stock_code}")

                    # 更新当前处理的股票
                    self.task_storage['overall_stats']['current_stock'] = stock_code

                    await throttler.wait_before_request()

                    query_result = await self.stock_query_service.query_stock_data(stock_code, force_refresh=True)

                    if not query_result.get('success'):
                        error_msg = query_result.get('message', '数据获取失败')
                        self.logger.error(f"[阶段1][轮次{retry_round}] 股票 {stock_code} 数据获取失败: {error_msg}")

                        if retry_round == 1:
                            retry_codes.append(stock_code)
                            initial_failures.add(stock_code)
                        else:
                            errors.append({
                                "stock_code": stock_code,
                                "stage": "data_update",
                                "reason": error_msg,
                                "timestamp": datetime.now().isoformat()
                            })
                            error_count += 1

                        throttler.record_failure()
                    else:
                        data = query_result.get('data', {})
                        save_result = self._save_stock_data_to_db(stock_code, data)
                        if save_result['success']:
                            if stock_code in initial_failures:
                                initial_failures.remove(stock_code)
                                # 移除之前的错误记录
                                errors = [err for err in errors if err.get('stock_code') != stock_code]
                                error_count = max(0, error_count - 1)

                            success_count += 1
                            data_records_count += save_result.get('data_count', 1)
                            self.logger.info(
                                f"[阶段1][轮次{retry_round}] 股票 {stock_code} 数据更新成功，"
                                f"获取 {save_result.get('data_count', 1)} 条数据"
                            )
                            for detail in data.get('data_source_detail', []):
                                if detail.get('status') not in ('success', None):
                                    errors.append({
                                        "stock_code": stock_code,
                                        "stage": "data_update",
                                        "reason": f"{detail.get('source')} {detail.get('status')}: {detail.get('reason')}",
                                        "severity": detail.get('status', 'info'),
                                        "timestamp": datetime.now().isoformat()
                                    })
                            throttler.record_success()
                        else:
                            if retry_round == 1:
                                retry_codes.append(stock_code)
                                initial_failures.add(stock_code)
                            else:
                                errors.append({
                                    "stock_code": stock_code,
                                    "stage": "data_update",
                                    "reason": "数据保存失败",
                                    "timestamp": datetime.now().isoformat()
                                })
                                error_count += 1
                            throttler.record_failure()

                    if retry_round == 1:
                        processed_stocks += 1

                    current_time = time.time()
                    if processed_stocks % 5 == 0 or (current_time - last_update_time) >= 5:
                        self._update_stage_progress("data_update", {
                            "processed_stocks": processed_stocks,
                            "success_count": success_count,
                            "error_count": error_count,
                            "data_records_count": data_records_count,
                            "current_stock": stock_code,
                            "throttle_delay": throttler.export_state(),
                            "retry_round": retry_round
                        })
                        last_update_time = current_time
                        self.logger.info(
                            f"[阶段1] 进度: {processed_stocks}/{total_stocks}, "
                            f"成功: {success_count}, 失败: {error_count}, 轮次: {retry_round}"
                        )

                except Exception as e:
                    self.logger.error(f"[阶段1][轮次{retry_round}] 处理股票 {stock_code} 时发生异常: {e}")
                    if retry_round == 1:
                        retry_codes.append(stock_code)
                        initial_failures.add(stock_code)
                    else:
                        errors.append({
                            "stock_code": stock_code,
                            "stage": "data_update",
                            "reason": f"处理异常: {str(e)}",
                            "timestamp": datetime.now().isoformat()
                        })
                        error_count += 1
                    throttler.record_failure()
                    if retry_round == 1:
                        processed_stocks += 1

            if retry_round == 1 and retry_codes:
                self.logger.warning(f"[阶段1] 第1轮结束，有 {len(retry_codes)} 支股票准备进入重试")
                pending_codes = retry_codes
                retry_codes = []
                retry_round += 1
                continue
            else:
                break
        
        # 计算执行时间
        execution_time = time.time() - start_time
        
        # 更新最终状态
        self._update_stage_progress("data_update", {
            "status": "completed",
            "processed_stocks": processed_stocks,
            "success_count": success_count,
            "error_count": error_count,
            "data_records_count": data_records_count,
            "execution_time": execution_time,
            "throttle_delay": throttler.export_state(),
            "retry_round": retry_round
        })
        
        self.logger.info(
            f"[阶段1] 完成，共处理 {processed_stocks} 支股票，"
            f"成功 {success_count}，失败 {error_count}，耗时 {execution_time:.2f}秒"
        )
        
        return StageResult(
            stage_name="数据获取与更新",
            status="completed",
            total_stocks=total_stocks,
            processed_stocks=processed_stocks,
            success_count=success_count,
            error_count=error_count,
            execution_time=execution_time,
            errors=errors
        )
    
    async def execute_stage_2_roc_update(
        self, 
        stock_codes: List[str]
    ) -> StageResult:
        """
        第二阶段：计算ROC并更新ROC表
        
        流程：
        1. 从stockdatadetail表读取每支股票的数据
        2. 调用calculation_engine.calculate_roc()计算ROC值
        3. 调用sorting_manager.add_stock_to_roc()添加或更新记录
        4. 所有股票处理完后，调用sorting_manager.update_roc_rankings()重新排序
        
        Args:
            stock_codes: 股票代码列表
            
        Returns:
            StageResult: 阶段执行结果
        """
        start_time = time.time()
        total_stocks = len(stock_codes)
        processed_stocks = 0
        success_count = 0
        error_count = 0
        errors = []
        
        self.logger.info(f"[阶段2] 开始计算ROC并更新ROC表，共 {total_stocks} 支股票")
        
        # 更新初始状态
        self._update_stage_progress("roc_recalculation", {
            "status": "running",
            "processed_stocks": 0,
            "success_count": 0,
            "error_count": 0
        })
        
        # 循环处理每支股票
        last_update_time = time.time()
        for idx, stock_code in enumerate(stock_codes, 1):
            try:
                # 从stockdatadetail表查询数据
                stock_data = self.db.query(StockDataDetail).filter(
                    StockDataDetail.stock_code == stock_code
                ).first()
                
                if not stock_data:
                    self.logger.warning(f"[阶段2] 股票 {stock_code} 在stockdatadetail表中不存在，跳过")
                    processed_stocks += 1
                    continue
                
                # 计算ROC值
                roc_result = calculation_engine.calculate_roc(stock_data)
                
                if not roc_result['valid']:
                    error_msg = roc_result.get('error', 'ROC计算失败')
                    self.logger.warning(f"[阶段2] 股票 {stock_code} ROC计算无效: {error_msg}")
                    errors.append({
                        "stock_code": stock_code,
                        "stage": "roc_calculation",
                        "reason": error_msg,
                        "timestamp": datetime.now().isoformat()
                    })
                    error_count += 1
                else:
                    # 添加或更新ROC记录
                    roc_value = roc_result['value']
                    add_result = self.sorting_manager.add_stock_to_roc(
                        self.db, 
                        stock_code, 
                        stock_data.stock_name, 
                        roc_value
                    )
                    
                    if add_result.get('success'):
                        success_count += 1
                        self.logger.info(f"[阶段2] 股票 {stock_code} ROC值 {roc_value:.6f} 更新成功")
                    else:
                        error_count += 1
                        errors.append({
                            "stock_code": stock_code,
                            "stage": "roc_update",
                            "reason": add_result.get('error', 'ROC记录更新失败'),
                            "timestamp": datetime.now().isoformat()
                        })
                
                processed_stocks += 1
                
                # 定期提交事务（每10支股票）
                if processed_stocks % 10 == 0:
                    self.db.commit()
                
                # 定期更新进度
                current_time = time.time()
                if processed_stocks % 5 == 0 or (current_time - last_update_time) >= 5:
                    self._update_stage_progress("roc_recalculation", {
                        "processed_stocks": processed_stocks,
                        "success_count": success_count,
                        "error_count": error_count
                    })
                    last_update_time = current_time
                    self.logger.info(
                        f"[阶段2] 进度: {processed_stocks}/{total_stocks}, "
                        f"成功: {success_count}, 失败: {error_count}"
                    )
                
            except Exception as e:
                self.logger.error(f"[阶段2] 处理股票 {stock_code} 时发生异常: {e}")
                errors.append({
                    "stock_code": stock_code,
                    "stage": "roc_calculation",
                    "reason": f"处理异常: {str(e)}",
                    "timestamp": datetime.now().isoformat()
                })
                error_count += 1
                processed_stocks += 1
                self.db.rollback()
        
        # 提交剩余的更改
        self.db.commit()
        
        # 重新排序ROC表
        self.logger.info(f"[阶段2] 开始重新排序ROC表")
        ranking_result = self.sorting_manager.update_roc_rankings(self.db)
        
        if not ranking_result.get('success'):
            self.logger.error(f"[阶段2] ROC表排序失败: {ranking_result.get('error')}")
        else:
            self.logger.info(f"[阶段2] ROC表排序成功，共 {ranking_result.get('total_records', 0)} 条记录")
        
        # 计算执行时间
        execution_time = time.time() - start_time
        
        # 更新最终状态
        self._update_stage_progress("roc_recalculation", {
            "status": "completed",
            "processed_stocks": processed_stocks,
            "success_count": success_count,
            "error_count": error_count,
            "execution_time": execution_time
        })
        
        self.logger.info(
            f"[阶段2] 完成，共处理 {processed_stocks} 支股票，"
            f"成功 {success_count}，失败 {error_count}，耗时 {execution_time:.2f}秒"
        )
        
        return StageResult(
            stage_name="ROC计算与更新",
            status="completed",
            total_stocks=total_stocks,
            processed_stocks=processed_stocks,
            success_count=success_count,
            error_count=error_count,
            execution_time=execution_time,
            errors=errors
        )
    
    async def execute_stage_3_roe_update(
        self, 
        stock_codes: List[str]
    ) -> StageResult:
        """
        第三阶段：计算ROE并更新ROE表
        
        流程：
        1. 从stockdatadetail表读取每支股票的数据
        2. 调用calculation_engine.calculate_roe()计算ROE值
        3. 调用sorting_manager.add_stock_to_roe()添加或更新记录
        4. 所有股票处理完后，调用sorting_manager.update_roe_rankings()重新排序
        
        Args:
            stock_codes: 股票代码列表
            
        Returns:
            StageResult: 阶段执行结果
        """
        start_time = time.time()
        total_stocks = len(stock_codes)
        processed_stocks = 0
        success_count = 0
        error_count = 0
        errors = []
        
        self.logger.info(f"[阶段3] 开始计算ROE并更新ROE表，共 {total_stocks} 支股票")
        
        # 更新初始状态
        self._update_stage_progress("roe_recalculation", {
            "status": "running",
            "processed_stocks": 0,
            "success_count": 0,
            "error_count": 0
        })
        
        # 循环处理每支股票
        last_update_time = time.time()
        for idx, stock_code in enumerate(stock_codes, 1):
            try:
                # 从stockdatadetail表查询数据
                stock_data = self.db.query(StockDataDetail).filter(
                    StockDataDetail.stock_code == stock_code
                ).first()
                
                if not stock_data:
                    self.logger.warning(f"[阶段3] 股票 {stock_code} 在stockdatadetail表中不存在，跳过")
                    processed_stocks += 1
                    continue
                
                # 计算ROE值
                roe_result = calculation_engine.calculate_roe(stock_data)
                
                if not roe_result['valid']:
                    error_msg = roe_result.get('error', 'ROE计算失败')
                    self.logger.warning(f"[阶段3] 股票 {stock_code} ROE计算无效: {error_msg}")
                    errors.append({
                        "stock_code": stock_code,
                        "stage": "roe_calculation",
                        "reason": error_msg,
                        "timestamp": datetime.now().isoformat()
                    })
                    error_count += 1
                else:
                    # 添加或更新ROE记录
                    roe_value = roe_result['value']
                    add_result = self.sorting_manager.add_stock_to_roe(
                        self.db, 
                        stock_code, 
                        stock_data.stock_name, 
                        roe_value
                    )
                    
                    if add_result.get('success'):
                        success_count += 1
                        self.logger.info(f"[阶段3] 股票 {stock_code} ROE值 {roe_value:.6f} 更新成功")
                    else:
                        error_count += 1
                        errors.append({
                            "stock_code": stock_code,
                            "stage": "roe_update",
                            "reason": add_result.get('error', 'ROE记录更新失败'),
                            "timestamp": datetime.now().isoformat()
                        })
                
                processed_stocks += 1
                
                # 定期提交事务（每10支股票）
                if processed_stocks % 10 == 0:
                    self.db.commit()
                
                # 定期更新进度
                current_time = time.time()
                if processed_stocks % 5 == 0 or (current_time - last_update_time) >= 5:
                    self._update_stage_progress("roe_recalculation", {
                        "processed_stocks": processed_stocks,
                        "success_count": success_count,
                        "error_count": error_count
                    })
                    last_update_time = current_time
                    self.logger.info(
                        f"[阶段3] 进度: {processed_stocks}/{total_stocks}, "
                        f"成功: {success_count}, 失败: {error_count}"
                    )
                
            except Exception as e:
                self.logger.error(f"[阶段3] 处理股票 {stock_code} 时发生异常: {e}")
                errors.append({
                    "stock_code": stock_code,
                    "stage": "roe_calculation",
                    "reason": f"处理异常: {str(e)}",
                    "timestamp": datetime.now().isoformat()
                })
                error_count += 1
                processed_stocks += 1
                self.db.rollback()
        
        # 提交剩余的更改
        self.db.commit()
        
        # 重新排序ROE表
        self.logger.info(f"[阶段3] 开始重新排序ROE表")
        ranking_result = self.sorting_manager.update_roe_rankings(self.db)
        
        if not ranking_result.get('success'):
            self.logger.error(f"[阶段3] ROE表排序失败: {ranking_result.get('error')}")
        else:
            self.logger.info(f"[阶段3] ROE表排序成功，共 {ranking_result.get('total_records', 0)} 条记录")
        
        # 计算执行时间
        execution_time = time.time() - start_time
        
        # 更新最终状态
        self._update_stage_progress("roe_recalculation", {
            "status": "completed",
            "processed_stocks": processed_stocks,
            "success_count": success_count,
            "error_count": error_count,
            "execution_time": execution_time
        })
        
        self.logger.info(
            f"[阶段3] 完成，共处理 {processed_stocks} 支股票，"
            f"成功 {success_count}，失败 {error_count}，耗时 {execution_time:.2f}秒"
        )
        
        return StageResult(
            stage_name="ROE计算与更新",
            status="completed",
            total_stocks=total_stocks,
            processed_stocks=processed_stocks,
            success_count=success_count,
            error_count=error_count,
            execution_time=execution_time,
            errors=errors
        )
    
    async def execute_stage_4_magic_sort_update(
        self, 
        stock_codes: List[str]
    ) -> StageResult:
        """
        第四阶段：更新Magic_sort表
        
        流程：
        1. 对每支股票，从ROC表和ROE表查询其序号
        2. 计算神奇得分 = ROC序号 + ROE序号
        3. 调用sorting_manager.add_stock_to_magic_sort()添加或更新记录
        4. 所有股票处理完后，调用sorting_manager.update_magic_sort_rankings()重新排序
        
        Args:
            stock_codes: 股票代码列表
            
        Returns:
            StageResult: 阶段执行结果
        """
        start_time = time.time()
        total_stocks = len(stock_codes)
        processed_stocks = 0
        success_count = 0
        error_count = 0
        errors = []
        
        self.logger.info(f"[阶段4] 开始更新Magic_sort表，共 {total_stocks} 支股票")
        
        # 更新初始状态
        self._update_stage_progress("magic_sort_update", {
            "status": "running",
            "processed_stocks": 0,
            "success_count": 0,
            "error_count": 0
        })
        
        # 循环处理每支股票
        last_update_time = time.time()
        for idx, stock_code in enumerate(stock_codes, 1):
            try:
                # 查询ROC记录
                roc_record = self.db.query(ROC).filter(ROC.stock_code == stock_code).first()
                # 查询ROE记录
                roe_record = self.db.query(ROE).filter(ROE.stock_code == stock_code).first()
                
                # 如果两个表都没有记录，跳过
                if not roc_record and not roe_record:
                    self.logger.warning(
                        f"[阶段4] 股票 {stock_code} 在ROC和ROE表中都不存在，跳过"
                    )
                    processed_stocks += 1
                    continue
                
                # 获取序号
                roc_rank = roc_record.sequence_number if roc_record else 0
                roe_rank = roe_record.sequence_number if roe_record else 0
                
                # 获取股票名称
                stock_name = (
                    roc_record.stock_name if roc_record 
                    else roe_record.stock_name if roe_record 
                    else f"股票{stock_code}"
                )
                
                # 计算神奇得分
                magic_score = roc_rank + roe_rank
                
                # 添加或更新Magic_sort记录
                add_result = self.sorting_manager.add_stock_to_magic_sort(
                    self.db,
                    stock_code,
                    stock_name,
                    roc_rank,
                    roe_rank,
                    force_refresh=True
                )
                
                if add_result.get('success'):
                    success_count += 1
                    self.logger.info(
                        f"[阶段4] 股票 {stock_code} 神奇得分 {magic_score} "
                        f"(ROC序号:{roc_rank}, ROE序号:{roe_rank}) 更新成功"
                    )
                else:
                    error_count += 1
                    errors.append({
                        "stock_code": stock_code,
                        "stage": "magic_sort_update",
                        "reason": add_result.get('error', 'Magic_sort记录更新失败'),
                        "timestamp": datetime.now().isoformat()
                    })
                
                processed_stocks += 1
                
                # 定期提交事务（每10支股票）
                if processed_stocks % 10 == 0:
                    self.db.commit()
                
                # 定期更新进度
                current_time = time.time()
                if processed_stocks % 5 == 0 or (current_time - last_update_time) >= 5:
                    self._update_stage_progress("magic_sort_update", {
                        "processed_stocks": processed_stocks,
                        "success_count": success_count,
                        "error_count": error_count
                    })
                    last_update_time = current_time
                    self.logger.info(
                        f"[阶段4] 进度: {processed_stocks}/{total_stocks}, "
                        f"成功: {success_count}, 失败: {error_count}"
                    )
                
            except Exception as e:
                self.logger.error(f"[阶段4] 处理股票 {stock_code} 时发生异常: {e}")
                errors.append({
                    "stock_code": stock_code,
                    "stage": "magic_sort_update",
                    "reason": f"处理异常: {str(e)}",
                    "timestamp": datetime.now().isoformat()
                })
                error_count += 1
                processed_stocks += 1
                self.db.rollback()
        
        # 提交剩余的更改
        self.db.commit()
        
        # 重新排序Magic_sort表
        self.logger.info(f"[阶段4] 开始重新排序Magic_sort表")
        ranking_result = self.sorting_manager.update_magic_sort_rankings(self.db)
        
        if not ranking_result.get('success'):
            self.logger.error(f"[阶段4] Magic_sort表排序失败: {ranking_result.get('error')}")
        else:
            self.logger.info(f"[阶段4] Magic_sort表排序成功，共 {ranking_result.get('total_records', 0)} 条记录")
        
        # 计算执行时间
        execution_time = time.time() - start_time
        
        # 更新最终状态
        self._update_stage_progress("magic_sort_update", {
            "status": "completed",
            "processed_stocks": processed_stocks,
            "success_count": success_count,
            "error_count": error_count,
            "execution_time": execution_time
        })
        
        self.logger.info(
            f"[阶段4] 完成，共处理 {processed_stocks} 支股票，"
            f"成功 {success_count}，失败 {error_count}，耗时 {execution_time:.2f}秒"
        )
        
        return StageResult(
            stage_name="神奇排序更新",
            status="completed",
            total_stocks=total_stocks,
            processed_stocks=processed_stocks,
            success_count=success_count,
            error_count=error_count,
            execution_time=execution_time,
            errors=errors
        )
    
    def _save_stock_data_to_db(self, stock_code: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        将股票数据保存到stockdatadetail表（UPSERT）
        
        Args:
            stock_code: 股票代码
            data: StockQueryService返回的19项数据
            
        Returns:
            Dict[str, Any]: 保存结果，包含success和data_count
        """
        try:
            # 辅助函数：将None转换为0，确保数值字段不为None
            def safe_get(key: str, default: float = 0.0) -> float:
                value = data.get(key)
                return default if value is None else float(value)
            
            # 构建UPSERT语句
            stmt = insert(StockDataDetail).values(
                stock_code=data.get('stock_code'),
                stock_name=data.get('stock_name'),
                # 交易数据（4项）
                closing_price=safe_get('closing_price', 0),
                highest_price=safe_get('highest_price', 0),
                lowest_price=safe_get('lowest_price', 0),
                trading_volume=safe_get('trading_volume', 0),
                # 基础财务数据（3项）
                market_cap=safe_get('market_cap', 0),
                net_profit=safe_get('net_profit', 0),
                fixed_assets=safe_get('fixed_assets', 0),
                # 流动资产（4项）
                accounts_receivable=safe_get('accounts_receivable', 0),
                other_receivables=safe_get('other_receivables', 0),
                prepaid_expenses=safe_get('prepaid_expenses', 0),
                inventory=safe_get('inventory', 0),
                # 流动负债（3项）
                current_liabilities=safe_get('current_liabilities', 0),
                short_term_debt=safe_get('short_term_debt', 0),
                non_current_liabilities=safe_get('non_current_liabilities', 0),
                # 长期负债（3项）
                notes_payable=safe_get('notes_payable', 0),
                long_term_debt=safe_get('long_term_debt', 0),
                bonds_payable=safe_get('bonds_payable', 0),
                # 现金资产（2项）
                cash_and_equivalents=safe_get('cash_and_equivalents', 0),
                trading_securities=safe_get('trading_securities', 0),
                # 时间戳
                updated_at=datetime.now()
            ).on_conflict_do_update(
                index_elements=['stock_code'],
                set_={
                    'stock_name': data.get('stock_name'),
                    'closing_price': safe_get('closing_price', 0),
                    'highest_price': safe_get('highest_price', 0),
                    'lowest_price': safe_get('lowest_price', 0),
                    'trading_volume': safe_get('trading_volume', 0),
                    'market_cap': safe_get('market_cap', 0),
                    'net_profit': safe_get('net_profit', 0),
                    'fixed_assets': safe_get('fixed_assets', 0),
                    'accounts_receivable': safe_get('accounts_receivable', 0),
                    'other_receivables': safe_get('other_receivables', 0),
                    'prepaid_expenses': safe_get('prepaid_expenses', 0),
                    'inventory': safe_get('inventory', 0),
                    'current_liabilities': safe_get('current_liabilities', 0),
                    'short_term_debt': safe_get('short_term_debt', 0),
                    'non_current_liabilities': safe_get('non_current_liabilities', 0),
                    'notes_payable': safe_get('notes_payable', 0),
                    'long_term_debt': safe_get('long_term_debt', 0),
                    'bonds_payable': safe_get('bonds_payable', 0),
                    'cash_and_equivalents': safe_get('cash_and_equivalents', 0),
                    'trading_securities': safe_get('trading_securities', 0),
                    'updated_at': datetime.now()
                }
            )
            
            self.db.execute(stmt)
            self.db.commit()
            
            # 计算数据条数（19项核心数据）
            data_count = 0
            for key, value in data.items():
                if key not in ['stock_code', 'stock_name'] and value is not None and value != 0:
                    data_count += 1
            
            return {
                'success': True,
                'data_count': max(data_count, 1)  # 至少1条数据
            }
            
        except Exception as e:
            self.logger.error(f"保存股票数据失败 {stock_code}: {e}")
            self.db.rollback()
            return {
                'success': False,
                'data_count': 0
            }
    
    def _update_stage_progress(
        self, 
        stage_key: str, 
        update_data: Dict[str, Any]
    ) -> None:
        """
        更新阶段进度到任务存储
        
        Args:
            stage_key: 阶段键名
            update_data: 更新的数据
        """
        if stage_key in self.task_storage['stage_progress']:
            self.task_storage['stage_progress'][stage_key].update(update_data)
            self.task_storage['last_update_time'] = datetime.now().isoformat()

