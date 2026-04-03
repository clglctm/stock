from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
from typing import Dict, Any, Optional, List
import os
import json
import asyncio
import logging
import time
from functools import lru_cache
from datetime import datetime

from app.core.config import settings
from app.core.config_manager import config_manager
from app.core.service_manager import service_manager
from app.core.deps import get_common_deps, CommonDeps
from app.core.event_bus import event_bus

logger = logging.getLogger(__name__)

router = APIRouter()

# WebSocket连接管理
class ConnectionManager:
    """WebSocket连接管理器"""
    
    def __init__(self):
        self.active_connections: List[WebSocket] = []
    
    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"WebSocket连接已建立，当前连接数: {len(self.active_connections)}")
    
    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        logger.info(f"WebSocket连接已断开，当前连接数: {len(self.active_connections)}")
    
    async def send_personal_message(self, message: str, websocket: WebSocket):
        try:
            await websocket.send_text(message)
        except Exception as e:
            logger.error(f"发送个人消息失败: {e}")
            self.disconnect(websocket)
    
    async def broadcast(self, message: str):
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except Exception as e:
                logger.error(f"广播消息失败: {e}")
                disconnected.append(connection)
        
        # 清理断开的连接
        for connection in disconnected:
            self.disconnect(connection)

manager = ConnectionManager()

# 配置数据模型
class DatabaseConfig(BaseModel):
    host: str
    port: int
    username: str
    password: str
    database: str

class DeepSeekConfig(BaseModel):
    api_key: str
    api_url: str
    model: str

class QwenConfig(BaseModel):
    api_key: str
    api_url: str
    model: str

class AIConfig(BaseModel):
    selected_model: str
    deepseek: DeepSeekConfig
    qwen: QwenConfig

# 保持向后兼容的扁平结构模型
class AIConfigLegacy(BaseModel):
    deepseek_api_key: str
    deepseek_api_url: str
    deepseek_model: str
    qwen_api_key: str
    qwen_api_url: str
    qwen_model: str
    selected_model: str

def validate_ai_config(ai_config) -> Dict[str, Any]:
    """验证AI配置（支持嵌套和扁平结构）"""
    validation_result = {
        "valid": True,
        "errors": [],
        "warnings": []
    }
    
    try:
        # 检查是否为嵌套结构
        if hasattr(ai_config, 'deepseek') and hasattr(ai_config, 'qwen'):
            # 嵌套结构验证
            if ai_config.selected_model == 'deepseek':
                if not ai_config.deepseek.api_key:
                    validation_result["errors"].append("DeepSeek API密钥不能为空")
                if not ai_config.deepseek.api_url:
                    validation_result["errors"].append("DeepSeek API地址不能为空")
            elif ai_config.selected_model == 'qwen':
                if not ai_config.qwen.api_key:
                    validation_result["errors"].append("QWEN API密钥不能为空")
                if not ai_config.qwen.api_url:
                    validation_result["errors"].append("QWEN API地址不能为空")
        else:
            # 扁平结构验证（向后兼容）
            if ai_config.selected_model == 'deepseek':
                if not ai_config.deepseek_api_key:
                    validation_result["errors"].append("DeepSeek API密钥不能为空")
                if not ai_config.deepseek_api_url:
                    validation_result["errors"].append("DeepSeek API地址不能为空")
            elif ai_config.selected_model == 'qwen':
                if not ai_config.qwen_api_key:
                    validation_result["errors"].append("QWEN API密钥不能为空")
                if not ai_config.qwen_api_url:
                    validation_result["errors"].append("QWEN API地址不能为空")
                    
    except Exception as e:
        validation_result["errors"].append(f"配置验证失败: {str(e)}")
    
    validation_result["valid"] = len(validation_result["errors"]) == 0
    return validation_result

class SystemConfig(BaseModel):
    environment: str
    debug: bool
    log_level: str
    api_timeout: int
    cache_ttl: int

class ConfigResponse(BaseModel):
    database: DatabaseConfig
    ai: AIConfig
    system: SystemConfig

