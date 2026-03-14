"""
简单的AkShare API测试
===================

直接测试AkShare API，不通过服务层
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import akshare as ak
import pandas as pd
import time

def test_akshare_apis():
    """测试AkShare各个API"""
    print("\n" + "="*60)
    print("简单AkShare API测试")
    print("="*60 + "\n")
    
    stock_code = "000063"
    test_results = {}
    
    # 测试1: 历史K线数据
    print(f"测试1: 获取历史K线数据 ({stock_code})...")
    try:
        hist_data = ak.stock_zh_a_hist(
            symbol=stock_code,
            period="daily",
            adjust="qfq"
        )
        if hist_data is not None and not hist_data.empty:
            print(f"  ✅ 成功 - 获取到 {len(hist_data)} 条数据")
            print(f"     最新日期: {hist_data.iloc[-1]['日期'] if '日期' in hist_data.columns else 'N/A'}")
            test_results['hist'] = True
        else:
            print(f"  ❌ 失败 - 返回空数据")
            test_results['hist'] = False
    except Exception as e:
        print(f"  ❌ 失败 - {str(e)[:150]}")
        test_results['hist'] = False
    
    time.sleep(2)  # 延迟2秒
    
    # 测试2: 资产负债表
    print(f"\n测试2: 获取资产负债表 ({stock_code})...")
    try:
        balance_sheet = ak.stock_balance_sheet_by_report_em(symbol=stock_code)
        if balance_sheet is not None and not balance_sheet.empty:
            print(f"  ✅ 成功 - 获取到 {len(balance_sheet)} 条数据")
            print(f"     字段数量: {len(balance_sheet.columns)}")
            print(f"     前5个字段: {list(balance_sheet.columns[:5])}")
            test_results['balance'] = True
        else:
            print(f"  ❌ 失败 - 返回空数据或None")
            test_results['balance'] = False
    except Exception as e:
        error_msg = str(e)
        print(f"  ❌ 失败 - {error_msg[:150]}")
        if "NoneType" in error_msg:
            print(f"     ⚠️ 检测到NoneType错误，可能是API返回了None")
        test_results['balance'] = False
    
    time.sleep(2)  # 延迟2秒
    
    # 测试3: 利润表
    print(f"\n测试3: 获取利润表 ({stock_code})...")
    try:
        profit_sheet = ak.stock_profit_sheet_by_report_em(symbol=stock_code)
        if profit_sheet is not None and not profit_sheet.empty:
            print(f"  ✅ 成功 - 获取到 {len(profit_sheet)} 条数据")
            print(f"     字段数量: {len(profit_sheet.columns)}")
            test_results['profit'] = True
        else:
            print(f"  ❌ 失败 - 返回空数据或None")
            test_results['profit'] = False
    except Exception as e:
        error_msg = str(e)
        print(f"  ❌ 失败 - {error_msg[:150]}")
        if "NoneType" in error_msg:
            print(f"     ⚠️ 检测到NoneType错误，可能是API返回了None")
        test_results['profit'] = False
    
    time.sleep(2)  # 延迟2秒
    
    # 测试4: 实时行情（如果可用）
    print(f"\n测试4: 获取实时行情数据...")
    try:
        spot_data = ak.stock_zh_a_spot_em()
        if spot_data is not None and not spot_data.empty:
            print(f"  ✅ 成功 - 获取到 {len(spot_data)} 条数据")
            # 查找测试股票
            stock_row = spot_data[spot_data['代码'] == stock_code]
            if not stock_row.empty:
                print(f"     找到股票 {stock_code} 的实时数据")
            test_results['spot'] = True
        else:
            print(f"  ❌ 失败 - 返回空数据")
            test_results['spot'] = False
    except Exception as e:
        error_msg = str(e)
        print(f"  ❌ 失败 - {error_msg[:150]}")
        test_results['spot'] = False
    
    # 汇总结果
    print("\n" + "="*60)
    print("测试结果汇总")
    print("="*60)
    
    success_count = sum(1 for v in test_results.values() if v)
    total_count = len(test_results)
    success_rate = (success_count / total_count) * 100 if total_count > 0 else 0
    
    print(f"\n成功率: {success_count}/{total_count} ({success_rate:.1f}%)")
    
    print("\n详细结果:")
    for api_name, success in test_results.items():
        status = "✅" if success else "❌"
        print(f"  {status} {api_name}: {'成功' if success else '失败'}")
    
    print("\n" + "="*60)
    
    if success_rate == 100:
        print("✅ 所有API测试通过，AkShare可以正常使用！")
    elif success_rate >= 50:
        print("⚠️ 部分API可用，可以使用成功的API")
    else:
        print("❌ 大部分API失败，建议:")
        print("   1. 等待一段时间后重试")
        print("   2. 检查网络连接")
        print("   3. 使用备用数据源（TuShare）")
    
    print("="*60 + "\n")
    
    return test_results


if __name__ == "__main__":
    try:
        results = test_akshare_apis()
    except KeyboardInterrupt:
        print("\n\n⚠️ 测试被中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ 测试异常: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
