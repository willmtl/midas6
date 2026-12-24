"""8-K items filed by the flagship's picks (flagship_history.json in data.ROOT/studies) in the 30 days before the
formation date, from EDGAR submissions (ticker -> CIK from today's company_tickers.json: delisted / foreign picks
have none). Per item: pick excess over the month basket when present vs absent. Pre-set veto: a pick with a
distress item (1.03 bankruptcy, 2.06 impairment, 3.01 delisting notice, 3.02 unregistered equity sale,
4.01 auditor change, 4.02 non-reliance) holds SPY in its slot, the rest of the month as is.
  deck-stack exec backend -- python -m engine.experiments.flagship_8k"""
import os
import concurrent.futures as cf, json, time, urllib.request
import numpy as np
import pandas as pd
from engine import data
from engine.metrics import stats
from engine.experiments.auditor_scan import UA

BAD = {"1.03", "2.06", "3.01", "3.02", "4.01", "4.02"}


def eq_m(r):   # formation-labelled months: month i is realised at label i+1; base 1 at the first label (stats needs the base)
    r = r.set_axis(pd.to_datetime(r.index))
    eq = (1 + r).cumprod().set_axis(pd.DatetimeIndex(list(r.index[1:]) + [r.index[-1] + pd.DateOffset(months=1)]))
    return pd.concat([pd.Series([1.0], [r.index[0]]), eq])


def get(url):
    time.sleep(0.15)                                       # SEC fair access: < 10 requests/s
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30))


def filings(cik):
    def build():
        j = get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
        parts = [j["filings"]["recent"]] + [get("https://data.sec.gov/submissions/" + f["name"]) for f in j["filings"].get("files", [])]
        df = pd.concat([pd.DataFrame({k: p.get(k, []) for k in ("form", "filingDate", "items")}) for p in parts])
        return df[df.form.isin(["8-K", "8-K/A"])].reset_index(drop=True)
    return data._cached(f"edgar/8k/{cik}", build)


