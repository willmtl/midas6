"""Intraday pairs (video Y-xX2Vv-rgc: S&P 500 pairs on 5-minute bars, 2017-12..2026-08 OOS, 9,007 trades, 17bp/trade
before costs, Sharpe 3.3 gross / 2.3 at 5bp per leg / 1.3 at 10bp, every year positive; daily bars ~11bp, 30-min ~1/4).
Rule: log A on log B over the last 18 sessions (hedge ratio b, skip if b <= 0), spread = residual, z over the last
7 sessions; open at |z| > 1.5 (long the cheap leg, short b of the rich one), close at |z| < 0.5, hold 1 hour .. 11 days.
Walk-forward: every quarter, score candidate pairs on the prior 6 months (50% reversion speed, 30% variance ratio, 20%
Sharpe of the rule), trade the best 15 (no stock in more than 2) the next quarter.
Ours: Polygon bars of the top-200 dollar-volume US names of each January (m15 cache; ETFs/ETNs dropped), BAR=15 or 5.
Candidates (shortcut: no sector map) = the 300 most correlated pairs of bar returns in the formation window.
Cost c per leg per side: net = gross - 2c (each leg traded in and out, return on gross notional 1 + b).
  deck-stack exec backend -- env PYTHONPATH=/app BAR=15 python -W ignore engine/experiments/intraday_pairs.py"""
import os
import numpy as np
import pandas as pd
from engine import data

BAR = int(os.environ.get("BAR", 15))
K = 5 / BAR
W_REG, W_Z = int(1440 * K), int(576 * K)
MIN_H, MAX_H = 60 // BAR, int(11 * 390 / BAR)
ENTER, EXIT, NPAIR, NCAND = 1.5, 0.5, 15, 300
ETN = {"VXX", "XIV", "UVXY", "SVXY", "TVIX", "VIXY", "GBTC", "ETHE", "BITO", "IBIT", "FBTC", "GLD", "SLV"}


def bars(tk, y):
    if BAR == 15:
        f = data.ROOT / "m15" / f"{tk}_{y}.parquet"
        return pd.read_parquet(f) if f.exists() else None
    def build():   # two Polygon calls per ticker-year: with extended hours a whole year can pass the 50k-row cap
        rows = [r for a, b in (("01-01", "06-30"), ("07-01", "12-31"))
                for r in data._polygon(f"/v2/aggs/ticker/{tk}/range/5/minute/{y}-{a}/{y}-{b}", adjusted="true", limit=50000)]
        return pd.DataFrame(rows or [], columns=list("tc"))[list("tc")]
    return data._cached(f"m5y/{tk}_{y}", build, final=int(y) < 2026)


def load():
    etf = set(data._cached("etfs_all", lambda: pd.DataFrame(   # same cache as reverse_split.py
        data._polygon("/v3/reference/tickers", type="ETF", market="stocks", active="true", limit=1000)
        + data._polygon("/v3/reference/tickers", type="ETF", market="stocks", active="false", limit=1000))).ticker) | ETN
    names = sorted({f.name.rsplit("_", 1)[0] for f in (data.ROOT / "m15").glob("*.parquet")} - etf)
    cols = {}
    for tk in names:
        parts = [b for y in range(2017, 2027) if (data.ROOT / "m15" / f"{tk}_{y}.parquet").exists()
                 for b in [bars(tk, y)] if b is not None and len(b)]
        if not parts:
            continue
        b = pd.concat(parts)
        ts = pd.to_datetime(b.t, unit="ms", utc=True).dt.tz_convert("America/New_York")
        m = ts.dt.hour * 60 + ts.dt.minute - 570
        keep = (m >= 0) & (m < 390)
        cols[tk] = pd.Series(np.log(b.c.values[keep]), index=ts[keep].dt.tz_localize(None).values).groupby(level=0).last()
    P = pd.DataFrame(cols).sort_index().astype("float32")
    print(f"{P.shape[1]} stocks, {len(P)} bars {P.index[0]:%Y-%m}..{P.index[-1]:%Y-%m}", flush=True)
    return P


def spread_z(la, lb):
    mA, mB = la.rolling(W_REG).mean(), lb.rolling(W_REG).mean()
    b = ((la * lb).rolling(W_REG).mean() - mA * mB) / ((lb * lb).rolling(W_REG).mean() - mB * mB)
    s = la - b * lb - (mA - b * mB)
    z = (s - s.rolling(W_Z).mean()) / s.rolling(W_Z).std()
    return s, z, b


def trades(la, lb, z, b, i0, i1):
    """Trades entered in bar positions [i0, i1); exits may run past i1. Returns list of (entry_pos, exit_pos, gross)."""
    zv, bv, A, B = z.values, b.values, np.exp(la.values), np.exp(lb.values)
    ok = ~np.isnan(A) & ~np.isnan(B)
    ent = np.flatnonzero((np.abs(zv) > ENTER) & ok & (bv > 0))
    ex = np.flatnonzero((np.abs(zv) < EXIT) & ok)
    valid = np.flatnonzero(ok)
    out, i = [], i0
    while True:
        k = np.searchsorted(ent, i)
        if k == len(ent) or ent[k] >= i1:
            return out
        e = ent[k]
        j = np.searchsorted(ex, e + MIN_H)
        x = min(ex[j] if j < len(ex) else len(zv) - 1, e + MAX_H, len(zv) - 1)
        x = valid[np.searchsorted(valid, x, side="right") - 1]   # last bar with both prices (a name leaving the top 200)
        if x <= e:
            i = e + 1
            continue
        sgn = -np.sign(zv[e])   # z > 0: A rich, short A, long b of B
        g = sgn * ((A[x] / A[e] - 1) - bv[e] * (B[x] / B[e] - 1)) / (1 + bv[e])
        out.append((e, x, g))
        i = x + 1


