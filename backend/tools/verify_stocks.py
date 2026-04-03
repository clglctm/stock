#!/usr/bin/env python3
"""验证股票数据清理结果"""

from sqlalchemy import create_engine, text

# 连接数据库
engine = create_engine('postgresql://chenli:011235@127.0.0.1:5432/stock_analysis')

with engine.connect() as conn:
    # 总记录数
    result = conn.execute(text('SELECT COUNT(*) FROM stocks'))
    total = result.scalar()

    # 上海股票数
    result = conn.execute(text("SELECT COUNT(*) FROM stocks WHERE market = 'SH'"))
    shanghai = result.scalar()

    # 深圳股票数
    result = conn.execute(text("SELECT COUNT(*) FROM stocks WHERE market = 'SZ'"))
    shenzhen = result.scalar()

    # 检查是否还有无效代码
    result = conn.execute(text("""
        SELECT code, name FROM stocks
        WHERE code IN ('000105', '000106', '000107', '000108', '000300')
        LIMIT 10
    """))
    invalid = result.fetchall()

    print('=' * 60)
    print('验证结果')
    print('=' * 60)
    print(f'总记录数: {total}')
    print(f'上海股票: {shanghai}')
    print(f'深圳股票: {shenzhen}')
    print()
    print('检查无效代码是否已删除:')
    if invalid:
        print(f'  ⚠️ 仍存在无效代码: {invalid}')
    else:
        print('  ✅ 无效代码已全部删除')

    # 检查代码分布
    result = conn.execute(text("""
        SELECT
            COUNT(CASE WHEN code LIKE '60%%' THEN 1 END) as sh_main,
            COUNT(CASE WHEN code LIKE '68%%' THEN 1 END) as sh_star,
            COUNT(CASE WHEN code LIKE '00%%' THEN 1 END) as sz_main,
            COUNT(CASE WHEN code LIKE '30%%' THEN 1 END) as sz_gem
        FROM stocks
    """))
    row = result.fetchone()
    print()
    print('代码分布:')
    print(f'  上海主板 (60x): {row[0]}')
    print(f'  科创板 (68x): {row[1]}')
    print(f'  深圳主板 (00x): {row[2]}')
    print(f'  创业板 (30x): {row[3]}')
    print('=' * 60)
