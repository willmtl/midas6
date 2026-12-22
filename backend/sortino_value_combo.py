#!/usr/bin/env python
"""Does the VALUE + SORTINO combination work historically? Base = Sortino full BUY (cross + DD>0, per-ticker
own calendar). Adds a PIT value gate at entry (P/B / profitability from panels pb & pe_ttm, monthly ffilled
to daily). Compares Sortino-alone vs several value definitions. $1B+ liquid. Saves BacktestResult."""
import os, json
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings"); os.environ["MKT_GATE"] = "0"
import django; django.setup()
import numpy as np, pandas as pd
import sortino_dd_scanner as S

S.ULCER_MIN = 0.0
WARM = max(S.SORT_WIN + S.SORT_SMOOTH + S.SORT_RSI + S.SORT_EMA, S.DD_DD, 200)
MCAP_FLOOR = 1e9; START = pd.Timestamp(S.START_DATE)
# value variants: name -> (pb_max, require_profit)
VARIANTS = {"sortino only": (None, False), "pb<5 & prof": (5.0, True), "pb<3 & prof": (3.0, True),
            "pb<2 & prof": (2.0, True), "pb<3 (any)": (3.0, False)}

b = S.pickle.load(open(S.PANELS, "rb"))
uni = list(b["common"]); mcap_m = b.get("mktcap_usd"); pb_p = b.get("pb"); pe_p = b.get("pe_ttm"); bankrupt = set(b["bankrupt_tk"])
cd = S.load_candles(uni)
ent = {k: [] for k in VARIANTS}; pf = {k: [] for k in VARIANTS}; all_dates = set()
for tk in uni:
    d = cd.get(tk)
    if d is None or "Close" not in d: continue
    c = d["Close"].dropna(); c = c[c > 0]
    if len(c) < WARM + 30: continue
    idx = c.index
    o = d["Open"].reindex(idx).ffill(); h = d["High"].reindex(idx).ffill(); l = d["Low"].reindex(idx).ffill()
    v = d["Volume"].reindex(idx).fillna(0.0); ohlc4 = (o + h + l + c) / 4.0
    ind = S.compute_indicators(c.to_frame(tk), ohlc4.to_frame(tk))
    srsi = ind["srsi"][tk].to_numpy(); se = ind["srsi_ema"][tk].to_numpy()
    nr = ind["nrsi"][tk].to_numpy(); ne = ind["nrsi_ema"][tk].to_numpy()
    dd = ind["dd_score"][tk].to_numpy(); ulc = ind["ulcer"][tk].to_numpy()
    cl = c.to_numpy(); valid = np.isfinite(cl); ret = c.pct_change().to_numpy()
    dvol = (c * v).rolling(63, min_periods=20).mean().to_numpy()
    mc = mcap_m[tk].reindex(idx, method="ffill").to_numpy() if (mcap_m is not None and tk in mcap_m.columns) else None
    pbv = pb_p[tk].reindex(idx, method="ffill").to_numpy() if (pb_p is not None and tk in pb_p.columns) else np.full(len(idx), np.nan)
    pev = pe_p[tk].reindex(idx, method="ffill").to_numpy() if (pe_p is not None and tk in pe_p.columns) else np.full(len(idx), np.nan)
    dts = idx.to_numpy(); isb = tk in bankrupt
    trips = S.run_state_machine(0, cl, srsi, se, nr, ne, dd, ulc, valid, WARM)
    for (ei, xir, reason, bac) in trips:
        if dts[ei] < START.to_datetime64(): continue
        openend = xir < 0; xi = (len(cl) - 1) if openend else xir
        if xi <= ei or not (dvol[ei] >= S.MINVOL): continue
        mcv = mc[ei] if mc is not None else np.nan
        if not (np.isfinite(mcv) and mcv >= MCAP_FLOOR): continue
        rt = (cl[xi] / cl[ei] - 1.0) * 100.0; p_b = pbv[ei]; p_e = pev[ei]
        seg_d = dts[ei + 1:xi + 1]; seg_r = np.nan_to_num(ret[ei + 1:xi + 1], nan=0.0)
        if isb and openend and len(seg_r): seg_r[-1] = -1.0
        for k, (pbmax, prof) in VARIANTS.items():
            if pbmax is not None:
                if not (np.isfinite(p_b) and 0 < p_b < pbmax): continue
                if prof and not (np.isfinite(p_e) and p_e > 0): continue
            ent[k].append(rt)
            pf[k].append(dict(entry=dts[ei], exit=dts[xi], dates=seg_d, rets=seg_r))
            all_dates.update(seg_d.tolist())

