"""
统计分析API模块
==================

提供knn_analysis表的REST API接口

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-10-27
"""

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from sqlalchemy.orm import Session
from typing import List, Dict
import csv
import io
import logging
from app.core.database import get_db

logger = logging.getLogger(__name__)
from app.schemas.knn_analysis import KNNAnalysisCreate, KNNAnalysisResponse
from app.schemas.batch_statistics import BatchStatisticsData, BatchStatisticsResponse, BatchStatisticsUploadResponse
from app.services.statistical_analysis_service import (
    get_all_analyses,
    create_analysis,
    calculate_statistics,
    search_stocks_from_database
)
from app.services.batch_statistics_service import batch_statistics_service

router = APIRouter()


@router.get("/list", response_model=List[KNNAnalysisResponse])
async def get_analysis_list(db: Session = Depends(get_db)):
    """获取所有分析记录列表"""
    try:
        analyses = get_all_analyses(db)
        return analyses
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取分析列表失败: {str(e)}")


@router.post("/add", response_model=KNNAnalysisResponse)
async def add_analysis(
    analysis_data: KNNAnalysisCreate,
    db: Session = Depends(get_db)
):
    """添加新的分析记录"""
    try:
        logger.debug(f"收到请求数据: {analysis_data}")
        logger.debug(f"confidence值: {analysis_data.confidence}, 类型: {type(analysis_data.confidence)}")
        new_analysis = create_analysis(db, analysis_data)
        logger.debug(f"保存后的数据: id={new_analysis.id}, confidence={new_analysis.confidence}, confidence类型: {type(new_analysis.confidence)}")
        
        # 手动序列化以确保包含所有字段
        result_dict = {
            'id': new_analysis.id,
            'stock_code': new_analysis.stock_code,
            'stock_name': new_analysis.stock_name,
            'direction': new_analysis.direction,
            'percent_20': new_analysis.percent_20,
            'percent_40': new_analysis.percent_40,
            'percent_60': new_analysis.percent_60,
            'percent_80': new_analysis.percent_80,
            'percent_100': new_analysis.percent_100,
            'confidence': float(new_analysis.confidence) if new_analysis.confidence is not None else 0.0,
            'created_at': new_analysis.created_at,
            'updated_at': new_analysis.updated_at
        }
        logger.debug(f"返回的字典: confidence={result_dict.get('confidence')}")
        return result_dict
    except Exception as e:
        logger.error(f"添加分析记录失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"添加分析记录失败: {str(e)}")


@router.get("/statistics")
async def get_statistics(db: Session = Depends(get_db)):
    """获取统计数据用于图表展示"""
    try:
        stats = calculate_statistics(db)
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取统计数据失败: {str(e)}")


@router.get("/search-stocks")
async def search_stocks(
    query: str = Query(..., min_length=1, max_length=50, description="搜索关键词"),
    limit: int = Query(20, ge=1, le=100, description="返回结果数量限制"),
    db: Session = Depends(get_db)
):
    """搜索股票（从stocks表）"""
    try:
        stocks = search_stocks_from_database(db, query, limit)
        return {
            "success": True,
            "data": stocks,
            "total": len(stocks)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"搜索股票失败: {str(e)}")


@router.post("/upload-batch-statistics", response_model=BatchStatisticsUploadResponse)
async def upload_batch_statistics(
    file: UploadFile = File(..., description="CSV文件"),
    db: Session = Depends(get_db)
):
    """
    上传CSV文件并处理批量统计
    
    CSV文件格式要求：
    - 表头：股票代码、股票名称、当前价格、当前日期、1天后、1天涨跌幅、2天后、2天涨跌幅、3天后、3天涨跌幅、操作建议、置信度
    - 数据行：对应的数据值
    """
    try:
        # 验证文件类型
        if not file.filename.endswith('.csv'):
            raise HTTPException(status_code=400, detail="仅支持CSV文件格式")
        
        # 读取文件内容
        file_content = await file.read()
        
        if not file_content:
            raise HTTPException(status_code=400, detail="文件内容为空")
        
        # 处理BOM标记
        if file_content.startswith(b'\xef\xbb\xbf'):
            file_content = file_content[3:]
        
        # 解析CSV
        csv_text = file_content.decode('utf-8')
        csv_reader = csv.DictReader(io.StringIO(csv_text))
        
        # 解析记录
        csv_records = []
        for row in csv_reader:
            try:
                # 提取字段（支持多种可能的列名）
                stock_code = row.get('股票代码', row.get('代码', '')).strip()
                stock_name = row.get('股票名称', row.get('名称', '')).strip()
                current_price_str = row.get('当前价格', row.get('价格', '0')).strip()
                current_date_str = row.get('当前日期', row.get('日期', '')).strip()
                day1_change_str = row.get('1天涨跌幅', row.get('1天', '0')).strip().replace('%', '')
                day2_change_str = row.get('2天涨跌幅', row.get('2天', '0')).strip().replace('%', '')
                day3_change_str = row.get('3天涨跌幅', row.get('3天', '0')).strip().replace('%', '')
                recommendation = row.get('操作建议', row.get('建议', '')).strip()
                confidence_str = row.get('置信度', '0').strip().replace('%', '')
                
                # 验证必要字段
                if not stock_code or not current_date_str:
                    continue
                
                # 转换为数值类型
                try:
                    current_price = float(current_price_str)
                    day1_change = float(day1_change_str) if day1_change_str else 0.0
                    day2_change = float(day2_change_str) if day2_change_str else 0.0
                    day3_change = float(day3_change_str) if day3_change_str else 0.0
                    confidence = float(confidence_str) if confidence_str else 0.0
                except ValueError:
                    continue
                
                csv_records.append({
                    'stock_code': stock_code,
                    'stock_name': stock_name,
                    'current_price': current_price,
                    'current_date': current_date_str,
                    'day1_change': day1_change,
                    'day2_change': day2_change,
                    'day3_change': day3_change,
                    'recommendation': recommendation,
                    'confidence': confidence
                })
            except Exception as e:
                # 跳过无效记录
                continue
        
        if not csv_records:
            raise HTTPException(status_code=400, detail="CSV文件中没有有效的记录")
        
        # 处理批量统计
        result = await batch_statistics_service.process_csv_batch_statistics(csv_records, db)
        
        return BatchStatisticsUploadResponse(
            success=True,
            message=f"批量统计处理完成：成功处理 {result['processed_records']} 条记录，失败 {result['failed_records']} 条",
            total_records=result['total_records'],
            processed_records=result['processed_records'],
            failed_records=result['failed_records'],
            failed_details=result.get('failed_details'),
            statistics=BatchStatisticsData(**result['statistics'])
        )
        
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"上传批量统计失败: {str(e)}")


@router.get("/batch-statistics", response_model=BatchStatisticsData)
async def get_batch_statistics(db: Session = Depends(get_db)):
    """获取最新的批量统计数据"""
    try:
        from app.models.knn_tj import KNNTJ
        
        # 获取最新的一条记录
        latest_record = db.query(KNNTJ).order_by(KNNTJ.created_at.desc()).first()
        
        if not latest_record:
            # 如果没有记录，返回默认值
            return BatchStatisticsData(
                total_count=0,
                direction_total_count=0,
                direction_correct_count=0,
                direction_percent=0.0,
                day1_correct_count=0,
                day1_percent=0.0,
                day2_correct_count=0,
                day2_percent=0.0,
                day3_correct_count=0,
                day3_percent=0.0
            )
        
        return BatchStatisticsData(**latest_record.to_dict())
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取批量统计数据失败: {str(e)}")

