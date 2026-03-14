"""
AkShare IP封禁解除工具
=====================

功能：
1. 诊断当前IP封禁状态
2. 测试AkShare API是否可用
3. 重置封禁检测状态
4. 提供解除封禁的建议
"""

import asyncio
import sys
import os
from datetime import datetime, timedelta

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine
from app.core.config import settings
from sqlalchemy.orm import Session
import akshare as ak
import pandas as pd
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AkShareUnbanTool:
    """AkShare解除封禁工具"""
    
    def __init__(self):
        self.test_stock_code = "000001"  # 测试用的股票代码（平安银行）
        self.ban_detector = None
        
        # 初始化IP封禁检测器
        try:
            from app.services.ip_ban_detector import IPBanDetector
            self.ban_detector = IPBanDetector()
        except Exception as e:
            logger.warning(f"无法初始化IP封禁检测器: {e}")
    
    def diagnose_ban_status(self) -> dict:
        """诊断当前封禁状态"""
        print("\n" + "="*60)
        print("1. 诊断IP封禁状态")
        print("="*60)
        
        status = {
            "detector_status": None,
            "test_result": None,
            "recommendations": []
        }
        
        # 检查检测器状态
        if self.ban_detector:
            detector_status = self.ban_detector.get_ban_status()
            status["detector_status"] = detector_status
            
            print(f"\n封禁检测器状态:")
            print(f"  - 是否被封禁: {detector_status.get('is_banned', False)}")
            if detector_status.get('ban_detected_at'):
                print(f"  - 封禁检测时间: {detector_status['ban_detected_at']}")
            print(f"  - 恢复尝试次数: {detector_status.get('ban_recovery_attempts', 0)}")
        else:
            print("⚠️ 封禁检测器未初始化")
        
        return status
    
    async def test_akshare_api(self) -> dict:
        """测试AkShare API是否可用"""
        print("\n" + "="*60)
        print("2. 测试AkShare API可用性")
        print("="*60)
        
        test_results = {
            "spot_data": False,
            "hist_data": False,
            "balance_sheet": False,
            "profit_sheet": False,
            "errors": []
        }
        
        # 测试1: 实时行情数据
        print(f"\n测试1: 获取实时行情数据...")
        try:
            spot_data = ak.stock_zh_a_spot_em()
            if spot_data is not None and not spot_data.empty:
                print(f"  ✅ 成功 - 获取到 {len(spot_data)} 条数据")
                test_results["spot_data"] = True
            else:
                print(f"  ❌ 失败 - 返回空数据")
                test_results["errors"].append("实时行情数据返回空")
        except Exception as e:
            error_msg = str(e)
            print(f"  ❌ 失败 - {error_msg[:100]}")
            test_results["errors"].append(f"实时行情: {error_msg}")
            
            # 检查是否是封禁特征
            if "invalid literal" in error_msg.lower() or "int()" in error_msg.lower():
                print(f"  ⚠️ 检测到可能的IP封禁特征（HTML错误页面）")
        
        # 测试2: 历史K线数据
        print(f"\n测试2: 获取历史K线数据（{self.test_stock_code}）...")
        try:
            hist_data = ak.stock_zh_a_hist(
                symbol=self.test_stock_code,
                period="daily",
                adjust="qfq"
            )
            if hist_data is not None and not hist_data.empty:
                print(f"  ✅ 成功 - 获取到 {len(hist_data)} 条数据")
                test_results["hist_data"] = True
            else:
                print(f"  ❌ 失败 - 返回空数据")
                test_results["errors"].append("历史K线数据返回空")
        except Exception as e:
            error_msg = str(e)
            print(f"  ❌ 失败 - {error_msg[:100]}")
            test_results["errors"].append(f"历史K线: {error_msg}")
            
            if "invalid literal" in error_msg.lower() or "int()" in error_msg.lower():
                print(f"  ⚠️ 检测到可能的IP封禁特征（HTML错误页面）")
        
        # 测试3: 资产负债表
        print(f"\n测试3: 获取资产负债表数据（{self.test_stock_code}）...")
        try:
            balance_sheet = ak.stock_balance_sheet_by_report_em(symbol=self.test_stock_code)
            if balance_sheet is not None and not balance_sheet.empty:
                print(f"  ✅ 成功 - 获取到 {len(balance_sheet)} 条数据")
                test_results["balance_sheet"] = True
            else:
                print(f"  ❌ 失败 - 返回空数据")
                test_results["errors"].append("资产负债表返回空")
        except Exception as e:
            error_msg = str(e)
            print(f"  ❌ 失败 - {error_msg[:100]}")
            test_results["errors"].append(f"资产负债表: {error_msg}")
            
            if "invalid literal" in error_msg.lower() or "int()" in error_msg.lower():
                print(f"  ⚠️ 检测到可能的IP封禁特征（HTML错误页面）")
        
        # 测试4: 利润表
        print(f"\n测试4: 获取利润表数据（{self.test_stock_code}）...")
        try:
            profit_sheet = ak.stock_profit_sheet_by_report_em(symbol=self.test_stock_code)
            if profit_sheet is not None and not profit_sheet.empty:
                print(f"  ✅ 成功 - 获取到 {len(profit_sheet)} 条数据")
                test_results["profit_sheet"] = True
            else:
                print(f"  ❌ 失败 - 返回空数据")
                test_results["errors"].append("利润表返回空")
        except Exception as e:
            error_msg = str(e)
            print(f"  ❌ 失败 - {error_msg[:100]}")
            test_results["errors"].append(f"利润表: {error_msg}")
            
            if "invalid literal" in error_msg.lower() or "int()" in error_msg.lower():
                print(f"  ⚠️ 检测到可能的IP封禁特征（HTML错误页面）")
        
        # 统计成功率
        success_count = sum([
            test_results["spot_data"],
            test_results["hist_data"],
            test_results["balance_sheet"],
            test_results["profit_sheet"]
        ])
        success_rate = (success_count / 4) * 100
        
        print(f"\n测试结果汇总:")
        print(f"  成功率: {success_count}/4 ({success_rate:.1f}%)")
        
        if success_rate == 0:
            print(f"  ⚠️ 所有测试均失败，IP可能已被封禁")
        elif success_rate < 50:
            print(f"  ⚠️ 大部分测试失败，IP可能部分被封禁")
        elif success_rate < 100:
            print(f"  ⚠️ 部分测试失败，某些API可能不可用")
        else:
            print(f"  ✅ 所有测试通过，API可用")
        
        return test_results
    
    def reset_ban_detector(self):
        """重置封禁检测器状态"""
        print("\n" + "="*60)
        print("3. 重置封禁检测器状态")
        print("="*60)
        
        if not self.ban_detector:
            print("⚠️ 封禁检测器未初始化，无法重置")
            return False
        
        old_status = self.ban_detector.get_ban_status()
        print(f"\n当前状态: 是否被封禁 = {old_status.get('is_banned', False)}")
        
        # 重置状态
        self.ban_detector._mark_recovered()
        new_status = self.ban_detector.get_ban_status()
        
        print(f"重置后状态: 是否被封禁 = {new_status.get('is_banned', False)}")
        print("✅ 封禁检测器状态已重置")
        
        return True
    
    def provide_recommendations(self, test_results: dict):
        """提供解除封禁的建议"""
        print("\n" + "="*60)
        print("4. 解除封禁建议")
        print("="*60)
        
        success_rate = (sum([
            test_results["spot_data"],
            test_results["hist_data"],
            test_results["balance_sheet"],
            test_results["profit_sheet"]
        ]) / 4) * 100
        
        recommendations = []
        
        if success_rate == 0:
            print("\n⚠️ 所有API测试均失败，IP很可能已被封禁")
            print("\n建议方案（按优先级排序）:")
            print("\n1. 【等待自动恢复】")
            print("   - AkShare的IP封禁通常是临时的（几小时到几天）")
            print("   - 建议等待 2-24 小时后重试")
            print("   - 期间可以使用备用数据源（TuShare）")
            
            print("\n2. 【更换网络/IP地址】")
            print("   - 如果使用家庭网络，尝试重启路由器获取新IP")
            print("   - 如果使用移动网络，尝试切换WiFi或使用手机热点")
            print("   - 如果使用VPN，尝试更换VPN节点")
            
            print("\n3. 【使用代理】")
            print("   - 配置HTTP/HTTPS代理")
            print("   - 在 config.json 中设置:")
            print("     \"akshare_anti_ban\": {")
            print("       \"proxy_enabled\": true,")
            print("       \"proxy_config_file\": \"config/proxy_config.json\"")
            print("     }")
            
            print("\n4. 【使用备用数据源】")
            print("   - 系统已自动切换到TuShare作为备用")
            print("   - 确保已配置 TUSHARE_TOKEN")
            print("   - 在 config.json 中设置: \"TUSHARE_TOKEN\": \"your_token\"")
            
            print("\n5. 【降低请求频率】")
            print("   - 检查是否有程序在频繁请求AkShare")
            print("   - 增加请求间隔时间")
            print("   - 启用缓存以减少实时请求")
            
        elif success_rate < 50:
            print("\n⚠️ 部分API失败，可能是部分封禁或网络问题")
            print("\n建议:")
            print("1. 等待一段时间后重试失败的API")
            print("2. 检查网络连接是否稳定")
            print("3. 使用成功的API作为临时替代方案")
            
        elif success_rate < 100:
            print("\n⚠️ 部分API可用，某些功能可能受限")
            print("\n建议:")
            print("1. 优先使用可用的API")
            print("2. 对于失败的API，等待一段时间后重试")
            print("3. 检查是否有特定API的限制")
            
        else:
            print("\n✅ API测试全部通过，未检测到封禁")
            print("\n如果系统仍提示封禁，可能是:")
            print("1. 封禁检测器误判 - 已提供重置功能")
            print("2. 特定股票代码的问题 - 尝试其他股票代码")
            print("3. 缓存问题 - 清除缓存后重试")
    
    async def run_full_diagnosis(self):
        """运行完整诊断"""
        print("\n" + "="*60)
        print("AkShare IP封禁诊断工具")
        print("="*60)
        
        # 1. 诊断封禁状态
        status = self.diagnose_ban_status()
        
        # 2. 测试API可用性
        test_results = await self.test_akshare_api()
        
        # 3. 提供建议
        self.provide_recommendations(test_results)
        
        # 4. 询问是否重置检测器
        if status.get("detector_status") and status["detector_status"].get("is_banned"):
            print("\n" + "="*60)
            response = input("\n是否重置封禁检测器状态？(y/n): ").strip().lower()
            if response == 'y':
                self.reset_ban_detector()
        
        print("\n" + "="*60)
        print("诊断完成")
        print("="*60 + "\n")
        
        return {
            "status": status,
            "test_results": test_results
        }


async def main():
    """主函数"""
    tool = AkShareUnbanTool()
    
    try:
        await tool.run_full_diagnosis()
    except KeyboardInterrupt:
        print("\n\n⚠️ 操作被用户中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ 诊断过程出错: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
