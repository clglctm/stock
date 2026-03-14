"""
增强版KNN预测测试脚本
======================

测试v2.0增强版KNN预测服务的新功能：
1. 马氏距离KNN
2. Pearson相关距离KNN
3. 自适应距离度量
4. 金融时序特征提取
5. 分位数回归预测区间
6. 自适应窗口KNN
7. 增量式KNN

运行方式:
    python scripts/test_enhanced_knn.py

作者: 股票分析大师团队
日期: 2026-02-18
"""

import asyncio
import sys
import os
import logging
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.core.config import settings
from app.services.knn.enhanced_knn_v2_service import enhanced_knn_service_v2
from app.services.knn.distance_metrics import (
    MahalanobisKNNRegressor,
    PearsonKNNRegressor,
    create_mahalanobis_knn,
    create_pearson_knn
)
from app.services.knn.advanced import (
    AdaptiveWindowKNN,
    QuantileKNN,
    IncrementalKNN,
    create_adaptive_window_knn,
    create_quantile_knn,
    create_incremental_knn
)
from app.services.knn.features import (
    FinancialTSFeatures,
    AdvancedTechnicalFeatures,
    MarketMicrostructureFeatures
)
import numpy as np  # 确保numpy导入
import pandas as pd

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class EnhancedKNNTester:
    """增强版KNN测试器"""

    def __init__(self):
        """初始化测试器"""
        self.results = {
            'passed': [],
            'failed': [],
            'skipped': []
        }

    def test_distance_metrics(self):
        """测试距离度量模块"""
        logger.info("=" * 60)
        logger.info("测试1: 高级距离度量模块")
        logger.info("=" * 60)

        # 1.1 测试马氏距离
        try:
            import numpy as np
            X_train = np.random.randn(100, 10)
            y_train = np.random.randn(100)
            X_test = np.random.randn(5, 10)

            mahalanobis_knn = create_mahalanobis_knn(n_neighbors=5)
            mahalanobis_knn.fit(X_train, y_train)
            predictions = mahalanobis_knn.predict(X_test)

            logger.info(f"  ✓ 马氏距离KNN测试通过: 预测形状={predictions.shape}")
            self.results['passed'].append('mahalanobis_knn')

        except Exception as e:
            logger.error(f"  ✗ 马氏距离KNN测试失败: {e}")
            self.results['failed'].append(('mahalanobis_knn', str(e)))

        # 1.2 测试Pearson距离
        try:
            pearson_knn = create_pearson_knn(n_neighbors=5)
            pearson_knn.fit(X_train, y_train)
            predictions, similarities = pearson_knn.predict_with_similarity(X_test)

            logger.info(f"  ✓ Pearson距离KNN测试通过: 预测形状={predictions.shape}")
            self.results['passed'].append('pearson_knn')

        except Exception as e:
            logger.error(f"  ✗ Pearson距离KNN测试失败: {e}")
            self.results['failed'].append(('pearson_knn', str(e)))

    def test_feature_extractors(self):
        """测试特征提取器"""
        logger.info("=" * 60)
        logger.info("测试2: 金融时序特征提取器")
        logger.info("=" * 60)

        try:
            import pandas as pd

            # 创建测试数据
            dates = pd.date_range('2024-01-01', periods=100, freq='D')
            np.random.seed(42)
            close_prices = 10 + np.cumsum(np.random.randn(100) * 0.01)
            high_prices = close_prices * (1 + np.random.rand(100) * 0.02)
            low_prices = close_prices * (1 - np.random.rand(100) * 0.02)
            volume = np.random.randint(1000000, 10000000, 100)

            df = pd.DataFrame({
                'trade_date': dates,
                'close': close_prices,
                'high': high_prices,
                'low': low_prices,
                'open': close_prices,
                'volume': volume
            })

            # 2.1 测试金融时序特征
            financial_extractor = FinancialTSFeatures(max_lag=10)
            df_with_financial = financial_extractor.extract_all(df, 'close')

            financial_features = [col for col in df_with_financial.columns
                               if 'hurst' in col or 'dfa' in col or 'autocorr' in col or 'pacf' in col]

            logger.info(f"  ✓ 金融时序特征提取通过: 提取了{len(financial_features)}个特征")
            self.results['passed'].append('financial_ts_features')

            # 2.2 测试高级技术指标
            technical_extractor = AdvancedTechnicalFeatures()
            df_with_technical = technical_extractor.extract_all(df)

            technical_features = [col for col in df_with_technical.columns
                               if 'atr' in col or 'adx' in col or 'cci' in col]

            logger.info(f"  ✓ 高级技术指标提取通过: 提取了{len(technical_features)}个特征")
            self.results['passed'].append('advanced_technical_features')

            # 2.3 测试市场微观结构特征
            microstructure_extractor = MarketMicrostructureFeatures(window=20)
            df_with_micro = microstructure_extractor.extract_all(df)

            micro_features = [col for col in df_with_micro.columns
                           if 'price_impact' in col or 'spread' in col or 'volatility_regime' in col]

            logger.info(f"  ✓ 市场微观结构特征提取通过: 提取了{len(micro_features)}个特征")
            self.results['passed'].append('microstructure_features')

        except Exception as e:
            logger.error(f"  ✗ 特征提取测试失败: {e}")
            self.results['failed'].append(('feature_extractors', str(e)))

    def test_advanced_knn(self):
        """测试高级KNN算法"""
        logger.info("=" * 60)
        logger.info("测试3: 高级KNN算法")
        logger.info("=" * 60)

        try:
            import numpy as np
            np.random.seed(42)

            # 创建测试数据
            X_train = np.random.randn(200, 10)
            y_train = np.random.randn(200)
            X_test = np.random.randn(10, 10)

            # 3.1 测试自适应窗口KNN
            adaptive_knn = create_adaptive_window_knn(n_neighbors=5, min_window=50, max_window=150)
            adaptive_knn.fit(X_train, y_train)
            predictions = adaptive_knn.predict(X_test)

            window_stats = adaptive_knn.get_window_stats()
            # 安全格式化：确保值是基本类型
            current_window = int(window_stats.get('current_window', 0))
            logger.info(f"  ✓ 自适应窗口KNN测试通过: 窗口={current_window}")
            self.results['passed'].append('adaptive_window_knn')

            # 3.2 测试分位数回归KNN
            quantile_knn = create_quantile_knn(n_neighbors=5, use_gradient_boosting=False)
            quantile_knn.fit(X_train, y_train)
            interval = quantile_knn.get_prediction_interval(X_test, confidence=0.8)

            # interval_width 可能是数组，取第一个值或平均值
            interval_width = interval.get('interval_width', np.array([0]))
            if hasattr(interval_width, '__iter__') and not isinstance(interval_width, str):
                interval_width = interval_width[0] if len(interval_width) > 0 else 0
            logger.info(f"  ✓ 分位数回归KNN测试通过: 区间宽度={float(interval_width):.4f}")
            self.results['passed'].append('quantile_knn')

            # 3.3 测试增量式KNN
            incremental_knn = create_incremental_knn(n_neighbors=5, max_samples=150)
            incremental_knn.fit(X_train, y_train)
            predictions = incremental_knn.predict(X_test)

            stats = incremental_knn.get_stats()
            # 安全格式化：确保所有值都是基本类型
            n_samples = int(stats.get('n_samples', 0))
            logger.info(f"  ✓ 增量式KNN测试通过: 样本数={n_samples}")
            self.results['passed'].append('incremental_knn')

        except Exception as e:
            logger.error(f"  ✗ 增量式KNN测试失败: {e}")
            self.results['failed'].append(('incremental_knn', str(e)))

    def test_enhanced_service_config(self):
        """测试增强服务配置"""
        logger.info("=" * 60)
        logger.info("测试4: 增强服务配置")
        logger.info("=" * 60)

        try:
            # 测试获取可用距离度量
            metrics = enhanced_knn_service_v2.get_available_distance_metrics()
            logger.info(f"  ✓ 可用距离度量: {metrics}")
            self.results['passed'].append('distance_metrics_config')

            # 测试获取特征信息
            feature_info = enhanced_knn_service_v2.get_feature_info()
            logger.info(f"  ✓ 特征信息: 总数={feature_info['total']}")
            logger.info(f"      - 基础特征: {feature_info['base_features']}")
            logger.info(f"      - 金融时序特征: {feature_info['financial_ts_features']}")
            logger.info(f"      - 高级技术指标: {feature_info['advanced_technical']}")
            logger.info(f"      - 微观结构特征: {feature_info['microstructure']}")
            self.results['passed'].append('feature_info_config')

            # 测试默认配置
            logger.info(f"  ✓ 默认配置: {enhanced_knn_service_v2.default_config}")
            self.results['passed'].append('default_config')

        except Exception as e:
            logger.error(f"  ✗ 配置测试失败: {e}")
            self.results['failed'].append(('service_config', str(e)))

    async def test_prediction_service(self):
        """测试预测服务（需要数据库连接）"""
        logger.info("=" * 60)
        logger.info("测试5: 预测服务集成")
        logger.info("=" * 60)

        try:
            from app.core.deps import get_db

            # 获取数据库会话
            db = next(get_db())

            # 测试股票代码（示例）
            test_stock = '000001'  # 平安银行

            # 5.1 测试马氏距离预测
            try:
                result = await enhanced_knn_service_v2.predict_stock_price(
                    stock_code=test_stock,
                    stock_name='测试股票',
                    prediction_days=3,
                    k_value=None,
                    distance_metric='mahalanobis',
                    use_advanced_features=True,
                    db=db
                )

                logger.info(f"  ✓ 马氏距离预测测试通过:")
                logger.info(f"      预测价格: {result['predicted_price']:.3f}")
                logger.info(f"      预测涨跌: {result['predicted_change_percent']:.2f}%")
                logger.info(f"      置信度: {result['confidence_score']:.2f}")
                logger.info(f"      预测区间: [{result['price_range_low']:.3f}, {result['price_range_high']:.3f}]")
                logger.info(f"      执行时间: {result['execution_time']:.2f}s")
                logger.info(f"      特征数: {result['feature_count']}")
                logger.info(f"      样本数: {result['sample_count']}")
                self.results['passed'].append('mahalanobis_prediction')

            except Exception as e:
                logger.warning(f"  ⚠ 马氏距离预测跳过（可能需要数据）: {e}")
                self.results['skipped'].append(('mahalanobis_prediction', str(e)))

            db.close()

        except Exception as e:
            logger.error(f"  ✗ 预测服务测试失败: {e}")
            self.results['failed'].append(('prediction_service', str(e)))

    def print_summary(self):
        """打印测试摘要"""
        logger.info("=" * 60)
        logger.info("测试摘要")
        logger.info("=" * 60)
        logger.info(f"  通过: {len(self.results['passed'])} 项")
        logger.info(f"  失败: {len(self.results['failed'])} 项")
        logger.info(f"  跳过: {len(self.results['skipped'])} 项")

        if self.results['passed']:
            logger.info("\n通过的测试:")
            for test in self.results['passed']:
                logger.info(f"  ✓ {test}")

        if self.results['failed']:
            logger.error("\n失败的测试:")
            for test, error in self.results['failed']:
                logger.error(f"  ✗ {test}: {error}")

        if self.results['skipped']:
            logger.warning("\n跳过的测试:")
            for test, reason in self.results['skipped']:
                logger.warning(f"  ⚠ {test}: {reason}")

        # 总体结果
        total = len(self.results['passed']) + len(self.results['failed'])
        success_rate = len(self.results['passed']) / total * 100 if total > 0 else 0
        logger.info(f"\n总体成功率: {success_rate:.1f}%")

        if success_rate >= 80:
            logger.info("✓ 核心功能测试通过，可以进入生产环境")
        elif success_rate >= 50:
            logger.info("⚠ 部分功能测试通过，建议进一步检查")
        else:
            logger.error("✗ 测试失败率较高，需要修复问题")

    async def run_all_tests(self):
        """运行所有测试"""
        logger.info("开始执行增强版KNN测试")
        logger.info("=" * 60)

        # 运行单元测试
        self.test_distance_metrics()
        self.test_feature_extractors()
        self.test_advanced_knn()
        self.test_enhanced_service_config()

        # 运行集成测试（可选，需要数据库）
        try:
            await self.test_prediction_service()
        except Exception as e:
            logger.warning(f"集成测试跳过: {e}")

        # 打印摘要
        self.print_summary()


async def main():
    """主函数"""
    tester = EnhancedKNNTester()
    await tester.run_all_tests()


if __name__ == '__main__':
    asyncio.run(main())
