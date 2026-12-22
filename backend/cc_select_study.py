#!/usr/bin/env python3
"""WHICH STOCKS suit covered calls? Real Polygon OPRA closes (wheel_opra cache, 2022-10..2025-12,
monthly anchors) for every cached name: buy the stock + sell a 30d +B% call vs hold, and split the
per-cycle excess by point-in-time features known at the anchor:
  ivrv  ATM implied vol / rv21 (option richness)     mom12  12m return (trend)
  er    126d efficiency ratio (low = choppy/range)   bp     book/price from core_financialreport
  calm  rv252 (low = usually quiet)                  spike  ATM implied vol / rv252 (IV jump vs its norm)
Terciles are ranked cross-sectionally per anchor month; t-stats are on the monthly means (n months).
Gates: always | recovered (a >=10% dip in the last 6m is back at its pre-dip high).
Run:  deck-stack exec celery-worker -- python -u /app/cc_select_study.py
"""
import os, sys, json
sys.path.insert(0, "/app")
import numpy as np, pandas as pd
from cc_top20_study import bs_call, implied_vol, rv, gate_open, raw_close, option_spots, FRIC, OPRA_DIR
from core.models import Candle, FinancialReport

BUFS = (0.05, 0.10)
FEATS = ("ivrv", "mom12", "er", "bp", "calm", "spike")


def book_per_share():
    rows = (FinancialReport.objects.exclude(total_equity=None).exclude(shares_outstanding=None)
            .filter(shares_outstanding__gt=0).values_list("ticker", "period_end", "avail_date", "total_equity", "shares_outstanding"))
    df = pd.DataFrame.from_records(list(rows), columns=["tk", "pe", "avail", "eq", "sh"]).dropna(subset=["pe", "eq", "sh"])
    from pit_fundamentals import repaired_avail_dates   # raw avail_date can be <= period_end (look-ahead)
    df["avail"] = pd.concat([repaired_avail_dates(g["pe"], g["avail"]) for _, g in df.groupby("tk")])   # per ticker (freq-aware floor)
    df = df.dropna(subset=["avail"])
    df["bps"] = df["eq"] / df["sh"]
    return {tk: g.sort_values("avail").set_index("avail")["bps"] for tk, g in df.groupby("tk")}


def cycles(tk, close, bps):
    fp = os.path.join(OPRA_DIR, f"{tk}.jsonl")
    c, dates = close.to_numpy(float), close.index
    v21, v63, v252 = rv(c, 21), rv(c, 63), rv(c, 252)
    raw = raw_close(tk).reindex(dates).to_numpy(float)
    out = []
    for l in open(fp):
        try:
            r = json.loads(l)
        except Exception:
            continue
        if r["right"] != "call" or r["dte"] != 30 or not r["band"]:
            continue
        i = int(dates.searchsorted(pd.Timestamp(r["entry_date"])))
        x = int(dates.searchsorted(pd.Timestamp(r["expiry"]), side="right")) - 1
        if i < 252 or x <= i or dates[-1] < pd.Timestamp(r["expiry"]) or not c[i] > 0:   # data ends before expiry: no settle price
            continue
        sp = option_spots(c, i, x, raw)
        if not sp:
            continue
        S0, ST = sp
        T = (pd.Timestamp(r["expiry"]) - pd.Timestamp(r["entry_date"])).days / 365
        lim = str(dates[i].date())                    # same-day option close only: no post-entry info
        quotes = {}
        for b in r["band"]:
            q = [p for d, p in b["series"] if d == lim]
            if q:
                quotes[b["strike"]] = q[0]
        if not quotes:
            continue
        atm = min(quotes, key=lambda k: abs(k - S0))
        iv = implied_vol(quotes[atm], S0, atm, T) if abs(atm / S0 - 1) < 0.03 else None
        w = c[i - 126:i + 1]
        b = bps.get(tk)
        b = b[:dates[i]] if b is not None else None
        f = dict(ivrv=iv / v21[i] if iv and v21[i] > 0 else np.nan,
                 mom12=c[i] / c[i - 252] - 1,
                 er=abs(w[-1] - w[0]) / np.abs(np.diff(w)).sum(),
                 bp=b.iloc[-1] / S0 if b is not None and len(b) and (dates[i] - b.index[-1]).days < 200 else np.nan,
                 calm=v252[i],
                 spike=iv / v252[i] if iv and v252[i] > 0 else np.nan,
                 recovered=gate_open(c, i, "recovered"))
        for B in BUFS:
            K = min(quotes, key=lambda k: abs(k - S0 * (1 + B)))
            prem = quotes[K]
            if abs(K / S0 - 1 - B) > 0.025 or prem > bs_call(S0, K, T, 3 * v63[i]):
                continue
            out.append(dict(tk=tk, month=r["entry_date"][:7], B=B, excess=(prem * (1 - FRIC) - max(ST - K, 0)) / S0,
                            S0=S0, K=K, prem=prem, ST=ST, iv=iv, hold=c[x] / c[i] - 1, **f))
    return out


