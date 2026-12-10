"""Daily/intraday indicators on completed bars. All functions take pandas Series indexed by time and
return Series aligned to the same index; value at t uses bars <= t only."""
import numpy as np
import pandas as pd


def ema(s, n):
    return s.ewm(span=n, adjust=False, min_periods=n).mean()


def rsi(close, n=14):
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    r = 100 - 100 / (1 + up / dn.replace(0, np.nan))
    return r.mask(dn == 0, np.where(up == 0, 50.0, 100.0))         # no losses in the window: 100 (flat: 50)


def macd_hist(close, fast=12, slow=26, signal=9):
    m = ema(close, fast) - ema(close, slow)
    return m - ema(m, signal)


def vwap(df):
    """Session VWAP for intraday bars (columns high, low, close, volume; tz-aware DatetimeIndex)."""
    tp = (df.high + df.low + df.close) / 3 * df.volume
    day = df.index.date
    return tp.groupby(day).cumsum() / df.volume.groupby(day).cumsum()


def drawdown(close, n=252):
    return close / close.rolling(n, min_periods=1).max() - 1


def slope(s, n=10):
    """Fractional change over n bars."""
    return s / s.shift(n) - 1


def rolling_beta(r, rm, n=60):
    """Beta from the n returns BEFORE t (shifted): the return at t is never in its own estimate."""
    cov = r.rolling(n).cov(rm)
    return (cov / rm.rolling(n).var()).shift(1)


def sortino(r, n=14, mar=0.0):
    """Rolling Sortino of per-bar returns (not annualized). Downside deviation floored to avoid blowups
    when a window has (almost) no losing bars."""
    ex = r - mar
    dd = np.sqrt((ex.clip(upper=0) ** 2).rolling(n).mean())
    floor = ex.abs().rolling(n).mean() * 0.1 + 1e-6
    return ex.rolling(n).mean() / np.maximum(dd, floor)


def independent(close, spy_close, cfg):
    """Spec §7: residual (beta-adjusted) returns and the indicators built on them. cfg = config.Stock."""
    r, rm = close.pct_change(), spy_close.reindex(close.index).pct_change()
    beta = rolling_beta(r, rm, cfg.beta_lookback).clip(-1, 4)          # unstable estimates clamped
    resid = r - beta * rm
    srt = ema(sortino(resid, cfg.sortino_lookback, cfg.mar), cfg.sortino_smooth)
    rs = close / spy_close.reindex(close.index)
    srt_rsi = rsi(srt, cfg.rsi_len)
    return pd.DataFrame({
        "beta": beta, "resid": resid,
        "isortino": srt, "isortino_sig": ema(srt, cfg.signal_ema),
        "isortino_rsi": srt_rsi, "isortino_rsi_sig": ema(srt_rsi, cfg.rsi_signal_ema),
        "rs": rs, "rs_slope": slope(rs, 10),
        "bmom": resid.rolling(20).sum(),                                 # beta-adjusted 20-bar momentum
    })


def weighted_ha(o, h, l, c, n=10):
    """Heikin Ashi with linearly increasing weights (recent bars weigh most); returns trend in [-1, 1]:
    weighted mean sign of HA candle bodies over the last n bars."""
    hc = (o + h + l + c) / 4
    ho = pd.Series(np.nan, index=c.index)
    vals_o, vals_c = o.to_numpy(float), hc.to_numpy(float)
    out = np.empty(len(c)); out[:] = np.nan
    if len(c):
        out[0] = (vals_o[0] + c.iloc[0]) / 2
        for i in range(1, len(c)):
            out[i] = (out[i - 1] + vals_c[i - 1]) / 2
    ho[:] = out
    body = np.sign(hc - ho)
    w = np.arange(1, n + 1, dtype=float)
    return body.rolling(n).apply(lambda x: (x * w).sum() / w.sum(), raw=True)


REGIMES = ("strong_bear", "bear", "sideways", "bull", "strong_bull")


def market_regime(close):
    """Spec §6 table with explicit precedence: bearish overrides first.
    strong_bear: P<EMA200 and EMA50<EMA200; bear: P<EMA200; sideways: P<EMA50 (above 200);
    strong_bull: P>EMA50,200 and EMA20>EMA50; bull: P>EMA50,200."""
    e20, e50, e200 = ema(close, 20), ema(close, 50), ema(close, 200)
    reg = np.select(
        [close < e200, close < e50, e20 > e50],
        ["bear", "sideways", "strong_bull"], "bull").astype(object)
    reg[((close < e200) & (e50 < e200)).to_numpy()] = "strong_bear"
    reg[e200.isna().to_numpy()] = None
    return pd.Series(reg, index=close.index)
