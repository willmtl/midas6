#!/usr/bin/env python3
"""NEAR ALL-TIME LOW + our timing (user: "have you tried incorporating RSI and our DD"). near_atl_study.py found buying a
sector ETF near its low = it keeps falling first (monthly book -8%/yr). Here, daily: does waiting for green DD (engine
indicators.independent().isortino > 0) and/or RSI crossing up its SMA14 (the parked one_dip entry) fix the timing?
Entry on day t close, filled at t+1 close. Exit A: fixed 63/126/252 sessions. Exit B: red DD + RSI crosses down its SMA14
(the parked exit). Same ETF re-enters only after COOL sessions. Each rule also runs WITHOUT the near-low filter, to see
whether the low adds anything. Daily bars from EODHD (Candle starts 2015-11).
Run: deck-stack exec backend -- sh -c 'DATA_IN=/app/_in python -u near_atl_timing.py'"""
import os, json, csv
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
from api.tasks import _eodhd_get
from engine import indicators as ind
from engine.config import Config

DATA_IN, BAND, MIN_HIST, COOL = os.environ.get("DATA_IN", "/app/.data"), 0.10, 756, 63
COMMOD = ["GLD", "SLV", "PPLT", "PALL", "USO", "BNO", "UNG", "UGA", "DBA", "DBC", "DBB", "DBO", "DBP", "CPER", "CORN",
          "WEAT", "SOYB", "CANE", "URA", "GSG"]
h = json.load(open(f"{DATA_IN}/monthly_px.json"))
sectors = sorted({r["etf"] for r in csv.DictReader(open(f"{DATA_IN}/sector_pe_bottom_scan.csv")) if r["etf"] != "-"} & set(h) - set(COMMOD))
sectors = [t for t in sectors if pd.Series([v[1] for _, v in sorted(h[t].items())]).pct_change().std() * 12 ** 0.5 >= 0.08]  # no cash/bond


def daily(t):
    bars = _eodhd_get(f"eod/{t}.US", **{"from": "2002-01-01"}) or []
    d = pd.DataFrame([b for b in bars if b.get("adjusted_close") and b.get("close")])
    if d.empty:
        return t, None
    d = d.set_index(pd.to_datetime(d.date))
    f = d.adjusted_close / d.close                            # dividend/split adjust the OHLC for Heikin Ashi
    return t, pd.DataFrame({"o": d.open * f, "h": d.high * f, "l": d.low * f, "c": d.adjusted_close})


with ThreadPoolExecutor(3) as ex:                          # 8 threads hit EODHD 429s
    ohlc = {t: d for t, d in ex.map(daily, sectors + COMMOD + ["SPY"]) if d is not None}
px = pd.DataFrame({t: d.c for t, d in ohlc.items()}).sort_index()
px = px.where(px > 0)
spy, cfg = px["SPY"], Config().stock
G, RSI, HA, HAW = {}, {}, {}, {}
for t in px.columns.drop("SPY"):
    c = px[t].dropna()
    if len(c) > MIN_HIST:
        G[t] = ind.independent(c, spy.reindex(c.index).ffill(), cfg).isortino > 0
        RSI[t] = ind.rsi(c, cfg.rsi_len)
        o = ohlc[t].loc[c.index]
        HA[t] = ind.weighted_ha(o.o, o.h, o.l, o.c, cfg.ha_len) > 0          # engine Heikin Ashi trend rising
        HAW[t] = ind.weekly_ha(o.o, o.h, o.l, o.c, cfg.ha_weekly_len) > 0
G, RSI = pd.DataFrame(G).reindex(px.index), pd.DataFrame(RSI).reindex(px.index)
ha, haw = (pd.DataFrame(x).reindex(px.index).fillna(False).astype(bool) for x in (HA, HAW))
RM = RSI.rolling(14).mean()                                # TradingView default: SMA 14 (as one_dip)
up = lambda a, b: (a > b) & (a.shift(1) <= b.shift(1))
cols = list(G.columns)
P = px[cols]
near = (P <= (1 + BAND) * P.cummin()) & (P.notna().cumsum() >= MIN_HIST)
rx = up(RSI, RM)
rx3 = rx.rolling(3).max().fillna(0).astype(bool) & (RSI > RM)   # crossed in the last 3 days, still above (parked best)
green = G.fillna(False).astype(bool)
exitB = ~green & up(-RSI, -RM)
print(f"days {px.index[0].date()}..{px.index[-1].date()}  sectors {len([t for t in cols if t in sectors])}  "
      f"commodities {len([t for t in cols if t in COMMOD])}\n")