class ConfigUpdateRequest(BaseModel):
    database: Optional[DatabaseConfig] = None
    ai: Optional[AIConfig] = None
    system: Optional[SystemConfig] = None

def parse_database_url(database_url: str) -> DatabaseConfig:
    """解析数据库URL"""
    try:
        # 格式: postgresql://username:password@host:port/database
        # 或者: postgresql+psycopg://username:password@host:port/database

        # 统一移除协议前缀
        url_part = database_url
        if url_part.startswith('postgresql+psycopg://'):
            url_part = url_part[21:]  # 移除 'postgresql+psycopg://'
        elif url_part.startswith('postgresql://'):
            url_part = url_part[13:]  # 移除 'postgresql://'
        else:
            # 不支持的协议，使用默认配置
            host = 'localhost'
            port = 5432
            username = 'postgres'
            password = ''
            database = 'stock_analysis'
            return DatabaseConfig(
                host=host,
                port=port,
                username=username,
                password=password,
                database=database
            )

        # 解析 URL 部分（username:password@host:port/database）
        if '@' in url_part:
            auth_part, host_part = url_part.split('@', 1)
            if ':' in auth_part:
                username, password = auth_part.split(':', 1)
            else:
                username = auth_part
                password = ''

            if '/' in host_part:
                host_port, database = host_part.split('/', 1)
                if ':' in host_port:
                    host, port = host_port.split(':', 1)
                    port = int(port)
                else:
                    host = host_port
                    port = 5432
            else:
                host = host_part
                port = 5432
                database = 'stock_analysis'
        else:
            # 没有认证信息
            username = 'postgres'
            password = ''
            if '/' in url_part:
                host_port, database = url_part.split('/', 1)
                if ':' in host_port:
                    host, port = host_port.split(':', 1)
                    port = int(port)
                else:
                    host = host_port
                    port = 5432
            else:
                host = url_part
                port = 5432
                database = 'stock_analysis'
            
        return DatabaseConfig(
            host=host,
            port=port,
            username=username,
            password=password,
            database=database
        )
    except Exception as e:
        logger.error(f"解析数据库URL失败: {e}")
        return DatabaseConfig(
            host='localhost',
            port=5432,
            username='postgres',
            password='',
            database='stock_analysis'
        )

# 配置缓存
_config_cache = {
    'data': None,
    'timestamp': 0,
    'ttl': 10  # 10秒缓存
}

def _get_cached_config():
    """获取缓存的配置"""
    current_time = time.time()
    if (_config_cache['data'] is not None and 
        current_time - _config_cache['timestamp'] < _config_cache['ttl']):
        return _config_cache['data']
    return None

def _set_cached_config(config_data):
    """设置配置缓存"""
    _config_cache['data'] = config_data
    _config_cache['timestamp'] = time.time()

def _clear_config_cache():
    """清除配置缓存"""
    _config_cache['data'] = None
    _config_cache['timestamp'] = 0

@router.get("/config", response_model=ConfigResponse)
async def get_config():
    """获取当前系统配置（无数据库依赖，带缓存）"""
    try:
        # 检查缓存
        cached_config = _get_cached_config()
        if cached_config is not None:
            logger.debug("从缓存返回配置")
            return cached_config
        
        # 解析数据库配置（仅解析URL，不建立连接）
        database_config = parse_database_url(config_manager.get_database_url())
        
        # AI配置 - 从配置管理器获取（嵌套结构）
        runtime_ai_config = config_manager.get_ai_config()
        ai_config = AIConfig(
            selected_model=runtime_ai_config['selected_model'],
            deepseek=DeepSeekConfig(
                api_key=runtime_ai_config['deepseek']['api_key'],
                api_url=runtime_ai_config['deepseek']['api_url'],
                model=runtime_ai_config['deepseek']['model']
            ),
            qwen=QwenConfig(
                api_key=runtime_ai_config['qwen']['api_key'],
                api_url=runtime_ai_config['qwen']['api_url'],
                model=runtime_ai_config['qwen']['model']
            )
        )
        
        # 系统配置 - 从配置管理器获取
        runtime_system_config = config_manager.get_system_config()
        system_config = SystemConfig(
            environment=runtime_system_config['ENVIRONMENT'],
            debug=runtime_system_config['DEBUG'],
            log_level=runtime_system_config['LOG_LEVEL'],
            api_timeout=runtime_system_config['API_REQUEST_TIMEOUT'],
            cache_ttl=runtime_system_config['CACHE_TTL']
        )
        
        response = ConfigResponse(
            database=database_config,
            ai=ai_config,
            system=system_config
        )
        
        # 更新缓存
        _set_cached_config(response)
        
        return response
        
    except Exception as e:
        logger.error(f"获取配置失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取配置失败: {str(e)}")