def main():
    M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
    cik = {v["ticker"]: v["cik_str"] for v in data._cached("edgar/company_tickers", lambda: pd.DataFrame(
        get("https://www.sec.gov/files/company_tickers.json").values())).to_dict("records")}
    p = pd.DataFrame([dict(date=m["date"], ticker=x["ticker"], ret=x["ret"], w=x["weight"], expo=m["exposure"]) for m in M for x in m["picks"] if x.get("ret") is not None])
    p["w"] = p.w / p.groupby("date").w.transform("sum") * p.expo       # weights are relative
    last = p.groupby("ticker").date.max()
    def pcik(tk):                                          # delisted / renamed: Polygon's record live at the pick date
        try:
            return _pcik(tk)
        except Exception:                                  # non-US symbols (e.g. "ABC.TO") are refused
            return None
    def _pcik(tk):
        rows = data._cached(f"edgar/pcik/{tk}", lambda: pd.DataFrame(
            [(r.get("cik"), (r.get("delisted_utc") or "")[:10]) for a in ("true", "false") for r in data._polygon("/v3/reference/tickers", ticker=tk, active=a, market="stocks")],
            columns=["cik", "delisted"]))
        rows = rows[rows.cik.notna() & ((rows.delisted == "") | (rows.delisted >= last[tk]))]
        return int(rows.cik.iloc[0]) if len(rows) else None
    miss = sorted(set(p.ticker) - set(cik))
    with cf.ThreadPoolExecutor(4) as ex:
        cik |= {t: c for t, c in zip(miss, ex.map(pcik, miss)) if c}
    tks = sorted(set(p.ticker) & set(cik))
    with cf.ThreadPoolExecutor(4) as ex:
        f = dict(zip(tks, ex.map(lambda t: filings(cik[t]), tks)))
    def items(r):
        x = f.get(r.ticker)
        if x is None:
            return None
        lo = str((pd.Timestamp(r.date) - pd.Timedelta(days=30)).date())
        x = x[(x.filingDate > lo) & (x.filingDate < r.date)]
        return set(",".join(x["items"]).split(",")) - {""}
    p["items"] = [items(r) for r in p.itertuples()]
    p["n8k"] = [None if f.get(r.ticker) is None else int(((f[r.ticker].filingDate > str((pd.Timestamp(r.date) - pd.Timedelta(days=30)).date()))
                & (f[r.ticker].filingDate < r.date)).sum()) for r in p.itertuples()]
    p["ex"] = p.ret - p.groupby("date").ret.transform("mean")
    c = p[p["items"].notna()]
    print(f"{len(p)} picks, {len(c)} with a CIK ({len(tks)} tickers); with any 8-K in 30d: {(c['items'].str.len() > 0).mean():.0%}")
    rows = []
    for it in sorted({i for s in c["items"] for i in s}):
        h = c["items"].apply(lambda s: it in s)
        if h.sum() >= 5:
            rows.append(dict(item=it, n=int(h.sum()), ex=c.ex[h].mean(), t=c.ex[h].mean() / (c.ex[h].std() / h.sum() ** .5), rest=c.ex[~h].mean()))
    print(pd.DataFrame(rows).to_string(index=False, float_format=lambda v: f"{v:+.3f}"))
    p["bad"] = p["items"].apply(lambda s: bool(s and s & BAD))
    print("vetoed picks:", p.bad.sum(), "mean excess", f"{p.ex[p.bad].mean():+.2%}")
    spy = {m["date"]: m["spy_ret"] for m in M}
    base = pd.Series({m["date"]: m["basket_ret"] * m["exposure"] for m in M})   # same exposure as the scaled pick weights
    veto = base + p[p.bad].assign(d=lambda x: x.w * (x.date.map(spy) - x.ret)).groupby("date").d.sum().reindex(base.index).fillna(0)
    for name, r in (("baseline", base), ("veto", veto)):
        s = stats(eq_m(r))
        print(f"{name:8} CAGR {s['cagr']:+.1%} Sharpe {r.mean() / r.std() * 12 ** .5:.2f} (monthly) DD {s['max_dd']:+.1%}")
    # out-of-sample check of flagship_news_tilt's news-timed leverage, 8-K count as the news-flow measure:
    # 2x when the picks' mean 8-K count is below its trailing 12-month median; borrow 6%/yr; 2016-08..2021-06 is new data
    a = p.dropna(subset=["n8k"]).groupby("date").n8k.mean().reindex(base.index)
    _dst = data.ROOT / "studies/flagship_8k_count.csv"
    _tmp = str(_dst) + ".tmp"
    a.rename("n8k").to_csv(_tmp)      # for insider_agg_lev combo()
    os.replace(_tmp, _dst)
    low = (a < a.rolling(12, min_periods=6).median().shift()).astype(float)
    rng = np.random.default_rng(0)
    for name, sl in (("2016-08..2021-06 (OOS)", slice(None, "2021-06-30")), ("2021-07+", slice("2021-07-01", None))):
        b, l = base[sl], low[sl]
        x, y = b[l == 1], b[l == 0]
        pl = [b[m == 1].mean() - b[m == 0].mean() for m in (pd.Series(rng.permutation(l.values), index=l.index) for _ in range(2000))]
        print(f"{name}: low months {int(l.sum())}/{len(l)}, basket {x.mean():+.2%} vs {y.mean():+.2%},"
              f" t {(x.mean() - y.mean()) / (x.var() / len(x) + y.var() / len(y)) ** .5:+.2f}, placebo p {np.mean(np.array(pl) >= x.mean() - y.mean()):.3f}")
        L = 1 + l
        for nm, lv in (("timed 2x", L), ("constant", pd.Series(L.mean(), index=L.index)), ("1x", L * 0 + 1)):
            r = lv * b - (lv - 1) * .06 / 12
            s = stats(eq_m(r))
            print(f"   {nm:9} lev {lv.mean():.2f} CAGR {s['cagr']:+.1%} Sharpe {r.mean() / r.std() * 12 ** .5:.2f} DD {s['max_dd']:+.1%}")
    # item veto learned on 2016-2020 picks (items with 10+ hits and excess t < -1.5), checked 2021+
    ci = c[c.date < "2021"]
    veto = set()
    for it in {i for s_ in ci["items"] for i in s_}:
        h = ci["items"].apply(lambda s_: it in s_)
        if h.sum() >= 10 and ci.ex[h].mean() / (ci.ex[h].std() / h.sum() ** .5) < -1.5:
            veto.add(it)
    print("IS item t-stats:", {it: round(ci.ex[h].mean() / (ci.ex[h].std() / h.sum() ** .5), 2) for it in sorted({i for s_ in ci["items"] for i in s_})
                               for h in [ci["items"].apply(lambda s_: it in s_)] if h.sum() >= 10})
    good = {it for it in {i for s_ in ci["items"] for i in s_} for h in [ci["items"].apply(lambda s_: it in s_)]
            if h.sum() >= 10 and ci.ex[h].mean() / (ci.ex[h].std() / h.sum() ** .5) > 1.5}
    g = p["items"].apply(lambda s_: bool(s_ and s_ & good))
    w2 = p.w * (1 + g) / (p.w * (1 + g)).groupby(p.date).transform("sum") * p.groupby("date").w.transform("sum")   # same exposure
    tilt = base + ((w2 - p.w) * p.ret).groupby(p.date).sum().reindex(base.index).fillna(0)
    print(f"IS-learned tilt items {sorted(good)} (2x weight); tilted 2021+ picks {int(g[p.date >= '2021'].sum())}/{int((p.date >= '2021').sum())}")
    for name, sl in (("2016-2020", slice(None, "2020-12-31")), ("2021+", slice("2021-01-01", None))):
        for nm, r0 in (("baseline", base[sl]), ("tilt", tilt[sl])):
            for lv in (1, 1.5):
                r = lv * r0 - (lv - 1) * .06 / 12
                s = stats(eq_m(r))
                print(f"{name} {nm:8} {lv}x CAGR {s['cagr']:+.1%} Sharpe {r.mean() / r.std() * 12 ** .5:.2f} DD {s['max_dd']:+.1%}")
    bad = p["items"].apply(lambda s_: bool(s_ and s_ & veto))
    if not bad.any():
        return
    v = base + p[bad].assign(d=lambda x: x.w * (x.date.map(spy) - x.ret)).groupby("date").d.sum().reindex(base.index).fillna(0)
    print(f"IS-learned veto items {sorted(veto)}; vetoed 2021+ picks {int(bad[p.date >= '2021'].sum())}")
    for name, sl in (("2016-2020", slice(None, "2020-12-31")), ("2021+", slice("2021-01-01", None))):
        for nm, r0 in (("baseline", base[sl]), ("veto", v[sl])):
            for lv in (1, 1.5):
                r = lv * r0 - (lv - 1) * .06 / 12
                s = stats(eq_m(r))
                print(f"{name} {nm:8} {lv}x CAGR {s['cagr']:+.1%} Sharpe {r.mean() / r.std() * 12 ** .5:.2f} DD {s['max_dd']:+.1%}")


if __name__ == "__main__":
    main()
