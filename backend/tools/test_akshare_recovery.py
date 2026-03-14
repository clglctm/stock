"""
测试AkShare是否已恢复
====================

快速测试脚本，用于验证AkShare API是否已恢复正常
"""

import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.akshare_service import AkShareService
from sqlalchemy import create_engine
from app.core.config import settings
from sqlalchemy.orm import Session


async def test_recovery():
    """测试AkShare是否已恢复"""
    print("\n" + "="*60)
    print("测试AkShare恢复状态")
    print("="*60 + "\n")
    
    stock_code = "000063"  # 测试股票代码
    
    engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
    db = Session(engine)
    
    try:
        service = AkShareService(db=db)
        
        print(f"正在测试获取股票 {stock_code} 的财务数据...\n")
        
        try:
            data = await service.get_financial_data(stock_code)
            
            # 检查关键字段
            key_fields = [
                'stock_code', 'stock_name', 'market_cap', 'net_profit',
                'cash_and_equivalents', 'accounts_receivable', 'current_liabilities'
            ]
            
            print("✅ 数据获取成功！\n")
            print("关键字段检查:")
            
            success_count = 0
            for field in key_fields:
                value = data.get(field)
                if value is not None and value != 0:
                    print(f"  ✅ {field}: {value}")
                    success_count += 1
                else:
                    print(f"  ❌ {field}: 未获取到数据")
            
            print(f"\n字段完整度: {success_count}/{len(key_fields)}")
            
            if success_count >= len(key_fields) * 0.7:
                print("\n✅ AkShare已恢复正常，可以正常使用！")
                return True
            else:
                print("\n⚠️ 部分数据缺失，可能仍在恢复中")
                return False
                
        except Exception as e:
            error_msg = str(e)
            print(f"❌ 数据获取失败: {error_msg[:200]}")
            
            # 检查是否是封禁相关错误
            if "invalid literal" in error_msg.lower() or "int()" in error_msg.lower():
                print("\n⚠️ 检测到IP封禁特征（HTML错误页面）")
                print("建议:")
                print("1. 等待更长时间后重试")
                print("2. 更换网络/IP地址")
                print("3. 使用备用数据源（TuShare）")
            
            return False
            
    finally:
        db.close()


if __name__ == "__main__":
    try:
        result = asyncio.run(test_recovery())
        sys.exit(0 if result else 1)
    except KeyboardInterrupt:
        print("\n\n⚠️ 测试被中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ 测试异常: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
