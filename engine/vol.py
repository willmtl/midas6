"""Black-Scholes pricing, implied vol from quotes (ThetaData VALUE has no vendor IV), realized-vol
forecasts and the matched-bucket IV z-score. European BS on American equity options: early-exercise
premium is small for OTM short-dated contracts; ITM puts' IV is biased up (noted in RESEARCH_LOG)."""
import math
import numpy as np
import pandas as pd

YEAR_SECONDS = 365 * 24 * 3600


def _ncdf(x):
    """Normal CDF, vectorized (no scipy in the image): Abramowitz-Stegun 7.1.26 erf, |err| < 1.5e-7."""
    z = np.asarray(x, float) / math.sqrt(2)
    t = 1 / (1 + 0.3275911 * np.abs(z))
    erf = 1 - t * (0.254829592 + t * (-0.284496736 + t * (1.421413741 + t * (-1.453152027 + t * 1.061405429)))) \
        * np.exp(-z * z)
    return 0.5 * (1 + np.sign(z) * erf)


def bs_price(S, K, T, sigma, right, r=0.0):
    """right: 'C'/'P' (scalar or array). T in years."""
    S, K, T, sigma = (np.asarray(a, float) for a in (S, K, T, sigma))
    T = np.maximum(T, 1e-9); sigma = np.maximum(sigma, 1e-9)
    d1 = (np.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)
    call = S * _ncdf(d1) - K * np.exp(-r * T) * _ncdf(d2)
    put = call - S + K * np.exp(-r * T)
    return np.where(np.char.upper(np.asarray(right, str)) == "C", call, put)


def bs_delta(S, K, T, sigma, right, r=0.0):
    S, K, T, sigma = (np.asarray(a, float) for a in (S, K, T, sigma))
    T = np.maximum(T, 1e-9); sigma = np.maximum(sigma, 1e-9)
    d1 = (np.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * np.sqrt(T))
    nd1 = _ncdf(d1)
    return np.where(np.char.upper(np.asarray(right, str)) == "C", nd1, nd1 - 1)


def implied_vol(price, S, K, T, right, r=0.0, lo=0.005, hi=5.0, iters=60):
    """Vectorized bisection. NaN where price is outside no-arbitrage bounds (stale/crossed quotes)."""
    price, S, K, T = (np.asarray(a, float) for a in (price, S, K, T))
    a = np.full(np.broadcast(price, S, K, T).shape, lo); b = np.full_like(a, hi)
    p_lo, p_hi = bs_price(S, K, T, a, right, r), bs_price(S, K, T, b, right, r)
    ok = (price > p_lo) & (price < p_hi) & (T > 0)
    for _ in range(iters):
        m = 0.5 * (a + b)
        hi_side = bs_price(S, K, T, m, right, r) > price
        b = np.where(hi_side, m, b); a = np.where(hi_side, a, m)
    return np.where(ok, 0.5 * (a + b), np.nan)


def expected_move(iv, t_years):
    """1-SD move as a fraction of spot (spec §13). Use actual time left for 0DTE, never 0."""
    return iv * np.sqrt(t_years)


def year_frac(ts, expiration):
    """Years from timestamp(s) to the 16:00 ET close of the expiration date."""
    exp = pd.Timestamp(expiration).tz_localize("America/New_York") + pd.Timedelta(hours=16) \
        if pd.Timestamp(expiration).tzinfo is None else pd.Timestamp(expiration)
    return (exp - pd.to_datetime(ts)).total_seconds() / YEAR_SECONDS if np.isscalar(ts) or isinstance(ts, pd.Timestamp) \
        else (exp - pd.to_datetime(ts)).dt.total_seconds().to_numpy() / YEAR_SECONDS


# ---- realized vol (daily close-to-close, annualized) ----

def rv(close, n=20):
    return np.log(close).diff().rolling(n).std() * math.sqrt(252)


def ewma_vol(close, lam=0.94):
    r2 = np.log(close).diff() ** 2
    return np.sqrt(r2.ewm(alpha=1 - lam, adjust=False).mean() * 252)


def har_rv_forecast(close, fit_window=500):
    """HAR-RV (Corsi 2009) on daily squared returns: RV_{t+1} ~ RV_d + RV_w(5) + RV_m(22), refit on a
    rolling past-only window. Returns annualized vol forecast for the next day, usable as the flat
    forecast over an option's remaining life."""
    r2 = (np.log(close).diff() ** 2).rename("d")
    X = pd.concat([r2, r2.rolling(5).mean().rename("w"), r2.rolling(22).mean().rename("m")], axis=1)
    y = r2.shift(-1)
    out = pd.Series(np.nan, index=close.index)
    for i in range(fit_window, len(close)):
        Xi, yi = X.iloc[i - fit_window:i - 1], y.iloc[i - fit_window:i - 1]   # y_{i-1} needs r2_i: excluded
        m = Xi.notna().all(1) & yi.notna()
        if m.sum() < 100:
            continue
        A = np.c_[np.ones(m.sum()), Xi[m].to_numpy()]
        beta = np.linalg.lstsq(A, yi[m].to_numpy(), rcond=None)[0]
        f = beta @ np.r_[1, X.iloc[i].to_numpy()]
        out.iloc[i] = math.sqrt(max(f, 1e-10) * 252)
    return out


# ---- IV z-score against past observations of the same (right, |delta| bucket, DTE bucket, time slot) ----

def bucket(values, edges):
    return np.searchsorted(np.asarray(edges), np.asarray(values, float), side="right")


def iv_zscore(df, lookback_sessions=20, min_samples=10, robust=False, smooth=3):
    """df columns: session (date), slot (time-of-day key), right, dbucket, tbucket, iv.
    df must be time-sorted within each session (EMA runs across slots). For each row: z of iv vs the same key's observations from the previous `lookback_sessions`
    sessions only (never the current session). Returns a Series aligned with df (EMA-smoothed per
    key within each session)."""
    key = ["right", "dbucket", "tbucket", "slot"]
    g = df.groupby(key + ["session"], sort=True)["iv"].mean().rename("iv").reset_index()
    g = g.sort_values(key + ["session"])
    roll = g.groupby(key)["iv"]
    if robust:
        med = roll.transform(lambda s: s.shift(1).rolling(lookback_sessions, min_samples).median())
        mad = roll.transform(lambda s: s.shift(1).rolling(lookback_sessions, min_samples).apply(
            lambda w: np.median(np.abs(w - np.median(w))), raw=True) * 1.4826)
        g["mu"], g["sd"] = med, mad
    else:
        g["mu"] = roll.transform(lambda s: s.shift(1).rolling(lookback_sessions, min_samples).mean())
        g["sd"] = roll.transform(lambda s: s.shift(1).rolling(lookback_sessions, min_samples).std())
    g = g.drop(columns="iv")
    out = df.merge(g, on=key + ["session"], how="left")
    z = (out["iv"] - out["mu"]) / out["sd"].where(out["sd"] > 1e-4)      # near-zero sd -> NaN
    if smooth and smooth > 1:
        z = z.groupby([out[k] for k in ["right", "dbucket", "tbucket", "session"]]).transform(
            lambda s: s.ewm(span=smooth, adjust=False).mean())
    return pd.Series(z.to_numpy(), index=df.index)