def tstat(df):
    m = df.groupby("month")["excess"].mean()
    return 100 * m.mean(), m.mean() / (m.std() / np.sqrt(len(m))) if len(m) > 2 else np.nan, len(df)


def main():
    tks = sorted(f[:-6] for f in os.listdir(OPRA_DIR) if f.endswith(".jsonl"))
    big = pd.DataFrame.from_records(list(Candle.objects.filter(ticker__in=tks, interval="1d", date__gte="2021-06-01")
                                         .values_list("ticker", "date", "close")), columns=["tk", "date", "close"])
    big["date"] = pd.to_datetime(big["date"])
    bps = book_per_share()
    rows = []
    for n, (tk, g) in enumerate(big.groupby("tk")):
        rows += cycles(tk, g.sort_values("date").set_index("date")["close"], bps)
        if n % 100 == 0:
            print(n, tk, len(rows), flush=True)
    df = pd.DataFrame(rows)
    for f in FEATS:                                    # cross-sectional terciles per month: 0 low .. 2 high
        df[f + "_t"] = df.groupby(["month", "B"])[f].transform(lambda s: pd.qcut(s.rank(method="first"), 3, labels=False)
                                                                if s.notna().sum() >= 9 else np.nan)
    print(f"\ncycles {len(df)}  names {df.tk.nunique()}  months {df.month.nunique()}  "
          f"bp coverage {df.bp.notna().mean():.0%}  ivrv coverage {df.ivrv.notna().mean():.0%}")
    for B in BUFS:
        d = df[df.B == B]
        print(f"\n===== 30d call +{B:.0%}: mean excess pp/cycle, t (monthly), n =====")
        for gate, dg in (("always", d), ("recovered", d[d.recovered])):
            print(f"-- {gate}: all  %.2f  t=%.1f  n=%d" % tstat(dg))
            for f in FEATS:
                print(f"   {f:6s}" + "".join(f"  T{t}: %6.2f t=%5.1f n=%5d" % tstat(dg[dg[f + '_t'] == t]) for t in (0, 1, 2)))
            combo = dg[(dg.ivrv_t == 2) & (dg.er_t == 0)]
            print("   combo rich-IV & choppy: %.2f t=%.1f n=%d" % tstat(combo))
            combo = dg[(dg.ivrv_t == 2) & (dg.mom12_t == 0)]
            print("   combo rich-IV & low-mom: %.2f t=%.1f n=%d" % tstat(combo))
            combo = dg[(dg.bp_t == 2) & (dg.er_t == 0)]
            print("   combo value & choppy:   %.2f t=%.1f n=%d" % tstat(combo))
            combo = dg[(dg.calm_t == 0) & (dg.spike_t == 2)]
            print("   combo calm & IV spike:  %.2f t=%.1f n=%d" % tstat(combo))
            combo = dg[(dg.calm_t <= 1) & (dg.spike > 1.5)]
            print("   calm/mid & IV>1.5x norm: %.2f t=%.1f n=%d" % tstat(combo))
            for h, dh in combo.groupby(combo.month < "2024-05"):
                print("     %s half: %.2f t=%.1f n=%d" % (("2nd", "1st")[h], *tstat(dh)))
    d = df[(df.B == 0.05) & (df.calm_t <= 1) & (df.spike > 1.5)].assign(yr=lambda x: x.month.str[:4])
    print("\n===== calm & IV>1.5x norm, +5% calls, by year: cycles, mean excess / hold / covered (%), %called =====")
    for yr, g in d.groupby("yr"):
        print(f"{yr}  n={len(g):4d}  excess {100*g.excess.mean():5.2f}  hold {100*g.hold.mean():6.2f}  "
              f"covered {100*(g.hold + g.excess).mean():5.2f}  called {100*(g.ST > g.K).mean():3.0f}%  win {100*(g.excess > 0).mean():3.0f}%")
    pd.set_option("display.width", 200)
    cols = ["month", "tk", "S0", "K", "prem", "ST", "iv", "calm", "spike", "hold", "excess"]
    ex = d.groupby("yr", group_keys=False).apply(lambda g: pd.concat([g.nlargest(2, "spike"), g.nsmallest(1, "excess"), g.nlargest(1, "excess")]))
    print(ex[cols].assign(hold=100 * ex.hold, excess=100 * ex.excess, iv=100 * ex.iv, calm=100 * ex.calm).round(2).to_string(index=False))


if __name__ == "__main__":
    main()
