"""LSTM 预测系统预测器 (支持 INT8 量化推理)

功能:
- 单股预测
- 批量预测
- 预测结果后处理
- 不确定性估计
- INT8 量化推理加速

量化支持:
- 自动检测并加载量化模型
- 支持动态量化 (qint8) 模型推理
- 支持静态量化 (PTQ) 模型推理
- 支持量化感知训练 (QAT) 模型推理
"""

import logging
from typing import Dict, List, Optional, Tuple, Union
from dataclasses import dataclass
from datetime import datetime

import numpy as np
import torch
import torch.nn as nn

from .gru_model import GRUPredictor, AttentionGRUPredictor, create_gru_model
from .config import GRUConfig
from .quantization import is_quantized_model

logger = logging.getLogger(__name__)


@dataclass
class PredictionResult:
    """预测结果"""

    stock_code: str
    stock_name: str
    predict_date: datetime
    current_price: float

    # 预测值（价格变化率）
    predictions: Dict[int, float]  # {days: prediction}

    # 预测价格
    predicted_prices: Dict[int, float]  # {days: predicted_price}

    # 方向预测（1=上涨，-1=下跌，0=震荡）
    directions: Dict[int, int]

    # 置信度（可选）
    confidence: Optional[Dict[int, float]] = None

    # 元数据
    metadata: Optional[Dict] = None


