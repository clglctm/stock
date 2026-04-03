"""
模型存储管理器
支持模型量化功能（阶段三-B）
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Dict, Any, Optional, Tuple

import torch
import torch.quantization as quantization
from sklearn.neighbors import KNeighborsRegressor

from app.services.lstm_knn.knn_adapter import KNNAdapter
from app.services.lstm_knn.model import StockLSTM

logger = logging.getLogger(__name__)


class LstmKnnModelManager:
    """负责保存与加载LSTM-KNN模型文件"""

    def __init__(self, base_path: str = "backend/models/lstm_knn"):
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)

    def _ensure_dir(self, stock_code: str, period: str, version: str) -> Path:
        target = self.base_path / stock_code / period / version
        target.mkdir(parents=True, exist_ok=True)
        return target

    def save_model(
        self,
        stock_code: str,
        period: str,
        version: str,
        lstm_state: Dict[str, Any],
        knn_model: KNeighborsRegressor,
        metadata: Dict[str, Any],
    ) -> str:
        model_dir = self._ensure_dir(stock_code, period, version)
        lstm_path = model_dir / "lstm.pt"
        knn_path = model_dir / "knn.pkl"
        meta_path = model_dir / "metadata.json"

        torch.save(lstm_state, lstm_path)
        KNNAdapter.save(knn_model, knn_path)
        with open(meta_path, "w", encoding="utf-8") as fp:
            json.dump(metadata, fp, ensure_ascii=False, indent=2, default=str)

        logger.info("保存LSTM-KNN模型: %s", model_dir)
        return str(model_dir)

    def load_model(
        self, stock_code: str, period: str, version: str
    ) -> Dict[str, Any]:
        model_dir = self.base_path / stock_code / period / version
        if not model_dir.exists():
            raise FileNotFoundError(f"模型目录不存在: {model_dir}")

        lstm_state = torch.load(model_dir / "lstm.pt", map_location="cpu")
        knn_model = KNNAdapter.load(model_dir / "knn.pkl")
        metadata_path = model_dir / "metadata.json"
        metadata = {}
        if metadata_path.exists():
            with open(metadata_path, "r", encoding="utf-8") as fp:
                metadata = json.load(fp)

        return {
            "lstm_state": lstm_state,
            "knn_model": knn_model,
            "metadata": metadata,
        }

