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


import datetime as dt
import pandas as pd


def _series(pairs):
    return pd.Series({pd.Timestamp(d): v for d, v in pairs}).sort_index()


def test_csp_expires_worthless_earns_premium():
    # One put, strike 95, premium 2.0, underlying ends at 100 (>strike) => keep full premium, stay FLAT.
    close = _series([("2023-01-03", 100), ("2023-02-03", 100)])
    legs = [dict(entry_date=dt.date(2023, 1, 3), expiry=dt.date(2023, 2, 3), right="put",
                 strike=95.0, entry_px=2.0, expiry_underlying=100.0, buyback_px=None, buyback_date=None)]
    eq = W.simulate_wheel(legs, close, friction=0.0, exit_mode="assign")
    # premium 2.0 on collateral 95 => +2.105%
    assert abs(eq.iloc[-1] - (1 + 2.0 / 95.0)) < 1e-6, f"CSP premium wrong: {eq.iloc[-1]}"


def test_csp_assigned_then_holds_shares():
    # Put strike 100, premium 3, underlying ends 90 => assigned at 100, now LONG shares worth 90,
    # but received 3 premium. Equity per unit collateral = (90 + 3) / 100 = 0.93.
    close = _series([("2023-01-03", 105), ("2023-02-03", 90)])
    legs = [dict(entry_date=dt.date(2023, 1, 3), expiry=dt.date(2023, 2, 3), right="put",
                 strike=100.0, entry_px=3.0, expiry_underlying=90.0, buyback_px=None, buyback_date=None)]
    eq = W.simulate_wheel(legs, close, friction=0.0, exit_mode="assign")
    assert abs(eq.iloc[-1] - 0.93) < 1e-6, f"assignment equity wrong: {eq.iloc[-1]}"


def test_close_before_assignment_stays_cash():
    # Same ITM put, but exit_mode='close_exp' closes at intrinsic (K-underK=10) instead of taking
    # shares -> stays fully in cash. After a later crash to 50, equity must NOT move (no shares held),
    # unlike take-assignment which would mark the shares down.
    close = _series([("2023-01-03", 105), ("2023-02-03", 90), ("2023-03-01", 50)])
    legs = [dict(entry_date=dt.date(2023, 1, 3), expiry=dt.date(2023, 2, 3), right="put",
                 strike=100.0, entry_px=3.0, expiry_underlying=90.0, buyback_px=None, buyback_date=None)]
    eq_close = W.simulate_wheel(legs, close, friction=0.0, exit_mode="close_exp")
    eq_assign = W.simulate_wheel(legs, close, friction=0.0, exit_mode="assign")
    # close_exp: cash = 1 + 0.01*3 - 0.01*(100-90) = 0.93, flat through the crash
    assert abs(eq_close.iloc[-1] - 0.93) < 1e-6, f"close_exp equity wrong: {eq_close.iloc[-1]}"
    # take-assignment holds 0.01 shares -> marked down to 0.03 + 0.01*50 = 0.53 after the crash
    assert abs(eq_assign.iloc[-1] - 0.53) < 1e-6, f"assign equity wrong: {eq_assign.iloc[-1]}"


def test_close_early_otm_then_itm_pays_intrinsic():
    # close_early: OTM 2d before expiry (no buyback), then expires ITM at 90 -> intrinsic 10 still paid: 1 + 0.01*(3-10) = 0.93
    close = _series([("2023-01-03", 105), ("2023-02-01", 101), ("2023-02-03", 90)])
    legs = [dict(entry_date=dt.date(2023, 1, 3), expiry=dt.date(2023, 2, 3), right="put", strike=100.0, entry_px=3.0,
                 expiry_underlying=90.0, buyback_px=0.5, buyback_underlying=101.0, buyback_date=dt.date(2023, 2, 1))]
    eq = W.simulate_wheel(legs, close, friction=0.0, exit_mode="close_early")
    assert abs(eq.iloc[-1] - 0.93) < 1e-6, f"close_early ITM expiry wrong: {eq.iloc[-1]}"


def test_friction_reduces_premium():
    close = _series([("2023-01-03", 100), ("2023-02-03", 100)])
    legs = [dict(entry_date=dt.date(2023, 1, 3), expiry=dt.date(2023, 2, 3), right="put",
                 strike=95.0, entry_px=2.0, expiry_underlying=100.0, buyback_px=None, buyback_date=None)]
    eq = W.simulate_wheel(legs, close, friction=0.05, exit_mode="assign")  # 5% of premium
    assert abs(eq.iloc[-1] - (1 + (2.0 * 0.95) / 95.0)) < 1e-6, f"friction not applied: {eq.iloc[-1]}"


def test_perf_doubling_over_one_year():
    idx = pd.date_range("2023-01-01", periods=253, freq="B")
    eq = pd.Series([1.0 * (2.0 ** (i / 252)) for i in range(len(idx))], index=idx)
    m = W.perf(eq)
    assert abs(m["total_ret"] - (eq.iloc[-1] - 1)) < 1e-9
    # 253 business days span ~352 calendar days (<1yr), so a double annualizes to ~105%, not exactly 100%
    assert 0.95 <= m["cagr"] <= 1.07, f"CAGR ~100% expected: {m['cagr']}"
    assert m["maxdd"] <= 0.0


def test_buy_hold_tracks_close():
    close = _series([("2023-01-03", 100), ("2023-01-04", 110), ("2023-01-05", 99)])
    bh = W.buy_hold(close)
    assert abs(bh.iloc[-1] - 0.99) < 1e-9, f"buy&hold wrong: {bh.iloc[-1]}"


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
