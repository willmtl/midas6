#!/usr/bin/env python3
"""Pure wheel-strategy logic: Black-Scholes strike selection, the wheel state machine, and
performance metrics. NO Django, NO network — fully unit-testable (see test_wheel_lib.py).
Options are PRICED from real OPRA closes elsewhere; BS here is used ONLY to translate a target
delta into a strike for lookup, and atm_iv (which understates moves) is acceptable for that."""
import math
from statistics import NormalDist

_N = NormalDist()


def _d1(spot, strike, t_years, sigma, r):
    if spot <= 0 or strike <= 0 or t_years <= 0 or sigma <= 0:
        return float("nan")
    return (math.log(spot / strike) + (r + 0.5 * sigma * sigma) * t_years) / (sigma * math.sqrt(t_years))


def bs_delta(spot, strike, t_years, sigma, right, r=0.04):
    """Signed Black-Scholes delta. call in (0,1); put in (-1,0)."""
    d1 = _d1(spot, strike, t_years, sigma, r)
    if math.isnan(d1):
        return float("nan")
    cdelta = _N.cdf(d1)
    return cdelta if right == "call" else cdelta - 1.0


def strike_for_delta(spot, target_abs_delta, t_years, sigma, right, r=0.04):
    """Analytic inversion: the strike whose |delta| == target_abs_delta.
    For a call target delta dc: d1 = N^-1(dc). For a put with |delta|=dp, the call-equivalent
    delta is (1 - dp). Then K = S * exp(-(d1*sigma*sqrt(T) - (r + 0.5 sigma^2) T))."""
    cdelta = target_abs_delta if right == "call" else (1.0 - target_abs_delta)
    cdelta = min(max(cdelta, 1e-4), 1 - 1e-4)
    d1 = _N.inv_cdf(cdelta)
    sqrtT = math.sqrt(t_years)
    return spot * math.exp(-(d1 * sigma * sqrtT - (r + 0.5 * sigma * sigma) * t_years))


import pandas as pd


def simulate_wheel(legs, daily_close, friction, exit_mode):
    """Daily equity (base 1.0) for one underlying running the wheel continuously over `legs`
    (time-ordered). SELF-FINANCING / multiplicative: every cycle is sized to CURRENT capital, so
    the curve can never cross zero. V = cash + n_shares*spot; starts fully in cash.

    `exit_mode` decides how an ITM short option is handled at expiry:
      - 'assign'      : full WHEEL. ITM put -> take shares (n_shares=cash/K, cash=premium), then sell
                        covered calls; ITM call -> called away at K (cash += n_shares*K). Owns stock.
      - 'close_exp'   : SELL BEFORE ASSIGNMENT. Pure short-put, never owns stock. OTM puts expire
                        worthless (keep full premium); ITM puts are bought back at INTRINSIC (K-underK).
      - 'close_early' : like close_exp but ITM puts (judged ITM at the buyback date) are bought back
                        ~2 trading days early at the real market price (buyback_px, incl. time value).
      - 'roll_all'    : crude blanket roll — buy back EVERY put ~2d early at market, moneyness-blind.

    Premium net of friction: sell at bid = px*(1-friction); buy-backs at ask = px*(1+friction).
    Non-'assign' modes never hold shares (pure premium harvest). FLAT value is cash (short option not
    marked daily — conservative stepwise curve); only held shares mark daily."""
    if not legs:
        return pd.Series(dtype=float)
    legs = sorted(legs, key=lambda L: pd.Timestamp(L["entry_date"]))
    idx = daily_close.sort_index().index
    cash = 1.0            # account starts fully in cash (normalized)
    n_shares = 0.0        # fractional shares held when LONG (only in 'assign' mode)
    leg_i = 0
    cur = None
    out = {}
    for d in idx:
        # 1) resolve the live leg at its expiry
        if cur is not None and d >= pd.Timestamp(cur["expiry"]):
            K = cur["strike"]; underK = cur["expiry_underlying"]
            if exit_mode == "assign":
                if cur["right"] == "put":                       # FLAT: collateral = cash
                    contracts = cash / K if K > 0 else 0.0
                    cash += contracts * cur["entry_px"] * (1 - friction)
                    if underK < K:                              # assigned: cash -> shares at K
                        n_shares = contracts; cash -= contracts * K
                else:                                           # LONG: covered call on n_shares
                    cash += n_shares * cur["entry_px"] * (1 - friction)
                    if underK > K:                              # called away at K
                        cash += n_shares * K; n_shares = 0.0
            else:                                               # pure short-put (never owns stock)
                contracts = cash / K if K > 0 else 0.0
                cash += contracts * cur["entry_px"] * (1 - friction)    # premium in
                buyback = 0.0                                   # per-share cost to close, if any
                if exit_mode == "close_exp":
                    if underK < K:
                        buyback = K - underK                    # intrinsic
                elif exit_mode == "close_early":
                    bpx = cur.get("buyback_px"); bu = cur.get("buyback_underlying")
                    if bpx is not None and bu is not None and bu < K:
                        buyback = bpx                           # market price ~2d early, ITM only
                elif exit_mode == "roll_all":
                    if cur.get("buyback_px") is not None:
                        buyback = cur["buyback_px"]             # blanket, moneyness-blind
                if buyback == 0.0 and underK < K:
                    buyback = K - underK                        # not bought back early but expires ITM: intrinsic
                if buyback > 0:
                    cash -= contracts * buyback * (1 + friction)
            cur = None
        # 2) open the next leg in sequence once flat-of-leg and its entry date has arrived
        if cur is None and leg_i < len(legs) and d >= pd.Timestamp(legs[leg_i]["entry_date"]):
            cur = legs[leg_i]; leg_i += 1
        # 3) mark equity: cash + shares marked at the daily close
        out[d] = cash + n_shares * float(daily_close.loc[d])
    return pd.Series(out).ffill()


import numpy as np


def perf(equity):
    """Total return, CAGR, annualized Sharpe (daily, 252), and max drawdown from an equity curve."""
    eq = equity.dropna()
    if len(eq) < 2:
        return dict(total_ret=0.0, cagr=0.0, sharpe=0.0, maxdd=0.0)
    rets = eq.pct_change().dropna()
    years = (eq.index[-1] - eq.index[0]).days / 365.25 or 1e-9
    cagr = eq.iloc[-1] ** (1 / years) - 1 if eq.iloc[-1] > 0 else -1.0
    sharpe = float(rets.mean() / rets.std() * np.sqrt(252)) if rets.std() > 0 else 0.0
    dd = (eq / eq.cummax() - 1.0).min()
    return dict(total_ret=float(eq.iloc[-1] - 1), cagr=float(cagr), sharpe=sharpe, maxdd=float(dd))


def buy_hold(daily_close):
    """Base-1.0 equity of holding the underlying over the series."""
    c = daily_close.dropna()
    if c.empty:
        return pd.Series(dtype=float)
    return c / c.iloc[0]
