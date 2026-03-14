"""
QWEN AI服务
===========

封装QWEN API调用逻辑，提供与DeepSeek服务一致的接口
"""
import logging
import httpx
import json
import asyncio
from typing import Dict, Any, Optional, AsyncGenerator
from datetime import datetime
from sqlalchemy.orm import Session

from app.core.config_manager import ConfigManager
from app.core.config import settings
from app.ai.response_adapter import get_response_adapter

logger = logging.getLogger(__name__)

class QwenService:
    """QWEN AI服务"""
    
    def __init__(self):
        self.config_manager = ConfigManager()
        self.api_key = None
        self.api_url = None
        self.model = None
        self.timeout = 120  # 增加到2分钟，给QWEN服务更多时间
        self.max_retries = 3
        self.connection_healthy = True
        self.last_error_time = None
        self.error_count = 0
        self.max_error_count = 5
        self.response_adapter = get_response_adapter()  # 集成响应适配器
        self._load_config()
        logger.info("QWEN服务初始化完成")
    
    def _load_config(self):
        """加载配置"""
        try:
            ai_config = self.config_manager.get_ai_config()
            self.api_key = ai_config['qwen']['api_key']
            self.api_url = ai_config['qwen']['api_url']
            self.model = ai_config['qwen']['model']
            
            logger.info(f"QWEN配置加载完成: {self.model}")
        except Exception as e:
            logger.error(f"加载QWEN配置失败: {e}")
            # 使用默认配置
            self.api_key = settings.QWEN_API_KEY
            self.api_url = settings.QWEN_API_URL
            self.model = settings.QWEN_MODEL
    
    def reload_config(self):
        """重新加载配置"""
        try:
            logger.info("开始重新加载QWEN配置...")
            self._load_config()
            logger.info("QWEN配置重新加载完成")
        except Exception as e:
            logger.error(f"QWEN配置重新加载失败: {e}")
            raise
    
    async def analyze_stock(
        self,
        stock_code: str,
        stock_name: Optional[str] = None,
        financial_data: Optional[Dict[str, Any]] = None,
        analysis_type: str = "comprehensive",
        prompt: Optional[str] = None,
        db: Optional[Session] = None
    ) -> Dict[str, Any]:
        """分析股票"""
        try:
            logger.info(f"开始QWEN分析: {stock_code}")
            
            # 构建请求数据
            if prompt:
                messages = [{"role": "user", "content": prompt}]
            else:
                # 使用默认提示词
                from app.ai.prompts import prompt_manager
                prompt = prompt_manager.generate_stock_analysis_prompt(
                    stock_code=stock_code,
                    stock_name=stock_name,
                    financial_data=financial_data,
                    analysis_type=analysis_type
                )
                messages = [{"role": "user", "content": prompt}]
            
            # 调用QWEN API
            timeout_config = httpx.Timeout(
                connect=30.0,  # 连接超时30秒
                read=self.timeout,  # 读取超时120秒
                write=30.0,  # 写入超时30秒
                pool=30.0  # 连接池超时30秒
            )
            async with httpx.AsyncClient(timeout=timeout_config) as client:
                headers = {
                    "Content-Type": "application/json"
                }
                
                payload = {
                    "model": self.model,
                    "messages": messages,
                    "stream": False,
                    "temperature": 0.7,
                    "max_tokens": 2000
                }
                
                response = await client.post(
                    f"{self.api_url}/chat/completions",
                    headers=headers,
                    json=payload
                )
                
                if response.status_code == 200:
                    result = response.json()
                    content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
                    
                    return {
                        "stock_code": stock_code,
                        "stock_name": stock_name or stock_code,
                        "summary": content[:200] + "..." if len(content) > 200 else content,
                        "recommendation": "基于QWEN模型的分析结果",
                        "confidence": 0.8,
                        "risk_level": "中等",
                        "key_points": [
                            "QWEN模型分析结果",
                            f"股票代码: {stock_code}",
                            f"分析类型: {analysis_type}"
                        ],
                        "model": "qwen",
                        "timestamp": datetime.now().isoformat(),
                        "data_available": financial_data is not None,
                        "content": content
                    }
                else:
                    logger.error(f"QWEN API调用失败: {response.status_code}, {response.text}")
                    return self._create_error_result(stock_code, stock_name, f"API调用失败: {response.status_code}")
                    
        except Exception as e:
            logger.error(f"QWEN分析失败: {e}")
            return self._create_error_result(stock_code, stock_name, str(e))
    
    async def stream_analysis(self, prompt: str) -> AsyncGenerator[str, None]:
        """流式分析 - 增强版本，具有更好的错误处理和恢复机制"""
        retry_count = 0
        max_retries = 3
        
        while retry_count <= max_retries:
            try:
                # 检查连接健康状态
                if not self.is_connection_healthy():
                    logger.warning("QWEN连接状态不健康，尝试健康检查")
                    health_ok = await self._health_check()
                    if not health_ok:
                        logger.error("QWEN健康检查失败，跳过此次请求")
                        yield f"# QWEN分析报告\n\n"
                        yield f"## 服务不可用\n"
                        yield f"QWEN服务当前不可用，请稍后重试或使用其他模型。\n"
                        break
                
                logger.info(f"开始QWEN流式分析 (尝试 {retry_count + 1}/{max_retries + 1})")
                import asyncio
                start_time = asyncio.get_event_loop().time()
                
                messages = [{"role": "user", "content": prompt}]
                
                # 设置更精确的超时配置
                timeout_config = httpx.Timeout(
                    connect=30.0,  # 连接超时30秒
                    read=self.timeout,  # 读取超时120秒
                    write=30.0,  # 写入超时30秒
                    pool=30.0  # 连接池超时30秒
                )
                
                async with httpx.AsyncClient(timeout=timeout_config) as client:
                    headers = {
                        "Content-Type": "application/json"
                    }
                    
                    payload = {
                        "model": self.model,
                        "messages": messages,
                        "stream": True,
                        "temperature": 0.7,
                        "max_tokens": 2000
                    }
                    
                    async with client.stream(
                        "POST",
                        f"{self.api_url}/chat/completions",
                        headers=headers,
                        json=payload
                    ) as response:
                        logger.info(f"QWEN流式响应状态码: {response.status_code}")
                        if response.status_code == 200:
                            logger.info("开始处理QWEN流式响应")
                            chunk_count = 0
                            content_chunks = 0
                            error_chunks = 0
                            
                            try:
                                async for line in response.aiter_lines():
                                    # 检查是否超时
                                    current_time = asyncio.get_event_loop().time()
                                    elapsed_time = current_time - start_time
                                    if elapsed_time > self.timeout:
                                        logger.error(f"QWEN流式分析超时: {elapsed_time:.2f}秒 > {self.timeout}秒")
                                        yield f"\n\n## ⚠️ 超时警告\n"
                                        yield f"QWEN服务响应超时（{elapsed_time:.2f}秒），分析可能不完整。\n"
                                        yield f"建议：关闭VPN后重试，或检查网络连接。\n"
                                        break
                                    
                                    chunk_count += 1
                                    logger.debug(f"收到QWEN数据块 {chunk_count}: {line[:100]}...")
                                    
                                    # 处理各种格式的数据行
                                    if line.startswith("data: "):
                                        data = line[6:]  # 移除 "data: " 前缀
                                        if data.strip() == "[DONE]":
                                            logger.info("QWEN流式分析完成")
                                            break
                                        
                                        try:
                                            chunk = json.loads(data)
                                            if "choices" in chunk and len(chunk["choices"]) > 0:
                                                delta = chunk["choices"][0].get("delta", {})
                                                
                                                # 使用响应适配器提取内容
                                                content = self.response_adapter.extract_content(delta, "qwen")
                                                if content:
                                                    content_chunks += 1
                                                    yield content
                                                    logger.debug(f"QWEN内容提取成功: {content[:50]}...")
                                                
                                                # 检查完成信号
                                                if self.response_adapter.is_finish_signal(delta, "qwen"):
                                                    logger.info("QWEN流式分析正常完成")
                                                    break
                                                    
                                                # 兼容原有的finish_reason检查 - 修复：finish_reason在delta中
                                                elif "finish_reason" in delta and delta["finish_reason"]:
                                                    finish_reason = delta["finish_reason"]
                                                    logger.info(f"QWEN流式分析完成，原因: {finish_reason}")
                                                    break
                                        except json.JSONDecodeError as e:
                                            error_chunks += 1
                                            logger.warning(f"QWEN数据块JSON解析失败: {e}, 数据: {data[:50]}...")
                                            # 如果错误块太多，可能存在问题
                                            if error_chunks > chunk_count * 0.1:  # 错误率超过10%
                                                logger.error(f"QWEN数据块错误率过高: {error_chunks}/{chunk_count}")
                                                yield f"\n\n## ⚠️ 数据错误警告\n"
                                                yield f"检测到数据块解析错误，可能影响分析完整性。\n"
                                            continue
                                    elif line.strip():  # 处理非空行
                                        logger.debug(f"收到非标准格式行: {line[:50]}...")
                                
                                logger.info(f"QWEN流式分析处理完成，共处理 {chunk_count} 个数据块，成功 {content_chunks} 个，错误 {error_chunks} 个")
                                
                                # 如果成功处理了内容，跳出重试循环
                                if content_chunks > 0:
                                    break
                                else:
                                    raise Exception("没有收到有效的内容数据")
                                    
                            except Exception as stream_error:
                                logger.error(f"QWEN流式数据处理异常: {stream_error}")
                                if retry_count < max_retries:
                                    retry_count += 1
                                    logger.info(f"准备重试QWEN流式分析 (第 {retry_count} 次)")
                                    yield f"\n\n## ⚠️ 连接中断\n"
                                    yield f"检测到连接中断，正在重试...\n"
                                    await asyncio.sleep(1)  # 短暂等待后重试
                                    continue
                                else:
                                    raise stream_error
                        else:
                            logger.error(f"QWEN流式API调用失败: {response.status_code}")
                            yield f"# QWEN分析报告\n\n"
                            yield f"## 错误信息\n"
                            yield f"API调用失败: {response.status_code}\n"
                            yield f"请检查QWEN服务配置或联系技术支持。\n"
                            break
                            
            except httpx.TimeoutException as e:
                logger.error(f"QWEN流式分析超时: {e}")
                self._record_error(f"超时: {str(e)}")
                if retry_count < max_retries:
                    retry_count += 1
                    logger.info(f"超时后重试QWEN流式分析 (第 {retry_count} 次)")
                    yield f"\n\n## ⚠️ 超时重试\n"
                    yield f"QWEN服务响应超时，正在重试...\n"
                    await asyncio.sleep(2)  # 超时后等待更长时间
                    continue
                else:
                    yield f"# QWEN分析报告\n\n"
                    yield f"## 超时错误\n"
                    yield f"QWEN服务响应超时（{self.timeout}秒），请检查网络连接或QWEN服务状态。\n"
                    yield f"建议：关闭VPN后重试，或增加超时时间。\n"
                    break
            except httpx.ConnectError as e:
                logger.error(f"QWEN连接错误: {e}")
                self._record_error(f"连接错误: {str(e)}")
                if retry_count < max_retries:
                    retry_count += 1
                    logger.info(f"连接错误后重试QWEN流式分析 (第 {retry_count} 次)")
                    yield f"\n\n## ⚠️ 连接重试\n"
                    yield f"连接失败，正在重试...\n"
                    await asyncio.sleep(2)
                    continue
                else:
                    yield f"# QWEN分析报告\n\n"
                    yield f"## 连接错误\n"
                    yield f"无法连接到QWEN服务: {str(e)}\n"
                    yield f"请检查网络连接或QWEN服务地址配置。\n"
                    break
            except Exception as e:
                logger.error(f"QWEN流式分析失败: {e}")
                self._record_error(f"分析失败: {str(e)}")
                if retry_count < max_retries:
                    retry_count += 1
                    logger.info(f"异常后重试QWEN流式分析 (第 {retry_count} 次)")
                    yield f"\n\n## ⚠️ 异常重试\n"
                    yield f"发生异常，正在重试...\n"
                    await asyncio.sleep(1)
                    continue
                else:
                    yield f"# QWEN分析报告\n\n"
                    yield f"## 错误信息\n"
                    yield f"分析失败: {str(e)}\n"
                    yield f"请检查网络连接或QWEN服务状态。\n"
                    break
    
    async def analyze_with_prompt(
        self,
        prompt: str,
        model: Optional[str] = None,
        streaming: bool = False
    ) -> Dict[str, Any]:
        """使用提示词进行分析"""
        try:
            target_model = model or self.model
            
            if streaming:
                # 流式分析
                content_parts = []
                async for chunk in self.stream_analysis(prompt):
                    content_parts.append(chunk)
                
                content = "".join(content_parts)
            else:
                # 非流式分析
                messages = [{"role": "user", "content": prompt}]
                
                timeout_config = httpx.Timeout(
                    connect=30.0,  # 连接超时30秒
                    read=self.timeout,  # 读取超时120秒
                    write=30.0,  # 写入超时30秒
                    pool=30.0  # 连接池超时30秒
                )
                async with httpx.AsyncClient(timeout=timeout_config) as client:
                    headers = {
                        "Content-Type": "application/json"
                    }
                    
                    payload = {
                        "model": target_model,
                        "messages": messages,
                        "stream": False,
                        "temperature": 0.7,
                        "max_tokens": 2000
                    }
                    
                    response = await client.post(
                        f"{self.api_url}/chat/completions",
                        headers=headers,
                        json=payload
                    )
                    
                    if response.status_code == 200:
                        result = response.json()
                        content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
                    else:
                        logger.error(f"QWEN API调用失败: {response.status_code}")
                        content = f"API调用失败: {response.status_code}"
            
            return {
                "success": True,
                "content": content,
                "model": target_model,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"QWEN提示词分析失败: {e}")
            return {
                "success": False,
                "content": f"分析失败: {str(e)}",
                "model": model or self.model,
                "timestamp": datetime.now().isoformat(),
                "error": str(e)
            }
    
    def test_connection(self) -> Dict[str, Any]:
        """测试连接"""
        try:
            logger.info("测试QWEN连接")
            
            # 简单的连接测试
            test_prompt = "你好，请回复'连接正常'"
            
            # 这里可以使用同步请求进行快速测试
            import requests
            
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": self.model,
                "messages": [{"role": "user", "content": test_prompt}],
                "stream": False,
                "max_tokens": 10
            }
            
            response = requests.post(
                f"{self.api_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
                
                # 更新连接状态
                self.connection_healthy = True
                self.error_count = 0
                self.last_error_time = None
                
                return {
                    "success": True,
                    "message": f"QWEN连接正常: {content[:50]}",
                    "model": self.model,
                    "api_url": self.api_url
                }
            else:
                self._record_error(f"HTTP {response.status_code}")
                return {
                    "success": False,
                    "message": f"连接失败: HTTP {response.status_code}",
                    "model": self.model,
                    "api_url": self.api_url
                }
                
        except Exception as e:
            self._record_error(str(e))
            logger.error(f"QWEN连接测试失败: {e}")
            return {
                "success": False,
                "message": f"连接测试失败: {str(e)}",
                "model": self.model,
                "api_url": self.api_url
            }
    
    def _record_error(self, error_message: str):
        """记录错误并更新连接状态"""
        import time
        self.error_count += 1
        self.last_error_time = time.time()
        
        if self.error_count >= self.max_error_count:
            self.connection_healthy = False
            logger.warning(f"QWEN连接状态标记为不健康，错误次数: {self.error_count}")
        
        logger.debug(f"QWEN错误记录: {error_message}, 错误次数: {self.error_count}")
    
    def _reset_error_count(self):
        """重置错误计数"""
        self.error_count = 0
        self.last_error_time = None
        self.connection_healthy = True
        logger.info("QWEN错误计数已重置，连接状态恢复")
    
    def is_connection_healthy(self) -> bool:
        """检查连接是否健康"""
        import time
        if self.last_error_time and time.time() - self.last_error_time > 300:  # 5分钟后重置
            self._reset_error_count()
        return self.connection_healthy
    
    async def _health_check(self) -> bool:
        """异步健康检查"""
        try:
            # 使用异步请求进行健康检查
            timeout_config = httpx.Timeout(connect=10.0, read=10.0)
            async with httpx.AsyncClient(timeout=timeout_config) as client:
                headers = {
                    "Content-Type": "application/json"
                }
                
                payload = {
                    "model": self.model,
                    "messages": [{"role": "user", "content": "ping"}],
                    "stream": False,
                    "max_tokens": 5
                }
                
                response = await client.post(
                    f"{self.api_url}/chat/completions",
                    headers=headers,
                    json=payload
                )
                
                if response.status_code == 200:
                    self._reset_error_count()
                    return True
                else:
                    self._record_error(f"健康检查失败: HTTP {response.status_code}")
                    return False
                    
        except Exception as e:
            self._record_error(f"健康检查异常: {str(e)}")
            return False
    
    def _create_error_result(
        self, 
        stock_code: str, 
        stock_name: Optional[str], 
        error_message: str
    ) -> Dict[str, Any]:
        """创建错误结果"""
        return {
            "stock_code": stock_code,
            "stock_name": stock_name or stock_code,
            "summary": f"QWEN分析失败: {error_message}",
            "recommendation": "请检查QWEN服务配置或重试",
            "confidence": 0.0,
            "risk_level": "未知",
            "key_points": [
                "QWEN模型分析失败",
                f"错误: {error_message}",
                "建议使用DeepSeek模型"
            ],
            "model": "qwen",
            "timestamp": datetime.now().isoformat(),
            "data_available": False,
            "error": error_message
        }

# 全局QWEN服务实例
qwen_service = QwenService()
