"""
用户反馈服务
============

为神奇排序系统提供用户反馈和通知机制
包括操作结果反馈、进度通知、状态更新等

主要功能：
1. 操作结果反馈
2. 进度通知
3. 状态更新
4. 用户指导

作者: 股票分析大师团队
版本: v3.0
创建时间: 2025-01-14
"""

import logging
import time
from typing import Dict, Any, Optional, List, Union
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from enum import Enum
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class FeedbackType(Enum):
    """反馈类型枚举"""
    SUCCESS = "success"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    PROGRESS = "progress"
    COMPLETION = "completion"


class FeedbackPriority(Enum):
    """反馈优先级枚举"""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


@dataclass
class FeedbackMessage:
    """反馈消息数据类"""
    message_id: str
    feedback_type: FeedbackType
    priority: FeedbackPriority
    title: str
    content: str
    details: Optional[Dict[str, Any]] = None
    timestamp: datetime = None
    expires_at: Optional[datetime] = None
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()
        
        if self.expires_at is None:
            # 默认24小时后过期
            self.expires_at = self.timestamp + timedelta(hours=24)


@dataclass
class OperationResult:
    """操作结果数据类"""
    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None
    error_code: Optional[str] = None
    execution_time: Optional[float] = None
    suggestions: Optional[List[str]] = None
    next_steps: Optional[List[str]] = None