@router.post("/config")
async def update_config(
    request: ConfigUpdateRequest,
    deps: CommonDeps = Depends(get_common_deps)
):
    """更新系统配置"""
    try:
        updated_configs = []
        
        if request.database:
            # 构建新的数据库URL并保存
            db_config = request.database
            new_database_url = f"postgresql://{db_config.username}:{db_config.password}@{db_config.host}:{db_config.port}/{db_config.database}"
            
            config_manager.set_config('DATABASE_URL', new_database_url)
            
            # 重新初始化数据库服务
            try:
                await service_manager.reinitialize_service('database_manager')
                updated_configs.append({
                    "type": "database",
                    "config": f"DATABASE_URL={new_database_url}",
                    "message": "数据库配置已更新并重新初始化"
                })
            except Exception as e:
                logger.error(f"数据库服务重新初始化失败: {e}")
                updated_configs.append({
                    "type": "database",
                    "config": f"DATABASE_URL={new_database_url}",
                    "message": f"数据库配置已更新，但重新初始化失败: {str(e)}"
                })
        
        if request.ai:
            ai_config = request.ai
            
            # 验证AI配置
            validation_result = validate_ai_config(ai_config)
            if not validation_result["valid"]:
                raise HTTPException(
                    status_code=400, 
                    detail=f"AI配置验证失败: {'; '.join(validation_result['errors'])}"
                )
            
            # 保存AI配置 - 支持嵌套结构
            if hasattr(ai_config, 'deepseek') and hasattr(ai_config, 'qwen'):
                # 新的嵌套结构
                ai_configs = {
                    'DEEPSEEK_API_KEY': ai_config.deepseek.api_key,
                    'DEEPSEEK_API_URL': ai_config.deepseek.api_url,
                    'DEEPSEEK_MODEL': ai_config.deepseek.model,
                    'QWEN_API_KEY': ai_config.qwen.api_key,
                    'QWEN_API_URL': ai_config.qwen.api_url,
                    'QWEN_MODEL': ai_config.qwen.model,
                    'SELECTED_MODEL': ai_config.selected_model,
                }
            else:
                # 兼容旧的扁平结构
                ai_configs = {
                    'DEEPSEEK_API_KEY': ai_config.deepseek_api_key,
                    'DEEPSEEK_API_URL': ai_config.deepseek_api_url,
                    'DEEPSEEK_MODEL': ai_config.deepseek_model,
                    'QWEN_API_KEY': ai_config.qwen_api_key,
                    'QWEN_API_URL': ai_config.qwen_api_url,
                    'QWEN_MODEL': ai_config.qwen_model,
                    'SELECTED_MODEL': ai_config.selected_model,
                }
            config_manager.update_configs(ai_configs)
            
            # 重新初始化AI服务
            try:
                await service_manager.reinitialize_service('ai_manager')
                updated_configs.append({
                    "type": "ai",
                    "config": ai_configs,
                    "message": "AI模型配置已更新并重新初始化"
                })
            except Exception as e:
                logger.error(f"AI服务重新初始化失败: {e}")
                updated_configs.append({
                    "type": "ai",
                    "config": ai_configs,
                    "message": f"AI模型配置已更新，但重新初始化失败: {str(e)}"
                })
        
        if request.system:
            sys_config = request.system
            # 保存系统配置
            system_configs = {
                'ENVIRONMENT': sys_config.environment,
                'DEBUG': sys_config.debug,
                'LOG_LEVEL': sys_config.log_level,
                'API_REQUEST_TIMEOUT': sys_config.api_timeout,
                'CACHE_TTL': sys_config.cache_ttl
            }
            config_manager.update_configs(system_configs)
            
            # 重新初始化缓存服务（如果缓存TTL发生变化）
            try:
                await service_manager.reinitialize_service('# 移除cache_manager引用')
                updated_configs.append({
                    "type": "system",
                    "config": system_configs,
                    "message": "系统配置已更新并重新初始化相关服务"
                })
            except Exception as e:
                logger.error(f"缓存服务重新初始化失败: {e}")
                updated_configs.append({
                    "type": "system",
                    "config": system_configs,
                                        "message": f"系统配置已更新，但缓存服务重新初始化失败: {str(e)}"                                                                            
                })
        
        # 配置更新后，清除配置缓存
        try:
            _clear_config_cache()
            logger.debug("配置缓存已清除")
        except Exception as e:
            logger.warning(f"清除配置缓存失败: {e}")
        
        return {
            "message": "配置更新成功",
            "success": True,
            "updated_configs": updated_configs,
            "note": "配置已立即生效，相关服务已重新初始化"
        }
        
    except Exception as e:
        logger.error(f"更新配置失败: {e}")
        raise HTTPException(status_code=500, detail=f"更新配置失败: {str(e)}")