def trades(sig, names):
    """entry t -> fill t+1 close; fixed-horizon returns minus SPY and the exit-B trade; COOL-session re-entry gap per ETF"""
    out = []
    for t in names:
        s, c, xb, sp = sig[t].fillna(False).values, P[t].values, exitB[t].values, spy.values
        i, n = 0, len(s)
        while i < n - 1:
            if s[i] and not np.isnan(c[i + 1]):
                e, r = i + 1, {"etf": t, "date": P.index[i]}
                for k in (63, 126, 252):
                    if e + k < n and not np.isnan(c[e + k]):
                        r[f"r{k}"] = c[e + k] / c[e] - 1
                        r[f"x{k}"] = r[f"r{k}"] - (sp[e + k] / sp[e] - 1)
                j = next((j for j in range(e + 1, n) if xb[j]), None)
                if j is not None and j + 1 < n:
                    r["rB"], r["dB"] = c[j + 1] / c[e] - 1, j + 1 - e
                    r["xB"] = r["rB"] - (sp[j + 1] / sp[e] - 1)
                out.append(r); i += COOL
            else:
                i += 1
    return pd.DataFrame(out)


RULES = {"near low (any day)": near, "near low + green DD": near & green, "near low + RSI x up SMA14": near & rx,
         "near low + green DD + RSI x up (3d)": near & green & rx3,
         "NO low filter: green DD + RSI x up (3d)": green & rx3,
         "near low + HA up": near & ha, "near low + weekly HA up": near & haw, "near low + green DD + HA up": near & green & ha,
         "near low + green DD + weekly HA up": near & green & haw}
for name, g in (("SECTORS", [t for t in cols if t in sectors]), ("COMMODITIES", [t for t in cols if t in COMMOD])):
    rows = []
    for lab, sig in RULES.items():
        d = trades(sig, g)
        if d.empty:
            continue
        m = d.date.dt.to_period("M").nunique()
        rows.append(dict(rule=lab, n=len(d), months=m, r6m=d.r126.mean() * 100, hit6=(d.r126 > 0).mean() * 100,
                         x6m=d.x126.mean() * 100, r12m=d.r252.mean() * 100, x12m=d.x252.mean() * 100,
                         t12=d.x252.mean() / d.x252.std() * np.sqrt(d.date.dt.year.nunique()) if d.x252.std() > 0 else np.nan,
                         exB=d.rB.mean() * 100, exB_vs_spy=d.xB.mean() * 100, exB_days=d.dB.median(),
                         exB_hit=(d.rB > 0).mean() * 100))
    print(f"== {name} (returns %, x = minus SPY; t12 uses distinct signal YEARS as n: 12m windows of signals in nearby months overlap; exB = exit on red DD + RSI x down)")
    print(pd.DataFrame(rows).set_index("rule").round(1).to_string() + "\n")

# ROBUSTNESS of the near-low filters on sectors (user: "+5.7% vs SPY t 0.9 is not bad"): placebo = each ETF's green-DD
# series circularly shifted by a random offset (keeps its on/off block lengths, breaks the timing), era split, drop the top.
sec = [t for t in cols if t in sectors]
rng = np.random.default_rng(0)
for lab_r, rule, shuf in (("near low + green DD", near & green, green), ("near low + weekly HA up", near & haw, haw),
                          ("near low + green DD + weekly HA up", near & green & haw, green & haw)):
    real = trades(rule, sec)
    print(f"\n== CHECKS: {lab_r}, sectors (x12 = 12m minus SPY, %); placebo shifts the filter series")
    for lab, m in (("2002-2014", real.date < "2015"), ("2015-2026", real.date >= "2015")):
        s = real[m]
        print(f"{lab}: n {len(s)}  x12 {s.x252.mean() * 100:+.1f}  median {s.x252.median() * 100:+.1f}  hit {(s.x252 > 0).mean() * 100:.0f}%")
    s = real.dropna(subset=["x252"]).sort_values("x252")
    print(f"drop the best trade ({s.etf.iloc[-1]} {s.date.iloc[-1].date()} {s.x252.iloc[-1] * 100:+.0f}): x12 {s.x252.iloc[:-1].mean() * 100:+.1f}; "
          f"drop best 5: {s.x252.iloc[:-5].mean() * 100:+.1f}; median all {s.x252.median() * 100:+.1f}")
    top = s.groupby("etf").x252.sum().idxmax()
    print(f"drop the top ETF ({top}, {int((s.etf == top).sum())} trades): x12 {s[s.etf != top].x252.mean() * 100:+.1f}")
    null = []
    for _ in range(200):
        gs = pd.DataFrame({t: np.roll(shuf[t].values, rng.integers(252, len(green) - 252)) for t in sec}, index=green.index)
        null.append(trades(near[sec] & gs, sec).x252.mean())
    null = np.array(null)
    print(f"placebo (200 random shifts): mean x12 {null.mean() * 100:+.1f}, 95th pct {np.percentile(null, 95) * 100:+.1f}; "
          f"real {s.x252.mean() * 100:+.1f} -> p {(null >= s.x252.mean()).mean():.2f}")

