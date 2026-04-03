"""
LSTM-KNN 训练 API
包含模型量化功能（阶段三-B）
"""

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.lstm_knn_schema import (
    TrainingConfigRequest,
    TrainingConfigResponse,
    TrainingRequest,
    TrainingResponse,
    TrainingStatusResponse,
)
from app.services.lstm_knn import LstmKnnService

logger = logging.getLogger(__name__)

router = APIRouter()


def get_service(db: Session = Depends(get_db)) -> LstmKnnService:
    return LstmKnnService(db=db)


@router.post("/training/config", response_model=TrainingConfigResponse)
async def create_or_update_config(
    request: TrainingConfigRequest,
    service: LstmKnnService = Depends(get_service),
):
    try:
        return await service.create_training_config(request)
    except Exception as exc:  # pragma: no cover - FastAPI handles response
        logger.error("创建训练配置失败：%s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/training/start", response_model=TrainingResponse)
async def start_training(
    request: TrainingRequest,
    service: LstmKnnService = Depends(get_service),
    client_id: Optional[str] = Query(None, description="WebSocket 客户端 ID"),
):
    try:
        request.client_id = client_id
        return await service.train_model(request)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:  # pragma: no cover
        logger.error("启动训练失败：%s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/training/status/{model_version_id}", response_model=TrainingStatusResponse)
async def get_training_status(
    model_version_id: int,
    service: LstmKnnService = Depends(get_service),
):
    try:
        return await service.get_training_status(model_version_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:  # pragma: no cover
        logger.error("查询训练状态失败：%s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))


# ============================================================================
# 阶段三-B：模型量化 API
# ============================================================================

@router.post("/model/quantize")
async def quantize_model(
    stock_code: str,
    period: str = "daily",
    version: str = "",
    output_version: Optional[str] = None,
    quantization_type: str = "dynamic",
    service: LstmKnnService = Depends(get_service),
):
    """
    对 LSTM-KNN 模型进行量化（INT8）

    ### 参数
    - **stock_code**: 股票代码
    - **period**: 周期 (daily/weekly/monthly)
    - **version**: 原始模型版本
    - **output_version**: 量化模型版本（可选，默认为原版本 + "_qint8"）
    - **quantization_type**: 量化类型 ("dynamic" | "static" | "qat")
        - `dynamic`: 动态量化（推荐，适用于 LSTM）
        - `static`: 静态量化（需要校准数据集）
        - `qat`: 量化感知训练（需在训练过程中执行）

    ### 返回
    - **success**: 是否成功
    - **message**: 消息
    - **quantized_model_path**: 量化模型路径
    - **compression_ratio**: 压缩率（%）
    - **original_size_kb**: 原始模型大小（KB）
    - **quantized_size_kb**: 量化后模型大小（KB）
    """
    try:
        from app.services.lstm_knn.model_manager import LstmKnnModelManager
        model_manager = LstmKnnModelManager()

        # 执行量化
        quantized_path, compression_ratio = model_manager.quantize_model(
            stock_code=stock_code,
            period=period,
            version=version,
            output_version=output_version,
            quantization_type=quantization_type,
        )

        # 获取文件大小
        original_sizes = model_manager.get_model_size(stock_code, period, version)
        quantized_sizes = model_manager.get_model_size(
            stock_code, period, output_version or f"{version}_qint8"
        )

        return {
            "success": True,
            "message": f"模型量化成功，压缩率：{compression_ratio:.1f}%",
            "quantized_model_path": quantized_path,
            "compression_ratio": compression_ratio,
            "original_size_kb": original_sizes["total"],
            "quantized_size_kb": quantized_sizes["total"],
        }

    except FileNotFoundError as exc:
        logger.warning(f"模型量化失败 - 模型不存在：{exc}")
        raise HTTPException(status_code=404, detail=f"模型不存在：{exc}")
    except ValueError as exc:
        logger.warning(f"模型量化失败 - 参数错误：{exc}")
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        logger.error(f"模型量化失败：{exc}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"模型量化失败：{exc}")


@router.get("/model/size/{stock_code}/{period}/{version}")
async def get_model_size_api(
    stock_code: str,
    period: str,
    version: str,
    service: LstmKnnService = Depends(get_service),
):
    """
    获取模型文件大小

    ### 返回
    - **lstm**: LSTM 模型大小（KB）
    - **knn**: KNN 模型大小（KB）
    - **metadata**: 元数据大小（KB）
    - **total**: 总大小（KB）
    """
    try:
        from app.services.lstm_knn.model_manager import LstmKnnModelManager
        model_manager = LstmKnnModelManager()
        sizes = model_manager.get_model_size(stock_code, period, version)
        return {"success": True, **sizes}

    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=f"模型不存在：{exc}")
    except Exception as exc:
        logger.error(f"获取模型大小失败：{exc}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))