@router.get("/config/validate")
async def validate_config(deps: CommonDeps = Depends(get_common_deps)):
    """验证当前配置"""
    try:
        validation_results = []
        
        # 验证数据库连接
        try:
            database_config = parse_database_url(config_manager.get_database_url())
            validation_results.append({
                "component": "database",
                "status": "success",
                "message": f"数据库配置解析成功: {database_config.host}:{database_config.port}/{database_config.database}"
            })
        except Exception as e:
            validation_results.append({
                "component": "database",
                "status": "error",
                "message": f"数据库配置解析失败: {str(e)}"
            })
        
        # 验证AI配置
        if settings.DEEPSEEK_API_KEY and settings.DEEPSEEK_API_KEY != "sk-test-key":
            validation_results.append({
                "component": "deepseek",
                "status": "success",
                "message": "DeepSeek API密钥已配置"
            })
        else:
            validation_results.append({
                "component": "deepseek",
                "status": "warning",
                "message": "DeepSeek API密钥未配置或使用默认值"
            })
        
        if settings.QWEN_API_KEY and settings.QWEN_API_KEY != "sk-test-key":
            validation_results.append({
                "component": "qwen",
                "status": "success",
                "message": "QWEN API密钥已配置"
            })
        else:
            validation_results.append({
                "component": "qwen",
                "status": "warning",
                "message": "QWEN API密钥未配置或使用默认值"
            })
        
        # 验证融合权重
        total_weight = settings.FUSION_DEFAULT_DEEPSEEK_WEIGHT + settings.FUSION_DEFAULT_QWEN_WEIGHT
        if abs(total_weight - 1.0) < 0.01:
            validation_results.append({
                "component": "fusion_weights",
                "status": "success",
                "message": f"融合权重配置正确: DeepSeek={settings.FUSION_DEFAULT_DEEPSEEK_WEIGHT}, QWEN={settings.FUSION_DEFAULT_QWEN_WEIGHT}"
            })
        else:
            validation_results.append({
                "component": "fusion_weights",
                "status": "error",
                "message": f"融合权重配置错误: 总和应为1.0，当前为{total_weight}"
            })
        
        return {
            "message": "配置验证完成",
            "validation_results": validation_results,
            "overall_status": "success" if all(r["status"] != "error" for r in validation_results) else "warning"
        }
        
    except Exception as e:
        logger.error(f"验证配置失败: {e}")
        raise HTTPException(status_code=500, detail=f"验证配置失败: {str(e)}")

@router.get("/config/current")
async def get_current_config(deps: CommonDeps = Depends(get_common_deps)):
    """获取当前完整配置"""
    try:
        # 获取各类配置
        ai_config = config_manager.get_ai_config()
        system_config = config_manager.get_system_config()
        data_sources_config = config_manager.get_data_sources_config()
        
        return {
            "success": True,
            "config": {
                "ai": ai_config,
                "system": system_config,
                "data_sources": data_sources_config
            },
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"获取当前配置失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取当前配置失败: {str(e)}")

