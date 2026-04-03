"""
预测融合层
==========

融合分类和回归预测结果，提供：
1. 一致性评分
2. 不确定性量化
3. 预测区间计算
4. 综合置信度

作者: KNN集成团队
版本: v3.1
创建时间: 2025-10-12
更新时间: 2026-03-29 (添加涨跌幅合理性验证)
"""

import numpy as np
from typing import Dict, Tuple, List
from scipy import stats
import logging

logger = logging.getLogger(__name__)


class PredictionFusion:
    """预测融合器"""

    # 方向顺序定义（用于计算一致性）
    DIRECTION_ORDER = ['strong_down', 'down', 'neutral', 'up', 'strong_up']

    # 方向到涨跌幅的映射（用于反向验证）
    DIRECTION_THRESHOLDS = {
        'strong_up': (0.05, float('inf')),
        'up': (0.02, 0.05),
        'neutral': (-0.02, 0.02),
        'down': (-0.05, -0.02),
        'strong_down': (float('-inf'), -0.05)
    }

    # 涨跌幅限制（3天预测最大30%）
    MAX_CHANGE_3DAY = 0.30
    MIN_CHANGE_3DAY = -0.30

    def fuse_predictions(
        self,
        classification_result: Dict,
        regression_result: Dict,
        current_price: float
    ) -> Dict:
        """
        融合分类和回归结果（回归器优先策略）

        核心策略：
        - 优先使用回归器的涨跌幅预测反推方向
        - 分类器方向作为参考，用于一致性评分和置信度计算
        - 当分类器和回归器方向不一致时，采用回归器方向，确保方向与涨跌幅一致
        - 对异常涨跌幅进行限制（3天最大±30%）

        Args:
            classification_result: 分类器结果
                {
                    'direction': 'up',
                    'probability': 0.72,
                    'probabilities': {'up': 0.72, ...}
                }
            regression_result: 回归器结果
                {
                    'final_prediction': 0.028,  # 涨跌幅
                    'individual_predictions': {'knn': 0.023, ...},
                    'model_contributions': {'knn': 0.00805, ...},
                    'uncertainty': 0.005,
                    'weights': {'knn': 0.35, ...}
                }
            current_price: 当前价格

        Returns:
            融合后的完整预测结果
        """
        try:
            # 1. 提取基本信息
            predicted_direction_classifier = classification_result['direction']
            direction_probability = classification_result['probability']
            predicted_change = regression_result['final_prediction']

            # 2. 根据回归器涨跌幅反推方向（回归器优先策略）
            predicted_direction_regression = self._infer_direction_from_change(predicted_change)

            # 3. 限制预测涨跌幅在合理范围内（核心修复）
            original_change = predicted_change
            if abs(predicted_change) > self.MAX_CHANGE_3DAY:
                logger.warning(f"预测涨跌幅异常: {predicted_change:.4f} ({predicted_change*100:.2f}%), "
                             f"限制为 ±{self.MAX_CHANGE_3DAY*100:.0f}%")
                predicted_change = max(self.MIN_CHANGE_3DAY, min(self.MAX_CHANGE_3DAY, predicted_change))

            # 4. 采用回归器方向作为最终方向（使用限制后的涨跌幅）
            predicted_direction = self._infer_direction_from_change(predicted_change)

            # 5. 计算预测价格（使用限制后的涨跌幅）
            predicted_price = current_price * (1 + predicted_change)

            # 6. 计算一致性评分（使用原始分类器方向）
            consistency_score = self.calculate_consistency_score(
                predicted_direction_classifier,
                predicted_change
            )

            # 7. 记录方向修正信息
            direction_corrected = (predicted_direction_classifier != predicted_direction_regression)
            original_classifier_direction = predicted_direction_classifier

            # 8. 计算预测区间
            individual_predictions = list(regression_result.get('individual_predictions', {}).values())
            if individual_predictions:
                prediction_interval = self.generate_prediction_interval(
                    individual_predictions,
                    current_price
                )
            else:
                # 如果没有单独预测，使用±5%的简单区间
                prediction_interval = (
                    float(current_price * 0.95),
                    float(current_price * 1.05)
                )

            # 9. 计算综合置信度
            uncertainty = regression_result.get('uncertainty', 0.05)
            confidence_score = self._calculate_overall_confidence(
                direction_probability,
                consistency_score,
                uncertainty
            )

            # 10. 构建完整结果
            result = {
                # 方向预测
                'predicted_direction': predicted_direction,
                'direction_probability': float(direction_probability),
                'direction_probabilities': classification_result.get('probabilities', {}),

                # 方向修正信息
                'original_classifier_direction': original_classifier_direction,
                'direction_corrected': direction_corrected,
                'regression_direction': predicted_direction_regression,

                # 价格预测
                'predicted_change_percent': float(predicted_change * 100),
                'predicted_price': float(predicted_price),
                'current_price': float(current_price),

                # 涨跌幅修正信息
                'original_change_percent': float(original_change * 100),
                'change_capped': abs(original_change) > self.MAX_CHANGE_3DAY,

                # 集成信息
                'model_contributions': regression_result.get('model_contributions', {}),
                'individual_predictions': regression_result.get('individual_predictions', {}),
                'ensemble_weights': regression_result.get('weights', {}),

                # 置信度评估
                'consistency_score': float(consistency_score),
                'uncertainty_score': float(uncertainty),
                'confidence_score': float(confidence_score),

                # 预测区间
                'prediction_interval': prediction_interval
            }

            # 11. 更新日志记录
            if direction_corrected:
                logger.info(f"方向修正: 分类器={original_classifier_direction} -> 回归器={predicted_direction}, "
                           f"涨跌幅={predicted_change*100:.2f}%, 一致性={consistency_score:.2%}")
            else:
                logger.debug(f"融合完成: 方向={predicted_direction}, "
                            f"价格={predicted_price:.2f}, "
                            f"一致性={consistency_score:.2%}")

            return result

        except Exception as e:
            logger.error(f"预测融合失败: {e}")
            raise

    def calculate_consistency_score(
        self,
        predicted_direction: str,
        predicted_change: float
    ) -> float:
        """
        计算分类和回归的一致性评分

        策略：
        1. 根据涨跌幅推断方向
        2. 与分类器预测的方向比较
        3. 完全一致=1.0，相邻类别=0.7，相隔2类=0.4，其他=0.1

        Args:
            predicted_direction: 分类器预测的方向
            predicted_change: 回归器预测的涨跌幅

        Returns:
            一致性评分 (0.0 - 1.0)
        """
        try:
            # 根据涨跌幅推断方向
            regression_direction = self._infer_direction_from_change(predicted_change)

            # 完全一致
            if regression_direction == predicted_direction:
                return 1.0

            # 计算类别距离
            try:
                idx1 = self.DIRECTION_ORDER.index(predicted_direction)
                idx2 = self.DIRECTION_ORDER.index(regression_direction)
                distance = abs(idx1 - idx2)

                if distance == 1:
                    return 0.7
                elif distance == 2:
                    return 0.4
                else:
                    return 0.1

            except ValueError:
                logger.warning(f"未知方向: {predicted_direction} 或 {regression_direction}")
                return 0.5

        except Exception as e:
            logger.error(f"一致性计算失败: {e}")
            return 0.5

    def _infer_direction_from_change(self, predicted_change: float) -> str:
        """
        根据涨跌幅反推方向

        使用与calculate_consistency_score相同的阈值映射：
        - strong_up: >= 5%
        - up: >= 2% 且 < 5%
        - neutral: >= -2% 且 < 2%
        - down: >= -5% 且 < -2%
        - strong_down: < -5%

        Args:
            predicted_change: 回归器预测的涨跌幅（小数形式，如0.028表示+2.8%）

        Returns:
            方向字符串
        """
        try:
            if predicted_change >= 0.05:
                return 'strong_up'
            elif predicted_change >= 0.02:
                return 'up'
            elif predicted_change >= -0.02:
                return 'neutral'
            elif predicted_change >= -0.05:
                return 'down'
            else:
                return 'strong_down'
        except Exception as e:
            logger.error(f"从涨跌幅反推方向失败: {e}")
            return 'neutral'

    def generate_prediction_interval(
        self,
        predictions: List[float],
        current_price: float,
        confidence_level: float = 0.95
    ) -> Tuple[float, float]:
        """
        生成预测区间

        基于多个模型预测的分布，使用t分布计算置信区间

        Args:
            predictions: 各模型的涨跌幅预测列表
            current_price: 当前价格
            confidence_level: 置信水平（默认95%）

        Returns:
            (下限价格, 上限价格)
        """
        try:
            if not predictions:
                return (float(current_price * 0.95), float(current_price * 1.05))

            # 转换为价格预测
            price_predictions = [
                current_price * (1 + pred)
                for pred in predictions
            ]

            # 计算统计量
            mean_price = np.mean(price_predictions)
            std_price = np.std(price_predictions, ddof=1)
            n = len(predictions)

            if n < 2:
                return (float(current_price * 0.95), float(current_price * 1.05))

            # 使用t分布计算置信区间
            t_value = stats.t.ppf((1 + confidence_level) / 2, n - 1)
            se = std_price / np.sqrt(n)
            margin = t_value * se

            lower = float(max(0, mean_price - margin))
            upper = float(mean_price + margin)

            logger.debug(f"预测区间: [{lower:.2f}, {upper:.2f}] (置信水平={confidence_level:.0%})")

            return (lower, upper)

        except Exception as e:
            logger.error(f"预测区间计算失败: {e}")
            return (float(current_price * 0.95), float(current_price * 1.05))

    def _calculate_overall_confidence(
        self,
        direction_probability: float,
        consistency_score: float,
        uncertainty: float,
        max_uncertainty: float = 0.1
    ) -> float:
        """
        计算综合置信度

        综合考虑：
        1. 方向预测概率（40%权重）
        2. 一致性评分（30%权重）
        3. 不确定性评分（30%权重）

        Args:
            direction_probability: 方向预测概率
            consistency_score: 一致性评分
            uncertainty: 不确定性（标准差）
            max_uncertainty: 最大不确定性阈值

        Returns:
            综合置信度 (0.0 - 1.0)
        """
        # 将不确定性转换为评分
        uncertainty_score = max(0, 1 - uncertainty / max_uncertainty)

        # 加权平均
        confidence = (
            0.4 * direction_probability +
            0.3 * consistency_score +
            0.3 * uncertainty_score
        )

        return float(min(1.0, max(0.0, confidence)))

    def validate_fusion_result(self, result: Dict) -> bool:
        """
        验证融合结果的有效性

        Args:
            result: 融合结果

        Returns:
            是否有效
        """
        required_fields = [
            'predicted_direction',
            'direction_probability',
            'predicted_change_percent',
            'predicted_price',
            'current_price',
            'consistency_score',
            'uncertainty_score',
            'confidence_score'
        ]

        for field in required_fields:
            if field not in result:
                logger.error(f"融合结果缺少字段: {field}")
                return False

        if not (0 <= result['direction_probability'] <= 1):
            logger.error(f"方向概率超出范围: {result['direction_probability']}")
            return False

        if not (0 <= result['consistency_score'] <= 1):
            logger.error(f"一致性评分超出范围: {result['consistency_score']}")
            return False

        if not (0 <= result['confidence_score'] <= 1):
            logger.error(f"置信度超出范围: {result['confidence_score']}")
            return False

        if result['predicted_price'] <= 0:
            logger.error(f"预测价格不合理: {result['predicted_price']}")
            return False

        return True

    def explain_consistency(
        self,
        predicted_direction: str,
        predicted_change: float,
        consistency_score: float
    ) -> str:
        """
        解释一致性评分

        Args:
            predicted_direction: 预测方向
            predicted_change: 预测涨跌幅
            consistency_score: 一致性评分

        Returns:
            解释文本
        """
        regression_direction = self._infer_direction_from_change(predicted_change)

        if consistency_score >= 0.9:
            return f"分类器和回归器高度一致，都预测{predicted_direction}"
        elif consistency_score >= 0.6:
            return f"分类器预测{predicted_direction}，回归器倾向{regression_direction}，基本一致"
        elif consistency_score >= 0.3:
            return f"分类器预测{predicted_direction}，回归器预测{regression_direction}，存在分歧"
        else:
            return f"分类器预测{predicted_direction}，回归器预测{regression_direction}，差异较大"
