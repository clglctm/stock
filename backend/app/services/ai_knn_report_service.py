"""
AI KNN报告服务
==============

提供AI KNN分析报告的数据库操作服务

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-10-27
"""

import logging
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.models.ai_knn_report import AIKNNReport

logger = logging.getLogger(__name__)


class AIKNNReportService:
    """AI KNN报告服务类"""
    
    def __init__(self, db: Session):
        """
        初始化服务
        
        Args:
            db: 数据库会话
        """
        self.db = db
    
    def get_latest_report(self) -> Optional[AIKNNReport]:
        """
        获取最新的AI KNN报告
        
        Returns:
            最新报告对象，如果不存在则返回None
        """
        try:
            report = self.db.query(AIKNNReport)\
                .order_by(desc(AIKNNReport.created_at))\
                .first()
            
            if report:
                logger.info(f"成功获取最新AI KNN报告，ID: {report.id}")
            else:
                logger.info("暂无AI KNN报告")
            
            return report
        except Exception as e:
            logger.error(f"获取最新AI KNN报告失败: {e}")
            raise
    
    def get_report_by_id(self, report_id: int) -> Optional[AIKNNReport]:
        """
        根据ID获取AI KNN报告
        
        Args:
            report_id: 报告ID
            
        Returns:
            报告对象，如果不存在则返回None
        """
        try:
            report = self.db.query(AIKNNReport)\
                .filter(AIKNNReport.id == report_id)\
                .first()
            
            if report:
                logger.info(f"成功获取AI KNN报告，ID: {report_id}")
            else:
                logger.warning(f"AI KNN报告不存在，ID: {report_id}")
            
            return report
        except Exception as e:
            logger.error(f"获取AI KNN报告失败，ID: {report_id}, 错误: {e}")
            raise
    
    def create_report(self, content: str) -> AIKNNReport:
        """
        创建新的AI KNN报告
        
        Args:
            content: 报告内容（Markdown格式）
            
        Returns:
            创建的报告对象
        """
        try:
            # 验证内容不为空
            if not content or not content.strip():
                raise ValueError("报告内容不能为空")
            
            # 创建报告对象
            report = AIKNNReport(ai_report=content.strip())
            
            # 保存到数据库
            self.db.add(report)
            self.db.commit()
            self.db.refresh(report)
            
            logger.info(f"成功创建AI KNN报告，ID: {report.id}")
            return report
        except ValueError as e:
            logger.error(f"创建AI KNN报告失败，验证错误: {e}")
            raise
        except Exception as e:
            logger.error(f"创建AI KNN报告失败: {e}")
            self.db.rollback()
            raise
    
    def get_recent_reports(self, limit: int = 10) -> list[AIKNNReport]:
        """
        获取最近的N条AI KNN报告
        
        Args:
            limit: 返回数量限制
            
        Returns:
            报告列表
        """
        try:
            reports = self.db.query(AIKNNReport)\
                .order_by(desc(AIKNNReport.created_at))\
                .limit(limit)\
                .all()
            
            logger.info(f"成功获取最近{len(reports)}条AI KNN报告")
            return reports
        except Exception as e:
            logger.error(f"获取最近AI KNN报告失败: {e}")
            raise

