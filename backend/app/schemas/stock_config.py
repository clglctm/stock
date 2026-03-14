"""
股票数据源配置数据模型
定义股票数据源配置的Pydantic模型
"""

from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field
from datetime import datetime

# from app.services.stock_data_sources.config_manager import (
#     SimplifiedDataSourceConfig, AkShareConfig, AlphaVantageConfig
# )

class ApiResponse(BaseModel):
    """API响应基础模型"""
    success: bool = Field(description="请求是否成功")
    message: str = Field(description="响应消息")
    data: Optional[Any] = Field(default=None, description="响应数据")

class StockDataSourceConfigResponse(ApiResponse):
    """股票数据源配置响应模型"""
    data: SimplifiedDataSourceConfig = Field(description="股票数据源配置")

class StockDataSourceConfigUpdateRequest(BaseModel):
    """股票数据源配置更新请求模型"""
    data: SimplifiedDataSourceConfig = Field(description="股票数据源配置")

class DataSourceTestRequest(BaseModel):
    """数据源测试请求模型"""
    symbol: Optional[str] = Field(default="AAPL", description="测试股票代码")
    timeout: Optional[int] = Field(default=30, description="测试超时时间")

class DataSourceTestResponse(ApiResponse):
    """数据源测试响应模型"""
    data: Optional[Dict[str, Any]] = Field(default=None, description="测试结果数据")

class DataSourceMonitorResponse(ApiResponse):
    """数据源监控响应模型"""
    data: Optional[Dict[str, Any]] = Field(default=None, description="监控数据")

class DataSourceStatus(BaseModel):
    """数据源状态模型"""
    name: str = Field(description="数据源名称")
    type: str = Field(description="数据源类型")
    status: str = Field(description="数据源状态")
    response_time: float = Field(description="响应时间")
    success_rate: float = Field(description="成功率")
    error_count: int = Field(description="错误次数")
    success_count: int = Field(description="成功次数")
    last_check: Optional[str] = Field(default=None, description="最后检查时间")
    last_error: Optional[str] = Field(default=None, description="最后错误信息")
    rate_limit_info: Dict[str, Any] = Field(description="速率限制信息")

class DataSourceHealthStatus(BaseModel):
    """数据源健康状态模型"""
    healthy: bool = Field(description="是否健康")
    status: Optional[DataSourceStatus] = Field(default=None, description="状态信息")
    error: Optional[str] = Field(default=None, description="错误信息")

class DataSourcePerformanceMetrics(BaseModel):
    """数据源性能指标模型"""
    source_name: str = Field(description="数据源名称")
    avg_response_time: float = Field(description="平均响应时间")
    success_rate: float = Field(description="成功率")
    total_requests: int = Field(description="总请求数")
    error_requests: int = Field(description="错误请求数")
    cache_hit_rate: float = Field(description="缓存命中率")
    rate_limit_remaining: int = Field(description="剩余请求数")
    last_updated: datetime = Field(description="最后更新时间")

class DataSourceConfigSummary(BaseModel):
    """数据源配置摘要模型"""
    total_sources: int = Field(description="总数据源数")
    enabled_sources: int = Field(description="启用的数据源数")
    healthy_sources: int = Field(description="健康的数据源数")
    default_source: str = Field(description="默认数据源")
    fallback_enabled: bool = Field(description="是否启用降级策略")
    cache_enabled: bool = Field(description="是否启用缓存")

class DataSourceRecommendation(BaseModel):
    """数据源推荐模型"""
    source_name: str = Field(description="推荐的数据源")
    reason: str = Field(description="推荐原因")
    confidence: float = Field(description="推荐置信度")
    performance_score: float = Field(description="性能评分")

class DataSourceUsageStats(BaseModel):
    """数据源使用统计模型"""
    source_name: str = Field(description="数据源名称")
    requests_today: int = Field(description="今日请求数")
    requests_this_hour: int = Field(description="本小时请求数")
    avg_response_time: float = Field(description="平均响应时间")
    success_rate: float = Field(description="成功率")
    last_request_time: Optional[datetime] = Field(default=None, description="最后请求时间")

class DataSourceAlert(BaseModel):
    """数据源告警模型"""
    source_name: str = Field(description="数据源名称")
    alert_type: str = Field(description="告警类型")
    severity: str = Field(description="严重程度")
    message: str = Field(description="告警消息")
    timestamp: datetime = Field(description="告警时间")
    resolved: bool = Field(default=False, description="是否已解决")

