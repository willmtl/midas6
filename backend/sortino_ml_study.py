#!/usr/bin/env python
"""ML study: which conditions after a Sortino-RSI bull cross predict 21-day excess return vs SPY?

Rows   = ticker-days 0..10 bars after a Sortino-RSI cross above its EMA (own calendar, per ticker).
Label  = 21-day forward return minus SPY's 21-day forward return over the same dates.
Feats  = asset/SPY RSI14 + run lengths above/below 50, bars since cross, Sortino-RSI gap, OHLC4-RSI gap,
         DD score asset/SPY, drawdown percentile, Ulcer, momentum, market cap.
Steps  1) HistGradientBoosting, walk-forward by year (purged), last 2 years held out.
       2) Permutation importance + binned partial dependence on the holdout.
       3) Brute-force grid of simple rules ranked on train years, re-checked on the holdout, vs Pine BUY.
Writes <PANELS dir>/studies/sortino_ml_study.json + sortino_ml_rows.parquet.
"""
import os, json, itertools
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.inspection import permutation_importance
import sortino_dd_scanner as S

S.ULCER_MIN = 0.0
WARM = max(S.SORT_WIN + S.SORT_SMOOTH + S.SORT_RSI + S.SORT_EMA, S.DD_DD, 200)
H = 21                      # label horizon (bars)
POST = 10                   # rows: bars 0..POST after the cross
PURGE = pd.Timedelta(days=45)
HOLD_YEARS = 2
MCAP_FLOOR = 1e9
START = pd.Timestamp(S.START_DATE)
OUT = os.path.join(os.path.dirname(S.PANELS), "studies")


def run_len(above):
    """Signed run length: +k = k consecutive bars True, -k = k consecutive bars False."""
    g = (above != above.shift()).cumsum()
    k = above.groupby(g).cumcount() + 1
    return k.where(above, -k)


def pct_rank(x, n):
    return x.rolling(n, min_periods=n).rank(pct=True)


def base_feats(c, ohlc4, tk):
    ind = {k: v[tk] for k, v in S.compute_indicators(c.to_frame(tk), ohlc4.to_frame(tk)).items()}
    rsi = S.wilder_rsi(c, 14)
    f = pd.DataFrame(index=c.index)
    f["rsi"] = rsi
    f["rsi_run"] = run_len(rsi > 50)
    f["srsi"] = ind["srsi"]
    f["srsi_gap"] = ind["srsi"] - ind["srsi_ema"]
    f["nrsi_gap"] = ind["nrsi"] - ind["nrsi_ema"]
    f["dd"] = ind["dd_score"]
    f["dd_pct"] = pct_rank(-ind["dist_hi"], 252)      # 1 = deepest 60-bar drawdown of the past year
    f["ulcer"] = ind["ulcer"]
    f["mom21"] = c.pct_change(21)
    f["mom126"] = c.pct_change(126)
    return f, ind


# ---------- build rows ----------
b = S.pickle.load(open(S.PANELS, "rb"))           # project's own panels file (same as sortino_clean_backtest)
uni = list(b["common"]); mcap_m = b.get("mktcap_usd")
cd = S.load_candles(uni + ["SPY"])

spy = cd["SPY"]; sc = spy["Close"].dropna()
sf, _ = base_feats(sc, (spy["Open"] + spy["High"] + spy["Low"] + spy["Close"]).reindex(sc.index) / 4.0, "SPY")
sf = sf[["rsi", "rsi_run", "dd", "dd_pct", "mom21"]].add_prefix("spy_")

