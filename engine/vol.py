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


def tree_price_delta(S, K, T, sigma, right, r=0.0, divs=(), steps=100):
    """IBKR-style American price and delta: CRR binomial tree, `steps` steps, early exercise at every node.
    Discrete dividends escrowed: the tree runs on S less the PV of the cash dividends paid before expiry, exercise
    values add back the PV still to come. divs: (years to ex-date, cash) pairs. Arrays of options, one scalar right."""
    S, K, T, sigma = np.broadcast_arrays(*(np.asarray(a, float) for a in (S, K, T, sigma)))
    if steps < 2:
        raise ValueError("Tree delta requires at least two steps")
    shape = S.shape
    S, K, T, sigma = (x.ravel() for x in (S, K, T, sigma))
    T = np.maximum(T, 1e-9); sigma = np.maximum(sigma, 1e-4)
    dt = T / steps
    u = np.exp(sigma * np.sqrt(dt)); d = 1 / u
    p = (np.exp(r * dt) - d) / (u - d); disc = np.exp(-r * dt)
    sign = 1.0 if str(right).upper() == "C" else -1.0
    pv_div = lambda t: sum(np.where((te > t) & (te <= T), x * np.exp(-r * (te - t)), 0.0) for te, x in divs) + 0 * T
    S0 = S - pv_div(0.0)
    j = np.arange(steps + 1)
    V = np.maximum(sign * (S0[:, None] * u[:, None] ** (2 * j - steps) + pv_div(T)[:, None] - K[:, None]), 0)
    for n in range(steps - 1, -1, -1):
        jn = j[:n + 1]
        Sn = S0[:, None] * u[:, None] ** (2 * jn - n) + pv_div(n * dt)[:, None]
        V = np.maximum(disc[:, None] * (p[:, None] * V[:, 1:] + (1 - p[:, None]) * V[:, :-1]), sign * (Sn - K[:, None]))
        if n == 1:
            delta = (V[:, 1] - V[:, 0]) / (Sn[:, 1] - Sn[:, 0])
    return V[:, 0].reshape(shape), delta.reshape(shape)


def tree_iv_delta(price, S, K, T, right, r=0.0, divs=(), iters=30):
    """Bisection on the tree price; NaN outside no-arbitrage bounds. Returns (iv, delta)."""
    price, S, K, T = np.broadcast_arrays(*(np.asarray(a, float) for a in (price, S, K, T)))
    a = np.full(price.shape, 0.005); b = np.full(price.shape, 3.0)
    ok = (T > 0) & (price > tree_price_delta(S, K, T, a, right, r, divs)[0]) & (price < tree_price_delta(S, K, T, b, right, r, divs)[0])
    for _ in range(iters):
        m = 0.5 * (a + b)
        hi_side = tree_price_delta(S, K, T, m, right, r, divs)[0] > price
        b = np.where(hi_side, m, b); a = np.where(hi_side, a, m)
    iv = np.where(ok, 0.5 * (a + b), np.nan)
    delta = tree_price_delta(S, K, T, np.where(ok, iv, 0.3), right, r, divs)[1]
    return iv, np.where(ok, delta, np.nan)


def expected_move(iv, t_years):
    """1-SD move as a fraction of spot (spec §13). Use actual time left for 0DTE, never 0."""
    return iv * np.sqrt(t_years)


def year_frac(ts, expiration):
    """Actual/365 to 16:00 New York for a date, or an explicit aware expiry.
    Naive observation times are New York wall times. Return a scalar or array.
    """
    zone = "America/New_York"
    exp = pd.Timestamp(expiration)
    if exp.tzinfo is None:
        exp = (exp.normalize() + pd.Timedelta(hours=16)).tz_localize(zone)
    times = pd.to_datetime(ts)
    if isinstance(times, pd.Series):
        times = pd.DatetimeIndex(times)
    if times.tzinfo is None:
        times = times.tz_localize(zone)
    seconds = (exp - times).total_seconds()
    return np.asarray(seconds) / YEAR_SECONDS if isinstance(times, pd.DatetimeIndex) else seconds / YEAR_SECONDS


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


def iv_zscore(df, lookback_sessions=20, min_samples=10, robust=False, smooth=3, *, sessions=None):
    """df columns: session (date), slot (time-of-day key), right, dbucket, tbucket, iv.
    df must be time-sorted within each session (EMA runs across slots). For each row: z of iv vs the same key's observations from the previous `lookback_sessions`
    sessions only (never the current session). Returns a Series aligned with df (EMA-smoothed per
    key within each session)."""
    key = ["right", "dbucket", "tbucket", "slot"]
    w = df.groupby(["session"] + key)["iv"].mean().unstack(key).sort_index()   # sessions a key missed stay NaN
    if sessions is not None:
        # Count even sampled sessions with no usable quote against the lookback.
        w = w.reindex(pd.Index(sessions, name="session").unique().sort_values())
    past = w.shift(1).rolling(lookback_sessions, min_samples)                  # window counts sessions, not rows
    if robust:
        mu = past.median()
        sd = past.apply(lambda x: np.nanmedian(np.abs(x - np.nanmedian(x))), raw=True) * 1.4826
    else:
        mu, sd = past.mean(), past.std()
    # Look up observed keys directly, without materializing a Cartesian product
    # of strike buckets, expirations and time slots during stack().
    rows = w.index.get_indexer(df["session"])
    cols = w.columns.get_indexer(pd.MultiIndex.from_frame(df[key]))
    valid = (rows >= 0) & (cols >= 0)
    z = np.full(len(df), np.nan)
    if valid.any():
        pos = rows[valid], cols[valid]
        scale = sd.to_numpy()[pos]
        z[valid] = (df["iv"].to_numpy(dtype=float)[valid] - mu.to_numpy()[pos]) / np.where(scale > 1e-4, scale, np.nan)
    if smooth and smooth > 1:
        # A simultaneous quote is not an earlier observation. Feed one mean per
        # slot into the EMA, then blend each quote with the previous slot's EMA.
        keys = ["session", "right", "dbucket", "tbucket", "slot"]
        frame = df[keys].reset_index(drop=True).assign(z=z)
        slots = frame.groupby(keys, sort=False, observed=True)["z"].mean().reset_index()
        slots["prior"] = slots.groupby(keys[:-1], sort=False, observed=True)["z"].transform(
            lambda x: x.ewm(span=smooth, adjust=False, ignore_na=True).mean().shift())
        prior = frame.merge(slots[keys + ["prior"]], on=keys, how="left", sort=False)["prior"].to_numpy()
        alpha = 2 / (smooth + 1)
        z = np.where(np.isnan(prior), z, alpha * z + (1 - alpha) * prior)
    return pd.Series(z, index=df.index)
