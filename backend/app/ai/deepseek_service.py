"""
Deepseek AI服务
封装Deepseek API调用逻辑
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

logger = logging.getLogger(__name__)

class DeepseekService:
    """Deepseek AI服务"""
    
    def __init__(self):
        self.config_manager = ConfigManager()
        self.api_key = None
        self.api_url = None
        self.model = None
        self.timeout = 600  # 增加到10分钟，AI分析可能需要较长时间
        self.max_retries = 3
        self._load_config()
        logger.info("Deepseek服务初始化完成")
    
    def _load_config(self):
        """加载配置（从系统设置获取）"""
        try:
            # 每次加载配置时都重新获取最新配置
            ai_config = self.config_manager.get_ai_config()
            
            # 检查配置结构
            if 'deepseek' not in ai_config:
                logger.warning("配置中没有deepseek节点，使用默认配置")
                raise ValueError("配置结构不完整")
            
            self.api_key = ai_config['deepseek'].get('api_key', '')
            self.api_url = ai_config['deepseek'].get('api_url', settings.DEEPSEEK_API_URL)
            self.model = ai_config['deepseek'].get('model', settings.DEEPSEEK_MODEL)
            
            logger.info(f"Deepseek配置加载完成: 模型={self.model}, API URL={self.api_url}, API密钥={'已配置' if self.api_key else '未配置'}")
            
            if not self.api_key or self.api_key == "":
                logger.warning("Deepseek API密钥为空，尝试使用默认配置")
                # 使用默认配置作为后备
                self.api_key = settings.DEEPSEEK_API_KEY
                if not self.api_key or self.api_key == "":
                    logger.error("默认Deepseek API密钥也为空，请检查系统设置中的AI配置")
                    raise ValueError("API密钥未配置")
                    
        except Exception as e:
            logger.error(f"加载Deepseek配置失败: {e}, 使用默认配置")
            # 使用默认配置
            self.api_key = settings.DEEPSEEK_API_KEY
            self.api_url = settings.DEEPSEEK_API_URL
            self.model = settings.DEEPSEEK_MODEL
            logger.info(f"使用默认Deepseek配置: {self.model}, API URL: {self.api_url}")
            if not self.api_key or self.api_key == "":
                logger.error("默认Deepseek API密钥也为空，请检查环境变量或系统设置")
    
    def reload_config(self):
        """重新加载配置（从系统设置获取最新配置）"""
        try:
            logger.info("开始重新加载DeepSeek配置...")
            # 重新加载运行时配置，获取最新的系统设置
            self.config_manager.reload_config()
            # 重新加载Deepseek配置
            self._load_config()
            logger.info("DeepSeek配置重新加载完成")
        except Exception as e:
            logger.error(f"DeepSeek配置重新加载失败: {e}")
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
            # 生成提示词
            if not prompt:
                from app.ai.prompts import prompt_manager
                prompt = prompt_manager.generate_stock_analysis_prompt(
                    stock_code=stock_code,
                    stock_name=stock_name,
                    financial_data=financial_data,
                    analysis_type=analysis_type,
                    db=db
                )
            
            # 调用Deepseek API
            response = await self._call_deepseek_api(prompt)
            
            # 构建结果
            result = {
                "stock_code": stock_code,
                "stock_name": stock_name or stock_code,
                "analysis_type": analysis_type,
                "model": self.model,
                "result": response,
                "timestamp": datetime.now().isoformat(),
                "data_available": financial_data is not None
            }
            
            logger.info(f"Deepseek分析完成: {stock_code}")
            return result
            
        except Exception as e:
            logger.error(f"Deepseek分析失败: {e}")
            return {
                "stock_code": stock_code,
                "stock_name": stock_name or stock_code,
                "error": str(e),
                "timestamp": datetime.now().isoformat(),
                "data_available": financial_data is not None
            }
    
    async def analyze_stock_stream(
        self,
        stock_code: str,
        stock_name: Optional[str] = None,
        financial_data: Optional[Dict[str, Any]] = None,
        analysis_type: str = "comprehensive",
        prompt: Optional[str] = None,
        db: Optional[Session] = None
    ) -> AsyncGenerator[str, None]:
        """流式分析股票"""
        try:
            # 生成提示词
            if not prompt:
                from app.ai.prompts import prompt_manager
                prompt = prompt_manager.generate_stock_analysis_prompt(
                    stock_code=stock_code,
                    stock_name=stock_name,
                    financial_data=financial_data,
                    analysis_type=analysis_type,
                    db=db
                )
            
            # 流式调用Deepseek API
            async for chunk in self._call_deepseek_api_stream(prompt):
                yield chunk
                
        except Exception as e:
            logger.error(f"Deepseek流式分析失败: {e}")
            yield f"分析失败: {str(e)}"
    
    async def _call_deepseek_api(self, prompt: str) -> str:
        """调用Deepseek API"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.3,
            "max_tokens": 5000,
            "stream": False
        }
        
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            for attempt in range(self.max_retries):
                try:
                    logger.info(f"调用Deepseek API (尝试 {attempt + 1}/{self.max_retries})")
                    
                    response = await client.post(
                        f"{self.api_url}/chat/completions",
                        headers=headers,
                        json=payload
                    )
                    
                    if response.status_code == 200:
                        data = response.json()
                        if "choices" in data and len(data["choices"]) > 0:
                            content = data["choices"][0]["message"]["content"]
                            logger.info("Deepseek API调用成功")
                            return content
                        else:
                            raise Exception("API响应格式错误")
                    else:
                        error_msg = f"HTTP {response.status_code}: {response.text}"
                        logger.warning(f"Deepseek API调用失败: {error_msg}")
                        if attempt < self.max_retries - 1:
                            await asyncio.sleep(2 ** attempt)  # 指数退避
                            continue
                        raise Exception(error_msg)
                        
                except httpx.TimeoutException:
                    logger.warning(f"Deepseek API超时 (尝试 {attempt + 1}/{self.max_retries})")
                    if attempt < self.max_retries - 1:
                        await asyncio.sleep(2 ** attempt)
                        continue
                    raise Exception("API调用超时")
                except Exception as e:
                    logger.error(f"Deepseek API调用异常: {e}")
                    if attempt < self.max_retries - 1:
                        await asyncio.sleep(2 ** attempt)
                        continue
                    raise e
            
            raise Exception("所有重试尝试都失败了")
    
    async def _call_deepseek_api_stream(self, prompt: str) -> AsyncGenerator[str, None]:
        """流式调用Deepseek API"""
        if not self.api_key:
            error_msg = "Deepseek API密钥未配置"
            logger.error(error_msg)
            yield f"错误: {error_msg}"
            return
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.3,
            "max_tokens": 8000,  # Deepseek API最大支持8192，设置为8000以确保不超过限制
            "stream": True
        }
        
        logger.info(f"开始流式调用Deepseek API: {self.api_url}, 模型: {self.model}, 提示词长度: {len(prompt)}")
        
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                # 使用正确的流式处理方式
                async with client.stream(
                    "POST",
                    f"{self.api_url}/chat/completions",
                    headers=headers,
                    json=payload
                ) as response:
                    
                    logger.info(f"Deepseek API响应状态码: {response.status_code}")
                    
                    if response.status_code == 200:
                        content_count = 0
                        # 使用aiter_text()处理流式响应（更可靠）
                        async for line in response.aiter_lines():
                            if not line:
                                continue
                                
                            line = line.strip()
                            if line.startswith("data: "):
                                data_str = line[6:]  # 移除 "data: " 前缀
                                
                                if data_str.strip() == "[DONE]":
                                    logger.info(f"Deepseek流式API调用完成，共收到 {content_count} 个内容块")
                                    return
                                
                                try:
                                    data = json.loads(data_str)
                                    if "choices" in data and len(data["choices"]) > 0:
                                        delta = data["choices"][0].get("delta", {})
                                        if "content" in delta and delta["content"]:
                                            content = delta["content"]
                                            content_count += 1
                                            if content_count % 50 == 0:
                                                logger.info(f"已收到 {content_count} 个内容块")
                                            yield content
                                except json.JSONDecodeError as e:
                                    logger.warning(f"JSON解析失败: {data_str[:100]}, 错误: {e}")
                                    continue
                    else:
                        error_text = await response.aread()
                        error_msg = f"HTTP {response.status_code}: {error_text.decode('utf-8', errors='ignore')}"
                        logger.error(f"Deepseek流式API调用失败: {error_msg}")
                        yield f"API调用失败: {error_msg}"
                        
            except httpx.TimeoutException:
                error_msg = f"Deepseek API调用超时（{self.timeout}秒）"
                logger.error(error_msg)
                yield f"错误: {error_msg}"
            except Exception as e:
                error_msg = f"Deepseek流式API调用异常: {str(e)}"
                logger.error(error_msg, exc_info=True)
                yield f"错误: {error_msg}"
    
    
    async def analyze_with_prompt(self, prompt: str) -> Dict[str, Any]:
        """使用自定义提示词进行分析"""
        try:
            logger.info("使用自定义提示词进行分析")
            
            result = await self._call_deepseek_api(prompt)
            # result 是字符串，直接使用
            return {
                "success": True,
                "content": result,
                "model": self.model,
                "timestamp": datetime.now().isoformat()
            }
                
        except Exception as e:
            logger.error(f"自定义提示词分析异常: {e}")
            return {
                "success": False,
                "content": f"分析异常: {str(e)}",
                "model": self.model,
                "timestamp": datetime.now().isoformat()
            }
    
    async def analyze_with_prompt_stream(self, prompt: str) -> AsyncGenerator[str, None]:
        """使用自定义提示词进行流式分析"""
        try:
            logger.info("使用自定义提示词进行流式分析")
            
            async for chunk in self._call_deepseek_api_stream(prompt):
                yield chunk
                
        except Exception as e:
            logger.error(f"自定义提示词流式分析失败: {e}")
            yield f"流式分析失败: {str(e)}"
    
    def test_connection(self) -> Dict[str, Any]:
        """测试连接"""
        try:
            # 简单的连接测试
            test_prompt = "请回复'连接测试成功'"
            
            # 这里可以使用同步调用来测试
            import requests
            
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": self.model,
                "messages": [
                    {
                        "role": "user",
                        "content": test_prompt
                    }
                ],
                "temperature": 0.1,
                "max_tokens": 10
            }
            
            response = requests.post(
                f"{self.api_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                if "choices" in data and len(data["choices"]) > 0:
                    return {
                        "success": True,
                        "message": "Deepseek连接测试成功",
                        "model": self.model,
                        "api_url": self.api_url
                    }
                else:
                    return {
                        "success": False,
                        "message": "API响应格式错误"
                    }
            else:
                return {
                    "success": False,
                    "message": f"HTTP {response.status_code}: {response.text}"
                }
                
        except Exception as e:
            logger.error(f"Deepseek连接测试失败: {e}")
            return {
                "success": False,
                "message": f"连接测试失败: {str(e)}"
            }
    
    def get_config(self) -> Dict[str, Any]:
        """获取配置信息"""
        return {
            "api_key": self.api_key[:10] + "..." if self.api_key else None,
            "api_url": self.api_url,
            "model": self.model,
            "timeout": self.timeout,
            "max_retries": self.max_retries
        }

# 全局Deepseek服务实例
deepseek_service = DeepseekService()
