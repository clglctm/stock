#!/usr/bin/env python3
"""
交叉比对和AI分析API调用脚本
============================

功能：
1. 调用交叉比对API（POST /api/v1/lstm-knn/cross-compare）
2. 调用AI分析API（POST /api/v1/lstm-knn/cross-compare/ai-analysis）

作者: 股票分析系统
版本: v1.0
创建时间: 2026-02-28
"""

import sys
import time
import logging
import requests

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)

# API配置
API_BASE_URL = "http://127.0.0.1:8000"
CROSS_COMPARE_API = f"{API_BASE_URL}/api/v1/lstm-knn/cross-compare"
AI_ANALYSIS_API = f"{API_BASE_URL}/api/v1/lstm-knn/cross-compare/ai-analysis"


def call_cross_compare() -> bool:
    """
    调用交叉比对API

    Returns:
        bool: 是否成功
    """
    logger.info("========================================")
    logger.info("调用交叉比对API")
    logger.info("========================================")
    logger.info(f"API地址: {CROSS_COMPARE_API}")

    try:
        response = requests.post(
            CROSS_COMPARE_API,
            headers={"Content-Type": "application/json"},
            json={},
            timeout=300  # 5分钟超时
        )

        if response.status_code == 200:
            result = response.json()
            logger.info("交叉比对API调用成功")
            if result.get("success"):
                stats = result.get("stats", {})
                logger.info(f"交叉统计: {stats}")
            else:
                logger.warning(f"返回成功状态为False: {result.get('message', '无消息')}")
            return True
        else:
            logger.error(f"交叉比对API调用失败，HTTP状态码: {response.status_code}")
            logger.error(f"响应内容: {response.text}")
            return False

    except requests.exceptions.Timeout:
        logger.error("交叉比对API请求超时")
        return False
    except requests.exceptions.ConnectionError:
        logger.error(f"无法连接到API服务: {API_BASE_URL}")
        logger.error("请确保FastAPI后端服务正在运行")
        return False
    except Exception as e:
        logger.error(f"交叉比对API调用异常: {e}")
        return False


def call_ai_analysis() -> bool:
    """
    调用AI分析API

    Returns:
        bool: 是否成功
    """
    logger.info("========================================")
    logger.info("调用AI分析API")
    logger.info("========================================")
    logger.info(f"API地址: {AI_ANALYSIS_API}")
    logger.info("注意：AI分析可能需要5分钟左右")

    try:
        response = requests.post(
            AI_ANALYSIS_API,
            headers={"Content-Type": "application/json"},
            json={},
            timeout=600  # 10分钟超时
        )

        if response.status_code == 200:
            result = response.json()
            logger.info("AI分析API调用成功")

            if result.get("success"):
                report_id = result.get("report_id")
                created_at = result.get("created_at")
                logger.info(f"报告ID: {report_id}")
                logger.info(f"创建时间: {created_at}")
                logger.info("AI分析报告已保存到数据库 lstm_knn_ai 表")
            else:
                logger.warning(f"返回成功状态为False: {result.get('message', '无消息')}")

            return True
        else:
            logger.error(f"AI分析API调用失败，HTTP状态码: {response.status_code}")
            logger.error(f"响应内容: {response.text}")
            return False

    except requests.exceptions.Timeout:
        logger.error("AI分析API请求超时")
        logger.error("AI分析可能需要更长时间，请稍后手动检查")
        return False
    except requests.exceptions.ConnectionError:
        logger.error(f"无法连接到API服务: {API_BASE_URL}")
        logger.error("请确保FastAPI后端服务正在运行")
        return False
    except Exception as e:
        logger.error(f"AI分析API调用异常: {e}")
        return False


def main() -> int:
    """
    主函数

    Returns:
        int: 退出码（0=成功，1=失败）
    """
    logger.info("开始执行交叉比对和AI分析流程")
    logger.info("")

    # 步骤1：调用交叉比对API
    cross_compare_success = call_cross_compare()

    if not cross_compare_success:
        logger.error("交叉比对失败，退出流程")
        return 1

    logger.info("")

    # 等待2秒再调用AI分析
    logger.info("等待2秒后调用AI分析API...")
    time.sleep(2)
    logger.info("")

    # 步骤2：调用AI分析API
    ai_analysis_success = call_ai_analysis()

    if not ai_analysis_success:
        logger.error("AI分析失败，但交叉比对已完成")
        logger.error("您可以稍后手动运行AI分析")
        return 1

    logger.info("")
    logger.info("========================================")
    logger.info("交叉比对和AI分析流程完成")
    logger.info("========================================")

    return 0


if __name__ == "__main__":
    sys.exit(main())
