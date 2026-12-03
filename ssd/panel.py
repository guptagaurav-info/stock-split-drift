"""Build the monthly panel: month-end prices, monthly total returns, liquidity, and the split events."""
import duckdb, numpy as np, pandas as pd

import os
RAW = os.environ.get("SSD_RAW", "data/raw/")


def build(raw=RAW, out="data/monthly.parquet"):
    con = duckdb.connect()
    con.execute(f"""
    create temp table ops as select distinct symbol from '{raw}stock_profile.parquet' where sector is not null and sector <> '';
    create temp table d as
      select p.symbol, cast(p.report_date as date) as dt, p.close, p.close * p.volume as dv
      from '{raw}stock_prices.parquet' p join ops using(symbol)
      where p.report_date >= '1998-01-01' and p.close > 0;
    create temp table m as
      select symbol, date_trunc('month', dt) as mon,
             arg_max(close, dt) as px, median(dv) as dv_med, count(*) as ndays
      from d group by 1, 2;
    create temp table dv as
      select symbol, date_trunc('month', cast(report_date as date)) as mon, sum(amount) as div
      from '{raw}stock_dividend_events.parquet' group by 1, 2;
    copy (select m.*, coalesce(dv.div, 0) as div from m left join dv using(symbol, mon) order by symbol, mon) to '{out}' (format parquet);
    """)
    spy = con.execute(f"""select date_trunc('month', cast(report_date as date)) as mon, arg_max(close, report_date) as spy
                          from '{raw}stock_prices.parquet' where symbol='SPY' group by 1 order by 1""").df()
    spy.to_csv("data/spy_monthly.csv", index=False)


def load_panel(path="data/monthly.parquet"):
    m = pd.read_parquet(path).sort_values(["symbol", "mon"])
    for c in ["px", "div", "dv_med"]:
        m[c] = m[c].astype(float)
    m["mon"] = pd.to_datetime(m["mon"])
    g = m.groupby("symbol")
    m["ret"] = (m.px + m["div"]) / g.px.shift(1) - 1
    # a missing month breaks the chain: only accept returns over consecutive months
    gap = (m.mon - g.mon.shift(1)).dt.days
    m.loc[(gap > 31) | gap.isna(), "ret"] = np.nan
    # data guard (added after the first run returned impossible benchmark values from bad price prints in the mirror):
    # drop monthly returns above +300% and months with a split-adjusted price below $1
    m.loc[(m.ret > 3) | (m.px < 1) | (g.px.shift(1) < 1), "ret"] = np.nan
    m["liq"] = g.dv_med.transform(lambda s: s.rolling(3, min_periods=3).mean())
    lr = np.log1p(m.ret)
    m["mom12"] = np.expm1(lr.groupby(m.symbol).transform(lambda s: s.rolling(12, min_periods=12).sum()))
    m["fwd12"] = np.expm1(lr.groupby(m.symbol).transform(lambda s: s[::-1].rolling(12, min_periods=12).sum()[::-1].shift(-1)))
    return m


def split_factor(s):
    a, b = str(s).split(":")
    return float(a) / float(b)
