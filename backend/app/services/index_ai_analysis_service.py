"""
指数AI分析服务
=============

专门处理指数AI分析报告的完整流程，与技术分析模块完全独立。

功能特性：
- 从market_data表获取指数数据
- 计算指数专用技术指标（MACD、RSI、KDJ、BOLL）
- 构建专业指数分析提示词
- 调用AI模型生成分析报告
- 存储到ai_report表

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-14
"""

import logging
import asyncio
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, date
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.models.market_data import MarketData
from app.models.ai_report import AIReport
from app.ai.unified_ai_service import unified_ai_service
from app.core.config_manager import config_manager

logger = logging.getLogger(__name__)


class IndexAIAnalysisService:
    """指数AI分析服务"""
    
    def __init__(self, db: Session):
        self.db = db
        self.unified_ai_service = unified_ai_service
        
        # 指数代码到名称的映射
        self.index_mapping = {
            '1A0001': '上证指数',
            '399001': '深证成指', 
            '1B0300': '沪深300',
            '399006': '创业板指'
        }
        
        logger.info("指数AI分析服务初始化完成")
    
    async def generate_index_ai_report(
        self, 
        index_code: str, 
        index_name: str,
        force_regenerate: bool = False
    ) -> Dict[str, Any]:
        """
        生成指数AI分析报告
        
        Args:
            index_code: 指数代码
            index_name: 指数名称
            force_regenerate: 是否强制重新生成
            
        Returns:
            生成结果字典
        """
        try:
            logger.info(f"开始生成指数AI分析报告: {index_name} ({index_code})")
            
            # 1. 获取指数市场数据
            market_data = self.get_index_market_data(index_code)
            if not market_data or len(market_data) < 30:
                raise Exception(f"指数数据不足，无法进行分析。数据量: {len(market_data) if market_data else 0}")
            
            # 2. 计算技术指标
            indicators = self.calculate_index_indicators(market_data)
            if not indicators:
                raise Exception("技术指标计算失败")
            
            # 3. 获取当前价格
            current_price = market_data[-1]['close_price']
            
            # 4. 构建AI分析提示词
            prompt = self.build_index_analysis_prompt(
                index_code=index_code,
                index_name=index_name,
                indicators=indicators,
                current_price=current_price
            )
            
            # 5. 调用AI生成报告
            ai_response = self.unified_ai_service.generate_analysis(prompt=prompt, model='deepseek')
            if not ai_response or not ai_response.get('success'):
                raise Exception(f"AI分析失败: {ai_response.get('content', '未知错误') if ai_response else 'AI服务无响应'}")
            
            # 6. 保存报告到数据库
            report_content = ai_response.get('content', '')
            await self.save_index_report_to_db(index_code, index_name, report_content)
            
            logger.info(f"指数AI分析报告生成成功: {index_name} ({index_code})")
            
            return {
                'success': True,
                'message': '指数AI分析报告生成成功',
                'index_code': index_code,
                'index_name': index_name,
                'report_content': report_content,
                'generated_at': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"生成指数AI分析报告失败: {index_code}, 错误: {e}")
            return {
                'success': False,
                'message': f'生成指数AI分析报告失败: {str(e)}',
                'index_code': index_code,
                'index_name': index_name
            }
    
    def get_index_market_data(self, index_code: str, limit: int = 200) -> List[Dict[str, Any]]:
        """
        从market_data表获取指数数据
        
        Args:
            index_code: 指数代码
            limit: 获取数据条数
            
        Returns:
            指数数据列表
        """
        try:
            # 从数据库获取指数数据，按日期倒序排列
            market_data = self.db.query(MarketData).filter(
                MarketData.index_code == index_code
            ).order_by(desc(MarketData.trade_date)).limit(limit).all()
            
            if not market_data:
                logger.warning(f"未找到指数数据: {index_code}")
                return []
            
            # 转换为字典格式，按日期正序排列（从旧到新）
            data_list = []
            for item in reversed(market_data):
                data_list.append({
                    'trade_date': item.trade_date,
                    'open_price': float(item.open_price) if item.open_price else 0,
                    'close_price': float(item.close_price) if item.close_price else 0,
                    'high_price': float(item.high_price) if item.high_price else 0,
                    'low_price': float(item.low_price) if item.low_price else 0,
                    'volume': int(item.volume) if item.volume else 0,
                    'turnover': float(item.turnover) if item.turnover else 0
                })
            
            logger.info(f"获取指数数据成功: {index_code}, 数据量: {len(data_list)}")
            return data_list
            
        except Exception as e:
            logger.error(f"获取指数数据失败: {index_code}, 错误: {e}")
            return []
    
    def calculate_index_indicators(self, data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        计算指数技术指标
        
        Args:
            data: 指数数据列表
            
        Returns:
            技术指标数据字典
        """
        try:
            if len(data) < 30:
                logger.warning("数据不足，无法计算技术指标")
                return {}
            
            # 提取价格数据
            closes = [item['close_price'] for item in data]
            highs = [item['high_price'] for item in data]
            lows = [item['low_price'] for item in data]
            
            indicators = {}
            
            # 计算MACD指标
            macd_data = self.calculate_index_macd(closes)
            if macd_data:
                indicators['macd'] = macd_data
            
            # 计算RSI指标
            rsi_data = self.calculate_index_rsi(closes)
            if rsi_data:
                indicators['rsi'] = rsi_data
            
            # 计算KDJ指标
            kdj_data = self.calculate_index_kdj(highs, lows, closes)
            if kdj_data:
                indicators['kdj'] = kdj_data
            
            # 计算BOLL指标
            boll_data = self.calculate_index_boll(closes)
            if boll_data:
                indicators['boll'] = boll_data
            
            logger.info(f"技术指标计算完成，包含指标: {list(indicators.keys())}")
            
            # 添加调试日志，查看具体的技术指标数据
            for indicator_name, indicator_data in indicators.items():
                logger.info(f"技术指标 {indicator_name} 数据: {indicator_data}")
            
            return indicators
            
        except Exception as e:
            logger.error(f"计算技术指标失败: {e}")
            return {}
    
    def calculate_index_macd(self, closes: List[float]) -> Optional[Dict[str, Any]]:
        """计算指数MACD指标"""
        try:
            if len(closes) < 26:
                return None
            
            import pandas as pd
            
            # 计算EMA
            ema_fast = pd.Series(closes).ewm(span=12, adjust=False).mean()
            ema_slow = pd.Series(closes).ewm(span=26, adjust=False).mean()
            
            # 计算MACD线（DIF）
            dif = ema_fast - ema_slow
            
            # 计算信号线（DEA）
            dea = dif.ewm(span=9, adjust=False).mean()
            
            # 计算MACD柱状线
            macd_histogram = dif - dea
            
            # 获取最新值
            latest_dif = float(dif.iloc[-1])
            latest_dea = float(dea.iloc[-1])
            latest_histogram = float(macd_histogram.iloc[-1])
            
            # 生成状态描述
            status_desc = self.generate_macd_status_description(latest_dif, latest_dea, latest_histogram)
            
            return {
                'dif': round(latest_dif, 4),
                'dea': round(latest_dea, 4),
                'macd': round(latest_histogram, 4),
                'status_description': status_desc
            }
            
        except Exception as e:
            logger.error(f"计算MACD指标失败: {e}")
            return None
    
    def calculate_index_rsi(self, closes: List[float]) -> Optional[Dict[str, Any]]:
        """计算指数RSI指标"""
        try:
            if len(closes) < 24:
                return None
            
            import pandas as pd
            
            # 计算价格变化
            price_changes = pd.Series(closes).diff()
            
            # 计算6日RSI
            rsi_6 = self.calculate_rsi_period(price_changes, 6)
            
            # 计算12日RSI
            rsi_12 = self.calculate_rsi_period(price_changes, 12)
            
            # 计算24日RSI
            rsi_24 = self.calculate_rsi_period(price_changes, 24)
            
            if rsi_6 is None or rsi_12 is None or rsi_24 is None:
                return None
            
            # 生成状态描述
            status_desc = self.generate_rsi_status_description(rsi_6, rsi_12, rsi_24)
            
            return {
                'rsi_6': round(rsi_6, 2),
                'rsi_12': round(rsi_12, 2),
                'rsi_24': round(rsi_24, 2),
                'status_description': status_desc
            }
            
        except Exception as e:
            logger.error(f"计算RSI指标失败: {e}")
            return None
    
    def calculate_rsi_period(self, price_changes: 'pd.Series', period: int) -> Optional[float]:
        """计算指定周期的RSI"""
        try:
            import pandas as pd
            
            gains = price_changes.where(price_changes > 0, 0)
            losses = -price_changes.where(price_changes < 0, 0)
            
            avg_gain = gains.rolling(window=period).mean()
            avg_loss = losses.rolling(window=period).mean()
            
            rs = avg_gain / avg_loss
            rsi = 100 - (100 / (1 + rs))
            
            return float(rsi.iloc[-1]) if not pd.isna(rsi.iloc[-1]) else None
            
        except Exception as e:
            logger.error(f"计算RSI周期失败: {period}, 错误: {e}")
            return None
    
    def calculate_index_kdj(self, highs: List[float], lows: List[float], closes: List[float]) -> Optional[Dict[str, Any]]:
        """计算指数KDJ指标"""
        try:
            if len(closes) < 9:
                return None
            
            import pandas as pd
            
            # 计算RSV
            high_series = pd.Series(highs)
            low_series = pd.Series(lows)
            close_series = pd.Series(closes)
            
            lowest_low = low_series.rolling(window=9).min()
            highest_high = high_series.rolling(window=9).max()
            
            rsv = (close_series - lowest_low) / (highest_high - lowest_low) * 100
            
            # 计算K值（3日EMA）
            k_values = rsv.ewm(alpha=1/3, adjust=False).mean()
            
            # 计算D值（3日EMA）
            d_values = k_values.ewm(alpha=1/3, adjust=False).mean()
            
            # 计算J值
            j_values = 3 * k_values - 2 * d_values
            
            # 获取最新值
            latest_k = float(k_values.iloc[-1])
            latest_d = float(d_values.iloc[-1])
            latest_j = float(j_values.iloc[-1])
            
            # 生成状态描述
            status_desc = self.generate_kdj_status_description(latest_k, latest_d, latest_j)
            
            return {
                'k': round(latest_k, 2),
                'd': round(latest_d, 2),
                'j': round(latest_j, 2),
                'status_description': status_desc
            }
            
        except Exception as e:
            logger.error(f"计算KDJ指标失败: {e}")
            return None
    
    def calculate_index_boll(self, closes: List[float]) -> Optional[Dict[str, Any]]:
        """计算指数BOLL指标"""
        try:
            if len(closes) < 20:
                return None
            
            import pandas as pd
            
            close_series = pd.Series(closes)
            
            # 计算中轨（20日移动平均）
            middle_band = close_series.rolling(window=20).mean()
            
            # 计算标准差
            std_dev = close_series.rolling(window=20).std()
            
            # 计算上轨和下轨
            upper_band = middle_band + 2 * std_dev
            lower_band = middle_band - 2 * std_dev
            
            # 获取最新值
            latest_upper = float(upper_band.iloc[-1])
            latest_middle = float(middle_band.iloc[-1])
            latest_lower = float(lower_band.iloc[-1])
            current_price = float(closes[-1])
            
            # 生成状态描述
            status_desc = self.generate_boll_status_description(current_price, latest_upper, latest_middle, latest_lower)
            
            return {
                'upper_band': round(latest_upper, 2),
                'middle_band': round(latest_middle, 2),
                'lower_band': round(latest_lower, 2),
                'current_price': round(current_price, 2),
                'status_description': status_desc
            }
            
        except Exception as e:
            logger.error(f"计算BOLL指标失败: {e}")
            return None
    
    def generate_macd_status_description(self, dif: float, dea: float, histogram: float) -> str:
        """生成MACD状态描述"""
        if dif > 0 and dea > 0:
            if dif > dea:
                return "DIF与DEA在零轴上方金叉且柱状线翻红"
            else:
                return "DIF在零轴上方下穿DEA形成死叉"
        elif dif < 0 and dea < 0:
            if dif > dea:
                return "DIF与DEA在零轴下方金叉且柱状线翻红"
            else:
                return "DIF与DEA在零轴下方死叉且柱状线翻绿"
        else:
            return "MACD指标处于零轴附近，方向不明确"
    
    def generate_rsi_status_description(self, rsi_6: float, rsi_12: float, rsi_24: float) -> str:
        """生成RSI状态描述"""
        if rsi_6 > 70:
            return "6日RSI位于70超买区上方并开始拐头"
        elif rsi_6 < 30:
            return "6日RSI位于30超卖区下方并开始拐头"
        elif 40 <= rsi_6 <= 60 and 40 <= rsi_12 <= 60 and 40 <= rsi_24 <= 60:
            return "三线均处于40-60的平衡区域"
        else:
            return "RSI指标处于正常波动区间"
    
    def generate_kdj_status_description(self, k: float, d: float, j: float) -> str:
        """生成KDJ状态描述"""
        if k > 80 and d > 80 and j > 80:
            return "K、D、J三线均高于80，进入超买区域"
        elif k < 20 and d < 20 and j < 20:
            return "K、D、J三线均低于20，进入超卖区域"
        elif j > k and k > d:
            return "J线从下方快速上穿K、D线形成金叉"
        elif j < k and k < d:
            return "J线从上方快速下穿K、D线形成死叉"
        else:
            return "KDJ指标处于正常波动区间"
    
    def generate_boll_status_description(self, current_price: float, upper: float, middle: float, lower: float) -> str:
        """生成BOLL状态描述"""
        if current_price >= upper:
            return "指数紧贴上轨运行，布林带开口极度扩张"
        elif current_price <= lower:
            return "指数紧贴下轨运行，可能存在反弹机会"
        elif current_price > middle:
            return "指数在中轨上方运行，趋势相对强势"
        elif current_price < middle:
            return "指数在中轨下方运行，趋势相对弱势"
        else:
            return "指数在中轨附近运行，方向不明确"
    
    def build_index_analysis_prompt(
        self,
        index_code: str,
        index_name: str,
        indicators: Dict[str, Any],
        current_price: float
    ) -> str:
        """
        构建指数AI分析提示词
        
        使用用户提供的专业指数分析提示词模板
        """
        try:
            # 获取当前日期
            current_date = datetime.now().strftime("%Y年%m月%d日")
            
            # 构建技术指标数据部分
            macd_data = indicators.get('macd', {})
            rsi_data = indicators.get('rsi', {})
            kdj_data = indicators.get('kdj', {})
            boll_data = indicators.get('boll', {})
            
            # 添加调试日志，查看传递给AI的技术指标数据
            logger.info(f"传递给AI的技术指标数据:")
            logger.info(f"MACD数据: {macd_data}")
            logger.info(f"RSI数据: {rsi_data}")
            logger.info(f"KDJ数据: {kdj_data}")
            logger.info(f"BOLL数据: {boll_data}")
            
            # 检查数据是否为空
            if not macd_data:
                logger.warning("MACD数据为空!")
            if not rsi_data:
                logger.warning("RSI数据为空!")
            if not kdj_data:
                logger.warning("KDJ数据为空!")
            if not boll_data:
                logger.warning("BOLL数据为空!")
            
            # 构建完整的提示词
            prompt = f"""角色：你是一名拥有15年经验的首席证券分析师，精通技术分析、量化交易和行为金融学。你的风格严谨、客观，善于用数据说话，同时能给出清晰的操作建议。

任务：请根据我提供的【指数基本信息】和【技术指标数据】，生成一份专业的技术分析报告。

【指数基本信息】
- 指数名称/代码：{index_name} {index_code}
- 当前点数：{current_price}
- 分析基准日：{current_date}

【技术指标数据】
请严格按照以下格式提供数据，确保AI准确理解：

MACD (Moving Average Convergence Divergence)
    DIF (快线)： {macd_data.get('dif', 'N/A')}
    DEA (慢线)： {macd_data.get('dea', 'N/A')}
    MACD (柱状线)： {macd_data.get('macd', 'N/A')}
    状态描述：{macd_data.get('status_description', 'N/A')}

RSI (Relative Strength Index)
    6日RSI： {rsi_data.get('rsi_6', 'N/A')}
    12日RSI： {rsi_data.get('rsi_12', 'N/A')}
    24日RSI： {rsi_data.get('rsi_24', 'N/A')}
    状态描述：{rsi_data.get('status_description', 'N/A')}

KDJ (随机指标)
    K值： {kdj_data.get('k', 'N/A')}
    D值： {kdj_data.get('d', 'N/A')}
    J值： {kdj_data.get('j', 'N/A')}
    状态描述： {kdj_data.get('status_description', 'N/A')}

BOLL (布林带)
    上轨： {boll_data.get('upper_band', 'N/A')}
    中轨： {boll_data.get('middle_band', 'N/A')}
    下轨： {boll_data.get('lower_band', 'N/A')}
    点数相对位置： {boll_data.get('current_price', 'N/A')}
    状态描述： {boll_data.get('status_description', 'N/A')}

---

报告输出要求：

请基于以上数据，撰写一份结构完整的技术分析报告，内容必须包括以下四个部分：

1. 技术指标深度分析
   - 以专业分析师的视角，逐一解读MACD、RSI、KDJ、BOLL四个指标的当前含义。
   - 不仅要说明"是什么"，更要解释"为什么"，即这些信号背后的市场心理和多空力量对比。
   - 要求：分析需要结合我提供的具体数值和状态描述。

2. 综合趋势判断
   - 综合以上所有指标，给出对指数短期、中期趋势的明确判断（例如：短期强势震荡，中期上升趋势面临考验）。
   - 指出当前的主要趋势和可能存在的次级趋势。

3. 关键买卖信号
   - 明确指出当前技术面上出现的买入、卖出或观望信号。
   - 说明这些信号的强度和质量（是强烈信号，还是需要确认的初步信号）。

4. 专业操作建议与风险提示
   - 操作建议：给出具体的策略，例如："现价可轻仓试多，突破X点加仓"、"建议持有者逢高减仓，将止损位设于X点"、"建议场外投资者保持观望，等待回调至X点附近再考虑介入"。
   - 结论概率：以百分比形式给出你对上述判断的信心程度（例如：基于当前技术面，上涨概率约65%，下跌概率约35%）。
   - 关键位置：指出后续需要关注的关键支撑位和阻力位。
   - 风险提示：提醒技术分析的局限性，并说明若指数跌破/涨破某个关键位置，当前结论将失效。"""

            logger.info(f"构建指数分析提示词成功: {index_name}")
            
            # 添加调试日志，查看提示词的具体内容
            logger.info(f"提示词长度: {len(prompt)}")
            logger.info(f"提示词前500字符: {prompt[:500]}")
            
            # 检查提示词中是否包含N/A
            if 'N/A' in prompt:
                logger.warning("提示词中包含N/A值!")
                # 查找所有N/A的位置
                import re
                na_positions = [(m.start(), m.end()) for m in re.finditer('N/A', prompt)]
                logger.warning(f"N/A出现位置: {na_positions}")
            else:
                logger.info("提示词中没有N/A值，数据传递正常")
            return prompt
            
        except Exception as e:
            logger.error(f"构建指数分析提示词失败: {e}")
            return ""
    
    async def save_index_report_to_db(self, index_code: str, index_name: str, content: str) -> bool:
        """
        保存指数报告到数据库
        
        Args:
            index_code: 指数代码
            index_name: 指数名称
            content: 报告内容
            
        Returns:
            保存是否成功
        """
        try:
            # 检查是否已存在报告
            existing_report = self.db.query(AIReport).filter(
                AIReport.stock_code == index_code
            ).first()
            
            if existing_report:
                # 更新现有报告
                existing_report.stock_name = index_name
                existing_report.analysis_report = content
                existing_report.report_status = 'completed'
                existing_report.generation_completed_at = datetime.now()
                existing_report.generation_error = None
            else:
                # 创建新报告
                new_report = AIReport(
                    stock_code=index_code,
                    stock_name=index_name,
                    analysis_report=content,
                    report_status='completed',
                    generation_completed_at=datetime.now()
                )
                self.db.add(new_report)
            
            self.db.commit()
            logger.info(f"指数报告保存成功: {index_name} ({index_code})")
            return True
            
        except Exception as e:
            logger.error(f"保存指数报告失败: {index_code}, 错误: {e}")
            self.db.rollback()
            return False
    
    async def get_index_report(self, index_code: str) -> Optional[Dict[str, Any]]:
        """
        获取指数AI报告
        
        Args:
            index_code: 指数代码
            
        Returns:
            报告数据字典
        """
        try:
            report = self.db.query(AIReport).filter(
                AIReport.stock_code == index_code
            ).first()
            
            if not report:
                return None
            
            return {
                'stock_code': report.stock_code,
                'stock_name': report.stock_name,
                'analysis_report': report.analysis_report,
                'report_status': report.report_status,
                'generation_completed_at': report.generation_completed_at,
                'updated_at': report.updated_at,
                'created_at': report.created_at
            }
            
        except Exception as e:
            logger.error(f"获取指数报告失败: {index_code}, 错误: {e}")
            return None
