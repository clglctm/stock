"""
DQN系统Pydantic Schema
=====================
定义DQN交易策略系统的数据验证和序列化模型
"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict, Any
from datetime import date, datetime


class TrainingRequest(BaseModel):
    """训练请求"""
    stock_code: str = Field(..., description="股票代码", min_length=6, max_length=10)
    config_id: int = Field(..., description="训练配置ID")
    total_timesteps: int = Field(default=100000, description="总训练步数", ge=1000, le=1000000)
    
    @field_validator('stock_code')
    @classmethod
    def validate_stock_code(cls, v: str) -> str:
        """验证股票代码格式"""
        if not v:
            raise ValueError('股票代码不能为空')
        code = v.strip().upper()
        if len(code) not in (6, 8) or not code.isalnum():
            raise ValueError('股票代码需为6位或8位字母数字组合')
        return code


class TrainingRequestWithAutoConfig(BaseModel):
    """自动创建配置的训练请求"""
    stock_code: str = Field(..., description="股票代码", min_length=6, max_length=10)
    stock_name: str = Field(..., description="股票名称，用于模型命名")
    total_timesteps: int = Field(default=100000, description="总训练步数", ge=1000, le=1000000)
    max_steps: int = Field(default=252, description="最大步数（每个Episode的最大步数）", ge=1, le=1000)
    required_days: int = Field(default=200, description="数据要求天数", ge=60, le=1000)
    
    @field_validator('stock_code')
    @classmethod
    def validate_stock_code(cls, v: str) -> str:
        """验证股票代码格式"""
        if not v:
            raise ValueError('股票代码不能为空')
        code = v.strip().upper()
        if len(code) not in (6, 8) or not code.isalnum():
            raise ValueError('股票代码需为6位或8位字母数字组合')
        return code


class TrainingResponse(BaseModel):
    """训练响应"""
    success: bool = Field(..., description="是否成功")
    model_version_id: int = Field(..., description="模型版本ID")
    version: str = Field(..., description="模型版本号")
    model_path: Optional[str] = Field(None, description="模型文件路径（训练完成后才有）")
    training_time: Optional[int] = Field(None, description="训练时间（秒）（训练完成后才有）")
    training_episodes: Optional[int] = Field(None, description="训练轮数（训练完成后才有）")
    metrics: Dict[str, Any] = Field(default={}, description="训练指标")
    status: Optional[str] = Field(None, description="训练状态：training/completed/failed")
    message: Optional[str] = Field(None, description="状态消息")


class TrainingStatusResponse(BaseModel):
    """训练状态响应"""
    id: int = Field(..., description="训练ID")
    stock_code: str = Field(..., description="股票代码")
    version: str = Field(..., description="模型版本")
    status: str = Field(..., description="状态：training/completed/failed")
    training_episodes: Optional[int] = Field(None, description="训练轮数")
    training_time: Optional[int] = Field(None, description="训练时间（秒）")
    total_return: Optional[float] = Field(None, description="总收益率")
    sharpe_ratio: Optional[float] = Field(None, description="夏普比率")
    max_drawdown: Optional[float] = Field(None, description="最大回撤")
    created_at: Optional[str] = Field(None, description="创建时间")
    updated_at: Optional[str] = Field(None, description="更新时间")


class TrainingConfigRequest(BaseModel):
    """训练配置请求"""
    stock_code: str = Field(..., description="股票代码")
    config_name: str = Field(..., description="配置名称")
    state_features: Optional[Dict[str, Any]] = Field(default=None, description="状态特征配置")
    reward_config: Optional[Dict[str, Any]] = Field(default=None, description="奖励函数配置")
    hyperparameters: Optional[Dict[str, Any]] = Field(default=None, description="超参数配置")


class TrainingConfigResponse(BaseModel):
    """训练配置响应"""
    config_id: int = Field(..., description="配置ID")
    stock_code: str = Field(..., description="股票代码")
    config_name: str = Field(..., description="配置名称")


class PredictionRequest(BaseModel):
    """预测请求"""
    stock_code: str = Field(..., description="股票代码", min_length=6, max_length=10)
    model_version: Optional[str] = Field(None, description="模型版本，None表示使用最新版本")
    
    @field_validator('stock_code')
    @classmethod
    def validate_stock_code(cls, v: str) -> str:
        """验证股票代码格式"""
        if not v:
            raise ValueError('股票代码不能为空')
        code = v.strip().upper()
        if len(code) not in (6, 8) or not code.isalnum():
            raise ValueError('股票代码需为6位或8位字母数字组合')
        return code


class PredictionResponse(BaseModel):
    """预测响应"""
    success: bool = Field(..., description="是否成功")
    stock_code: str = Field(..., description="股票代码")
    action: int = Field(..., description="动作：0=卖出, 1=持有, 2=买入")
    action_name: str = Field(..., description="动作名称")
    q_values: Dict[str, float] = Field(..., description="各动作的Q值")
    confidence: float = Field(..., description="置信度")
    state_features: Dict[str, Any] = Field(default={}, description="状态特征")


class PredictionHistoryItem(BaseModel):
    """预测历史项"""
    id: int = Field(..., description="记录ID")
    stock_code: str = Field(..., description="股票代码")
    trade_date: str = Field(..., description="交易日期")
    action: int = Field(..., description="动作")
    action_name: str = Field(..., description="动作名称")
    q_values: Dict[str, float] = Field(..., description="Q值")
    confidence: float = Field(..., description="置信度")
    created_at: str = Field(..., description="创建时间")


class PredictionHistoryResponse(BaseModel):
    """预测历史响应"""
    success: bool = Field(..., description="是否成功")
    stock_code: str = Field(..., description="股票代码")
    signals: List[PredictionHistoryItem] = Field(default=[], description="信号列表")
    total: int = Field(..., description="总记录数")


class BacktestRequest(BaseModel):
    """回测请求"""
    stock_code: str = Field(..., description="股票代码")
    model_version: str = Field(..., description="模型版本")
    start_date: str = Field(..., description="开始日期 YYYY-MM-DD")
    end_date: str = Field(..., description="结束日期 YYYY-MM-DD")
    
    @field_validator('start_date', 'end_date')
    @classmethod
    def validate_date(cls, v: str) -> str:
        """验证日期格式"""
        try:
            datetime.strptime(v, '%Y-%m-%d')
        except ValueError:
            raise ValueError('日期格式应为 YYYY-MM-DD')
        return v


class BacktestMetrics(BaseModel):
    """回测指标"""
    total_return: float = Field(..., description="总收益率")
    sharpe_ratio: float = Field(..., description="夏普比率")
    max_drawdown: float = Field(..., description="最大回撤")
    final_balance: float = Field(..., description="最终资金")
    max_balance: float = Field(..., description="最大资金")
    min_balance: float = Field(..., description="最小资金")
    total_steps: int = Field(..., description="总步数")
    buy_count: int = Field(..., description="买入次数")
    sell_count: int = Field(..., description="卖出次数")
    hold_count: int = Field(..., description="持有次数")
    total_trades: int = Field(..., description="总交易次数")
    avg_reward: float = Field(..., description="平均奖励")
    total_reward: float = Field(..., description="总奖励")


class BacktestHistoryItem(BaseModel):
    """回测历史项"""
    step: int = Field(..., description="步数")
    action: int = Field(..., description="动作")
    reward: float = Field(..., description="奖励")
    cash: float = Field(..., description="现金")
    shares_held: int = Field(..., description="持股数")
    total_asset: float = Field(..., description="总资产")
    date: Optional[str] = Field(None, description="日期")
    return_pct: float = Field(..., description="收益率")


class BacktestResponse(BaseModel):
    """回测响应"""
    success: bool = Field(..., description="是否成功")
    stock_code: str = Field(..., description="股票代码")
    start_date: str = Field(..., description="开始日期")
    end_date: str = Field(..., description="结束日期")
    initial_balance: float = Field(..., description="初始资金")
    final_balance: float = Field(..., description="最终资金")
    metrics: BacktestMetrics = Field(..., description="评估指标")
    history: List[BacktestHistoryItem] = Field(default=[], description="历史记录")


class ModelVersionItem(BaseModel):
    """模型版本项"""
    id: int = Field(..., description="版本ID")
    version: str = Field(..., description="版本号")
    status: str = Field(..., description="状态")
    training_episodes: Optional[int] = Field(None, description="训练轮数")
    total_return: Optional[float] = Field(None, description="总收益率")
    sharpe_ratio: Optional[float] = Field(None, description="夏普比率")
    max_drawdown: Optional[float] = Field(None, description="最大回撤")
    created_at: Optional[str] = Field(None, description="创建时间")


class ModelListResponse(BaseModel):
    """模型列表响应"""
    success: bool = Field(..., description="是否成功")
    stock_code: str = Field(..., description="股票代码")
    models: List[ModelVersionItem] = Field(default=[], description="模型列表")


class CleanupResponse(BaseModel):
    """清理响应"""
    success: bool = Field(..., description="是否成功")
    stock_code: str = Field(..., description="股票代码")
    deleted_models: int = Field(default=0, description="删除的模型数量")
    deleted_signals: int = Field(default=0, description="删除的信号数量")
    deleted_configs: int = Field(default=0, description="删除的配置数量")
    message: Optional[str] = Field(None, description="可选消息")