# TAKE PROFIT (user: "is it because we dont take profit"): exit at the first close >= entry x (1 + TP), else after 252
# sessions; optional stop at entry x (1 - SL). ret/yr = sum of trade returns / sum of days held x 252 (cash freed early is
# reusable), x = trade minus SPY over the same days. Baseline "any day" = same exits on every day of every sector ETF.
def tp_trades(sig, names, tp, sl=None):
    out = []
    for t in names:
        s, c, sp = sig[t].fillna(False).values, P[t].values, spy.values
        i, n = 0, len(s)
        while i < n - 253:
            if s[i] and not np.isnan(c[i + 1]):
                e = i + 1
                k = next((k for k in range(e + 1, e + 253) if c[k] >= c[e] * (1 + tp) or (sl and c[k] <= c[e] * (1 - sl))), e + 252)
                if not np.isnan(c[k]):
                    out.append(dict(etf=t, r=c[k] / c[e] - 1, x=c[k] / c[e] - sp[k] / sp[e], days=k - e, date=P.index[i]))
                i += COOL
            else:
                i += 1
    return pd.DataFrame(out)


print("\n== TAKE PROFIT, sectors (max hold 252 sessions)")
rows = []
for lab, rule in (("near low", near), ("near low + green DD", near & green), ("any day (baseline)", P.notna())):
    for tp, sl in ((9, None), (0.1, None), (0.2, None), (0.3, None), (0.5, None), (0.2, 0.2), (0.3, 0.15)):
        d = tp_trades(rule, sec, tp, sl)
        m = d.date.dt.to_period("M").nunique()
        rows.append(dict(rule=lab, exit="hold 252" if tp == 9 else f"TP {tp:.0%}" + (f" SL {sl:.0%}" if sl else ""), n=len(d),
                         hit_tp=(d.days < 252).mean() * 100, days=d.days.median(), r=d.r.mean() * 100, x=d.x.mean() * 100,
                         t=d.x.mean() / d.x.std() * np.sqrt(d.date.dt.year.nunique()), r_yr=d.r.sum() / d.days.sum() * 25200,
                         x_yr=d.x.sum() / d.days.sum() * 25200, worst=d.r.min() * 100))
print(pd.DataFrame(rows).set_index(["rule", "exit"]).round(1).to_string())

# WHAT THE WINNERS SHARE (user: "so those winners have nothing else in common"): features at the entry day for every
# near-low trade (sectors), top 20% by 12m excess vs the rest. Features: depth below the prior peak, months since the peak,
# 1m/6m momentum, 1y vol, RSI, DD score, SPY's own state (drawdown, above its 200d), ETF age. Each feature: winners'
# median vs the rest, and the 12m excess of the trades above vs below the feature's median, split by era (a real trait
# should hold in both halves).
nt = trades(near, sec).dropna(subset=["x252"])
spy_dd, spy_200 = spy / spy.cummax() - 1, spy > spy.rolling(200).mean()
F = []
for _, r in nt.iterrows():
    c, i = P[r.etf].dropna(), r.date
    k = c.index.get_loc(i)
    F.append(dict(depth=c.iloc[k] / c.iloc[:k + 1].max() - 1, months_since_peak=(k - c.iloc[:k + 1].values.argmax()) / 21,
                  mom1=c.iloc[k] / c.iloc[max(k - 21, 0)] - 1, mom6=c.iloc[k] / c.iloc[max(k - 126, 0)] - 1,
                  vol=c.pct_change().iloc[max(k - 252, 1):k + 1].std() * 252 ** 0.5, rsi=RSI.at[i, r.etf],
                  dd_score=ind.independent(c.iloc[:k + 1], spy.reindex(c.index[:k + 1]).ffill(), cfg).isortino.iloc[-1],
                  spy_dd=spy_dd.at[i], spy_above_200=float(spy_200.at[i]), age_years=k / 252))
nt = pd.concat([nt.reset_index(drop=True), pd.DataFrame(F)], axis=1)
win = nt.x252 >= nt.x252.quantile(0.8)
print(f"\n== WINNERS (top 20% by 12m vs SPY, n {win.sum()}) vs the rest (n {(~win).sum()}), near-low sector trades")
print(nt[win].sort_values("x252", ascending=False)[["etf", "date", "x252", "depth", "months_since_peak", "mom6", "vol", "spy_dd"]]
      .assign(date=lambda d: d.date.dt.date).round(2).to_string(index=False))
