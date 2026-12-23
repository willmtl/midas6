"""Can a long straddle reach Sharpe 3? Search over conditioned entries on an index ETF (TK, default QQQ), ThetaData NBBO at
15:50 ET (QUOTE rule). Every session d: ATM straddle (strike nearest the parity-implied spot of the nearest expiry), expiry
nearest the target DTE (7 / 30) that outlives the exit; bought at d's ask, sold at the bid h sessions later (h = 1 / 5 / 10).
Unhedged, and delta-hedged at each 15:50 with the underlying at the parity spot (BS delta from the legs' mid IVs; shortcut:
stock spread not charged, ~0.01% of spot per rebalance, small vs option spreads).
Signals known at d (quantiles expanding over the past only, 250 obs warm-up):
  cheap    straddle IV / HAR-RV forecast bottom 20%; IV / RV20 bottom 20%; IV 252d rank bottom 20%
  rich     same, top 20% (the mirror, to see the sign)
  regime   VIX / VIX3M > 1 (backwardation); VIX 5d change top 20%; |1d return| top 10% (shock day)
  combo    cheap IV/HAR and |1d return| top 20% (cheap vol right after a move); corr break (20d corr with QQQ minus its 252d median < -0.3)
  macro    FOMC decision inside the hold / next session; term: 7 DTE IV / 30 DTE IV bottom 20% (front cheap), and with FOMC
  events   single names: earnings reaction inside the hold; 1..3 sessions after a reaction; corr break without earnings
Book: non-overlapping blocks of h sessions; a block holds one straddle when its signal is on at the block start, else
cash. Sharpe = mean / sd of block returns * sqrt(252 / h), median over the h block offsets; premium sizing cancels out.
Halves 2021..2023 | 2024+; pass = Sharpe >= 3 in both halves. Tails per trade (q10 / q50 / q90, mean without the top 5%).
  cd backend && deck-stack exec backend -- env PYTHONPATH=/app CHAIN_DIR=/app/engine/.cache/chain_src TK=QQQ timeout 3h python -m engine.experiments.long_straddle_search"""
import os
import numpy as np
import pandas as pd
import yfinance as yf
from engine import data, vol

TK = os.environ.get("TK", "QQQ")
CD = os.environ.get("CHAIN_DIR")   # copies of chain_at parquets fetched by other sessions (THREADS=1 fetch runs ~4 sessions/min)
ch = pd.concat([pd.read_parquet(f"{CD}/{TK}/{y}.parquet") if CD else data.chain_at(TK, y) for y in range(2020, 2027)
                if not CD or os.path.exists(f"{CD}/{TK}/{y}.parquet")])
ch = ch.astype({"date": "datetime64[ns]", "expiration": "datetime64[ns]", "strike": float})
ch = ch[(ch.bid > 0) & (ch.ask >= ch.bid)].assign(mid=lambda x: (x.bid + x.ask) / 2)
G = {d: g.set_index(["expiration", "strike", "right"]).sort_index() for d, g in ch.groupby("date")}
days = pd.DatetimeIndex(sorted(G))
print(f"{TK}: {len(days)} sessions {days[0].date()}..{days[-1].date()}", flush=True)

def spot(g, d):     # parity spot from the nearest expiry: K + C - P at the strike where |C - P| is smallest
    e = g.index.get_level_values(0)
    x = g.loc[e[e > d].min()].mid.unstack("right").dropna()
    k = (x.C - x.P).abs().idxmin()
    return k + x.C[k] - x.P[k]

S = pd.Series({d: spot(G[d], d) for d in days})
ts = lambda d: d + pd.Timedelta(hours=15, minutes=50)

