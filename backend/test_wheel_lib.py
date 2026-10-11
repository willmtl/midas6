#!/usr/bin/env python3
"""Wheel library invariant checks (plain-script harness — the container has no pytest).
Run all:  MSYS_NO_PATHCONV=1 docker exec rotation-backend-1 python -u /app/test_wheel_lib.py
Run one:  ... python -u /app/test_wheel_lib.py <test_name>
Exit 0 = all pass, 1 = a failure."""
import sys
import wheel_lib as W


def test_bs_delta_atm_call_about_half():
    d = W.bs_delta(spot=100, strike=100, t_years=30 / 365, sigma=0.40, right="call")
    assert 0.50 <= d <= 0.60, f"ATM call delta off: {d}"


def test_bs_delta_put_is_negative():
    d = W.bs_delta(spot=100, strike=100, t_years=30 / 365, sigma=0.40, right="put")
    assert -0.55 <= d <= -0.40, f"ATM put delta off: {d}"


def test_strike_for_delta_roundtrips():
    # pick the 0.30-delta put strike, then confirm its delta is ~0.30
    k = W.strike_for_delta(spot=100, target_abs_delta=0.30, t_years=30 / 365, sigma=0.40, right="put")
    assert k < 100, f"0.30-delta put should be OTM (below spot): {k}"
    d = abs(W.bs_delta(spot=100, strike=k, t_years=30 / 365, sigma=0.40, right="put"))
    assert abs(d - 0.30) < 0.01, f"roundtrip delta off: {d}"


def test_strike_for_delta_call_is_otm_above():
    k = W.strike_for_delta(spot=100, target_abs_delta=0.16, t_years=45 / 365, sigma=0.50, right="call")
    assert k > 100, f"0.16-delta call should be OTM (above spot): {k}"


ALL = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
if __name__ == "__main__":
    tests = [globals()[sys.argv[1]]] if len(sys.argv) > 1 else ALL
    fails = 0
    for t in tests:
        try:
            t(); print(f"PASS {t.__name__}", flush=True)
        except AssertionError as e:
            fails += 1; print(f"FAIL {t.__name__}: {e}", flush=True)
    sys.exit(1 if fails else 0)
