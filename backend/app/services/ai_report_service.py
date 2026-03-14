import logging
import asyncio
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.ai_report import AIReport
from app.models.stock import StockKlineData
from app.ai.deepseek_service import deepseek_service

logger = logging.getLogger(__name__)

class AIReportService:
    """AI报告服务"""
    
    def __init__(self, db: Session):
        self.db = db
        self.ai_service = deepseek_service
    
    def get_report(self, stock_code: str) -> Optional[AIReport]:
        """
        获取AI报告
        
        Args:
            stock_code: 股票代码
            
        Returns:
            AIReport对象，如果不存在返回None
        """
        try:
            report = self.db.query(AIReport).filter(
                AIReport.stock_code == stock_code
            ).first()
            
            return report
            
        except Exception as e:
            logger.error(f"获取AI报告失败: {stock_code}, 错误: {e}")
            raise
    
    def create_empty_report(self, stock_code: str, stock_name: str) -> AIReport:
        """
        创建空白报告记录
        
        Args:
            stock_code: 股票代码
            stock_name: 股票名称
            
        Returns:
            创建的AIReport对象
        """
        try:
            report = AIReport(
                stock_code=stock_code,
                stock_name=stock_name,
                report_status='empty'
            )
            self.db.add(report)
            self.db.commit()
            self.db.refresh(report)
            
            logger.info(f"创建空白报告记录: {stock_code}")
            return report
            
        except IntegrityError:
            # 如果已存在，则获取现有记录
            self.db.rollback()
            return self.get_report(stock_code)
        except Exception as e:
            self.db.rollback()
            logger.error(f"创建空白报告失败: {stock_code}, 错误: {e}")
            raise
    
    async def generate_report(
        self, 
        stock_code: str, 
        stock_name: str,
        force_regenerate: bool = False
    ) -> Dict[str, Any]:
        """
        生成AI分析报告（异步方法）
        
        Args:
            stock_code: 股票代码
            stock_name: 股票名称
            force_regenerate: 是否强制重新生成
            
        Returns:
            包含生成状态的字典
        """
        report = None  # 初始化report变量
        try:
            # 获取或创建报告记录
            report = self.get_report(stock_code)
            if not report:
                report = self.create_empty_report(stock_code, stock_name)
            
            # 检查是否正在生成
            if report.report_status == 'generating' and not force_regenerate:
                # 检查是否超时（超过10分钟认为超时）
                if report.generation_started_at:
                    elapsed = datetime.now() - report.generation_started_at
                    if elapsed < timedelta(minutes=10):
                        return {
                            'status': 'generating',
                            'message': '报告正在生成中，请稍候',
                            'started_at': report.generation_started_at
                        }
            
            # 更新状态为生成中
            report.report_status = 'generating'
            report.generation_started_at = datetime.now()
            report.generation_error = None
            self.db.commit()
            
            # 获取技术指标数据
            indicator_data = self._extract_technical_indicators(stock_code)
            if not indicator_data:
                raise ValueError(f"无法获取股票 {stock_code} 的技术指标数据")
            
            # 获取当前价格
            current_price = self._get_current_price(stock_code)
            
            # 构建AI提示词
            prompt = self._build_analysis_prompt(
                stock_code=stock_code,
                stock_name=stock_name,
                indicator_data=indicator_data,
                current_price=current_price
            )
            
            # 调用AI生成报告（异步调用，使用配置管理器的配置）
            try:
                ai_response = await self.ai_service.analyze_with_prompt(prompt=prompt)
            except asyncio.TimeoutError:
                raise Exception('AI服务响应超时，请检查网络连接或稍后重试')
            except Exception as e:
                logger.error(f"调用AI服务失败: {e}")
                raise Exception(f"AI生成失败: {str(e)}")
            
            # 验证响应格式
            if not ai_response or not ai_response.get('success'):
                error_msg = ai_response.get('content', 'AI生成失败') if ai_response else 'AI服务无响应'
                raise Exception(error_msg)
            
            # 保存报告
            report.analysis_report = ai_response.get('content', '')
            report.report_status = 'completed'
            report.generation_completed_at = datetime.now()
            self.db.commit()
            
            logger.info(f"AI报告生成成功: {stock_code}")
            
            return {
                'status': 'completed',
                'message': 'AI报告生成成功',
                'report': report.analysis_report,
                'completed_at': report.generation_completed_at
            }
            
        except Exception as e:
            logger.error(f"生成AI报告失败: {stock_code}, 错误: {e}")
            
            # 更新失败状态
            if report:
                report.report_status = 'failed'
                report.generation_error = str(e)
                self.db.commit()
            
            return {
                'status': 'failed',
                'message': f'AI报告生成失败: {str(e)}',
                'error': str(e)
            }
    
    def update_report_content(self, stock_code: str, content: str) -> AIReport:
        """
        更新报告内容（用户编辑后保存）
        
        Args:
            stock_code: 股票代码
            content: 更新后的内容
            
        Returns:
            更新后的AIReport对象
        """
        try:
            report = self.get_report(stock_code)
            if not report:
                raise ValueError(f"报告不存在: {stock_code}")
            
            report.analysis_report = content
            report.updated_at = datetime.now()
            self.db.commit()
            self.db.refresh(report)
            
            logger.info(f"更新报告内容: {stock_code}")
            return report
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"更新报告内容失败: {stock_code}, 错误: {e}")
            raise
    
    def _extract_technical_indicators(self, stock_code: str) -> Optional[Dict[str, Any]]:
        """
        从数据库提取技术指标数据
        
        Args:
            stock_code: 股票代码
            
        Returns:
            技术指标数据字典
        """
        try:
            # 从数据库获取K线数据
            import pandas as pd
            from app.services.technical_service import TechnicalIndicatorService
            
            # 获取最近100天的K线数据
            kline_data = self.db.query(StockKlineData).filter(
                StockKlineData.stock_code == stock_code,
                StockKlineData.period == 'daily'
            ).order_by(StockKlineData.trade_date.desc()).limit(100).all()
            
            if not kline_data or len(kline_data) < 30:
                logger.warning(f"K线数据不足: {stock_code}, 数量: {len(kline_data) if kline_data else 0}")
                return None
            
            # 转换为DataFrame（倒序排列，日期从旧到新）
            df = pd.DataFrame([{
                'trade_date': item.trade_date,
                'open': float(item.open_price),
                'high': float(item.high_price),
                'low': float(item.low_price),
                'close': float(item.close_price),
                'volume': float(item.volume)
            } for item in reversed(kline_data)])
            
            # 计算技术指标
            tech_service = TechnicalIndicatorService()
            indicators = tech_service.calculate_indicators(
                df, 
                indicators=['MACD', 'RSI', 'KDJ', 'BOLL']
            )
            
            return indicators
            
        except Exception as e:
            logger.error(f"提取技术指标失败: {stock_code}, 错误: {e}")
            return None
    
    def _get_current_price(self, stock_code: str) -> float:
        """
        获取当前价格（最新收盘价）
        
        Args:
            stock_code: 股票代码
            
        Returns:
            当前价格
        """
        try:
            latest_kline = self.db.query(StockKlineData).filter(
                StockKlineData.stock_code == stock_code,
                StockKlineData.period == 'daily'
            ).order_by(StockKlineData.trade_date.desc()).first()
            
            if latest_kline:
                return float(latest_kline.close_price)
            
            return 0.0
            
        except Exception as e:
            logger.error(f"获取当前价格失败: {stock_code}, 错误: {e}")
            return 0.0
    
    def _build_analysis_prompt(
        self,
        stock_code: str,
        stock_name: str,
        indicator_data: Dict[str, Any],
        current_price: float
    ) -> str:
        """
        构建专业的技术分析提示词
        使用15年经验证券分析师角色模板
        
        Args:
            stock_code: 股票代码
            stock_name: 股票名称
            indicator_data: 技术指标数据 (Dict[str, IndicatorResult])
            current_price: 当前价格
            
        Returns:
            专业提示词字符串
        """
        from datetime import datetime
        
        # 获取分析基准日
        analysis_date = datetime.now().strftime('%Y年%m月%d日')
        
        # 提取最新指标值（从IndicatorResult对象）
        macd = indicator_data.get('MACD')
        rsi = indicator_data.get('RSI')
        kdj = indicator_data.get('KDJ')
        boll = indicator_data.get('BOLL')
        
        # MACD: metadata中包含macd_line, signal_line, histogram
        macd_line = 0.0
        signal_line = 0.0
        histogram = 0.0
        macd_status = "MACD数据不足，无法分析"
        
        if macd and macd.metadata:
            macd_values = macd.metadata.get('macd_line', [])
            signal_values = macd.metadata.get('signal_line', [])
            histogram_values = macd.metadata.get('histogram', [])
            
            if macd_values and len(macd_values) > 0:
                try:
                    macd_line = float(macd_values[-1])
                except (ValueError, TypeError):
                    macd_line = 0.0
            if signal_values and len(signal_values) > 0:
                try:
                    signal_line = float(signal_values[-1])
                except (ValueError, TypeError):
                    signal_line = 0.0
            if histogram_values and len(histogram_values) > 0:
                try:
                    histogram = float(histogram_values[-1])
                except (ValueError, TypeError):
                    histogram = 0.0
            
            # 生成MACD状态描述
            macd_status = self._generate_macd_status_description(macd_line, signal_line, histogram)
        
        # RSI: 计算多周期RSI (6日、12日、24日)
        rsi6 = 50.0
        rsi12 = 50.0
        rsi24 = 50.0
        rsi_status = "RSI数据不足，无法分析"
        
        if rsi and rsi.metadata:
            # 从K线数据计算多周期RSI
            close_prices = rsi.metadata.get('close_prices', [])
            if close_prices and len(close_prices) >= 24:
                rsi6 = self._calculate_rsi(close_prices, 6)
                rsi12 = self._calculate_rsi(close_prices, 12)
                rsi24 = self._calculate_rsi(close_prices, 24)
                rsi_status = self._generate_rsi_status_description(rsi6, rsi12, rsi24)
        
        # KDJ: metadata中包含k_values, d_values, j_values
        k_value = 50.0
        d_value = 50.0
        j_value = 50.0
        kdj_status = "KDJ数据不足，无法分析"
        
        if kdj and kdj.metadata:
            k_values = kdj.metadata.get('k_values', [])
            d_values = kdj.metadata.get('d_values', [])
            j_values = kdj.metadata.get('j_values', [])
            
            if k_values and len(k_values) > 0:
                try:
                    k_value = float(k_values[-1])
                except (ValueError, TypeError):
                    k_value = 50.0
            if d_values and len(d_values) > 0:
                try:
                    d_value = float(d_values[-1])
                except (ValueError, TypeError):
                    d_value = 50.0
            if j_values and len(j_values) > 0:
                try:
                    j_value = float(j_values[-1])
                except (ValueError, TypeError):
                    j_value = 50.0
            
            kdj_status = self._generate_kdj_status_description(k_value, d_value, j_value)
        
        # BOLL: metadata中包含upper_band, middle_band, lower_band
        upper_band = current_price * 1.02
        middle_band = current_price
        lower_band = current_price * 0.98
        boll_status = "BOLL数据不足，无法分析"
        
        if boll and boll.metadata:
            upper_values = boll.metadata.get('upper_band', [])
            middle_values = boll.metadata.get('middle_band', [])
            lower_values = boll.metadata.get('lower_band', [])
            
            if upper_values and len(upper_values) > 0:
                try:
                    upper_band = float(upper_values[-1])
                except (ValueError, TypeError):
                    upper_band = current_price * 1.02
            if middle_values and len(middle_values) > 0:
                try:
                    middle_band = float(middle_values[-1])
                except (ValueError, TypeError):
                    middle_band = current_price
            if lower_values and len(lower_values) > 0:
                try:
                    lower_band = float(lower_values[-1])
                except (ValueError, TypeError):
                    lower_band = current_price * 0.98
            
            boll_status = self._generate_boll_status_description(upper_band, middle_band, lower_band, current_price)
        
        # 构建专业提示词
        prompt = f"""角色：你是一名拥有15年经验的首席证券分析师，精通技术分析、量化交易和行为金融学。你的风格严谨、客观，善于用数据说话，同时能给出清晰的操作建议。

任务：请根据我提供的【股票基本信息】和【技术指标数据】，以纯Markdown格式生成一份专业的技术分析报告。

【股票基本信息】
- 股票名称/代码：{stock_name} {stock_code}
- 当前价格：{current_price:.2f}
- 分析基准日：{analysis_date}

【技术指标数据】
请严格按照以下格式提供数据，确保AI准确理解：

MACD (Moving Average Convergence Divergence)**
    DIF (快线)： {macd_line:.4f}
    DEA (慢线)： {signal_line:.4f}
    MACD (柱状线)： {histogram:.4f}
    状态描述：{macd_status}

RSI (Relative Strength Index)**
    6日RSI： {rsi6:.2f}
    12日RSI： {rsi12:.2f}
    24日RSI： {rsi24:.2f}
    状态描述： {rsi_status}

KDJ (随机指标)
    K值： {k_value:.2f}
    D值： {d_value:.2f}
    J值： {j_value:.2f}
    状态描述： {kdj_status}

BOLL (布林带)
    上轨： {upper_band:.2f}
    中轨： {middle_band:.2f}
    下轨： {lower_band:.2f}
    股价相对位置： {current_price:.2f}
    状态描述：{boll_status}

请基于以上数据，撰写一份结构完整的技术分析报告，内容必须包括以下四个部分：
一、基本面分析
1. 公司所属板块与行业地位
   - 判断公司所属行业（如科技、消费、新能源等）及细分板块  
   - 分析行业周期性与政策影响  

2. 运营状况评估 
   - 财务健康度：根据公开数据推测（如有市值、估值可参考）  
   - 盈利能力：若数据包含市值/财报信息，计算ROE、毛利率等  
   - 风险提示：是否存在异常波动或成交量异动  

3. 未来前景推断  
   - 结合行业趋势、技术面与资金流动作出前景展望  

二、经典技术分析请求
1. 趋势分析指标  
   - 移动平均线（MA5、MA20、MA60）  
   - 布林带（Bollinger Bands）分析价格通道与波动率  

2. 动量与强弱指标  
   - 相对强弱指数（RSI）判断超买/超卖  
   - 平滑异同移动平均线（MACD）分析金叉/死叉信号  

3. 成交量与价格关系  
   - 量价配合分析（上涨放量/下跌缩量）  
   - 能量潮（OBV）验证趋势强度  

4. 关键价位识别  
   - 支撑位与阻力位（通过近期高低点、成交密集区判断）  

三、操作指南请求
1. 买入策略  
   - 理想买入价位：结合支撑位、均线黏合区、RSI超卖区域  
   - 买入时机：出现量价配合的突破信号或MACD底背离时  

2. 卖出策略（针对持有者）  
   - 止盈价位：靠近阻力位、RSI超买区域或出现放量滞涨时  
   - 止损价位：跌破关键支撑位或趋势线破位时  

3. 风险提示  
   - 注明分析基于历史数据，实际操作需结合市场动态  

四、长期波段操作策略请求
1. 波段买卖逻辑  
   - 买入区间：在中期支撑位（如MA60）或布林带下轨附近分批建仓  
   - 卖出区间：在阻力位或布林带上轨附近分批减仓  

2. 持仓管理建议  
   - 底仓保留比例建议（如50%），剩余资金用于波段操作  
   - 动态调整策略（如趋势破位时暂停波段）  

3. 最大化收益要点  
   - 利用周线/月线趋势确认大方向  
   - 结合成交量与指标背离捕捉转折点  

六、输出格式要求
请按以下结构输出分析报告：  
```
1. 数据概览  
   - 统计摘要（时间范围、价格区间、日均成交量）  

2. 基本面推断  
   - 行业板块分析  
   - 运营与风险提示  

3. 技术分析详情  
   - 趋势与动量指标信号  
   - 关键价位图表（文字描述或ASCII示意图）  

4. 操作指南  
   - 买入/卖出价位表格  
   - 风险控制建议  

5. 长期波段策略  
   - 波段区间示意图  
   - 资金管理建议  
```
   """
        
        return prompt
    
    def _calculate_rsi(self, prices: list, period: int) -> float:
        """
        计算RSI指标
        
        Args:
            prices: 收盘价列表
            period: RSI周期
            
        Returns:
            RSI值
        """
        if len(prices) < period + 1:
            return 50.0
        
        gains = 0
        losses = 0
        
        for i in range(1, period + 1):
            change = prices[i] - prices[i - 1]
            if change > 0:
                gains += change
            else:
                losses += abs(change)
        
        if losses == 0:
            return 100.0
        if gains == 0:
            return 0.0
        
        rs = gains / losses
        return 100 - (100 / (1 + rs))
    
    def _generate_macd_status_description(self, dif: float, dea: float, histogram: float) -> str:
        """
        生成MACD状态描述
        """
        if dif > dea and histogram > 0:
            return "DIF在零轴上方上穿DEA形成金叉，MACD柱状线翻红，显示多头力量增强"
        elif dif < dea and histogram < 0:
            return "DIF在零轴下方下穿DEA形成死叉，MACD柱状线翻绿，显示空头力量增强"
        elif dif > dea and histogram < 0:
            return "DIF与DEA在零轴下方金叉且柱状线翻红，显示空头力量减弱，多头开始反击"
        elif dif < dea and histogram > 0:
            return "DIF与DEA在零轴上方死叉且柱状线翻绿，显示多头力量减弱，空头开始反击"
        elif dif > 0 and dea > 0:
            return "DIF与DEA均在零轴上方运行，显示多头趋势持续"
        elif dif < 0 and dea < 0:
            return "DIF与DEA均在零轴下方运行，显示空头趋势持续"
        else:
            return "DIF与DEA在零轴附近震荡，显示多空力量相对平衡"
    
    def _generate_rsi_status_description(self, rsi6: float, rsi12: float, rsi24: float) -> str:
        """
        生成RSI状态描述
        """
        if rsi6 > 70 and rsi12 > 70:
            return "6日RSI和12日RSI均位于70超买区上方，显示短期超买严重，存在回调风险"
        elif rsi6 < 30 and rsi12 < 30:
            return "6日RSI和12日RSI均位于30超卖区下方，显示短期超卖严重，存在反弹机会"
        elif rsi6 > rsi12 and rsi12 > rsi24:
            return "三线呈多头排列，6日RSI位于70超买区上方并开始拐头，显示短期强势但需警惕回调"
        elif rsi6 < rsi12 and rsi12 < rsi24:
            return "三线呈空头排列，6日RSI位于30超卖区下方并开始拐头，显示短期弱势但存在反弹机会"
        elif rsi6 >= 40 and rsi6 <= 60 and rsi12 >= 40 and rsi12 <= 60:
            return "三线均处于40-60的平衡区域，显示多空力量相对均衡"
        else:
            return "RSI指标显示多空力量在转换过程中，需要进一步观察确认"
    
    def _generate_kdj_status_description(self, k: float, d: float, j: float) -> str:
        """
        生成KDJ状态描述
        """
        if k > 80 and d > 80 and j > 80:
            return "K、D、J三线均高于80，进入超买区域，显示短期上涨动能过强，存在回调风险"
        elif k < 20 and d < 20 and j < 20:
            return "K、D、J三线均低于20，进入超卖区域，显示短期下跌动能过强，存在反弹机会"
        elif j > k and k > d:
            return "J线从下方快速上穿K、D线形成金叉，显示短期上涨动能增强"
        elif j < k and k < d:
            return "J线从上方快速下穿K、D线形成死叉，显示短期下跌动能增强"
        elif k > d and j > k:
            return "K线上穿D线形成金叉，J线位于K线上方，显示短期趋势转强"
        elif k < d and j < k:
            return "K线下穿D线形成死叉，J线位于K线下方，显示短期趋势转弱"
        else:
            return "K、D、J三线在50附近震荡，显示短期趋势不明朗，需要进一步观察"
    
    def _generate_boll_status_description(self, upper: float, middle: float, lower: float, current_price: float) -> str:
        """
        生成BOLL状态描述
        """
        band_position = (current_price - lower) / (upper - lower)
        
        if current_price > upper:
            return "股价突破上轨运行，布林带开口扩张，显示强势上涨但需警惕回调"
        elif current_price < lower:
            return "股价跌破下轨运行，布林带开口扩张，显示弱势下跌但存在反弹机会"
        elif current_price > middle and band_position > 0.7:
            return "股价紧贴上轨运行，布林带开口极度扩张，显示强势但超买风险增加"
        elif current_price < middle and band_position < 0.3:
            return "股价紧贴下轨运行，布林带开口极度扩张，显示弱势但超卖机会增加"
        elif current_price > middle:
            return "股价在中轨上方运行，显示多头趋势持续"
        elif current_price < middle:
            return "股价在中轨下方运行，显示空头趋势持续"
        else:
            return "股价在中轨附近震荡，显示多空力量相对平衡"
    
    def get_or_create_industry_report(self, industry_id: str, industry_name: str) -> AIReport:
        """
        获取或创建行业报告记录
        
        Args:
            industry_id: 行业ID（英文），存储在stock_code字段
            industry_name: 行业中文名称，存储在stock_name字段
            
        Returns:
            AIReport对象
        """
        try:
            # 先尝试通过industry_id（存储在stock_code）查询
            report = self.db.query(AIReport).filter(
                AIReport.stock_code == industry_id
            ).first()
            
            if report:
                return report
            
            # 如果不存在，创建新记录
            report = AIReport(
                stock_code=industry_id,
                stock_name=industry_name,
                report_status='empty'
            )
            self.db.add(report)
            self.db.commit()
            self.db.refresh(report)
            
            logger.info(f"创建行业报告记录: {industry_id} ({industry_name})")
            return report
            
        except IntegrityError:
            # 如果并发创建导致冲突，获取现有记录
            self.db.rollback()
            return self.db.query(AIReport).filter(
                AIReport.stock_code == industry_id
            ).first()
        except Exception as e:
            self.db.rollback()
            logger.error(f"获取或创建行业报告失败: {industry_id}, 错误: {e}")
            raise
    
    def update_industry_report(self, industry_id: str, report_content: str, industry_name: str = None) -> AIReport:
        """
        更新行业报告内容（如果不存在则创建）
        
        Args:
            industry_id: 行业ID（英文），对应stock_code字段
            report_content: 报告内容（Markdown格式）
            industry_name: 行业中文名称（可选，创建新记录时需要）
            
        Returns:
            更新后的AIReport对象
        """
        try:
            report = self.db.query(AIReport).filter(
                AIReport.stock_code == industry_id
            ).first()
            
            if not report:
                # 如果记录不存在，创建新记录
                if not industry_name:
                    raise ValueError(f"创建新行业报告需要提供industry_name参数: {industry_id}")
                
                logger.info(f"行业报告不存在，创建新记录: {industry_id} ({industry_name})")
                report = AIReport(
                    stock_code=industry_id,
                    stock_name=industry_name,
                    analysis_report=report_content,
                    report_status='completed'
                )
                self.db.add(report)
            else:
                # 更新现有记录
                report.analysis_report = report_content
                report.report_status = 'completed'
                report.generation_error = None  # 清除之前的错误信息
                report.generation_completed_at = datetime.now()
                report.updated_at = datetime.now()
            
            self.db.commit()
            self.db.refresh(report)
            
            logger.info(f"保存行业报告内容成功: {industry_id}")
            return report
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"保存行业报告内容失败: {industry_id}, 错误: {e}")
            raise
    
    def get_industry_report_by_name(self, industry_name: str) -> Optional[AIReport]:
        """
        通过行业名称获取报告
        
        Args:
            industry_name: 行业中文名称
            
        Returns:
            AIReport对象，如果不存在返回None
        """
        try:
            report = self.db.query(AIReport).filter(
                AIReport.stock_name == industry_name
            ).first()
            
            return report
            
        except Exception as e:
            logger.error(f"通过行业名称获取报告失败: {industry_name}, 错误: {e}")
            raise