def trade(i, dte, h):   # (unhedged, hedged) premium-relative return and entry IV, or None
    if i + h >= len(days):
        return None
    d0, d1 = days[i], days[i + h]
    g = G[d0]
    exps = g.index.get_level_values(0).unique()
    exps = exps[exps > d1]
    if exps.empty:
        return None
    e = exps[np.abs((exps - d0).days - dte).argmin()]
    ks = g.loc[e].index.get_level_values(0).unique()
    k = ks[np.abs(ks - S[d0]).argmin()]
    path, ivs = [], []
    for j in range(i, i + h + 1):
        try:
            q = G[days[j]].loc[(e, k)]
            c, p = q.loc["C"], q.loc["P"]
        except KeyError:
            return None
        T = float(vol.year_frac(ts(days[j]), e))
        iv = vol.implied_vol(np.array([c.mid, p.mid]), S[days[j]], k, T, np.array(["C", "P"]))
        dl = vol.bs_delta(S[days[j]], k, T, iv, np.array(["C", "P"])).sum()
        path.append((c, p, dl))
        ivs.append(np.nanmean(iv))
    cost = path[0][0].ask + path[0][1].ask
    exit_ = path[-1][0].bid + path[-1][1].bid
    hedge = sum(0 if np.isnan(path[m][2]) else -path[m][2] * (S[days[i + m + 1]] - S[days[i + m]]) for m in range(h))
    return (exit_ / cost - 1, (exit_ - cost + hedge) / cost, ivs[0])

# signals
px = data.bars(TK).close
px.index = pd.DatetimeIndex(px.index).tz_localize(None).normalize()
px = px.reindex(days).ffill()
har, rv20 = vol.har_rv_forecast(px), vol.rv(px)
r1 = np.log(px).diff().abs()
V = yf.download(["^VIX", "^VIX3M"], start="2019-01-01", auto_adjust=True, progress=False)["Close"]
V.index = V.index.tz_localize(None)
V = V.reindex(days).ffill()
qq = np.log(data.bars("QQQ").close)
qq.index = pd.DatetimeIndex(qq.index).tz_localize(None).normalize()
lr = np.log(px).diff()
cbrk = lr.rolling(20).corr(qq.reindex(days).ffill().diff())
cbrk = cbrk - cbrk.rolling(252, 120).median()
E = []                                                   # reaction session of each report (single names only)
if TK not in ("QQQ", "SPY", "IWM"):
    for _, x in data.earnings(TK).iterrows():
        r = pd.Timestamp(x.report_date)
        E.append(days.searchsorted(r, "right") if str(x.when).lower().startswith("a") else days.searchsorted(r))
E = np.array([e for e in E if e < len(days)], int)
hi = lambda s, q=0.8: s > s.expanding(250).quantile(q)
lo = lambda s, q=0.2: s < s.expanding(250).quantile(q)

FOMC = pd.to_datetime(["2020-01-29", "2020-03-03", "2020-03-16", "2020-04-29", "2020-06-10", "2020-07-29", "2020-09-16", "2020-11-05",
    "2020-12-16", "2021-01-27", "2021-03-17", "2021-04-28", "2021-06-16", "2021-07-28", "2021-09-22", "2021-11-03", "2021-12-15",
    "2022-01-26", "2022-03-16", "2022-05-04", "2022-06-15", "2022-07-27", "2022-09-21", "2022-11-02", "2022-12-14", "2023-02-01",
    "2023-03-22", "2023-05-03", "2023-06-14", "2023-07-26", "2023-09-20", "2023-11-01", "2023-12-13", "2024-01-31", "2024-03-20",
    "2024-05-01", "2024-06-12", "2024-07-31", "2024-09-18", "2024-11-07", "2024-12-18", "2025-01-29", "2025-03-19", "2025-05-07",
    "2025-06-18", "2025-07-30", "2025-09-17", "2025-10-29", "2025-12-10", "2026-01-28", "2026-03-18", "2026-04-29", "2026-06-17",
    "2026-07-29", "2026-09-16", "2026-10-28", "2026-12-09"])   # decision days (2020-03-16: Sunday 03-15 cut, first session)
