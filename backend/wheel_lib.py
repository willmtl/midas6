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


def simulate_wheel(legs, daily_close, friction, roll):
    """Daily equity (base 1.0) for one underlying running the wheel continuously over `legs`
    (time-ordered). SELF-FINANCING / multiplicative: every cycle is sized to CURRENT capital, so
    the curve can never cross zero (an earlier fixed-1-share model blew up when the underlying
    multiplied far past the initial strike — assignment drove cash negative and pct_change exploded).

    Track `cash` (dollars) and `n_shares` (fractional share count); account value V = cash + n_shares*spot.
    FLAT (n_shares=0, all cash is put collateral): short a put strike K, premium p. Securable
      shares = cash/K. premium income = (cash/K)*p_net.
        - not assigned (underlying >= K): cash += premium (stay FLAT).
        - assigned (underlying < K): buy cash/K shares at K -> n_shares = cash/K, cash = premium (LONG).
    LONG (hold n_shares, covered call strike Kc, premium pc): premium = n_shares*pc_net; cash += premium.
        - not called (underlying <= Kc): stay LONG.
        - called away (underlying > Kc): cash += n_shares*Kc; n_shares = 0 (FLAT).

    Premium net of friction: sell at bid = px*(1-friction). For `roll=True`, a leg carrying
    buyback_px/buyback_date is closed early at ask = px*(1+friction) (no assignment that cycle).
    FLAT value is cash (flat between resolutions — short option not marked daily, conservative);
    LONG value marks the shares at the daily close."""
    if not legs:
        return pd.Series(dtype=float)
    legs = sorted(legs, key=lambda L: pd.Timestamp(L["entry_date"]))
    idx = daily_close.sort_index().index
    cash = 1.0            # account starts fully in cash (normalized)
    n_shares = 0.0        # fractional shares held when LONG
    leg_i = 0
    cur = None
    out = {}
    for d in idx:
        # 1) resolve the live leg if its end (buyback date in roll mode, else expiry) has arrived
        if cur is not None:
            rolled = roll and cur.get("buyback_date") is not None and cur.get("buyback_px") is not None
            end = pd.Timestamp(cur["buyback_date"]) if rolled else pd.Timestamp(cur["expiry"])
            if d >= end:
                K = cur["strike"]; underK = cur["expiry_underlying"]
                if cur["right"] == "put":                       # FLAT: collateral = cash
                    contracts = cash / K if K > 0 else 0.0
                    net = cur["entry_px"] * (1 - friction) - (cur["buyback_px"] * (1 + friction) if rolled else 0.0)
                    cash += contracts * net
                    if (not rolled) and underK < K:             # assigned: convert cash -> shares at K
                        n_shares = contracts; cash -= contracts * K
                else:                                           # LONG: covered call on n_shares
                    net = cur["entry_px"] * (1 - friction) - (cur["buyback_px"] * (1 + friction) if rolled else 0.0)
                    cash += n_shares * net
                    if (not rolled) and underK > K:             # called away at K
                        cash += n_shares * K; n_shares = 0.0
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
