"""Pre-registered tests of post-split drift. Writes reports/metrics.json, events.csv, calendar.csv and figures."""
import json, numpy as np, pandas as pd, statsmodels.api as sm
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from ssd.panel import build, load_panel, split_factor

START, END = "2000-01-01", "2025-10-31"


def nw_mean(x, lags):
    x = pd.Series(x).dropna()
    f = sm.OLS(x.values, np.ones(len(x))).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
    return float(f.params[0]), float(f.tvalues[0]), int(len(x))


def main():
    build()
    m = load_panel()
    # universe: top 2,000 by liquidity each month, 12 months of history
    m["rank"] = m.groupby("mon").liq.rank(ascending=False)
    u = m[(m["rank"] <= 2000) & m.mom12.notna()].copy()
    sp = pd.read_csv("data/splits.csv", parse_dates=["report_date"])
    sp["f"] = sp.split_factor.map(split_factor)
    sp["mon"] = sp.report_date.dt.to_period("M").dt.to_timestamp()
    sp = sp[(sp.report_date >= START) & (sp.report_date <= END)]
    # exclusion list for benchmarks: any split (either direction, factor != 1) in previous or next 12 months
    allsp = pd.read_csv("data/splits.csv", parse_dates=["report_date"]); allsp["mon"] = allsp.report_date.dt.to_period("M").dt.to_timestamp()
    near = set()
    for s, mo in zip(allsp.symbol, allsp.mon):
        for k in range(-12, 13):
            near.add((s, mo + pd.DateOffset(months=k)))
    u["near_split"] = [(s, mo) in near for s, mo in zip(u.symbol, u.mon)]
    u["mq"] = u.groupby("mon").mom12.transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False))
    u["lt"] = u.groupby("mon").liq.transform(lambda s: pd.qcut(s.rank(method="first"), 3, labels=False))
    bench = u[~u.near_split & u.fwd12.notna()].groupby(["mon", "mq", "lt"]).fwd12.mean().rename("bench").reset_index()
    spym = pd.read_csv("data/spy_monthly.csv", parse_dates=["mon"]).set_index("mon").spy
    spy_f12 = (spym.shift(-12) / spym - 1).rename("spy12")

    def events(lo, hi):
        e = sp[(sp.f >= lo) & (sp.f <= hi)].sort_values("report_date")
        keep, last = [], {}
        for r in e.itertuples():
            if r.symbol in last and (r.report_date - last[r.symbol]).days < 365:
                continue
            last[r.symbol] = r.report_date; keep.append(r.Index)
        e = e.loc[keep, ["symbol", "report_date", "mon", "f"]]
        e = e.merge(u[["symbol", "mon", "mom12", "fwd12", "mq", "lt", "liq"]], on=["symbol", "mon"], how="inner")
        e = e.merge(bench, on=["mon", "mq", "lt"], how="left").merge(spy_f12, left_on="mon", right_index=True, how="left")
        e = e.dropna(subset=["fwd12", "bench"])
        e["abn"] = e.fwd12 - e.bench
        return e

    fw, rv = events(1.5, 20), events(0.02, 0.5)
    fw.to_csv("reports/events_forward.csv", index=False); rv.to_csv("reports/events_reverse.csv", index=False)
    res = {"n_forward": int(len(fw)), "n_reverse": int(len(rv))}

    def summarize(e, tag):
        bym = e.groupby("mon").abn.mean()
        b, t, n = nw_mean(bym, 11)
        out = {"abn12": b, "t": t, "event_months": n, "n_events": int(len(e)),
               "raw12_mean": float(e.fwd12.mean()), "raw12_median": float(e.fwd12.median()),
               "bench12_mean": float(e.bench.mean()), "spy12_mean": float(e.spy12.mean()),
               "raw_minus_spy": float((e.fwd12 - e.spy12).mean()), "prior12_median": float(e.mom12.median()),
               "share_top_mom_quintile": float((e.mq == 4).mean()), "hit_rate": float((e.abn > 0).mean())}
        for lab, a, z in [("h1", "2000-01-01", "2012-12-31"), ("h2", "2013-01-01", "2025-10-31")]:
            s = bym[(bym.index >= a) & (bym.index <= z)]
            bb, tt, nn = nw_mean(s, 11); out[lab] = {"abn12": bb, "t": tt, "event_months": nn, "n_events": int(((e.mon >= a) & (e.mon <= z)).sum())}
        res[tag] = out
    summarize(fw, "forward"); summarize(rv, "reverse")
    for lab, lo, hi in [("2for1_or_more", 2, 20), ("below_2for1", 1.5, 1.999)]:
        e = fw[(fw.f >= lo) & (fw.f <= hi)]
        b, t, n = nw_mean(e.groupby("mon").abn.mean(), 11); res["forward_" + lab] = {"abn12": b, "t": t, "n_events": int(len(e))}

    # calendar-time portfolio: each month hold stocks within 12 months after forward split; monthly return minus matched benchmark monthly return
    u2 = u.copy(); u2["ret_next"] = u2.groupby("symbol").ret.shift(-1)
    bm = u2[~u2.near_split].groupby(["mon", "mq", "lt"]).ret_next.mean().rename("bret").reset_index()
    rows = []
    for r in fw.itertuples():
        for k in range(12):
            rows.append((r.symbol, r.mon + pd.DateOffset(months=k), r.mq, r.lt))
    h = pd.DataFrame(rows, columns=["symbol", "mon", "mq0", "lt0"])
    h = h.merge(u2[["symbol", "mon", "ret_next"]], on=["symbol", "mon"], how="inner")
    h = h.merge(bm, left_on=["mon", "mq0", "lt0"], right_on=["mon", "mq", "lt"], how="left").dropna(subset=["ret_next", "bret"])
    cal = h.groupby("mon").apply(lambda d: pd.Series({"port": d.ret_next.mean(), "bench": d.bret.mean(), "n": len(d)}))
    cal["abn"] = cal.port - cal.bench
    cal = cal[cal.n >= 10]
    cal.to_csv("reports/calendar.csv")
    b, t, n = nw_mean(cal.abn, 3)
    res["calendar"] = {"abn_monthly": b, "t": t, "months": n, "abn_annual": (1 + b) ** 12 - 1,
                       "port_annual": float((1 + cal.port).prod() ** (12 / len(cal)) - 1), "bench_annual": float((1 + cal.bench).prod() ** (12 / len(cal)) - 1),
                       "avg_holdings": float(cal.n.mean())}
    F, R = res["forward"], res["reverse"]
    res["hypotheses"] = {"H1": F["abn12"] > 0 and F["t"] > 2, "H2": all(F[h]["abn12"] > 0 and F[h]["t"] > 2 for h in ["h1", "h2"]),
                         "H3": res["calendar"]["abn_monthly"] > 0 and res["calendar"]["t"] > 2, "H4": R["abn12"] < 0 and R["t"] < -2}
    json.dump(res, open("reports/metrics.json", "w"), indent=1)

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})
    fig, ax = plt.subplots(figsize=(8, 4.2))
    labs = ["Raw return", "Matched benchmark", "S&P 500 (SPY)"]
    vals = [F["raw12_mean"] * 100, F["bench12_mean"] * 100, F["spy12_mean"] * 100]
    ax.bar(labs, vals, color=["#0b2545", "#c9a227", "#9aa3ad"], width=0.55)
    for i, v in enumerate(vals): ax.text(i, v + 0.3, f"{v:.1f}%", ha="center")
    ax.set_ylabel("Average 12-month return after the split (%)")
    ax.set_title(f"Forward splits, 2000–2025 ({F['n_events']:,} events): raw vs matched benchmark vs S&P 500", loc="left", fontsize=10.5)
    ax.spines[["top", "right"]].set_visible(False); fig.tight_layout(); fig.savefig("reports/figures/split_returns.png", dpi=180); plt.close(fig)
    fig, ax = plt.subplots(figsize=(8, 4))
    g = (1 + cal.abn).cumprod()
    ax.plot(g.index, g.values, color="#0b2545"); ax.axhline(1, color="black", lw=0.8)
    ax.set_ylabel("Growth of $1, splitters minus matched stocks")
    ax.set_title("Calendar-time: recent splitters vs stocks with the same momentum and liquidity", loc="left", fontsize=10.5)
    ax.spines[["top", "right"]].set_visible(False); fig.tight_layout(); fig.savefig("reports/figures/calendar_abn.png", dpi=180); plt.close(fig)
    print(json.dumps(res["hypotheses"]))


if __name__ == "__main__":
    main()
