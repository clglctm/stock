import pytest
from datetime import datetime, timedelta

from app.services.enhanced_kline_service import SingleStockUpdateService


def test_standardize_kline_payload_accepts_various_fields():
    service = SingleStockUpdateService()

    payload_list = [
        {
            'date': '2025-01-02',
            'open': 10.0,
            'close': 11.0,
            'high': 12.0,
            'low': 9.5,
            'volume': 12345,
            'amount': 100000.0,
        },
        {
            'trade_date': '2025-01-03',
            'open_price': 11.0,
            'close_price': 10.5,
            'high_price': 12.3,
            'low_price': 10.1,
            'volume': 23456,
            'turnover': 200000.0,
        },
    ]

    result = service._standardize_kline_payload(payload_list)
    assert len(result) == 2
    assert set(result[0].keys()) == {
        'trade_date', 'open_price', 'close_price', 'high_price', 'low_price', 'volume', 'turnover'
    }
    assert result[0]['trade_date'] == '2025-01-02'
    assert isinstance(result[0]['open_price'], float)
    assert isinstance(result[0]['volume'], int)


def test_determine_data_range_clamps_future_end_date():
    service = SingleStockUpdateService()

    # 模拟数据库最新记录日期为两天前
    class Dummy:
        pass

    dummy = Dummy()
    dummy.trade_date = datetime.now().date() - timedelta(days=2)
    dummy.updated_at = datetime.now() - timedelta(days=3)

    tomorrow = (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')
    rng = service._determine_data_range(dummy, None, tomorrow)

    assert rng['needs_update'] is True
    # 结束日期被裁剪到今天
    assert rng['end_date'] <= datetime.now().strftime('%Y-%m-%d')


