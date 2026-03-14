"""
行业分析服务
================

整合 Tavily 搜索结果、Sequential Thinking 分析结果，构建结构化的提示词模板，
调用 AI 服务生成最终报告。

作者: 股票分析大师团队
版本: v1.0
创建时间: 2026-03-05
"""

import logging
from typing import Dict, Any, Optional, AsyncGenerator
from datetime import datetime
from sqlalchemy.orm import Session

from app.services.mcp_service import mcp_service
from app.services.sequential_thinking_service import sequential_thinking_service
from app.services.translation_service import translation_service
from app.ai.prompts import prompt_manager
from app.ai.deepseek_service import deepseek_service

logger = logging.getLogger(__name__)


class IndustryAnalysisService:
    """行业分析服务"""

    def __init__(self, db: Session):
        self.db = db
        self.translation_service = translation_service
        self.prompt_manager = prompt_manager

    async def generate_industry_report(
        self,
        industry_id: str,
        industry_name: str,
        use_mcp_search: bool = True,
        use_sequential_thinking: bool = True
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        生成行业分析报告（流式输出）

        Args:
            industry_id: 行业英文ID（如 'technology'）
            industry_name: 行业中文名称（如 '科技'）
            use_mcp_search: 是否使用 MCP Tavily 搜索
            use_sequential_thinking: 是否使用 Sequential Thinking

        Yields:
            分析结果字典
        """
        try:
            # 确保行业名称是中文的
            chinese_industry_name = self.translation_service.INDUSTRY_ID_TO_NAME.get(
                industry_id.lower(),
                industry_name if self.translation_service.is_chinese_text(industry_name) else None
            ) or industry_name

            logger.info(f"开始生成行业分析报告: {chinese_industry_name} ({industry_id})")

            # 发送开始信号
            yield {
                "type": "start",
                "industry_id": industry_id,
                "industry_name": chinese_industry_name,
                "message": f"开始生成【{chinese_industry_name}】行业分析报告..."
            }

            # 第一步：MCP Tavily 搜索（如果启用）
            realtime_info = None
            if use_mcp_search:
                yield {
                    "type": "search",
                    "message": f"正在搜索【{chinese_industry_name}】行业的最新市场信息..."
                }

                try:
                    search_result = await mcp_service.search_industry_info(
                        industry_name=chinese_industry_name,
                        search_depth="basic",
                        max_results=10
                    )

                    if search_result.get("success"):
                        realtime_info = search_result
                        logger.info(f"搜索成功，获得 {len(search_result.get('raw_results', []))} 条结果")
                        yield {
                            "type": "search_complete",
                            "message": f"搜索完成，找到 {len(search_result.get('raw_results', []))} 条相关信息"
                        }
                    else:
                        logger.warning(f"搜索失败: {search_result.get('error')}")
                        yield {
                            "type": "search_warning",
                            "message": "搜索服务暂时不可用，将使用历史数据分析"
                        }
                except Exception as e:
                    logger.error(f"搜索过程中出错: {e}")
                    yield {
                        "type": "search_error",
                        "message": "搜索过程出现异常，将使用历史数据分析"
                    }

            # 第二步：Sequential Thinking 深度分析（如果启用）
            thinking_context = None
            if use_sequential_thinking:
                yield {
                    "type": "thinking",
                    "message": "正在进行深度思考分析..."
                }

                try:
                    thinking_result = await sequential_thinking_service._call_mcp_sequential_thinking(
                        problem=f"请对{chinese_industry_name}行业进行深度分析",
                        context={
                            "industry_name": chinese_industry_name,
                            "industry_id": industry_id
                        }
                    )

                    if thinking_result.get("success"):
                        thinking_context = thinking_result.get("result", {})
                        logger.info(f"深度思考分析完成")
                        yield {
                            "type": "thinking_complete",
                            "message": "深度思考分析完成"
                        }
                    else:
                        logger.warning(f"深度思考失败: {thinking_result.get('error')}")
                        yield {
                            "type": "thinking_warning",
                            "message": "深度思考服务暂时不可用，将使用标准分析"
                        }
                except Exception as e:
                    logger.error(f"深度思考过程中出错: {e}")
                    yield {
                        "type": "thinking_error",
                        "message": "深度思考过程出现异常，将使用标准分析"
                    }

            # 第三步：构建提示词
            yield {
                "type": "prompt_building",
                "message": "正在构建分析提示词..."
            }

            prompt = self.prompt_manager.generate_industry_analysis_prompt(
                industry_name=chinese_industry_name,
                analysis_type="comprehensive",
                realtime_info=realtime_info,
                thinking_context=thinking_context
            )

            logger.info("提示词构建完成")

            # 第四步：调用 AI 服务生成报告
            yield {
                "type": "generating",
                "message": f"AI 正在生成【{chinese_industry_name}】行业分析报告..."
            }

            try:
                # 使用 DeepSeek 流式生成
                async for chunk in deepseek_service.analyze_stock_stream(
                    stock_code=industry_id,
                    stock_name=chinese_industry_name,
                    analysis_type="industry"
                ):
                    if isinstance(chunk, str):
                        yield {
                            "type": "content",
                            "chunk": chunk,
                            "message": None
                        }

                yield {
                    "type": "complete",
                    "message": f"【{chinese_industry_name}】行业分析报告生成完成"
                }

                logger.info(f"行业分析报告生成完成: {chinese_industry_name}")

            except Exception as e:
                logger.error(f"AI 生成过程中出错: {e}")
                yield {
                    "type": "error",
                    "error": str(e),
                    "message": f"生成失败: {str(e)}"
                }

        except Exception as e:
            logger.error(f"行业分析报告生成失败: {e}")
            yield {
                "type": "error",
                "error": str(e),
                "message": f"生成失败: {str(e)}"
            }

    async def generate_industry_report_sync(
        self,
        industry_id: str,
        industry_name: str,
        use_mcp_search: bool = True,
        use_sequential_thinking: bool = True
    ) -> Dict[str, Any]:
        """
        生成行业分析报告（同步版本）

        Args:
            industry_id: 行业英文ID（如 'technology'）
            industry_name: 行业中文名称（如 '科技'）
            use_mcp_search: 是否使用 MCP Tavily 搜索
            use_sequential_thinking: 是否使用 Sequential Thinking

        Returns:
            分析结果字典
        """
        try:
            # 确保行业名称是中文的
            chinese_industry_name = self.translation_service.INDUSTRY_ID_TO_NAME.get(
                industry_id.lower(),
                industry_name if self.translation_service.is_chinese_text(industry_name) else None
            ) or industry_name

            logger.info(f"开始生成行业分析报告（同步）: {chinese_industry_name} ({industry_id})")

            # 第一步：MCP Tavily 搜索
            realtime_info = None
            if use_mcp_search:
                try:
                    search_result = await mcp_service.search_industry_info(
                        industry_name=chinese_industry_name,
                        search_depth="basic",
                        max_results=10
                    )

                    if search_result.get("success"):
                        realtime_info = search_result
                        logger.info(f"搜索成功")
                except Exception as e:
                    logger.error(f"搜索过程中出错: {e}")

            # 第二步：Sequential Thinking 深度分析
            thinking_context = None
            if use_sequential_thinking:
                try:
                    thinking_result = await sequential_thinking_service._call_mcp_sequential_thinking(
                        problem=f"请对{chinese_industry_name}行业进行深度分析",
                        context={
                            "industry_name": chinese_industry_name,
                            "industry_id": industry_id
                        }
                    )

                    if thinking_result.get("success"):
                        thinking_context = thinking_result.get("result", {})
                        logger.info(f"深度思考分析完成")
                except Exception as e:
                    logger.error(f"深度思考过程中出错: {e}")

            # 第三步：构建提示词
            prompt = self.prompt_manager.generate_industry_analysis_prompt(
                industry_name=chinese_industry_name,
                analysis_type="comprehensive",
                realtime_info=realtime_info,
                thinking_context=thinking_context
            )

            # 第四步：调用 AI 服务生成报告
            try:
                result = await deepseek_service.analyze_stock(
                    stock_code=industry_id,
                    stock_name=chinese_industry_name,
                    analysis_type="industry",
                    db=self.db
                )

                if result and isinstance(result, dict):
                    analysis_report = result.get("analysis_result", "")
                    return {
                        "success": True,
                        "industry_id": industry_id,
                        "industry_name": chinese_industry_name,
                        "analysis_report": analysis_report,
                        "realtime_info": realtime_info,
                        "thinking_context": thinking_context,
                        "timestamp": datetime.now().isoformat()
                    }
                else:
                    return {
                        "success": False,
                        "error": "AI 服务返回了无效结果",
                        "industry_id": industry_id,
                        "industry_name": chinese_industry_name,
                        "timestamp": datetime.now().isoformat()
                    }

            except Exception as e:
                logger.error(f"AI 生成过程中出错: {e}")
                return {
                    "success": False,
                    "error": str(e),
                    "industry_id": industry_id,
                    "industry_name": chinese_industry_name,
                    "timestamp": datetime.now().isoformat()
                }

        except Exception as e:
            logger.error(f"行业分析报告生成失败: {e}")
            return {
                "success": False,
                "error": str(e),
                "industry_id": industry_id,
                "industry_name": industry_name,
                "timestamp": datetime.now().isoformat()
            }

    def save_report_to_database(
        self,
        industry_id: str,
        industry_name: str,
        analysis_report: str,
        report_status: str = 'completed'
    ) -> Dict[str, Any]:
        """
        保存报告到数据库

        Args:
            industry_id: 行业英文ID
            industry_name: 行业中文名称
            analysis_report: 分析报告内容
            report_status: 报告状态

        Returns:
            保存结果
        """
        try:
            from app.models.ai_report import AIReport

            # 检查是否已存在报告
            existing_report = self.db.query(AIReport).filter(
                AIReport.stock_code == industry_id
            ).first()

            if existing_report:
                # 更新现有报告
                existing_report.analysis_report = analysis_report
                existing_report.stock_name = industry_name
                existing_report.report_status = report_status
                existing_report.generation_completed_at = datetime.now()
                existing_report.updated_at = datetime.now()
                self.db.commit()
                logger.info(f"更新行业报告: {industry_name}")
                return {
                    "success": True,
                    "action": "updated",
                    "report": existing_report
                }
            else:
                # 创建新报告
                new_report = AIReport(
                    stock_code=industry_id,
                    stock_name=industry_name,
                    analysis_report=analysis_report,
                    report_status=report_status,
                    generation_started_at=datetime.now(),
                    generation_completed_at=datetime.now() if report_status == 'completed' else None,
                    created_at=datetime.now(),
                    updated_at=datetime.now()
                )
                self.db.add(new_report)
                self.db.commit()
                self.db.refresh(new_report)
                logger.info(f"创建行业报告: {industry_name}")
                return {
                    "success": True,
                    "action": "created",
                    "report": new_report
                }

        except Exception as e:
            logger.error(f"保存行业报告到数据库失败: {e}")
            self.db.rollback()
            return {
                "success": False,
                "error": str(e)
            }
