"""Shared loader for the things_to_try chain studies (ttt_19/20/22/41/53/63/64/65/66/67): the cached 16:15 EOD QQQ/SPY chains
(engine/.cache/chain_eod/<tk>/<year>.parquet, 2020-2026) joined to the underlying's raw 16:00 close, with mid, spread, T,
Black-Scholes IV at the mid (r = DTB3) and delta. Cached to engine/.cache/studies/ttt_chain_<tk>.parquet (first build ~2 min).
Nothing here fetches: run with THETADATA_API_KEY= (bars/fred/dividends come from today's cache files).
shortcut: spot is the 16:00 close while the quotes are the 16:15 closing NBBO (ETF options trade to 16:15); a late move
  leaks into IV/delta (small for QQQ, noted in RESEARCH_LOG for the 15:50 vs 16:15 comparison).
shortcut: European BS on American options, no dividend yield (QQQ ~0.6%/yr); deep ITM puts' IV biased up, so studies use
  OTM contracts (puts K<=S, calls K>=S) unless they say otherwise."""
import os
import numpy as np, pandas as pd
from statistics import NormalDist
from engine import data
from engine.data import ROOT
from engine.vol import implied_vol, bs_delta, YEAR_SECONDS

IS, OOS = ("2020-01-01", "2023-12-31"), ("2024-01-01", "2026-12-31")
REP = "/app/engine/reports"
FEE = 0.65                                                           # per contract (config.Costs)


def spot(tk):
    b = data.bars(tk, "2020-01-01")
    b.index = pd.to_datetime(b.index)
    return b


def rate():
    return (data.fred("DTB3").shift(1) / 100).rename("r")                # FRED lag 1: d's print lands after d's close


def chain(tk="QQQ", max_dte=45, band=0.25):
    fp = ROOT / "studies" / f"ttt_chain_{tk}.parquet"
    if fp.exists():
        return pd.read_parquet(fp)
    C = pd.concat([pd.read_parquet(f) for f in sorted((ROOT / "chain_eod" / tk).glob("*.parquet"))], ignore_index=True)
    C["right"] = C.right.astype(str).str.upper().str[0]
    C["date"], C["expiration"] = pd.to_datetime(C.date).dt.normalize(), pd.to_datetime(C.expiration).dt.normalize()
    C = C.drop_duplicates(["date", "expiration", "strike", "right"])
    C["dte"] = (C.expiration - C.date).dt.days
    C = C[(C.dte >= 1) & (C.dte <= max_dte)]
    b = spot(tk)
    C["S"] = C.date.map(b.close)
    C = C[C.S.notna() & (C.strike / C.S - 1).abs().le(band)].copy()
    r = rate(); C["r"] = C.date.map(r.reindex(pd.date_range(r.index.min(), C.date.max())).ffill()).fillna(0.0)
    C["mid"] = (C.bid + C.ask) / 2
    C["ok"] = (C.bid > 0) & (C.ask >= C.bid)                          # crossed / one-sided quotes flagged, kept
    C["T"] = (C.dte * 86400 - 900) / YEAR_SECONDS                     # 16:15 observation to 16:00 expiry
    iv = np.full(len(C), np.nan)
    for rt in ("C", "P"):
        m = (C.right == rt).values & C.ok.values
        iv[m] = implied_vol(C.mid.values[m], C.S.values[m], C.strike.values[m], C["T"].values[m], rt, C.r.values[m])
    C["iv"] = iv
    C["delta"] = np.where(np.isfinite(iv), bs_delta(C.S, C.strike, C["T"], np.nan_to_num(iv, nan=.2), C.right.values, C.r.values), np.nan)
    C = C.reset_index(drop=True)
    fp.parent.mkdir(parents=True, exist_ok=True); C.to_parquet(str(fp) + ".tmp"); os.replace(str(fp) + ".tmp", fp)
    return C


def tstat(s):
    s = pd.Series(s).dropna()
    return (s.mean() / s.std(ddof=1) * len(s) ** .5) if len(s) > 2 and s.std(ddof=1) > 0 else np.nan


def pval(t):
    return 2 * (1 - NormalDist().cdf(abs(t))) if np.isfinite(t) else 1.0


def bh(p):
    p = np.asarray(p, float); n = len(p); o = np.argsort(p)
    q = np.empty(n); q[o] = np.minimum.accumulate((p[o] * n / np.arange(1, n + 1))[::-1])[::-1]
    return np.clip(q, 0, 1)


def split_row(test, s, cluster="W"):
    """s: Series indexed by date. Cluster to calendar `cluster` means, then mean/t IS, OOS, all."""
    s = pd.Series(s).dropna(); s.index = pd.to_datetime(s.index)
    out = dict(test=test)
    for k, (a, b) in {"is": IS, "oos": OOS, "all": (IS[0], OOS[1])}.items():
        x = s[a:b]
        m = x.groupby(x.index.to_period(cluster)).mean() if cluster else x
        out[f"m_{k}"], out[f"t_{k}"], out[f"n_{k}"] = m.mean(), tstat(m), len(x)
    return out


def judge(rows):
    R = pd.DataFrame(rows)
    R["p"] = [pval(t) for t in R.t_all]; R["q"] = bh(R.p.values)
    R["pass"] = (R.t_is.abs() > 2) & (R.t_oos.abs() > 2) & (np.sign(R.t_is) == np.sign(R.t_oos)) & (R.q < .10)
    return R


def tails(x):
    """q10/50/90, win rate, mean, mean without the top 5% (wins removed), top-5% share of the total."""
    x = pd.Series(x).dropna().sort_values()
    if len(x) < 5:
        return dict(n=len(x))
    k = max(1, int(len(x) * .05)); tot = x.sum()
    return dict(n=len(x), q10=x.quantile(.1), q50=x.median(), q90=x.quantile(.9), win=100 * (x > 0).mean(), mean=x.mean(),
                mean_ex_top5=x.iloc[:-k].mean(), top5_share=100 * x.iloc[-k:].sum() / tot if tot else np.nan)


def tails_split(x):
    x = pd.Series(x).dropna(); x.index = pd.to_datetime(x.index)
    return pd.DataFrame({lab: tails(x[a:b]) for lab, (a, b) in {"IS": IS, "OOS": OOS, "all": (IS[0], OOS[1])}.items()}).T.round(3)


def metrics(r):
    """daily (or per-period, ann=periods/yr) return series -> Sharpe, Omega(0), CAGR, MaxDD."""
    r = pd.Series(r).dropna()
    if len(r) < 10 or r.std() == 0:
        return {}
    eq = (1 + r).cumprod(); yrs = (r.index[-1] - r.index[0]).days / 365.25 or 1
    return dict(CAGR=100 * (eq.iloc[-1] ** (1 / yrs) - 1), Sharpe=r.mean() / r.std() * np.sqrt(len(r) / yrs),
                Omega=r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan, MaxDD=100 * (eq / eq.cummax().clip(lower=1) - 1).min())


def write(name, doc, body):
    _dst = f"{REP}/{name}.md"
    _tmp = str(_dst) + ".tmp"
    open(_tmp, "w").write(f"# {name}\n\n{doc.strip()}\n\n{body}\n")
    os.replace(_tmp, _dst)
    print(body)


def fmt(R, cols=("test", "m_is", "t_is", "m_oos", "t_oos", "m_all", "t_all", "n_all", "q", "pass")):
    return "```\n" + R[[c for c in cols if c in R]].to_string(index=False, float_format=lambda v: f"{v:.4g}") + "\n```"