rows = []
for tk in uni:
    d = cd.get(tk)
    if d is None or tk == "SPY": continue
    c = d["Close"].dropna(); c = c[c > 0]
    if len(c) < WARM + 30: continue
    idx = c.index
    o = d["Open"].reindex(idx).ffill(); h = d["High"].reindex(idx).ffill(); l = d["Low"].reindex(idx).ffill()
    f, ind = base_feats(c, (o + h + l + c) / 4.0, tk)
    f = f.join(sf.reindex(idx, method="ffill"))
    f["dd_rel"] = f["dd"] - f["spy_dd"]
    # cross events and bars since the last one
    s, se = ind["srsi"], ind["srsi_ema"]
    cu = (s.shift() <= se.shift()) & (s > se)
    pos = np.arange(len(idx))
    last = pd.Series(np.where(cu, pos, np.nan), index=idx).ffill()
    f["since_x"] = pos - last
    # label: 21-bar fwd return minus SPY over the same calendar dates
    fwd_i = pos + H
    ok = fwd_i < len(idx)
    cl = c.to_numpy(); spy_on = sc.reindex(idx, method="ffill").to_numpy()
    lab = np.full(len(idx), np.nan)
    lab[ok] = cl[fwd_i[ok]] / cl[ok] - spy_on[fwd_i[ok]] / spy_on[ok]
    f["y"] = lab
    # Pine BUY entries (for comparison)
    v = d["Volume"].reindex(idx).fillna(0.0)
    dvol = (c * v).rolling(63, min_periods=20).mean()
    trips = S.run_state_machine(0, cl, s.to_numpy(), se.to_numpy(), ind["nrsi"].to_numpy(),
                                ind["nrsi_ema"].to_numpy(), ind["dd_score"].to_numpy(),
                                ind["ulcer"].to_numpy(), np.isfinite(cl), WARM)
    f["pine_buy"] = False
    f.iloc[[t[0] for t in trips], f.columns.get_loc("pine_buy")] = True
    mc = mcap_m[tk].reindex(idx, method="ffill") if (mcap_m is not None and tk in mcap_m.columns) else pd.Series(np.nan, idx)
    f["log_mcap"] = np.log10(mc)
    keep = (f["since_x"] <= POST) & (pos >= WARM) & (idx >= START) & (dvol >= S.MINVOL) & ((mc >= MCAP_FLOOR) if mcap_m is not None else True) & f["y"].notna()   # unknown mcap is not eligible (NaN used to pass the floor)
    f = f[keep]
    f["tk"] = tk
    rows.append(f)

df = pd.concat(rows).reset_index(names="date")
df["y"] = df["y"].clip(-1.0, 3.0)                 # tame split/data spikes
FEATS = [c for c in df.columns if c not in ("date", "tk", "y", "pine_buy")]
print(f"rows={len(df):,} tickers={df.tk.nunique()} {df.date.min().date()}..{df.date.max().date()}")
print(f"base mean excess21={df.y.mean():+.4f}  pine_buy rows={df.pine_buy.sum():,} mean={df.y[df.pine_buy].mean():+.4f}")


def ic(a, b):
    return pd.Series(np.asarray(a)).rank().corr(pd.Series(np.asarray(b)).rank())


def month_t(y, dates):
    """t-stat on monthly means (rows overlap heavily; this clusters by month)."""
    m = pd.Series(y.to_numpy()).groupby(pd.DatetimeIndex(dates).to_period("M")).mean()
    return m.mean() / (m.std(ddof=1) / np.sqrt(len(m))) if len(m) > 2 else np.nan


def model():
    return HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, max_leaf_nodes=31,
                                         min_samples_leaf=500, l2_regularization=1.0, random_state=0)


# ---------- walk-forward ----------
last_year = df.date.max().year
hold_start = pd.Timestamp(f"{last_year - HOLD_YEARS + 1}-01-01")
wf = []
for yr in range(START.year + 3, hold_start.year):
    t0 = pd.Timestamp(f"{yr}-01-01")
    tr = df[df.date < t0 - PURGE]; te = df[(df.date >= t0) & (df.date < pd.Timestamp(f"{yr + 1}-01-01"))]
    m = model().fit(tr[FEATS], tr.y)
    p = m.predict(te[FEATS]); top = p >= np.quantile(p, 0.9)
    wf.append(dict(year=yr, n=len(te), ic=ic(p, te.y), all=te.y.mean(), top10=te.y.to_numpy()[top].mean(),
                   pine=te.y[te.pine_buy].mean()))
wf = pd.DataFrame(wf)
print("\nwalk-forward (mean excess21 by group):\n", wf.round(4).to_string(index=False))

tr = df[df.date < hold_start - PURGE]; ho = df[df.date >= hold_start]
m = model().fit(tr[FEATS], tr.y)
p = m.predict(ho[FEATS])
ho_top = p >= np.quantile(p, 0.9)
hold = dict(n=len(ho), ic=ic(p, ho.y), all=ho.y.mean(), top10=ho.y.to_numpy()[ho_top].mean(), pine=ho.y[ho.pine_buy].mean())
print("\nholdout", hold_start.date(), {k: round(v, 4) for k, v in hold.items()})

