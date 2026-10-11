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