class DataSourceConfigValidation(BaseModel):
    """数据源配置验证模型"""
    valid: bool = Field(description="配置是否有效")
    errors: List[str] = Field(default=[], description="错误列表")
    warnings: List[str] = Field(default=[], description="警告列表")
    suggestions: List[str] = Field(default=[], description="建议列表")

class DataSourceTestResult(BaseModel):
    """数据源测试结果模型"""
    source_name: str = Field(description="数据源名称")
    test_type: str = Field(description="测试类型")
    success: bool = Field(description="测试是否成功")
    response_time: float = Field(description="响应时间")
    error_message: Optional[str] = Field(default=None, description="错误消息")
    test_data: Optional[Dict[str, Any]] = Field(default=None, description="测试数据")
    timestamp: datetime = Field(description="测试时间")

class DataSourceConfigTemplate(BaseModel):
    """数据源配置模板模型"""
    name: str = Field(description="模板名称")
    description: str = Field(description="模板描述")
    config: SimplifiedDataSourceConfig = Field(description="配置数据")
    use_case: str = Field(description="使用场景")
    performance_rating: float = Field(description="性能评级")

class DataSourceMigrationPlan(BaseModel):
    """数据源迁移计划模型"""
    from_source: str = Field(description="源数据源")
    to_source: str = Field(description="目标数据源")
    migration_steps: List[str] = Field(description="迁移步骤")
    estimated_time: int = Field(description="预计时间（分钟）")
    risk_level: str = Field(description="风险等级")
    rollback_plan: List[str] = Field(description="回滚计划")

class DataSourceBackupConfig(BaseModel):
    """数据源备份配置模型"""
    enabled: bool = Field(default=False, description="是否启用备份")
    backup_interval: int = Field(default=3600, description="备份间隔（秒）")
    max_backups: int = Field(default=10, description="最大备份数")
    backup_location: str = Field(description="备份位置")
    compression: bool = Field(default=True, description="是否压缩")

class DataSourceConfigHistory(BaseModel):
    """数据源配置历史模型"""
    version: int = Field(description="版本号")
    config: SimplifiedDataSourceConfig = Field(description="配置数据")
    change_description: str = Field(description="变更描述")
    changed_by: str = Field(description="变更人")
    changed_at: datetime = Field(description="变更时间")
    rollback_available: bool = Field(default=True, description="是否可回滚")

class DataSourceConfigAudit(BaseModel):
    """数据源配置审计模型"""
    action: str = Field(description="操作类型")
    source_name: str = Field(description="数据源名称")
    old_config: Optional[Dict[str, Any]] = Field(default=None, description="旧配置")
    new_config: Optional[Dict[str, Any]] = Field(default=None, description="新配置")
    user: str = Field(description="操作用户")
    timestamp: datetime = Field(description="操作时间")
    ip_address: Optional[str] = Field(default=None, description="IP地址")
    user_agent: Optional[str] = Field(default=None, description="用户代理")

class DataSourceConfigExport(BaseModel):
    """数据源配置导出模型"""
    export_version: str = Field(description="导出版本")
    export_time: datetime = Field(description="导出时间")
    config: SimplifiedDataSourceConfig = Field(description="配置数据")
    metadata: Dict[str, Any] = Field(description="元数据")
    checksum: str = Field(description="校验和")

class DataSourceConfigImport(BaseModel):
    """数据源配置导入模型"""
    import_data: DataSourceConfigExport = Field(description="导入数据")
    validate_only: bool = Field(default=False, description="仅验证")
    backup_current: bool = Field(default=True, description="备份当前配置")
    merge_strategy: str = Field(default="replace", description="合并策略")

class DataSourceConfigDiff(BaseModel):
    """数据源配置差异模型"""
    field_path: str = Field(description="字段路径")
    old_value: Any = Field(description="旧值")
    new_value: Any = Field(description="新值")
    change_type: str = Field(description="变更类型")
    impact_level: str = Field(description="影响级别")

class DataSourceConfigValidationResult(BaseModel):
    """数据源配置验证结果模型"""
    valid: bool = Field(description="是否有效")
    errors: List[str] = Field(default=[], description="错误列表")
    warnings: List[str] = Field(default=[], description="警告列表")
    suggestions: List[str] = Field(default=[], description="建议列表")
    diff: List[DataSourceConfigDiff] = Field(default=[], description="差异列表")
    validation_time: datetime = Field(description="验证时间")