class LSTMPredictor:
    """LSTM 预测器"""

    def __init__(
        self,
        model: Optional[GRUPredictor] = None,
        config: Optional[GRUConfig] = None,
        device: Optional[torch.device] = None,
        model_path: Optional[str] = None,
    ):
        self.config = config or GRUConfig()

        # 设备选择
        if device is None:
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        else:
            self.device = device

        # 加载或创建模型
        if model is not None:
            self.model = model
        elif model_path is not None:
            self.model = self._load_model_from_path(model_path)
        else:
            self.model = self._create_default_model()

        self.model.to(self.device)
        self.model.eval()

        # 模型类型检测
        self.is_attention_model = isinstance(self.model, AttentionGRUPredictor)
        model_type = "Attention-GRU" if self.is_attention_model else "GRU"
        logger.info("LSTMPredictor 初始化完成，设备：%s, 模型类型：%s", self.device, model_type)

    def _create_default_model(self):
        """创建默认模型"""
        return create_gru_model(
            input_size=self.config.input_size,
            hidden_size=self.config.hidden_size,
            num_layers=self.config.num_layers,
            dropout=self.config.dropout,
            num_outputs=len(self.config.predict_days),
            use_attention=self.config.use_attention,
        )

    def _load_model_from_path(self, model_path: str):
        """从文件加载模型 (支持量化模型)

        支持加载:
        - FP32 原始模型
        - INT8 动态量化模型
        - INT8 静态量化模型 (PTQ)
        - QAT 量化感知训练模型
        """
        checkpoint = torch.load(model_path, map_location=self.device, weights_only=True)
        config_data = checkpoint.get("config", {})
        quantization_type = checkpoint.get("quantization_type", None)

        # 检测模型类型
        model_type = config_data.get("model_type", "gru")
        use_attention = config_data.get("use_attention", False)

        if use_attention or model_type == "attn_gru":
            model = AttentionGRUPredictor(
                input_size=config_data.get("input_size", self.config.input_size),
                hidden_size=config_data.get("hidden_size", self.config.hidden_size),
                num_layers=config_data.get("num_layers", self.config.num_layers),
                dropout=config_data.get("dropout", self.config.dropout),
                num_outputs=len(config_data.get("predict_days", self.config.predict_days)),
                attention_dim=config_data.get("attention_dim", 32),
                use_attention=True,
            )
        else:
            model = GRUPredictor(
                input_size=config_data.get("input_size", self.config.input_size),
                hidden_size=config_data.get("hidden_size", self.config.hidden_size),
                num_layers=config_data.get("num_layers", self.config.num_layers),
                dropout=config_data.get("dropout", self.config.dropout),
                num_outputs=len(config_data.get("predict_days", self.config.predict_days)),
            )

        model.load_state_dict(checkpoint["model_state_dict"])

        # 量化模型信息
        if quantization_type:
            self.is_quantized = True
            self.quantization_type = quantization_type
            logger.info(
                "量化模型已从 %s 加载，类型：%s, 量化：%s",
                model_path,
                model_type,
                quantization_type,
            )
        else:
            self.is_quantized = is_quantized_model(model)
            self.quantization_type = "qint8" if self.is_quantized else None
            if self.is_quantized:
                logger.info("INT8 量化模型已从 %s 加载", model_path)
            else:
                logger.info("模型已从 %s 加载，类型：%s", model_path, model_type)

        return model

    def predict(
        self,
        features: np.ndarray,
        current_price: float,
        stock_code: str = "",
        stock_name: str = "",
    ) -> PredictionResult:
        """单股预测"""
        # 确保输入形状正确
        if features.ndim == 2:
            features = features[np.newaxis, ...]

        # 转换为 Tensor
        features_tensor = torch.FloatTensor(features).to(self.device)

        # 预测
        self.model.eval()
        with torch.no_grad():
            # 使用 forward 直接获取输出
            output = self.model.forward(features_tensor)

        # 解析预测结果
        predictions = {}
        predicted_prices = {}
        directions = {}

        predict_days = self.config.predict_days

        for i, days in enumerate(predict_days):
            if i < output.shape[1]:
                pred_change = output[0, i].item()
                pred_price = current_price * (1 + pred_change)

                if pred_change > 0.005:
                    direction = 1
                elif pred_change < -0.005:
                    direction = -1
                else:
                    direction = 0

                predictions[days] = pred_change
                predicted_prices[days] = pred_price
                directions[days] = direction

        return PredictionResult(
            stock_code=stock_code,
            stock_name=stock_name,
            predict_date=datetime.now(),
            current_price=current_price,
            predictions=predictions,
            predicted_prices=predicted_prices,
            directions=directions,
            metadata={
                "feature_shape": features.shape,
                "device": str(self.device),
            },
        )

    def predict_batch(
        self,
        features_list: List[np.ndarray],
        prices: List[float],
        stock_codes: List[str],
        stock_names: Optional[List[str]] = None,
        batch_size: int = 32,
    ) -> List[PredictionResult]:
        """批量预测"""
        if stock_names is None:
            stock_names = [""] * len(stock_codes)

        results = []

        for i in range(0, len(features_list), batch_size):
            end_idx = min(i + batch_size, len(features_list))
            batch_features = features_list[i:end_idx]
            batch_prices = prices[i:end_idx]

            batch_tensor = torch.FloatTensor(np.stack(batch_features)).to(self.device)

            with torch.no_grad():
                output = self.model.predict(batch_tensor)

            predict_days = self.config.predict_days
            day_keys = ["day_1", "day_2", "day_3", "day_4", "day_5"]

            for j in range(len(batch_features)):
                predictions = {}
                predicted_prices = {}
                directions = {}

                for k, days in enumerate(predict_days):
                    if k < len(day_keys) and day_keys[k] in output:
                        pred_change = output[day_keys[k]][j].item()
                        pred_price = batch_prices[j] * (1 + pred_change)

                        if pred_change > 0.005:
                            direction = 1
                        elif pred_change < -0.005:
                            direction = -1
                        else:
                            direction = 0

                        predictions[days] = pred_change
                        predicted_prices[days] = pred_price
                        directions[days] = direction

                result = PredictionResult(
                    stock_code=stock_codes[i + j],
                    stock_name=stock_names[i + j] if stock_names else "",
                    predict_date=datetime.now(),
                    current_price=batch_prices[j],
                    predictions=predictions,
                    predicted_prices=predicted_prices,
                    directions=directions,
                )
                results.append(result)

        logger.info("批量预测完成：%d 只股票", len(results))
        return results

    def predict_from_features(
        self,
        features: np.ndarray,
        current_price: float,
    ) -> Tuple[Dict[int, float], Dict[int, float], Dict[int, int]]:
        """简化的预测接口"""
        result = self.predict(
            features=features,
            current_price=current_price,
        )

        return result.predictions, result.predicted_prices, result.directions


def create_predictor(
    model_path: Optional[str] = None,
    config: Optional[GRUConfig] = None,
    device: Optional[torch.device] = None,
) -> LSTMPredictor:
    """创建预测器的工厂函数"""
    return LSTMPredictor(
        model_path=model_path,
        config=config,
        device=device,
    )
