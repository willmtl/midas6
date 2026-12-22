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


def dmi(high, low, close, n=14):
    """Wilder's +DI, -DI and ADX."""
    up, dn = high.diff(), -low.diff()
    pdm = up.where((up > dn) & (up > 0), 0.0).where(up.notna())       # first bar has no move: NaN, not a 0 DM
    mdm = dn.where((dn > up) & (dn > 0), 0.0).where(dn.notna())
    tr = pd.concat([high - low, (high - close.shift()).abs(), (low - close.shift()).abs()], axis=1).max(axis=1)
    w = lambda s: s.ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    atr = w(tr)
    pdi, mdi = 100 * w(pdm) / atr, 100 * w(mdm) / atr
    adx = w(100 * (pdi - mdi).abs() / (pdi + mdi).replace(0, np.nan))
    return pd.DataFrame(dict(pdi=pdi, mdi=mdi, adx=adx))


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


def dd_score(r, dd, cfg):
    """Pine "DD Downside" score: EMA(return) / (sqrt(EMA(downside^2)) + drawdown penalty), EMA-smoothed."""
    risk = np.sqrt(ema(r.clip(upper=0) ** 2, cfg.sortino_lookback)) + (-dd).clip(lower=0) * cfg.dd_weight
    raw = (ema(r, cfg.sortino_lookback) / risk).where(risk > 1e-8, 0.0).where(risk.notna())
    return ema(raw, cfg.sortino_smooth)


def independent(close, spy_close, cfg):
    """Spec §7 / Pine "DD Independent": residual (beta-adjusted) returns and the indicators built on them.
    isortino = DD score of the residual returns, with the drawdown of their synthetic equity. cfg = config.Stock."""
    r, rm = close.pct_change(), spy_close.pct_change().reindex(close.index)   # market return on its own bars
    beta = rolling_beta(r, rm, cfg.beta_lookback)                      # previous-bar beta, as usePreviousBeta
    resid = r - beta * rm
    eq = np.log((1 + resid).clip(lower=1e-6)).fillna(0.0).cumsum()      # synthetic independent log equity
    srt = dd_score(resid, np.exp(eq - eq.rolling(cfg.dd_lookback).max()) - 1, cfg)
    rs = close / spy_close.reindex(close.index)
    srt_rsi = rsi(srt, cfg.rsi_len)
    return pd.DataFrame({
        "beta": beta, "resid": resid,
        "dd_stock": dd_score(r, close / close.rolling(cfg.dd_lookback).max() - 1, cfg),
        "sortino": dd_score(r, r * 0, cfg),                              # plain rolling Sortino (no drawdown penalty)
        "isortino": srt, "isortino_sig": ema(srt, cfg.signal_ema),
        "isortino_rsi": srt_rsi, "isortino_rsi_sig": ema(srt_rsi, cfg.rsi_signal_ema),
        "rs": rs, "rs_slope": slope(rs, 10),
        "bmom": resid.rolling(20).sum(),                                 # beta-adjusted 20-bar momentum
    })


def weekly(close, spy_close, cfg):
    """independent() plus RSI(close) and its signal on weekly (Friday) bars, suffixed _w, as of each day's last
    completed week (lengths count weeks; same holiday shortcut as weekly_ha)."""
    w, spy_w = (s.resample("W-FRI").last().dropna() for s in (close, spy_close))
    r = rsi(w, cfg.rsi_len)
    x = independent(w, spy_w, cfg).assign(rsi=r, rsi_sig=ema(r, cfg.rsi_signal_ema))
    return x.add_suffix("_w").reindex(close.index, method="ffill")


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


def weekly_ha(o, h, l, c, n=4):
    """weighted_ha on weekly (Friday) bars, known from the week's last session's close: a day sees only completed
    weeks (shortcut: a holiday-shortened week counts from its Friday label, one session late)."""
    w = pd.DataFrame({"o": o, "h": h, "l": l, "c": c}).resample("W-FRI").agg(
        {"o": "first", "h": "max", "l": "min", "c": "last"}).dropna()
    return weighted_ha(w.o, w.h, w.l, w.c, n).reindex(c.index, method="ffill")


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


def inflation_overlay(reg, cpi, level=0.03, lag_days=45):
    """Lower the trend regime one step while CPI YoY is above `level` and rising, as known at the time: a month's
    CPI counts from lag_days after the month starts (shortcut: fixed lag; BLS publishes ~10-15th of the next month)."""
    yoy = cpi.pct_change(12)
    hot = (yoy > level) & (yoy > yoy.shift(1))
    hot.index = hot.index + pd.Timedelta(days=lag_days)
    hot = hot.reindex(reg.index, method="ffill").fillna(False).astype(bool)
    down = reg.map(lambda r: REGIMES[max(0, REGIMES.index(r) - 1)] if r in REGIMES else r)
    return reg.where(~hot, down)


def divergence(p, r, k, look=60):
    """True k sessions after a pivot low (min of the 2k+1 around it) under the previous pivot (<= look back) with r
    higher: bullish divergence, known on that day. Pass -p, -r for bearish (highs)."""
    piv = np.flatnonzero((p == p.rolling(2 * k + 1, center=True).min()).values)
    out, last = pd.Series(False, p.index), None
    for j in piv:
        if last is not None and j - last <= look and p.iloc[j] < p.iloc[last] and r.iloc[j] > r.iloc[last] and j + k < len(p):
            out.iloc[j + k] = True
        last = j
    return out
