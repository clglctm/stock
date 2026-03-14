"""
测试AkShare财务数据的替代方案
============================

尝试不同的API和方法获取财务数据
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
import akshare as ak
import time
from sqlalchemy import create_engine
from app.core.config import settings
from sqlalchemy.orm import Session


async def test_alternative_apis():
    """测试替代的财务数据API"""
    print("\n" + "="*60)
    print("测试AkShare财务数据替代方案")
    print("="*60 + "\n")
    
    stock_code = "000063"
    results = {}
    
    # 测试1: 财务摘要API
    print(f"测试1: 财务摘要API ({stock_code})...")
    try:
        financial_abstract = ak.stock_financial_abstract_ths(symbol=stock_code)
        if financial_abstract is not None and not financial_abstract.empty:
            print(f"  ✅ 成功 - 获取到 {len(financial_abstract)} 条数据")
            print(f"     字段: {list(financial_abstract.columns)[:5]}")
            results['abstract'] = True
        else:
            print(f"  ❌ 失败 - 返回空数据")
            results['abstract'] = False
    except Exception as e:
        print(f"  ❌ 失败 - {str(e)[:150]}")
        results['abstract'] = False
    
    await asyncio.sleep(2)
    
    # 测试2: 财务分析指标
    print(f"\n测试2: 财务分析指标 ({stock_code})...")
    try:
        indicators = ak.stock_financial_analysis_indicator(symbol=stock_code, start_year="2024")
        if indicators is not None and not indicators.empty:
            print(f"  ✅ 成功 - 获取到 {len(indicators)} 条数据")
            print(f"     字段: {list(indicators.columns)[:5]}")
            results['indicators'] = True
        else:
            print(f"  ❌ 失败 - 返回空数据")
            results['indicators'] = False
    except Exception as e:
        print(f"  ❌ 失败 - {str(e)[:150]}")
        results['indicators'] = False
    
    await asyncio.sleep(2)
    
    # 测试3: 个股信息（可能包含市值）
    print(f"\n测试3: 个股信息 ({stock_code})...")
    try:
        stock_info = ak.stock_individual_info_em(symbol=stock_code)
        if stock_info is not None and not stock_info.empty:
            print(f"  ✅ 成功 - 获取到 {len(stock_info)} 条数据")
            # 查找总市值
            if 'item' in stock_info.columns and 'value' in stock_info.columns:
                info_dict = dict(zip(stock_info['item'], stock_info['value']))
                if '总市值' in info_dict:
                    print(f"     总市值: {info_dict['总市值']}")
            results['info'] = True
        else:
            print(f"  ❌ 失败 - 返回空数据")
            results['info'] = False
    except Exception as e:
        print(f"  ❌ 失败 - {str(e)[:150]}")
        results['info'] = False
    
    await asyncio.sleep(2)
    
    # 测试4: 使用AkShareService（带防护机制）
    print(f"\n测试4: 使用AkShareService获取财务数据...")
    try:
        from app.services.akshare_service import AkShareService
        
        engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
        db = Session(engine)
        
        try:
            service = AkShareService(db=db)
            # 增加超时
            service.timeout = 60
            
            data = await service.get_financial_data(stock_code)
            
            # 检查关键字段
            key_fields = ['market_cap', 'net_profit', 'cash_and_equivalents', 
                         'accounts_receivable', 'current_liabilities']
            success_count = sum(1 for f in key_fields if data.get(f) is not None and data.get(f) != 0)
            
            if success_count > 0:
                print(f"  ✅ 成功 - 获取到 {success_count}/{len(key_fields)} 个关键字段")
                for field in key_fields:
                    value = data.get(field)
                    if value:
                        print(f"     {field}: {value}")
                results['service'] = True
            else:
                print(f"  ❌ 失败 - 未获取到关键字段")
                results['service'] = False
        finally:
            db.close()
            
    except Exception as e:
        print(f"  ❌ 失败 - {str(e)[:200]}")
        results['service'] = False
    
    # 汇总
    print("\n" + "="*60)
    print("测试结果汇总")
    print("="*60)
    
    success_count = sum(1 for v in results.values() if v)
    total_count = len(results)
    
    print(f"\n成功率: {success_count}/{total_count}")
    
    if success_count > 0:
        print("\n✅ 找到可用的替代方案！")
        print("\n建议:")
        if results.get('abstract'):
            print("  - 可以使用财务摘要API获取部分财务数据")
        if results.get('indicators'):
            print("  - 可以使用财务分析指标API获取财务数据")
        if results.get('service'):
            print("  - AkShareService可以获取部分数据，建议继续使用")
    else:
        print("\n❌ 所有替代方案都失败")
        print("\n建议:")
        print("  1. 使用备用数据源（TuShare）")
        print("  2. 等待一段时间后重试")
        print("  3. 检查网络连接")
    
    print("="*60 + "\n")
    
    return results


if __name__ == "__main__":
    try:
        results = asyncio.run(test_alternative_apis())
    except KeyboardInterrupt:
        print("\n\n⚠️ 测试被中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ 测试异常: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
