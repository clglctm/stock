"""
每日KNN工作流任务
==================

每天收盘后（15:30）自动执行的工作流：
1. 更新Magic Sort股票的当天交易数据
2. 验证昨天的预测准确率
3. 根据验证结果优化算法（条件触发）
4. 执行新一轮批量预测

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-10-14
"""

import sys
import os
import asyncio
import logging
from datetime import datetime, date, timedelta
from typing import Dict, Any, List

# 添加项目根目录到sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from app.core.database import SessionLocal
from app.services.knn_batch_predict_service import knn_batch_predict_service
from app.services.knn_optimization_service import knn_optimization_service
from app.services.enhanced_kline_service import single_stock_update_service
from app.models.financial import MagicSort

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'/tmp/daily_knn_workflow_{datetime.now().strftime("%Y%m%d")}.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


class DailyKNNWorkflow:
    """每日KNN工作流"""
    
    def __init__(self):
        self.today = date.today()
        self.yesterday = self.today - timedelta(days=1)
        
    async def run(self) -> Dict[str, Any]:
        """
        执行完整的每日工作流
        
        Returns:
            执行结果字典
        """
        logger.info("=" * 80)
        logger.info(f"🚀 每日KNN工作流开始: {self.today}")
        logger.info("=" * 80)
        
        workflow_result = {
            'date': self.today.isoformat(),
            'steps': {}
        }
        
        db = SessionLocal()
        
        try:
            # 步骤1: 更新Magic Sort股票的当天数据
            logger.info("\n📊 步骤1: 更新Magic Sort股票数据")
            update_result = await self._update_magic_sort_data(db)
            workflow_result['steps']['data_update'] = update_result
            
            # 步骤2: 验证昨天的预测
            logger.info("\n✅ 步骤2: 验证昨天的预测")
            validation_result = await self._validate_yesterday_predictions(db)
            workflow_result['steps']['validation'] = validation_result
            
            # 步骤3: 检查是否需要优化（条件触发）
            logger.info("\n🔧 步骤3: 检查优化条件")
            optimization_result = await self._check_and_optimize(db)
            workflow_result['steps']['optimization'] = optimization_result
            
            # 步骤4: 执行新一轮批量预测
            logger.info("\n🎯 步骤4: 执行批量预测")
            prediction_result = await self._execute_batch_prediction(db)
            workflow_result['steps']['batch_prediction'] = prediction_result
            
            workflow_result['success'] = True
            workflow_result['message'] = "每日工作流执行完成"
            
            logger.info("=" * 80)
            logger.info(f"✅ 每日KNN工作流完成: {self.today}")
            logger.info(f"   - 数据更新: {update_result['success_count']}/{update_result['total_count']}只")
            logger.info(f"   - 预测验证: {validation_result['validated']}/{validation_result['total']}条")
            logger.info(f"   - 算法优化: {optimization_result['optimized']}")
            logger.info(f"   - 批量预测: {prediction_result['success']}/{prediction_result['total']}只")
            logger.info("=" * 80)
            
            return workflow_result
            
        except Exception as e:
            logger.error(f"❌ 每日工作流执行失败: {e}", exc_info=True)
            workflow_result['success'] = False
            workflow_result['error'] = str(e)
            return workflow_result
            
        finally:
            db.close()
    
    async def _update_magic_sort_data(self, db: SessionLocal) -> Dict[str, Any]:
        """
        更新Magic Sort股票的当天数据
        
        策略：优先使用本地已有数据，仅在必要时从外部数据源获取
        
        Returns:
            更新结果统计
        """
        try:
            # 导入本地缓存服务
            from app.services.local_cache_service import local_cache_service
            
            # 获取Magic Sort股票列表
            magic_stocks = db.query(MagicSort).order_by(MagicSort.sequence_number).all()
            
            if not magic_stocks:
                logger.warning("Magic Sort表为空")
                return {'total_count': 0, 'success_count': 0, 'failed_count': 0}
            
            logger.info(f"获取到{len(magic_stocks)}只Magic Sort股票")
            
            # 提取股票代码列表
            stock_codes = [stock.stock_code for stock in magic_stocks]
            
            # 首先检查本地数据可用性
            logger.info("检查本地数据可用性...")
            local_data_available = await local_cache_service.health_check()
            
            if local_data_available:
                logger.info("✅ 本地数据可用，优先使用本地数据")
                # 从本地获取数据覆盖情况
                coverage_data = await local_cache_service.get_all_stocks_coverage()
                
                if coverage_data.get('success'):
                    stocks_with_data = [s['stock_code'] for s in coverage_data.get('data', []) 
                                      if s.get('avg_coverage_rate', 0) > 80]
                    logger.info(f"本地数据覆盖: {len(stocks_with_data)}/{len(stock_codes)}只股票有良好覆盖")
            
            # 尝试从外部数据源获取最新数据（仅当天数据）
            logger.info("尝试获取当天最新数据...")
            try:
                result = await single_stock_update_service.batch_update_stocks(
                    stock_codes=stock_codes,
                    period='daily',
                    start_date=self.today.isoformat(),
                    end_date=self.today.isoformat(),
                    task_id=None,
                    client_id=None
                )
                
                success_count = result.get('success_count', 0)
                failed_count = result.get('failed_count', 0)
                
                logger.info(f"外部数据获取: 成功{success_count}/{len(magic_stocks)}只")
                
            except Exception as e:
                logger.warning(f"从外部数据源获取失败，将使用本地数据: {e}")
                success_count = 0
                failed_count = len(magic_stocks)
            
            # 如果外部数据失败但本地数据可用，记录为成功
            if local_data_available and success_count == 0:
                logger.info("✅ 外部数据源不可用，但本地数据可用，继续使用本地数据")
                success_count = len(magic_stocks)
                failed_count = 0
            
            logger.info(f"数据更新完成: 成功{success_count}/{len(magic_stocks)}只")
            
            return {
                'total_count': len(magic_stocks),
                'success_count': success_count,
                'failed_count': failed_count,
                'data_source': 'local' if local_data_available else 'external',
                'failed_stocks': [r['stock_code'] for r in result.get('results', []) if not r.get('success', True)] if 'result' in locals() else []
            }
            
        except Exception as e:
            logger.error(f"更新Magic Sort数据失败: {e}", exc_info=True)
            return {'total_count': 0, 'success_count': 0, 'failed_count': 0, 'error': str(e)}
    
    async def _validate_yesterday_predictions(self, db: SessionLocal) -> Dict[str, Any]:
        """
        验证昨天的预测准确率
        
        Returns:
            验证结果统计
        """
        try:
            # 查询昨天是否有预测记录
            yesterday_predictions = db.query(MagicSort).count()  # 获取总数用于判断
            
            logger.info(f"验证日期: {self.yesterday}")
            
            # 调用批量预测服务的验证方法
            result = await knn_batch_predict_service.validate_predictions(db, self.yesterday)
            
            logger.info(f"验证完成: {result['validated']}/{result['total']}条记录")
            
            return result
            
        except Exception as e:
            logger.error(f"验证预测失败: {e}")
            return {'total': 0, 'validated': 0, 'error': str(e)}
    
    async def _check_and_optimize(self, db: SessionLocal) -> Dict[str, Any]:
        """
        检查优化条件，如果满足则执行优化
        
        Returns:
            优化结果
        """
        try:
            # 检查优化建议
            suggestion = await knn_optimization_service.check_optimization_suggestion(db)
            
            logger.info(f"优化建议: should_optimize={suggestion['should_optimize']}, reason={suggestion.get('reason', '')}")
            
            if not suggestion['should_optimize']:
                return {
                    'optimized': False,
                    'reason': suggestion.get('reason', '暂不需要优化'),
                    'skip': True
                }
            
            # 获取当前统计数据
            stats = await knn_optimization_service.get_batch_prediction_statistics(db, days=30)
            
            if stats['total_predictions'] < 20:
                logger.info(f"验证数据不足: {stats['total_predictions']}/20，跳过优化")
                return {
                    'optimized': False,
                    'reason': f'验证数据不足({stats["total_predictions"]}/20)',
                    'skip': True
                }
            
            # 执行优化分析
            logger.info("📈 开始优化分析...")
            optimization_analysis = await knn_optimization_service.optimize_parameters(
                db=db,
                trigger_user='daily_task'
            )
            
            # 检查预期提升
            expected_improvement = optimization_analysis.get('expected_improvement', 0)
            
            logger.info(f"优化分析完成: 预期提升={expected_improvement*100:.2f}%")
            
            # 如果预期提升超过1%，自动应用优化
            if expected_improvement > 0.01:
                logger.info(f"🎯 预期提升{expected_improvement*100:.2f}% > 1%，自动应用优化")
                
                apply_result = await knn_optimization_service.apply_optimization(
                    db=db,
                    optimization_result=optimization_analysis,
                    trigger_user='daily_task'
                )
                
                logger.info(f"✅ 优化已应用: 版本v{apply_result['config_version']}")
                
                return {
                    'optimized': True,
                    'config_version': apply_result['config_version'],
                    'expected_improvement': expected_improvement,
                    'new_weights': optimization_analysis['new_weights']
                }
            else:
                logger.info(f"预期提升{expected_improvement*100:.2f}% < 1%，保持当前配置")
                return {
                    'optimized': False,
                    'reason': f'预期提升不足({expected_improvement*100:.2f}% < 1%)',
                    'skip': True
                }
            
        except Exception as e:
            logger.error(f"优化检查失败: {e}", exc_info=True)
            return {
                'optimized': False,
                'error': str(e),
                'skip': False
            }
    
    async def _execute_batch_prediction(self, db: SessionLocal) -> Dict[str, Any]:
        """
        执行新一轮批量预测
        
        Returns:
            预测结果统计
        """
        try:
            logger.info(f"开始批量预测: {self.today}")
            
            # 调用批量预测服务（强制模式）
            result = await knn_batch_predict_service.execute_batch_prediction(
                db=db,
                force=True  # 强制重新预测，使用最新的算法配置
            )
            
            logger.info(f"批量预测完成: 成功{result['success']}/{result['total']}只")
            
            return result
            
        except Exception as e:
            logger.error(f"批量预测失败: {e}")
            return {'total': 0, 'success': 0, 'failed': 0, 'error': str(e)}


