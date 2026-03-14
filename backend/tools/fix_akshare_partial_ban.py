"""
修复AkShare部分封禁问题
=====================

针对部分API失败的情况，提供修复方案
"""

import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.akshare_service import AkShareService
from sqlalchemy import create_engine
from app.core.config import settings
from sqlalchemy.orm import Session
import akshare as ak
import time


async def test_with_retry(api_func, *args, max_retries=3, delay=2, **kwargs):
    """带重试的API测试"""
    for attempt in range(max_retries):
        try:
            result = api_func(*args, **kwargs)
            if result is not None:
                if hasattr(result, 'empty'):
                    if not result.empty:
                        return result, True
                else:
                    return result, True
            if attempt < max_retries - 1:
                print(f"  尝试 {attempt + 1}/{max_retries} 失败，等待 {delay} 秒后重试...")
                await asyncio.sleep(delay)
        except Exception as e:
            error_msg = str(e)
            if attempt < max_retries - 1:
                print(f"  尝试 {attempt + 1}/{max_retries} 失败: {error_msg[:80]}...")
                print(f"  等待 {delay} 秒后重试...")
                await asyncio.sleep(delay)
            else:
                return None, False
    return None, False


async def fix_partial_ban():
    """修复部分封禁问题"""
    print("\n" + "="*60)
    print("AkShare部分封禁修复工具")
    print("="*60 + "\n")
    
    stock_code = "000063"
    
    print("方案1: 使用AkShareService（带防护机制）")
    print("-" * 60)
    
    engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
    db = Session(engine)
    
    try:
        service = AkShareService(db=db)
        
        # 增加超时和重试
        service.timeout = 60  # 增加超时到60秒
        service.max_retries = 5  # 增加重试次数
        service.retry_delay = 3  # 增加重试延迟
        
        print(f"\n正在获取股票 {stock_code} 的财务数据（使用防护机制）...")
        
        try:
            data = await service.get_financial_data(stock_code)
            
            # 检查关键字段
            key_fields = {
                'market_cap': '股票总市值',
                'net_profit': '净利润',
                'fixed_assets': '固定资产',
                'cash_and_equivalents': '货币资金',
                'accounts_receivable': '应收账款',
                'current_liabilities': '流动负债'
            }
            
            print("\n✅ 数据获取成功！")
            print("\n关键字段:")
            success_count = 0
            for field, name in key_fields.items():
                value = data.get(field)
                if value is not None and value != 0:
                    print(f"  ✅ {name}: {value}")
                    success_count += 1
                else:
                    print(f"  ❌ {name}: 未获取到")
            
            print(f"\n字段完整度: {success_count}/{len(key_fields)}")
            
            if success_count >= len(key_fields) * 0.7:
                print("\n✅ 使用AkShareService成功获取数据！")
                print("建议: 继续使用AkShareService，它已包含防护机制")
                return True
            else:
                print("\n⚠️ 部分数据缺失，尝试其他方案...")
                
        except Exception as e:
            print(f"\n❌ AkShareService获取失败: {str(e)[:200]}")
    
    finally:
        db.close()
    
    print("\n" + "="*60)
    print("方案2: 直接调用AkShare API（带重试）")
    print("-" * 60)
    
    print(f"\n测试1: 获取资产负债表（{stock_code}）...")
    result, success = await test_with_retry(
        ak.stock_balance_sheet_by_report_em,
        symbol=stock_code,
        max_retries=3,
        delay=3
    )
    
    if success:
        print(f"  ✅ 成功 - 获取到 {len(result)} 条数据")
    else:
        print(f"  ❌ 失败 - 多次重试后仍无法获取")
    
    print(f"\n测试2: 获取利润表（{stock_code}）...")
    result, success = await test_with_retry(
        ak.stock_profit_sheet_by_report_em,
        symbol=stock_code,
        max_retries=3,
        delay=3
    )
    
    if success:
        print(f"  ✅ 成功 - 获取到 {len(result)} 条数据")
    else:
        print(f"  ❌ 失败 - 多次重试后仍无法获取")
    
    print("\n" + "="*60)
    print("修复建议")
    print("="*60)
    
    print("\n1. 【使用AkShareService】")
    print("   - 已包含防护机制（重试、限流、缓存）")
    print("   - 自动处理部分API失败的情况")
    print("   - 推荐使用此方法")
    
    print("\n2. 【增加延迟】")
    print("   - 在请求之间增加延迟（3-5秒）")
    print("   - 避免频繁请求导致封禁")
    
    print("\n3. 【使用备用数据源】")
    print("   - 如果AkShare部分API失败，使用TuShare作为补充")
    print("   - 系统已自动支持故障切换")
    
    print("\n4. 【等待恢复】")
    print("   - 部分API失败可能是临时的")
    print("   - 等待一段时间后重试")
    
    return False


if __name__ == "__main__":
    try:
        result = asyncio.run(fix_partial_ban())
        print("\n" + "="*60)
        if result:
            print("✅ 修复成功！")
        else:
            print("⚠️ 部分API仍不可用，建议使用备用数据源")
        print("="*60 + "\n")
    except KeyboardInterrupt:
        print("\n\n⚠️ 操作被中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ 修复过程出错: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