hs = ho.sample(min(len(ho), 40000), random_state=0)
pi = permutation_importance(m, hs[FEATS], hs.y, n_repeats=3, random_state=0, scoring="r2")
imp = pd.Series(pi.importances_mean, FEATS).sort_values(ascending=False)
print("\npermutation importance (holdout):\n", imp.round(5).to_string())

# binned partial dependence: mean label by feature decile (train) — readable thresholds
pdp = {}
for fe in imp.index[:8]:
    q = pd.qcut(tr[fe], 10, duplicates="drop")
    g = tr.groupby(q, observed=True).y.agg(["mean", "size"])
    pdp[fe] = [(str(k), round(r["mean"], 4), int(r["size"])) for k, r in g.iterrows()]
    print(f"\n{fe}:", " | ".join(f"{k} {mu:+.4f}" for k, mu, _ in pdp[fe]))

# ---------- brute-force rule grid ----------
GRID = {
    "rsi_run":     [None, ("ge", 1), ("ge", 3), ("ge", 5), ("ge", 10), ("ge", 20), ("le", -1), ("le", -5)],
    "spy_rsi_run": [None, ("ge", 1), ("ge", 5), ("ge", 10), ("ge", 20), ("le", -1)],
    "since_x":     [None, ("le", 0), ("le", 2), ("le", 5)],
    "dd":          [None, ("ge", 0.0), ("ge", 0.01), ("ge", 0.1), ("ge", 0.3), ("lt", 0.0)],
    "spy_dd":      [None, ("ge", 0.0), ("lt", 0.0)],
    "dd_pct":      [None, ("le", 0.3), ("ge", 0.7)],
    "srsi":        [None, ("le", 40), ("ge", 50)],
}
OPS = {"ge": np.greater_equal, "le": np.less_equal, "lt": np.less}
mask_cache = {(k, c): (OPS[c[0]](df[k].to_numpy(), c[1]) if c else np.ones(len(df), bool))
              for k, cs in GRID.items() for c in cs}
is_tr = (df.date < hold_start - PURGE).to_numpy(); is_ho = (df.date >= hold_start).to_numpy()
res = []
for combo in itertools.product(*[[(k, c) for c in cs] for k, cs in GRID.items()]):
    mk = np.logical_and.reduce([mask_cache[kc] for kc in combo])
    a, bh = mk & is_tr, mk & is_ho
    if a.sum() < 2000 or bh.sum() < 200: continue
    res.append(dict(rule=" & ".join(f"{k} {c[0]} {c[1]}" for k, c in combo if c) or "ALL",
                    n_tr=int(a.sum()), tr=df.y[a].mean(), t_tr=month_t(df.y[a], df.date[a]),
                    n_ho=int(bh.sum()), ho=df.y[bh].mean()))
res = pd.DataFrame(res).sort_values("t_tr", ascending=False)
print(f"\nrule grid: {len(res):,} combos tested; top 25 by train month-clustered t:")
print(res.head(25).round(4).to_string(index=False))
pb = df.pine_buy.to_numpy()
ref = {"pine_buy": dict(tr=df.y[pb & is_tr].mean(), ho=df.y[pb & is_ho].mean(),
                        n_tr=int((pb & is_tr).sum()), n_ho=int((pb & is_ho).sum())),
       "all_rows": dict(tr=df.y[is_tr].mean(), ho=df.y[is_ho].mean())}
print("\nreference:", {k: {kk: round(vv, 4) for kk, vv in v.items()} for k, v in ref.items()})
print("rank corr train vs holdout mean across rules:", round(ic(res.tr, res.ho), 3))

os.makedirs(OUT, exist_ok=True)
_dst = os.path.join(OUT, "sortino_ml_rows.parquet")
_tmp = str(_dst) + ".tmp"
df.to_parquet(_tmp)
os.replace(_tmp, _dst)
_dst = os.path.join(OUT, "sortino_ml_study.json")
_tmp = str(_dst) + ".tmp"
json.dump(dict(walk_forward=wf.to_dict("records"), holdout=hold, importance=imp.to_dict(), pdp=pdp,
               top_rules=res.head(100).to_dict("records"), reference=ref),
          open(_tmp, "w"), indent=1, default=float)
os.replace(_tmp, _dst)