class UserFeedbackService:
    """用户反馈服务"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.feedback_history: List[FeedbackMessage] = []
        self.active_feedback: Dict[str, FeedbackMessage] = {}
        self.logger.info("用户反馈服务初始化完成")
    
    def create_feedback(
        self,
        feedback_type: FeedbackType,
        priority: FeedbackPriority,
        title: str,
        content: str,
        details: Optional[Dict[str, Any]] = None,
        expires_in_hours: int = 24,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None
    ) -> FeedbackMessage:
        """
        创建反馈消息
        
        Args:
            feedback_type: 反馈类型
            priority: 优先级
            title: 标题
            content: 内容
            details: 详细信息
            expires_in_hours: 过期时间（小时）
            user_id: 用户ID
            session_id: 会话ID
            
        Returns:
            FeedbackMessage: 反馈消息对象
        """
        message_id = f"fb_{int(time.time() * 1000)}"
        
        feedback = FeedbackMessage(
            message_id=message_id,
            feedback_type=feedback_type,
            priority=priority,
            title=title,
            content=content,
            details=details,
            expires_at=datetime.now() + timedelta(hours=expires_in_hours),
            user_id=user_id,
            session_id=session_id
        )
        
        # 添加到活跃反馈
        self.active_feedback[message_id] = feedback
        
        # 添加到历史记录
        self.feedback_history.append(feedback)
        
        # 保持历史记录不超过1000条
        if len(self.feedback_history) > 1000:
            self.feedback_history = self.feedback_history[-1000:]
        
        self.logger.info(f"创建反馈消息: {message_id} - {title}")
        
        return feedback
    
    def create_success_feedback(
        self,
        title: str,
        content: str,
        details: Optional[Dict[str, Any]] = None,
        suggestions: Optional[List[str]] = None,
        next_steps: Optional[List[str]] = None
    ) -> FeedbackMessage:
        """创建成功反馈"""
        if details is None:
            details = {}
        
        if suggestions:
            details['suggestions'] = suggestions
        if next_steps:
            details['next_steps'] = next_steps
        
        return self.create_feedback(
            feedback_type=FeedbackType.SUCCESS,
            priority=FeedbackPriority.NORMAL,
            title=title,
            content=content,
            details=details
        )
    
    def create_error_feedback(
        self,
        title: str,
        content: str,
        error_code: Optional[str] = None,
        suggestions: Optional[List[str]] = None
    ) -> FeedbackMessage:
        """创建错误反馈"""
        details = {}
        if error_code:
            details['error_code'] = error_code
        if suggestions:
            details['suggestions'] = suggestions
        
        return self.create_feedback(
            feedback_type=FeedbackType.ERROR,
            priority=FeedbackPriority.HIGH,
            title=title,
            content=content,
            details=details
        )
    
    def create_progress_feedback(
        self,
        title: str,
        content: str,
        progress_percentage: int,
        estimated_time_remaining: Optional[str] = None
    ) -> FeedbackMessage:
        """创建进度反馈"""
        details = {
            'progress_percentage': progress_percentage,
            'estimated_time_remaining': estimated_time_remaining
        }
        
        return self.create_feedback(
            feedback_type=FeedbackType.PROGRESS,
            priority=FeedbackPriority.NORMAL,
            title=title,
            content=content,
            details=details,
            expires_in_hours=1  # 进度消息1小时后过期
        )
    
    def create_info_feedback(
        self,
        title: str,
        content: str,
        details: Optional[Dict[str, Any]] = None
    ) -> FeedbackMessage:
        """创建信息反馈"""
        return self.create_feedback(
            feedback_type=FeedbackType.INFO,
            priority=FeedbackPriority.LOW,
            title=title,
            content=content,
            details=details
        )
    
    def create_warning_feedback(
        self,
        title: str,
        content: str,
        suggestions: Optional[List[str]] = None
    ) -> FeedbackMessage:
        """创建警告反馈"""
        details = {}
        if suggestions:
            details['suggestions'] = suggestions
        
        return self.create_feedback(
            feedback_type=FeedbackType.WARNING,
            priority=FeedbackPriority.NORMAL,
            title=title,
            content=content,
            details=details
        )
    
    def get_active_feedback(self, user_id: Optional[str] = None, session_id: Optional[str] = None) -> List[FeedbackMessage]:
        """获取活跃的反馈消息"""
        now = datetime.now()
        active_messages = []
        
        for message_id, feedback in self.active_feedback.items():
            # 检查是否过期
            if feedback.expires_at and feedback.expires_at < now:
                continue
            
            # 检查用户匹配
            if user_id and feedback.user_id and feedback.user_id != user_id:
                continue
            
            # 检查会话匹配
            if session_id and feedback.session_id and feedback.session_id != session_id:
                continue
            
            active_messages.append(feedback)
        
        # 按优先级和时间排序
        active_messages.sort(key=lambda x: (x.priority.value, x.timestamp), reverse=True)
        
        return active_messages
    
    def mark_feedback_read(self, message_id: str) -> bool:
        """标记反馈消息为已读"""
        if message_id in self.active_feedback:
            del self.active_feedback[message_id]
            self.logger.info(f"反馈消息已标记为已读: {message_id}")
            return True
        return False
    
    def cleanup_expired_feedback(self) -> int:
        """清理过期的反馈消息"""
        now = datetime.now()
        expired_count = 0
        
        expired_ids = []
        for message_id, feedback in self.active_feedback.items():
            if feedback.expires_at and feedback.expires_at < now:
                expired_ids.append(message_id)
        
        for message_id in expired_ids:
            del self.active_feedback[message_id]
            expired_count += 1
        
        if expired_count > 0:
            self.logger.info(f"清理了 {expired_count} 条过期反馈消息")
        
        return expired_count
    
    def get_feedback_stats(self) -> Dict[str, Any]:
        """获取反馈统计信息"""
        now = datetime.now()
        
        # 统计活跃反馈
        active_count = len(self.active_feedback)
        
        # 按类型统计活跃反馈
        active_by_type = {}
        for feedback in self.active_feedback.values():
            if feedback.expires_at and feedback.expires_at < now:
                continue
            feedback_type = feedback.feedback_type.value
            active_by_type[feedback_type] = active_by_type.get(feedback_type, 0) + 1
        
        # 统计历史反馈
        total_history = len(self.feedback_history)
        
        # 最近24小时的反馈
        recent_24h = [
            f for f in self.feedback_history
            if f.timestamp > now - timedelta(hours=24)
        ]
        
        return {
            'active_feedback_count': active_count,
            'active_by_type': active_by_type,
            'total_history_count': total_history,
            'recent_24h_count': len(recent_24h),
            'last_cleanup': now.isoformat()
        }


class MagicSortFeedbackService:
    """神奇排序专用反馈服务"""
    
    def __init__(self):
        self.feedback_service = UserFeedbackService()
        self.logger = logging.getLogger(__name__)
    
    def stock_added_success(self, stock_code: str, stock_name: str, roc_value: float, roe_value: float, final_rank: int) -> FeedbackMessage:
        """股票成功加入神奇排序的反馈"""
        title = f"股票 {stock_code} 已成功加入神奇排序"
        content = f"股票 {stock_code} ({stock_name}) 已成功加入神奇排序系统。\n\n" \
                 f"ROC值: {roc_value:.4f} ({roc_value*100:.2f}%)\n" \
                 f"ROE值: {roe_value:.4f} ({roe_value*100:.2f}%)\n" \
                 f"最终排名: 第 {final_rank} 名"
        
        suggestions = [
            "查看完整的神奇排序结果",
            "继续添加其他股票进行比较",
            "查看ROC和ROE详细排名"
        ]
        
        next_steps = [
            "点击'查看神奇排序结果'查看完整排名",
            "可以继续添加其他股票进行对比分析"
        ]
        
        return self.feedback_service.create_success_feedback(
            title=title,
            content=content,
            details={
                'stock_code': stock_code,
                'stock_name': stock_name,
                'roc_value': roc_value,
                'roe_value': roe_value,
                'final_rank': final_rank
            },
            suggestions=suggestions,
            next_steps=next_steps
        )
    
    def stock_not_found_error(self, stock_code: str) -> FeedbackMessage:
        """股票未找到的错误反馈"""
        title = f"股票 {stock_code} 未找到"
        content = f"未找到股票 {stock_code} 的财务数据。\n\n" \
                 f"请确保：\n" \
                 f"1. 股票代码格式正确\n" \
                 f"2. 已点击'读取数据'获取财务数据\n" \
                 f"3. 股票代码存在于数据库中"
        
        suggestions = [
            "检查股票代码格式是否正确",
            "先点击'读取数据'获取财务数据",
            "确认股票代码是否存在于系统中"
        ]
        
        return self.feedback_service.create_error_feedback(
            title=title,
            content=content,
            suggestions=suggestions
        )
    
    def calculation_error(self, stock_code: str, missing_fields: List[str]) -> FeedbackMessage:
        """计算错误的反馈"""
        title = f"股票 {stock_code} 计算失败"
        content = f"无法计算股票 {stock_code} 的ROC/ROE指标。\n\n" \
                 f"缺少必要字段: {', '.join(missing_fields)}\n\n" \
                 f"请确保财务数据完整后再试。"
        
        suggestions = [
            "检查财务数据是否完整",
            "重新获取股票财务数据",
            "联系管理员检查数据源"
        ]
        
        return self.feedback_service.create_error_feedback(
            title=title,
            content=content,
            suggestions=suggestions
        )
    
    def ranking_update_progress(self, total_stocks: int, processed: int) -> FeedbackMessage:
        """排名更新进度反馈"""
        progress_percentage = int((processed / total_stocks) * 100) if total_stocks > 0 else 0
        
        title = "正在更新排名"
        content = f"正在更新神奇排序排名...\n\n" \
                 f"进度: {processed}/{total_stocks} ({progress_percentage}%)\n" \
                 f"预计剩余时间: {self._estimate_remaining_time(total_stocks, processed)}"
        
        return self.feedback_service.create_progress_feedback(
            title=title,
            content=content,
            progress_percentage=progress_percentage,
            estimated_time_remaining=self._estimate_remaining_time(total_stocks, processed)
        )
    
    def ranking_update_complete(self, total_updated: int) -> FeedbackMessage:
        """排名更新完成反馈"""
        title = "排名更新完成"
        content = f"神奇排序排名已成功更新。\n\n" \
                 f"共更新了 {total_updated} 个股票的排名。\n" \
                 f"您可以查看最新的排名结果。"
        
        suggestions = [
            "查看最新的神奇排序结果",
            "检查您关注的股票排名变化",
            "继续添加新股票进行分析"
        ]
        
        return self.feedback_service.create_success_feedback(
            title=title,
            content=content,
            suggestions=suggestions
        )
    
    def cache_performance_warning(self, hit_rate: float) -> FeedbackMessage:
        """缓存性能警告"""
        title = "缓存性能警告"
        content = f"缓存命中率较低 ({hit_rate:.1f}%)，可能影响系统性能。\n\n" \
                 f"建议：\n" \
                 f"1. 检查缓存配置\n" \
                 f"2. 优化缓存策略\n" \
                 f"3. 监控系统资源使用"
        
        suggestions = [
            "检查缓存配置设置",
            "监控系统性能指标",
            "联系管理员优化缓存策略"
        ]
        
        return self.feedback_service.create_warning_feedback(
            title=title,
            content=content,
            suggestions=suggestions
        )
    
    def system_health_warning(self, health_score: int, issues: List[str]) -> FeedbackMessage:
        """系统健康警告"""
        title = "系统健康警告"
        content = f"系统健康分数: {health_score}/100\n\n" \
                 f"发现的问题:\n" + "\n".join(f"• {issue}" for issue in issues)
        
        suggestions = [
            "检查系统资源使用情况",
            "监控API响应时间",
            "联系管理员进行系统优化"
        ]
        
        return self.feedback_service.create_warning_feedback(
            title=title,
            content=content,
            suggestions=suggestions
        )
    
    def _estimate_remaining_time(self, total: int, processed: int) -> str:
        """估算剩余时间"""
        if processed == 0:
            return "计算中..."
        
        remaining = total - processed
        if remaining <= 0:
            return "即将完成"
        
        # 简单的线性估算
        avg_time_per_item = 0.1  # 假设每个项目0.1秒
        estimated_seconds = remaining * avg_time_per_item
        
        if estimated_seconds < 60:
            return f"{int(estimated_seconds)}秒"
        else:
            minutes = int(estimated_seconds / 60)
            return f"{minutes}分钟"


# 全局用户反馈服务实例
user_feedback_service = UserFeedbackService()
magic_sort_feedback_service = MagicSortFeedbackService()
