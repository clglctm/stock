-- 添加历史年份分区
-- 创建时间: 2025-01-14
-- 版本: v1.0
-- 说明: 为stock_kline_data表添加2000-2023年的历史分区

-- 创建2000年分区
CREATE TABLE IF NOT EXISTS stock_kline_data_2000 PARTITION OF stock_kline_data
    FOR VALUES FROM ('2000-01-01') TO ('2001-01-01');

-- 创建2001年分区
CREATE TABLE IF NOT EXISTS stock_kline_data_2001 PARTITION OF stock_kline_data
    FOR VALUES FROM ('2001-01-01') TO ('2002-01-01');

-- 创建2002年分区
CREATE TABLE IF NOT EXISTS stock_kline_data_2002 PARTITION OF stock_kline_data
    FOR VALUES FROM ('2002-01-01') TO ('2003-01-01');

-- 创建2003年分区
CREATE TABLE IF NOT EXISTS stock_kline_data_2003 PARTITION OF stock_kline_data
    FOR VALUES FROM ('2003-01-01') TO ('2004-01-01');

-- 创建2004年分区
CREATE TABLE IF NOT EXISTS stock_kline_data_2004 PARTITION OF stock_kline_data
    FOR VALUES FROM ('2004-01-01') TO ('2005-01-01');

-- 创建2005年分区
CREATE TABLE IF NOT EXISTS stock_kline_data_2005 PARTITION OF stock_kline_data
    FOR VALUES FROM ('2005-01-01') TO ('2006-01-01');

-- 创建2006年分区
CREATE TABLE IF NOT EXISTS stock_kline_data_2006 PARTITION OF stock_kline_data
    FOR VALUES FROM ('2006-01-01') TO ('2007-01-01');

-- 创建2007年分区
CREATE TABLE IF NOT EXISTS stock_kline_data_2007 PARTITION OF stock_kline_data
    FOR VALUES FROM ('2007-01-01') TO ('2008-01-01');

-- 创建2008年分区
CREATE TABLE IF NOT EXISTS stock_kline_data_2008 PARTITION OF stock_kline_data
    FOR VALUES FROM ('2008-01-01') TO ('2009-01-01');

-- 创建2009年分区
CREATE TABLE IF NOT EXISTS stock_kline_data_2009 PARTITION OF stock_kline_data
    FOR VALUES FROM ('2009-01-01') TO ('2010-01-01');

-- 创建2010年分区
CREATE TABLE IF NOT EXISTS stock_kline_data_2010 PARTITION OF stock_kline_data
    FOR VALUES FROM ('2010-01-01') TO ('2011-01-01');

-- 创建2011年分区
CREATE TABLE IF NOT EXISTS stock_kline_data_2011 PARTITION OF stock_kline_data
    FOR VALUES FROM ('2011-01-01') TO ('2012-01-01');

-- 创建2012年分区
CREATE TABLE IF NOT EXISTS stock_kline_data_2012 PARTITION OF stock_kline_data
    FOR VALUES FROM ('2012-01-01') TO ('2013-01-01');

-- 创建2013年分区
CREATE TABLE IF NOT EXISTS stock_kline_data_2013 PARTITION OF stock_kline_data
    FOR VALUES FROM ('2013-01-01') TO ('2014-01-01');

-- 创建2014年分区
CREATE TABLE IF NOT EXISTS stock_kline_data_2014 PARTITION OF stock_kline_data
    FOR VALUES FROM ('2014-01-01') TO ('2015-01-01');

-- 创建2015年分区
CREATE TABLE IF NOT EXISTS stock_kline_data_2015 PARTITION OF stock_kline_data
    FOR VALUES FROM ('2015-01-01') TO ('2016-01-01');

-- 创建2016年分区
CREATE TABLE IF NOT EXISTS stock_kline_data_2016 PARTITION OF stock_kline_data
    FOR VALUES FROM ('2016-01-01') TO ('2017-01-01');

-- 创建2017年分区
CREATE TABLE IF NOT EXISTS stock_kline_data_2017 PARTITION OF stock_kline_data
    FOR VALUES FROM ('2017-01-01') TO ('2018-01-01');

-- 创建2018年分区
CREATE TABLE IF NOT EXISTS stock_kline_data_2018 PARTITION OF stock_kline_data
    FOR VALUES FROM ('2018-01-01') TO ('2019-01-01');

-- 创建2019年分区
CREATE TABLE IF NOT EXISTS stock_kline_data_2019 PARTITION OF stock_kline_data
    FOR VALUES FROM ('2019-01-01') TO ('2020-01-01');

-- 创建2020年分区
CREATE TABLE IF NOT EXISTS stock_kline_data_2020 PARTITION OF stock_kline_data
    FOR VALUES FROM ('2020-01-01') TO ('2021-01-01');

-- 创建2021年分区
CREATE TABLE IF NOT EXISTS stock_kline_data_2021 PARTITION OF stock_kline_data
    FOR VALUES FROM ('2021-01-01') TO ('2022-01-01');

-- 创建2022年分区
CREATE TABLE IF NOT EXISTS stock_kline_data_2022 PARTITION OF stock_kline_data
    FOR VALUES FROM ('2022-01-01') TO ('2023-01-01');

-- 创建2023年分区
CREATE TABLE IF NOT EXISTS stock_kline_data_2023 PARTITION OF stock_kline_data
    FOR VALUES FROM ('2023-01-01') TO ('2024-01-01');

-- 添加注释
COMMENT ON TABLE stock_kline_data_2000 IS '2000年K线数据分区';
COMMENT ON TABLE stock_kline_data_2001 IS '2001年K线数据分区';
COMMENT ON TABLE stock_kline_data_2002 IS '2002年K线数据分区';
COMMENT ON TABLE stock_kline_data_2003 IS '2003年K线数据分区';
COMMENT ON TABLE stock_kline_data_2004 IS '2004年K线数据分区';
COMMENT ON TABLE stock_kline_data_2005 IS '2005年K线数据分区';
COMMENT ON TABLE stock_kline_data_2006 IS '2006年K线数据分区';
COMMENT ON TABLE stock_kline_data_2007 IS '2007年K线数据分区';
COMMENT ON TABLE stock_kline_data_2008 IS '2008年K线数据分区';
COMMENT ON TABLE stock_kline_data_2009 IS '2009年K线数据分区';
COMMENT ON TABLE stock_kline_data_2010 IS '2010年K线数据分区';
COMMENT ON TABLE stock_kline_data_2011 IS '2011年K线数据分区';
COMMENT ON TABLE stock_kline_data_2012 IS '2012年K线数据分区';
COMMENT ON TABLE stock_kline_data_2013 IS '2013年K线数据分区';
COMMENT ON TABLE stock_kline_data_2014 IS '2014年K线数据分区';
COMMENT ON TABLE stock_kline_data_2015 IS '2015年K线数据分区';
COMMENT ON TABLE stock_kline_data_2016 IS '2016年K线数据分区';
COMMENT ON TABLE stock_kline_data_2017 IS '2017年K线数据分区';
COMMENT ON TABLE stock_kline_data_2018 IS '2018年K线数据分区';
COMMENT ON TABLE stock_kline_data_2019 IS '2019年K线数据分区';
COMMENT ON TABLE stock_kline_data_2020 IS '2020年K线数据分区';
COMMENT ON TABLE stock_kline_data_2021 IS '2021年K线数据分区';
COMMENT ON TABLE stock_kline_data_2022 IS '2022年K线数据分区';
COMMENT ON TABLE stock_kline_data_2023 IS '2023年K线数据分区';