master = np.array(sorted(all_dates)); pos = {d: i for i, d in enumerate(master)}; M = len(master)
sq = S.load_candles(["SPY", "QQQ"])
def book(trips, maxpos=0):
    ts = trips
    if maxpos > 0:
        ts2 = sorted(ts, key=lambda x: x["entry"]); adm = []; ends = []
        for x in ts2:
            ends = [e for e in ends if e > x["entry"]]
            if len(ends) < maxpos: adm.append(x); ends.append(x["exit"])
        ts = adm
    dsum = np.zeros(M); wsum = np.zeros(M)
    for x in ts:
        p = np.array([pos[d] for d in x["dates"]])
        if len(p): np.add.at(dsum, p, x["rets"]); np.add.at(wsum, p, 1.0)
    port = np.where(wsum > 0, dsum / wsum, 0.0); inv = np.where(wsum > 0)[0]
    if len(inv) < 2: return None
    a, z = inv[0], inv[-1]; pr = pd.Series(port[a:z+1], index=pd.to_datetime(master[a:z+1]))
    eq = (1 + pr).cumprod(); yrs = (pr.index[-1] - pr.index[0]).days / 365.25
    return dict(n=len(ts), total=round(float(eq.iloc[-1]-1)*100), cagr=round(((eq.iloc[-1])**(1/yrs)-1)*100, 1) if yrs > 0 else 0,
                sharpe=round(float(pr.mean()/pr.std()*np.sqrt(252)), 2) if pr.std() > 0 else 0,
                maxdd=round(float((eq/eq.cummax().clip(lower=1)-1).min()*100), 1))
def bench(sym):
    s = sq.get(sym, {}).get("Close"); s = s.dropna(); s = s[s.index <= pd.to_datetime(master[-1])]
    s = s.iloc[max(int(s.index.searchsorted(pd.to_datetime(master[0]))) - 1, 0):]   # from the close before the first return day
    return round(float(s.iloc[-1]/s.iloc[0]-1)*100) if len(s) > 1 else None

print("VALUE + SORTINO combination (historical, per-ticker, $1B+)\n")
print(f"{'variant':<16}{'trades':>8}{'mean':>7}{'med':>7}{'win%':>6}{'ALL-EW':>8}{'CAGR':>6}{'Shrp':>6}{'maxDD':>7}{'max10':>7}")
print("-" * 80)
out = {}
for k in VARIANTS:
    rt = np.array(ent[k]); a = book(pf[k]); b10 = book(pf[k], maxpos=10)
    if a is None: print(f"{k:<16} (no trades)"); continue
    print(f"{k:<16}{len(rt):>8}{np.mean(rt):>+7.2f}{np.median(rt):>+7.2f}{np.mean(rt>0)*100:>6.0f}{a['total']:>+8}{a['cagr']:>6}{a['sharpe']:>6}{a['maxdd']:>7}{b10['total']:>+7}")
    out[k] = dict(trades=len(rt), mean=round(float(np.mean(rt)), 2), median=round(float(np.median(rt)), 2), all=a, max10=b10)
print("-" * 80)
print(f"{'SPY / QQQ':<16}{'':>8}{'':>7}{'':>7}{'':>6}{bench('SPY'):>+8}{'':>6}{'':>6}{'':>7}{bench('QQQ'):>+7}")
payload = dict(strategy="value+sortino combo (Sortino BUY + PIT P/B/profit gate)", computed_at=pd.Timestamp.now("UTC").isoformat(),
               variants=out, spy=bench("SPY"), qqq=bench("QQQ"))
_tmp = str("/app/.data/studies/sortino_value_combo.json") + ".tmp"
json.dump(payload, open(_tmp, "w"), indent=1, default=str)
os.replace(_tmp, "/app/.data/studies/sortino_value_combo.json")
try:
    from core.models import BacktestResult as BR
    from django.utils import timezone as tz
    BR.objects.update_or_create(kind="sortino_value_combo", defaults=dict(computed_at=tz.now(), payload=payload))
    print("\nsaved BacktestResult[sortino_value_combo]")
except Exception as e:
    print("BR save skipped:", e)
