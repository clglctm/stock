"""
IP封禁检测器
=============

检测AkShare API是否返回封禁响应，包括HTML错误页面、特定状态码等。

功能特性：
1. 检测HTML错误页面
2. 检测特定错误模式
3. 追踪封禁状态
4. 提供封禁恢复检测
"""

import logging
import re
from typing import Dict, Any, Optional
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class IPBanDetector:
    """IP封禁检测器"""
    
    def __init__(self):
        self.ban_status = {
            'is_banned': False,
            'ban_detected_at': None,
            'ban_recovery_attempts': 0,
            'last_check_time': None
        }
        # HTML错误页面的特征关键词
        self.html_error_keywords = [
            '403', 'Forbidden', 'Access Denied', '被封禁', 'IP被封', '访问被拒绝',
            'invalid literal', 'int()', 'base 10', '<html', '<!DOCTYPE html',
            'error', 'Error', 'ERROR'
        ]
    
    def detect_ban(self, response: Any, error: Optional[Exception] = None) -> bool:
        """
        检测是否被封禁
        
        Args:
            response: API响应（可能是DataFrame、字符串或其他类型）
            error: 异常对象
            
        Returns:
            bool: 是否检测到封禁
        """
        try:
            # 检查错误信息
            if error:
                error_str = str(error).lower()
                # 检查是否是HTML错误页面的特征错误
                if any(keyword in error_str for keyword in ['invalid literal', 'int()', 'base 10']):
                    # 这通常表示返回了HTML而非数据
                    logger.warning(f"检测到可能的IP封禁（错误模式）: {error}")
                    self._mark_banned()
                    return True
            
            # 检查响应内容
            if response is None:
                return False
            
            # 如果是字符串，检查是否是HTML
            if isinstance(response, str):
                if self.is_html_error_page(response):
                    logger.warning("检测到IP封禁（HTML错误页面）")
                    self._mark_banned()
                    return True
            
            # 如果是DataFrame，检查是否为空且错误信息包含HTML特征
            if hasattr(response, 'empty'):
                if response.empty:
                    # 空数据本身不是封禁，但如果错误信息包含HTML特征，可能是封禁
                    if error and any(keyword in str(error).lower() for keyword in self.html_error_pattern_keywords):
                        logger.warning("检测到IP封禁（空数据+HTML错误特征）")
                        self._mark_banned()
                        return True
            
            # 如果之前检测到封禁，但这次成功获取数据，可能已恢复
            if self.ban_status['is_banned']:
                if not (hasattr(response, 'empty') and response.empty):
                    logger.info("检测到封禁可能已恢复")
                    self._mark_recovered()
            
            return False
            
        except Exception as e:
            logger.error(f"封禁检测异常: {e}")
            return False
    
    def is_html_error_page(self, content: str) -> bool:
        """
        检查内容是否是HTML错误页面
        
        Args:
            content: 响应内容
            
        Returns:
            bool: 是否是HTML错误页面
        """
        if not content or not isinstance(content, str):
            return False
        
        content_lower = content.lower()
        
        # 检查HTML标签
        if '<html' in content_lower or '<!doctype html' in content_lower:
            # 检查是否包含错误关键词
            if any(keyword.lower() in content_lower for keyword in ['403', 'forbidden', 'access denied', '被封禁', 'ip被封']):
                return True
        
        # 检查是否是HTML格式的错误信息
        if re.search(r'<[^>]+>', content) and any(keyword.lower() in content_lower for keyword in self.html_error_pattern_keywords):
            return True
        
        return False
    
    def _mark_banned(self) -> None:
        """标记为已封禁"""
        if not self.ban_status['is_banned']:
            self.ban_status['is_banned'] = True
            self.ban_status['ban_detected_at'] = datetime.now()
            self.ban_status['ban_recovery_attempts'] = 0
            logger.warning("IP封禁状态已标记")
    
    def _mark_recovered(self) -> None:
        """标记为已恢复"""
        if self.ban_status['is_banned']:
            self.ban_status['is_banned'] = False
            self.ban_status['ban_detected_at'] = None
            self.ban_status['ban_recovery_attempts'] = 0
            logger.info("IP封禁状态已恢复")
    
    def get_ban_status(self) -> Dict[str, Any]:
        """
        获取封禁状态
        
        Returns:
            Dict: 封禁状态信息
        """
        status = self.ban_status.copy()
        if status['ban_detected_at']:
            status['ban_detected_at'] = status['ban_detected_at'].isoformat()
        if status['last_check_time']:
            status['last_check_time'] = status['last_check_time'].isoformat()
        return status
    
    async def check_ban_recovery(self, test_func) -> bool:
        """
        检查封禁是否已恢复（通过轻量测试请求）
        
        Args:
            test_func: 测试函数（应该是一个轻量级的API调用）
            
        Returns:
            bool: 是否已恢复
        """
        if not self.ban_status['is_banned']:
            return True
        
        try:
            self.ban_status['ban_recovery_attempts'] += 1
            self.ban_status['last_check_time'] = datetime.now()
            
            # 执行测试请求
            result = await test_func()
            
            # 检查结果
            if result and not (hasattr(result, 'empty') and result.empty):
                logger.info("封禁恢复检测：测试请求成功，封禁可能已解除")
                self._mark_recovered()
                return True
            else:
                logger.debug(f"封禁恢复检测：测试请求仍失败（尝试 {self.ban_status['ban_recovery_attempts']}）")
                return False
                
        except Exception as e:
            logger.warning(f"封禁恢复检测异常: {e}")
            return False