@router.get("/config/history")
async def get_config_history(limit: int = 10, deps: CommonDeps = Depends(get_common_deps)):
    """获取配置变更历史"""
    try:
        # 从事件总线获取配置变更历史
        history = event_bus.get_event_history("config_changed", limit)
        
        return {
            "success": True,
            "history": history,
            "total": len(history)
        }
        
    except Exception as e:
        logger.error(f"获取配置历史失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取配置历史失败: {str(e)}")

@router.post("/config/validate-changes")
async def validate_config_changes(
    request: ConfigUpdateRequest, 
    deps: CommonDeps = Depends(get_common_deps)
):
    """验证配置变更（不实际应用）"""
    try:
        validation_results = []
        
        if request.ai:
            ai_config = request.ai
            validation_result = validate_ai_config(ai_config)
            validation_results.append({
                "config_type": "ai",
                "valid": validation_result["valid"],
                "errors": validation_result["errors"],
                "warnings": validation_result["warnings"]
            })
        
        if request.database:
            # 验证数据库配置
            try:
                db_config = request.database
                new_database_url = f"postgresql://{db_config.username}:{db_config.password}@{db_config.host}:{db_config.port}/{db_config.database}"
                validation_results.append({
                    "config_type": "database",
                    "valid": True,
                    "errors": [],
                    "warnings": [],
                    "parsed_url": new_database_url
                })
            except Exception as e:
                validation_results.append({
                    "config_type": "database",
                    "valid": False,
                    "errors": [str(e)],
                    "warnings": []
                })
        
        overall_valid = all(result["valid"] for result in validation_results)
        
        return {
            "success": True,
            "overall_valid": overall_valid,
            "validation_results": validation_results
        }
        
    except Exception as e:
        logger.error(f"验证配置变更失败: {e}")
        raise HTTPException(status_code=500, detail=f"验证配置变更失败: {str(e)}")

# 配置变更事件监听器
def config_change_listener(event_info: Dict[str, Any]):
    """配置变更事件监听器"""
    try:
        message = json.dumps({
            "type": "config_changed",
            "event": event_info
        })
        asyncio.create_task(manager.broadcast(message))
        logger.info("配置变更事件已广播到WebSocket客户端")
    except Exception as e:
        logger.error(f"广播配置变更事件失败: {e}")

# 订阅配置变更事件
event_bus.subscribe("config_changed", config_change_listener)
event_bus.subscribe("config_batch_changed", config_change_listener)
event_bus.subscribe("config_reloaded", config_change_listener)

@router.websocket("/ws/config")
async def config_websocket(websocket: WebSocket):
    """配置变更WebSocket连接"""
    await manager.connect(websocket)
    
    try:
        # 发送连接成功消息
        await manager.send_personal_message(
            json.dumps({
                "type": "connected",
                "message": "配置变更监听已启动",
                "timestamp": datetime.now().isoformat()
            }),
            websocket
        )
        
        # 保持连接活跃
        while True:
            try:
                # 等待客户端消息（心跳）
                data = await websocket.receive_text()
                message = json.loads(data)
                
                if message.get("type") == "ping":
                    await manager.send_personal_message(
                        json.dumps({"type": "pong"}),
                        websocket
                    )
                elif message.get("type") == "get_current_config":
                    # 发送当前配置
                    current_config = {
                        "ai": config_manager.get_ai_config(),
                        "system": config_manager.get_system_config(),
                        "data_sources": config_manager.get_data_sources_config()
                    }
                    await manager.send_personal_message(
                        json.dumps({
                            "type": "current_config",
                            "config": current_config
                        }),
                        websocket
                    )
                
            except WebSocketDisconnect:
                break
            except Exception as e:
                logger.error(f"WebSocket消息处理失败: {e}")
                break
    
    except WebSocketDisconnect:
        pass
    except Exception as e:
        logger.error(f"WebSocket连接异常: {e}")
    finally:
        manager.disconnect(websocket)
