"""Shared loader for list 12 ideas 1-10 (execution and contract selection): QQQ 15:50 chains (chain_1550) with spot at
15:50 (close of the 15:45 5-minute bar), T, r = DTB3, Black-Scholes IV and delta at the bid, mid and ask; QQQ 5-minute
chains (chain5m) for the intraday ideas; raw daily closes for settlement. Cached to engine/.cache/forkA/c1550.parquet.
shortcut: European BS without dividends on American options (as _chain_common); OTM puts only where delta matters.
Run: deck-stack exec backend -- python engine/experiments/list12_exec/<study>.py (cache files of a seeded worktree)."""
import os, glob
import numpy as np, pandas as pd


def ndtr(x):
    """normal CDF, Abramowitz-Stegun 7.1.26 (|error| < 1.5e-7); the backend image has no scipy."""
    z = np.abs(x) / np.sqrt(2); t = 1 / (1 + 0.3275911 * z)
    e = 1 - t * (0.254829592 + t * (-0.284496736 + t * (1.421413741 + t * (-1.453152027 + t * 1.061405429)))) * np.exp(-z * z)
    return 0.5 * (1 + np.sign(x) * e)

C = os.environ.get("CACHE", "/app/engine/.cache")
OUT = os.path.join(C, "forkA")
IS_END = "2023-12-31"                                                # IS 2020-23, OOS 2024+
FEE = 0.65                                                           # $/contract, config.Costs (what every backtest charges)
YEAR = 365 * 24 * 3600


def daily():
    f = sorted(glob.glob(f"{C}/bars/QQQ_1999-01-01_*.parquet"))[-1]
    b = pd.read_parquet(f)
    b.index = pd.to_datetime(b.index).tz_localize(None).normalize()
    return b


def rate():
    r = pd.read_parquet(sorted(glob.glob(f"{C}/fred/DTB3_2026*.parquet"))[-1])
    return pd.Series(r.value.values / 100, pd.to_datetime(r.date)).sort_index().ffill()


def spot1550():
    out = {}
    for f in sorted(glob.glob(f"{C}/bars5m/QQQ/*.parquet")):
        d = f[-18:-8]
        if d < "2020":
            continue
        b = pd.read_parquet(f)
        if "t" in b.columns:
            b = b.set_index("t")
        b.index = pd.to_datetime(b.index, utc=True)
        t = b.index.tz_convert("America/New_York").strftime("%H:%M")
        x = b.close[t == "15:45"]
        if len(x):
            out[pd.Timestamp(d)] = float(x.iloc[0])
    return pd.Series(out)


def bs(S, K, T, v, put, r):
    sq = v * np.sqrt(T); d1 = (np.log(S / K) + (r + v * v / 2) * T) / sq; d2 = d1 - sq
    c = S * ndtr(d1) - K * np.exp(-r * T) * ndtr(d2)
    p = c - S + K * np.exp(-r * T)
    return np.where(put, p, c), np.where(put, ndtr(d1) - 1, ndtr(d1))


def iv(px, S, K, T, put, r, it=40):
    lo, hi = np.full(len(px), 0.01), np.full(len(px), 3.0)
    for _ in range(it):
        m = (lo + hi) / 2
        p, _d = bs(S, K, T, m, put, r)
        lo, hi = np.where(p < px, m, lo), np.where(p < px, hi, m)
    m = (lo + hi) / 2
    intr = np.where(put, np.maximum(K * np.exp(-r * T) - S, 0), np.maximum(S - K * np.exp(-r * T), 0))
    return np.where((px > intr + 1e-4) & (px > 0), m, np.nan)


def chain1550(max_dte=70, band=0.25):
    fp = f"{OUT}/c1550.parquet"
    if os.path.exists(fp):
        return pd.read_parquet(fp)
    fs = [f for f in sorted(glob.glob(f"{C}/chain_1550/QQQ/*.parquet"))]
    c = pd.concat([pd.read_parquet(f) for f in fs]).drop_duplicates(["date", "expiration", "strike", "right"])
    c["date"] = pd.to_datetime(c.date); c["expiration"] = pd.to_datetime(c.expiration)
    S = spot1550(); dc = daily().close
    c["S"] = c.date.map(S).fillna(c.date.map(dc))
    c = c[c.S.notna() & ((c.expiration - c.date).dt.days.between(0, max_dte)) & ((c.strike / c.S - 1).abs() < band)].copy()
    c["T"] = ((c.expiration + pd.Timedelta(hours=16)) - (c.date + pd.Timedelta(hours=15, minutes=50))).dt.total_seconds() / YEAR
    c["r"] = c.date.map(rate().reindex(pd.date_range("2019-12-01", "2027-01-31")).ffill())
    c["mid"] = (c.bid + c.ask) / 2
    put = (c.right == "P").values
    for k in ("bid", "mid", "ask"):
        c["iv_" + k] = iv(c[k].values, c.S.values, c.strike.values, c["T"].values, put, c.r.values)
        c["d_" + k] = bs(c.S.values, c.strike.values, c["T"].values, c["iv_" + k].values, put, c.r.values)[1]
    os.makedirs(OUT, exist_ok=True); c.reset_index(drop=True).to_parquet(fp)
    return c


def settle_px():
    """raw close by date (options settle on unadjusted prices)."""
    return daily().close


def chain5m_files():
    return sorted(glob.glob(f"{C}/chain5m/QQQ/*.parquet"))


def spot5m(day):
    f = f"{C}/bars5m/QQQ/{pd.Timestamp(day).date()}.parquet"
    if not os.path.exists(f):
        return None
    b = pd.read_parquet(f)
    if "t" in b.columns:
        b = b.set_index("t")
    b.index = pd.to_datetime(b.index, utc=True).tz_convert("America/New_York")
    return b


def tails(x):
    x = pd.Series(x).dropna()
    if len(x) < 5:
        return dict(n=len(x))
    return dict(n=len(x), q10=x.quantile(.1), q50=x.median(), q90=x.quantile(.9), win=100 * (x > 0).mean(), mean=x.mean())


def split(df, col, by="date"):
    """tails of df[col] on IS (2020-23) and OOS (2024+)."""
    d = pd.to_datetime(df[by])
    return pd.DataFrame({"IS": tails(df.loc[d <= IS_END, col]), "OOS": tails(df.loc[d > IS_END, col])}).T


def wheel_puts(c, delta=0.20, dte=7, max_sp=0.10, dcol="d_mid"):
    """the live wheel's pick each day: expiry closest to 7 DTE, put nearest |delta| among spreads <= 10% of mid."""
    p = c[(c.right == "P") & (c.bid > 0) & (c.ask > c.bid) & ((c.ask - c.bid) <= max_sp * c.mid) & c[dcol].notna()].copy()
    p["dte"] = (p.expiration - p.date).dt.days
    p = p[p.dte.between(3, 12)]
    p["dd"] = (p.dte - dte).abs()
    p = p[p.dd == p.groupby("date").dd.transform("min")]
    p["err"] = (p[dcol].abs() - delta).abs()
    return p.loc[p.groupby("date").err.idxmin()].set_index("date")