F = days.searchsorted(FOMC)
IV = {dte: pd.Series({days[i]: v[2] for i in range(len(days)) if (v := trade(i, dte, 1))}).reindex(days) for dte in (7, 30)}
term = IV[7] / IV[30]                                    # front straddle IV over 30 DTE: low = front cheap
rows, tails = [], []
for dte in (7, 30):
    for h in (1, 5, 10):
        R = {i: trade(i, dte, h) for i in range(len(days))}
        R = pd.DataFrame({days[i]: v for i, v in R.items() if v is not None}, index=["raw", "hedged", "iv"]).T
        iv = R.iv.reindex(days)
        rank = (iv - iv.rolling(252, 120).min()) / (iv.rolling(252, 120).max() - iv.rolling(252, 120).min())
        sig = {"all": pd.Series(True, days), "cheap IV/HAR": lo(iv / har), "cheap IV/RV20": lo(iv / rv20),
               "cheap IV rank": rank < 0.2, "rich IV/HAR": hi(iv / har), "rich IV/RV20": hi(iv / rv20),
               "VIX backwardation": V["^VIX"] / V["^VIX3M"] > 1, "VIX 5d jump": hi(V["^VIX"].diff(5)),
               "shock day |r| top10%": hi(r1, 0.9), "cheap IV/HAR + |r| top20%": lo(iv / har) & hi(r1),
               "corr break < -0.3": cbrk < -0.3,
               "FOMC inside hold": pd.Series([((F > i) & (F <= i + h)).any() for i in range(len(days))], days),
               "FOMC 1 session ahead": pd.Series([(F == i + 1).any() for i in range(len(days))], days),
               "front cheap IV7/IV30 bottom20%": lo(term), "front cheap + FOMC inside hold":
               lo(term) & pd.Series([((F > i) & (F <= i + h)).any() for i in range(len(days))], days)}
        if len(E):   # report reaction inside the hold (i < e <= i + h); 1..3 sessions after a reaction (IV crushed)
            ix = np.arange(len(days))
            sig["earnings inside hold"] = pd.Series([((E > i) & (E <= i + h)).any() for i in ix], days)
            sig["1-3 sessions after earnings"] = pd.Series([((i - E >= 1) & (i - E <= 3)).any() for i in ix], days)
            sig["corr break, no earnings in hold"] = (cbrk < -0.3) & ~sig["earnings inside hold"]
        for sn, s in sig.items():
            s = s.reindex(days).fillna(False).astype(bool) & days.to_series().ge("2021-01-01").values
            for leg in ("raw", "hedged"):
                x = R[leg].reindex(days)
                row = [TK, dte, h, sn, leg]
                for a, b in (("2021", "2023"), ("2024", "2026"), ("2021", "2026")):
                    sh, n = [], 0
                    for off in range(h):
                        blk = days[off::h]
                        blk = blk[(blk >= a) & (blk <= f"{b}-12-31")]
                        br = (x[blk].where(s[blk], 0.0)).fillna(0.0)
                        n = int((s[blk] & x[blk].notna()).sum())
                        sh.append(br.mean() / br.std() * np.sqrt(252 / h) if br.std() > 0 else np.nan)
                    row += [np.nanmedian(sh), n]
                t = x[s].dropna()
                row += [t.quantile(.1), t.median(), t.quantile(.9), t.mean(), t[t < t.quantile(.95)].mean()]
                rows.append(row)
        print(f"done dte {dte} h {h}", flush=True)
cols = ["tk", "dte", "h", "signal", "leg", "sh1", "n1", "sh2", "n2", "sh", "n", "q10", "q50", "q90", "mean", "trim"]
T = pd.DataFrame(rows, columns=cols)
T["pass"] = (T.sh1 >= 3) & (T.sh2 >= 3)
fmt = {c: (lambda v: f"{v:6.2f}") for c in ("sh1", "sh2", "sh")} | {c: (lambda v: f"{v:+.3f}") for c in ("q10", "q50", "q90", "mean", "trim")}
out = [f"{TK} 15:50 NBBO, {len(days)} sessions; Sharpe annualized on h-session blocks (cash when off); "
       f"pass (Sharpe >= 3 both halves): {int(T['pass'].sum())} of {len(T)}",
       T.sort_values("sh", ascending=False).to_string(index=False, formatters=fmt)]
print("\n".join(out))
p = f"/app/engine/reports/long_straddle_search_{TK}.md"
open(p + ".tmp", "w").write(__doc__ + "\n```\n" + "\n".join(out) + "\n```\n")
os.replace(p + ".tmp", p)