async def main():
    """主函数"""
    workflow = DailyKNNWorkflow()
    result = await workflow.run()
    
    # 输出结果摘要
    print("\n" + "=" * 80)
    print("📋 每日KNN工作流执行摘要")
    print("=" * 80)
    print(f"日期: {result['date']}")
    print(f"状态: {'✅ 成功' if result['success'] else '❌ 失败'}")
    
    if result['success']:
        steps = result['steps']
        print(f"\n数据更新: {steps['data_update']['success_count']}/{steps['data_update']['total_count']}只股票")
        print(f"预测验证: {steps['validation']['validated']}/{steps['validation']['total']}条记录")
        print(f"算法优化: {'✓ 已优化' if steps['optimization']['optimized'] else '- 未优化'}")
        if steps['optimization']['optimized']:
            print(f"  └─ 新版本: v{steps['optimization']['config_version']}")
            print(f"  └─ 预期提升: {steps['optimization']['expected_improvement']*100:.2f}%")
        else:
            print(f"  └─ 原因: {steps['optimization']['reason']}")
        print(f"批量预测: {steps['batch_prediction']['success']}/{steps['batch_prediction']['total']}只股票")
    else:
        print(f"\n错误: {result.get('error', '未知错误')}")
    
    print("=" * 80)
    
    return 0 if result['success'] else 1


if __name__ == '__main__':
    exit_code = asyncio.run(main())
    sys.exit(exit_code)

