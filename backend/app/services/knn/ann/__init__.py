"""
ANN 近似最近邻模块
==================

使用 Facebook FAISS 库进行近似最近邻搜索

功能：
1. FAISS 索引构建和搜索（Flat/IVF/HNSW）
2. GPU 加速支持
3. 向量量化压缩
4. HNSW 图索引

作者：股票分析大师团队
版本：v2.0
创建时间：2026-04-02
"""

from .faiss_index import faiss_knn
from .faiss_enhanced import (
    FaissKNNEnhanced,
    create_faiss_knn_enhanced,
    benchmark_faiss_enhanced
)
from .hnsw_index import hnsw_knn

__all__ = [
    'faiss_knn',
    'hnsw_knn',
    'FaissKNNEnhanced',
    'create_faiss_knn_enhanced',
    'benchmark_faiss_enhanced'
]