old = nt.date < "2015"
rows = []
for f in ["depth", "months_since_peak", "mom1", "mom6", "vol", "rsi", "dd_score", "spy_dd", "spy_above_200", "age_years"]:
    hi = nt[f] > nt[f].median()
    rows.append(dict(feature=f, win_median=nt.loc[win, f].median(), rest_median=nt.loc[~win, f].median(),
                     x12_above=nt.loc[hi, "x252"].mean() * 100, x12_below=nt.loc[~hi, "x252"].mean() * 100,
                     gap_0214=(nt.loc[hi & old, "x252"].mean() - nt.loc[~hi & old, "x252"].mean()) * 100,
                     gap_1526=(nt.loc[hi & ~old, "x252"].mean() - nt.loc[~hi & ~old, "x252"].mean()) * 100))
print("\nper feature: medians, 12m excess above vs below the feature median, and that gap per era (same sign = consistent)")
print(pd.DataFrame(rows).set_index("feature").round(2).to_string())
print("\nwinners by ETF:", nt[win].etf.value_counts().to_dict())
print("winners by year:", nt[win].date.dt.year.value_counts().sort_index().to_dict())
print("all trades by year:", nt.date.dt.year.value_counts().sort_index().to_dict())

# FOLLOW-UP: high 1y vol (>= 35%/yr, fixed cut) was the only winner trait with a large same-sign gap in both eras. Is it
# real for near-low entries, or do volatile ETFs just beat SPY on any day (beta in a rising market)?
vol1y = P.pct_change().rolling(252).std() * 252 ** 0.5
for lab, rule in (("near low + vol >= 35%", near & (vol1y >= 0.35)), ("near low + vol < 35%", near & (vol1y < 0.35)),
                  ("any day + vol >= 35%", P.notna() & (vol1y >= 0.35)), ("near low + vol >= 35% + green DD", near & green & (vol1y >= 0.35))):
    d = trades(rule, sec).dropna(subset=["x252"]).sort_values("x252")
    m = d.date.dt.to_period("M").nunique()
    o = d.date < "2015"
    print(f"{lab}: n {len(d)} x12 {d.x252.mean() * 100:+.1f} t {d.x252.mean() / d.x252.std() * np.sqrt(d.date.dt.year.nunique()):.1f} median "
          f"{d.x252.median() * 100:+.1f} | 2002-14 {d[o].x252.mean() * 100:+.1f} (n {o.sum()}) 2015-26 {d[~o].x252.mean() * 100:+.1f} "
          f"(n {(~o).sum()}) | drop best 5 {d.x252.iloc[:-5].mean() * 100:+.1f} | worst {d.x252.min() * 100:+.0f}")

# LEAD CHECK: vol cut sweep 25..50%/yr (a real effect should not live only at 35%), each with a placebo that circularly
# shifts each ETF's green-DD series (100 draws) -> p = share of draws with x12 >= real.
print("\n== VOL CUT SWEEP: near low + 1y vol >= cut + green DD, sectors")
for cut in (0.25, 0.30, 0.35, 0.40, 0.45, 0.50):
    hv = near[sec] & (vol1y[sec] >= cut)
    d = trades(hv & green[sec], sec).dropna(subset=["x252"])
    if len(d) < 5:
        print(f"cut {cut:.0%}: n {len(d)}"); continue
    m, o = d.date.dt.to_period("M").nunique(), d.date < "2015"
    null = [trades(hv & pd.DataFrame({t: np.roll(green[t].values, rng.integers(252, len(green) - 252)) for t in sec},
                                     index=green.index), sec).x252.mean() for _ in range(100)]
    no_dd = trades(hv, sec).x252.mean()
    print(f"cut {cut:.0%}: n {len(d)} x12 {d.x252.mean() * 100:+.1f} t {d.x252.mean() / d.x252.std() * np.sqrt(d.date.dt.year.nunique()):.1f} "
          f"median {d.x252.median() * 100:+.1f} | 02-14 {d[o].x252.mean() * 100:+.1f} (n {o.sum()}) 15-26 "
          f"{d[~o].x252.mean() * 100:+.1f} (n {(~o).sum()}) | no DD filter {no_dd * 100:+.1f} | placebo mean "
          f"{np.nanmean(null) * 100:+.1f} p {(np.array(null) >= d.x252.mean()).mean():.2f}")