def main():
    P = load()
    idx = P.index
    R = P.diff()
    qs = pd.date_range("2017-07-01", idx[-1], freq="QS")
    rows = []
    for q0, q1 in zip(qs[:-1], list(qs[1:])):
        f0 = q0 - pd.DateOffset(months=6)
        fi0, i0, i1 = idx.searchsorted(f0), idx.searchsorted(q0), idx.searchsorted(q1)
        live = P.columns[P.iloc[fi0:i0].notna().mean() > 0.9]
        live = live[P.iloc[i0:min(i1, len(P)) ][live].notna().mean() > 0.5]
        C = R.iloc[fi0:i0][live].corr().values
        iu = np.triu_indices(len(live), 1)
        top = np.argsort(-np.nan_to_num(C[iu]))[:NCAND]
        lo = max(0, fi0 - W_REG - W_Z - 10)
        sc = []
        for a, c in zip(iu[0][top], iu[1][top]):
            A, B = live[a], live[c]
            la, lb = P[A].iloc[lo:i1 + MAX_H].ffill(), P[B].iloc[lo:i1 + MAX_H].ffill()
            s, z, b = spread_z(la, lb)
            t = trades(la, lb, z, b, fi0 - lo, i0 - lo)
            if len(t) < 5:
                continue
            g = np.array([x[2] for x in t])
            fs = s.iloc[fi0 - lo:i0 - lo].dropna().values
            ds = np.diff(fs)
            lam = np.polyfit(fs[:-1] - fs[:-1].mean(), ds, 1)[0]
            vr = np.var(fs[26:] - fs[:-26]) / (26 * np.var(ds))
            sc.append(dict(A=A, B=B, speed=-lam, vr=vr, sh=g.mean() / g.std() * np.sqrt(len(g)), la=la, lb=lb, z=z, b=b, lo=lo))
        if not sc:
            continue
        S = pd.DataFrame(sc)
        S["score"] = 0.5 * S.speed.rank(pct=True) + 0.3 * (-S.vr).rank(pct=True) + 0.2 * S.sh.rank(pct=True)
        used, n = {}, 0
        for _, r in S.sort_values("score", ascending=False).iterrows():
            if used.get(r.A, 0) >= 2 or used.get(r.B, 0) >= 2:
                continue
            used[r.A] = used.get(r.A, 0) + 1
            used[r.B] = used.get(r.B, 0) + 1
            for e, x, g in trades(r.la, r.lb, r.z, r.b, i0 - r.lo, i1 - r.lo):
                rows.append(dict(pair=f"{r.A}/{r.B}", entry=r.la.index[e], exit=r.la.index[x], bars=x - e, g=g))
            n += 1
            if n == NPAIR:
                break
        print(f"{q0:%Y-%m} pairs {n} trades so far {len(rows)}", flush=True)
    T = pd.DataFrame(rows)
    T.to_csv(f"/tmp/intraday_pairs_{BAR}.csv", index=False)
    out = [__doc__.split("\n")[0], f"BAR {BAR}m, {len(T)} trades {T.entry.min():%Y-%m}..{T.entry.max():%Y-%m}, "
           f"median hold {T.bars.median() * BAR / 60:.1f}h", ""]
    for c in (0, 2, 5, 10):
        net = T.g - 2 * c / 1e4
        m = net.groupby(T.exit.dt.to_period("M")).sum() / NPAIR
        top = net.nlargest(max(1, len(net) // 100)).index
        out.append(f"cost {c:2d}bp/leg: mean {net.mean() * 1e4:+6.1f}bp/trade median {net.median() * 1e4:+6.1f} "
                   f"win {(net > 0).mean() * 100:3.0f}% w/o top1% {net.drop(top).mean() * 1e4:+6.1f}bp  "
                   f"monthly-book Sharpe {m.mean() / m.std() * np.sqrt(12):+.2f} CAGR {((1 + m).prod() ** (12 / len(m)) - 1) * 100:+.1f}%")
    out += ["", "by year, gross bp/trade | net at 5bp/leg | trades"]
    for y, g in T.groupby(T.entry.dt.year):
        out.append(f"  {y}  {g.g.mean() * 1e4:+6.1f}  {(g.g - 1e-3).mean() * 1e4:+6.1f}  {len(g):5d}")
    out += ["", "top pairs by gross P&L share"]
    pp = T.groupby("pair").g.agg(["sum", "count", "mean"]).sort_values("sum", ascending=False)
    out.append(f"  top 10 pairs {pp['sum'].head(10).sum() / T.g.sum() * 100:.0f}% of gross P&L, {len(pp)} pairs total")
    out += [f"  {p:<12} n {r['count']:4.0f} mean {r['mean'] * 1e4:+6.1f}bp" for p, r in pp.head(5).iterrows()]
    txt = "\n".join(out)
    print(txt)
    open(f"engine/reports/intraday_pairs_{BAR}m.txt", "w").write(txt + "\n")


if __name__ == "__main__":
    main()
