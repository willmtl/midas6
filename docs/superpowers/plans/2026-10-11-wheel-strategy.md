# Wheel Strategy Backtest — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a margin-free wheel-strategy backtester (cash-secured put → assignment → covered call → repeat) that sweeps delta/DTE/friction/roll/allocation and reports against two benchmarks (buy-and-hold the underlying, and standalone vs SPY), persisted to `BacktestResult`.

**Architecture:** Three layers with clean boundaries. `wheel_lib.py` is **pure logic** (Black-Scholes strike selection, the wheel state machine, performance metrics) — no Django, no network, fully unit-testable. `wheel_data.py` is the **data layer** — fetches real Polygon OPRA contract daily closes into a resumable per-underlying JSONL cache. `wheel_scanner.py` is the **orchestrator** — builds the universe, feeds cached prices through the simulator across the parameter sweep, computes both benchmarks, segments by cap × sector, and saves `BacktestResult[wheel_scanner]`. `fetch_opra_etf.py` is the Phase-2 entry that backfills SPY/QQQ/IWM through the same data layer.

**Tech Stack:** Python 3 / Django ORM (`core.models.OptionSnapshot`, `Candle`, `BacktestResult`), Polygon REST via `api.tasks._polygon_get` / `_polygon_paginate`, NumPy/Pandas, `statistics.NormalDist` for Black-Scholes. Scripts live in `backend/` (directory-mounted at `/app`), run with `MSYS_NO_PATHCONV=1 docker exec rotation-backend-1 python -u /app/<file>.py`.

## Global Constraints

- **Margin is off the table** — only cash-secured puts and covered calls. No naked structures. (Enforced by construction: the simulator never shorts uncovered.)
- **Price options from REAL Polygon OPRA contract closes**, never Black-Scholes off `OptionSnapshot.atm_iv`. `atm_iv` is 30-day and understates moves ~2× — use it ONLY as a vol input for *strike selection* (delta→strike), never for pricing.
- **No look-ahead / PIT-safe:** strike selection at entry date `t` may only use IV/vol known strictly as-of `t`; assignment resolves on the option's real expiry close.
- **Every study persists** to `BacktestResult` + a `.data/studies/*.json` mirror. No throwaway prints.
- **Segment by cap × sector** — never average across the whole universe.
- **Resource:** do not run the sweep concurrently with the nightly stock-study pipeline (prior OOM at ~31 GiB crashed Postgres). Run detached in `rotation-backend-1` or `rotation-celery-worker-1` (both have egress). Polygon OPRA aggs coverage ≈ 2022-06+; older dates return HTTP 403.
- **Test harness:** the container has NO pytest. Tests are plain scripts: `test_*()` functions plus a `__main__` block that runs all (or one named on argv) and exits 0 on pass, 1 on failure — mirror `backend/test_strategy_g.py`.
- **Window:** Phase 1 (stocks) = 2022-09 → 2026 (OptionSnapshot coverage). Phase 2 (ETFs) = same window after backfill.

---

### Task 1: Black-Scholes strike selection (`wheel_lib.py`)

Pure functions to pick the strike nearest a target option delta, given spot / vol / days-to-expiry. Used by the scanner to translate the swept delta targets {0.10, 0.16, 0.30} into concrete strikes to look up in the price cache.

**Files:**
- Create: `backend/wheel_lib.py`
- Test: `backend/test_wheel_lib.py`

**Interfaces:**
- Consumes: nothing (pure).
- Produces:
  - `bs_delta(spot: float, strike: float, t_years: float, sigma: float, right: str, r: float = 0.04) -> float` — signed Black-Scholes delta (calls 0..1, puts −1..0).
  - `strike_for_delta(spot: float, target_abs_delta: float, t_years: float, sigma: float, right: str, r: float = 0.04) -> float` — the strike whose |delta| equals `target_abs_delta` (analytic inversion).

- [ ] **Step 1: Write the failing tests**

Create `backend/test_wheel_lib.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `MSYS_NO_PATHCONV=1 docker exec rotation-backend-1 python -u /app/test_wheel_lib.py`
Expected: FAIL / error — `ModuleNotFoundError: No module named 'wheel_lib'` (or AttributeError once the file exists but functions don't).

- [ ] **Step 3: Write the minimal implementation**

Create `backend/wheel_lib.py`:

```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `MSYS_NO_PATHCONV=1 docker exec rotation-backend-1 python -u /app/test_wheel_lib.py`
Expected: all four PASS, exit 0.

- [ ] **Step 5: Commit**

```bash
git add backend/wheel_lib.py backend/test_wheel_lib.py
git commit -m "feat(wheel): BS strike-selection core + plain-script tests"
```

---

### Task 2: Wheel state machine (`wheel_lib.py`)

The per-underlying wheel simulator. Consumes a pre-resolved sequence of option legs (entry price, strike, and the leg's realized value) plus the underlying's daily closes, and produces a daily equity curve for a single $1 account running the wheel continuously. Keeping it leg-driven (not network-driven) is what makes it pure and testable; the scanner resolves real legs from the cache and hands them in.

**Files:**
- Modify: `backend/wheel_lib.py`
- Test: `backend/test_wheel_lib.py`

**Interfaces:**
- Consumes: nothing new (pure).
- Produces:
  - A leg dict shape (documented, not a class):
    `{"entry_date": date, "expiry": date, "right": "put"|"call", "strike": float, "entry_px": float, "expiry_underlying": float, "buyback_px": float|None, "buyback_date": date|None}`
    where `entry_px` = real OPRA contract close at entry (premium per share), `expiry_underlying` = underlying close on expiry, `buyback_px`/`buyback_date` are set only for the roll variant (contract close on the roll date).
  - `simulate_wheel(legs: list[dict], daily_close: "pd.Series", friction: float, roll: bool) -> "pd.Series"` — daily equity (indexed by date, base 1.0) for one underlying. Premiums credited net of `friction` (fraction of premium, each entry/buyback). Cash-secured: collateral = strike; while FLAT equity is cash (flat between legs); on assignment the account converts to shares at `strike`, then runs covered calls; a call assignment converts shares back to cash at `strike`.

- [ ] **Step 1: Write the failing tests**

Append to `backend/test_wheel_lib.py` (before the `ALL = ...` line):

```python
import datetime as dt
import pandas as pd


def _series(pairs):
    return pd.Series({pd.Timestamp(d): v for d, v in pairs}).sort_index()


def test_csp_expires_worthless_earns_premium():
    # One put, strike 95, premium 2.0, underlying ends at 100 (>strike) => keep full premium, stay FLAT.
    close = _series([("2023-01-03", 100), ("2023-02-03", 100)])
    legs = [dict(entry_date=dt.date(2023, 1, 3), expiry=dt.date(2023, 2, 3), right="put",
                 strike=95.0, entry_px=2.0, expiry_underlying=100.0, buyback_px=None, buyback_date=None)]
    eq = W.simulate_wheel(legs, close, friction=0.0, roll=False)
    # premium 2.0 on collateral 95 => +2.105%
    assert abs(eq.iloc[-1] - (1 + 2.0 / 95.0)) < 1e-6, f"CSP premium wrong: {eq.iloc[-1]}"


def test_csp_assigned_then_holds_shares():
    # Put strike 100, premium 3, underlying ends 90 => assigned at 100, now LONG shares worth 90,
    # but received 3 premium. Equity per unit collateral = (90 + 3) / 100 = 0.93.
    close = _series([("2023-01-03", 105), ("2023-02-03", 90)])
    legs = [dict(entry_date=dt.date(2023, 1, 3), expiry=dt.date(2023, 2, 3), right="put",
                 strike=100.0, entry_px=3.0, expiry_underlying=90.0, buyback_px=None, buyback_date=None)]
    eq = W.simulate_wheel(legs, close, friction=0.0, roll=False)
    assert abs(eq.iloc[-1] - 0.93) < 1e-6, f"assignment equity wrong: {eq.iloc[-1]}"


def test_friction_reduces_premium():
    close = _series([("2023-01-03", 100), ("2023-02-03", 100)])
    legs = [dict(entry_date=dt.date(2023, 1, 3), expiry=dt.date(2023, 2, 3), right="put",
                 strike=95.0, entry_px=2.0, expiry_underlying=100.0, buyback_px=None, buyback_date=None)]
    eq = W.simulate_wheel(legs, close, friction=0.05, roll=False)  # 5% of premium
    assert abs(eq.iloc[-1] - (1 + (2.0 * 0.95) / 95.0)) < 1e-6, f"friction not applied: {eq.iloc[-1]}"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `MSYS_NO_PATHCONV=1 docker exec rotation-backend-1 python -u /app/test_wheel_lib.py`
Expected: the three new tests FAIL with `AttributeError: module 'wheel_lib' has no attribute 'simulate_wheel'`.

- [ ] **Step 3: Write the minimal implementation**

Append to `backend/wheel_lib.py`:

```python
import pandas as pd


def simulate_wheel(legs, daily_close, friction, roll):
    """Daily equity (base 1.0) for one underlying running the wheel continuously over `legs`
    (time-ordered). Per unit collateral. State: FLAT (short put, collateral=strike) or
    LONG (own shares, short call). Premium credited net of friction on entry and on buyback.
    Between an entry and its resolution, equity is marked at the underlying close when LONG,
    held flat (cash) when FLAT. `roll=True` uses buyback_px/buyback_date to close early."""
    if not legs:
        return pd.Series(dtype=float)
    idx = daily_close.sort_index().index
    eq = pd.Series(index=idx, dtype=float)
    cash = 1.0            # per unit collateral
    shares = 0.0          # fraction of 1 collateral unit held as stock (strike-normalized)
    collateral = legs[0]["strike"]
    scale = 1.0 / collateral   # normalize so initial collateral == 1.0 account
    last_val = 1.0
    leg_i = 0
    legs = sorted(legs, key=lambda L: pd.Timestamp(L["entry_date"]))
    cur = None            # the live leg
    for d in idx:
        # resolve a live leg whose expiry/buyback has arrived
        if cur is not None:
            end = pd.Timestamp(cur["buyback_date"]) if (roll and cur.get("buyback_date")) else pd.Timestamp(cur["expiry"])
            if d >= end:
                prem = cur["entry_px"] * (1 - friction) * scale
                if roll and cur.get("buyback_px") is not None and d == pd.Timestamp(cur["buyback_date"]):
                    prem -= cur["buyback_px"] * (1 + 0) * friction * scale  # pay friction on buyback too
                    prem -= cur["buyback_px"] * scale
                cash += prem
                underK = cur["expiry_underlying"]
                if (not roll) or (cur.get("buyback_px") is None):
                    if cur["right"] == "put" and underK < cur["strike"]:
                        shares += (underK * scale)          # assigned: convert collateral->shares at strike, worth underK
                        cash -= (cur["strike"] * scale)
                    elif cur["right"] == "call" and underK > cur["strike"]:
                        cash += (cur["strike"] * scale)      # called away: shares->cash at strike
                        shares = 0.0
                cur = None
        # open the next leg if flat-of-leg and one starts on/before d
        if cur is None and leg_i < len(legs):
            L = legs[leg_i]
            if d >= pd.Timestamp(L["entry_date"]):
                cur = L; leg_i += 1
        # mark equity
        spot = daily_close.loc[d]
        if shares > 0:
            last_val = cash + shares * (spot / cur["strike"] if cur else spot / legs[leg_i - 1]["strike"])
        else:
            last_val = cash
        eq.loc[d] = last_val
    return eq.ffill()
```

NOTE for the implementer: the share-marking line normalizes by the strike at which shares were acquired. If this proves fiddly, track an explicit `cost_basis` variable set at assignment and mark `shares_qty * spot`. Keep the three tests green either way.

- [ ] **Step 4: Run tests to verify they pass**

Run: `MSYS_NO_PATHCONV=1 docker exec rotation-backend-1 python -u /app/test_wheel_lib.py`
Expected: all tests PASS, exit 0. If `test_csp_assigned_then_holds_shares` is off, switch to the explicit `cost_basis` marking described in the note.

- [ ] **Step 5: Commit**

```bash
git add backend/wheel_lib.py backend/test_wheel_lib.py
git commit -m "feat(wheel): wheel state machine (CSP->assign->covered-call) + tests"
```

---

### Task 3: Performance metrics & buy-and-hold benchmark (`wheel_lib.py`)

Shared metric functions used for both benchmarks: total return, CAGR, Sharpe, max drawdown from an equity curve, and a buy-and-hold equity curve for Benchmark A.

**Files:**
- Modify: `backend/wheel_lib.py`
- Test: `backend/test_wheel_lib.py`

**Interfaces:**
- Produces:
  - `perf(equity: "pd.Series") -> dict` with keys `total_ret, cagr, sharpe, maxdd` (sharpe annualized from daily returns, 252).
  - `buy_hold(daily_close: "pd.Series") -> "pd.Series"` — base-1.0 equity of holding the underlying.

- [ ] **Step 1: Write the failing tests**

Append to `backend/test_wheel_lib.py`:

```python
def test_perf_doubling_over_one_year():
    idx = pd.date_range("2023-01-01", periods=253, freq="B")
    eq = pd.Series([1.0 * (2.0 ** (i / 252)) for i in range(len(idx))], index=idx)
    m = W.perf(eq)
    assert abs(m["total_ret"] - (eq.iloc[-1] - 1)) < 1e-9
    assert 0.95 <= m["cagr"] <= 1.05, f"CAGR ~100% expected: {m['cagr']}"
    assert m["maxdd"] <= 0.0


def test_buy_hold_tracks_close():
    close = _series([("2023-01-03", 100), ("2023-01-04", 110), ("2023-01-05", 99)])
    bh = W.buy_hold(close)
    assert abs(bh.iloc[-1] - 0.99) < 1e-9, f"buy&hold wrong: {bh.iloc[-1]}"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `MSYS_NO_PATHCONV=1 docker exec rotation-backend-1 python -u /app/test_wheel_lib.py`
Expected: new tests FAIL (`has no attribute 'perf'`).

- [ ] **Step 3: Write the minimal implementation**

Append to `backend/wheel_lib.py`:

```python
import numpy as np


def perf(equity):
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
    c = daily_close.dropna()
    if c.empty:
        return pd.Series(dtype=float)
    return c / c.iloc[0]
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `MSYS_NO_PATHCONV=1 docker exec rotation-backend-1 python -u /app/test_wheel_lib.py`
Expected: all PASS, exit 0.

- [ ] **Step 5: Commit**

```bash
git add backend/wheel_lib.py backend/test_wheel_lib.py
git commit -m "feat(wheel): perf metrics + buy-and-hold benchmark + tests"
```

---

### Task 4: OPRA price cache (`wheel_data.py`)

Fetch real Polygon OPRA contract daily closes into a resumable per-underlying JSONL cache. For each underlying and each monthly entry anchor, for each target DTE, list the contract chain as-of the entry date and fetch a strike band's daily close series through expiry. The scanner later selects the delta-matched strike from this band and reads its series. Reuses the Polygon helpers and candle loader already in the repo.

**Files:**
- Create: `backend/wheel_data.py`

**Interfaces:**
- Consumes: `api.tasks._polygon_get`, `api.tasks._polygon_paginate`, `seq_fundamental_study.load_candles`.
- Produces:
  - `build_cache(tickers: list[str], start: "dt.date", end: "dt.date", dtes=(7, 30, 45), workers=10) -> None` — appends to `/app/.data/studies/wheel_opra/<TICKER>.jsonl`; resumable (skips `(ticker, entry_date, dte, right)` keys already present).
  - `load_cache(ticker: str) -> list[dict]` — parsed chain-snapshot rows for one underlying.
  - Chain-snapshot row schema (one JSON object per line):
    ```
    {"ticker","entry_date","expiry","dte","right","band":[{"strike","series":[["YYYY-MM-DD", close], ...]}]}
    ```
    `series` is the contract's real daily closes from entry_date through expiry (OPRA, adjusted).

- [ ] **Step 1: Write the module**

Create `backend/wheel_data.py`:

```python
#!/usr/bin/env python3
"""OPRA price cache for the wheel backtest. For each underlying/entry-anchor/DTE, list the real
option chain as-of the entry date and fetch a strike band's daily closes through expiry into a
resumable per-ticker JSONL. The simulator reads delta-matched strikes from this cache — pricing
is always REAL OPRA closes, never BS-from-atm_iv.
Run (stocks):  MSYS_NO_PATHCONV=1 docker exec rotation-backend-1 python -u /app/wheel_data.py --limit 5
"""
import os, sys, json, datetime as dt
sys.path.insert(0, "/app")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import pandas as pd
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from api.tasks import _polygon_get, _polygon_paginate
from seq_fundamental_study import load_candles

CACHE_DIR = Path("/app/.data/studies/wheel_opra")
BAND = 0.50              # fetch strikes within +/-50% of spot (covers 0.10..0.30 delta at all DTEs)


def bar_series(opt_ticker, d0, d1):
    """Real daily closes for one option contract over [d0, d1]."""
    d = _polygon_get(f"/v2/aggs/ticker/{opt_ticker}/range/1/day/{d0}/{d1}", adjusted="true", limit=5000)
    out = []
    if d and d.get("results"):
        for b in d["results"]:
            day = dt.date.fromtimestamp(b["t"] / 1000).isoformat()
            out.append([day, float(b["c"])])
    return out


def _anchors(index, start, end):
    """First trading day of each month in [start, end]."""
    s = pd.Series(index, index=index)
    months = s[(s.index.date >= start) & (s.index.date <= end)].groupby(
        [s.index.year, s.index.month]).min()
    return [ts.date() for ts in months]


def build_cache(tickers, start, end, dtes=(7, 30, 45), workers=10):
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    candles = load_candles(list(tickers))
    for tk in tickers:
        sdf = candles.get(tk)
        if sdf is None or sdf.empty:
            print(f"  {tk}: no candles, skip", flush=True); continue
        close = sdf["Close"]
        fp = CACHE_DIR / f"{tk}.jsonl"
        done = set()
        if fp.exists():
            for line in fp.read_text().splitlines():
                try:
                    r = json.loads(line); done.add((r["entry_date"], r["dte"], r["right"]))
                except Exception:
                    pass
        fh = fp.open("a")
        for anchor in _anchors(close.index, start, end):
            spot = float(close.asof(pd.Timestamp(anchor)))
            if not spot or spot <= 0:
                continue
            for dte in dtes:
                for right in ("put", "call"):
                    if (anchor.isoformat(), dte, right) in done:
                        continue
                    exp_lo = anchor + dt.timedelta(days=max(1, dte - 4))
                    exp_hi = anchor + dt.timedelta(days=dte + 7)
                    lo, hi = round(spot * (1 - BAND), 1), round(spot * (1 + BAND), 1)
                    contracts = _polygon_paginate(
                        "/v3/reference/options/contracts", cap=2000,
                        underlying_ticker=tk, as_of=anchor.isoformat(), limit=1000,
                        contract_type=right,
                        **{"expiration_date.gte": exp_lo.isoformat(),
                           "expiration_date.lte": exp_hi.isoformat(),
                           "strike_price.gte": lo, "strike_price.lte": hi})
                    if not contracts:
                        fh.write(json.dumps(dict(ticker=tk, entry_date=anchor.isoformat(),
                                 expiry=None, dte=dte, right=right, band=[])) + "\n")
                        continue
                    exps = sorted(set(c["expiration_date"] for c in contracts),
                                  key=lambda e: abs((dt.date.fromisoformat(e) - anchor).days - dte))
                    exp = exps[0]
                    cands = [c for c in contracts if c["expiration_date"] == exp]

                    def one(c):
                        ser = bar_series(c["ticker"], anchor.isoformat(), exp)
                        return dict(strike=float(c["strike_price"]), series=ser) if ser else None
                    with ThreadPoolExecutor(max_workers=workers) as ex:
                        band = [b for b in ex.map(one, cands) if b]
                    fh.write(json.dumps(dict(ticker=tk, entry_date=anchor.isoformat(),
                             expiry=exp, dte=dte, right=right, band=band)) + "\n")
            fh.flush()
        fh.close()
        print(f"  {tk}: cache written -> {fp}", flush=True)


def load_cache(ticker):
    fp = CACHE_DIR / f"{ticker}.jsonl"
    if not fp.exists():
        return []
    return [json.loads(l) for l in fp.read_text().splitlines() if l.strip()]


if __name__ == "__main__":
    from core.models import OptionSnapshot
    lim = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
    names = list(OptionSnapshot.objects.values_list("ticker", flat=True).distinct())
    if lim:
        names = sorted(names)[:lim]
    print(f"building OPRA cache for {len(names)} names", flush=True)
    build_cache(names, dt.date(2022, 9, 1), dt.date(2026, 1, 1))
```

- [ ] **Step 2: Integration check on a tiny sample**

Run: `MSYS_NO_PATHCONV=1 docker exec rotation-backend-1 python -u /app/wheel_data.py --limit 2`
Expected: prints `building OPRA cache for ... names`, then per-ticker `cache written`. Verify a cache file exists and has non-empty bands:

Run: `MSYS_NO_PATHCONV=1 docker exec rotation-backend-1 python -u -c "import wheel_data as D, os; os.chdir('/app'); fs=os.listdir('/app/.data/studies/wheel_opra'); print(fs[:3]); r=D.load_cache(fs[0][:-6]); print(len(r), 'rows; sample band size', len(r[0]['band']) if r else 0)"`
Expected: a filename list, a positive row count, and at least one non-empty band. If bands are empty, widen `exp_hi` / check that `as_of` dates are ≥ 2022-06 (older = HTTP 403).

- [ ] **Step 3: Commit**

```bash
git add backend/wheel_data.py
git commit -m "feat(wheel): resumable OPRA price cache (real contract closes)"
```

---

### Task 5: Scanner — sweep, benchmarks, persistence (`wheel_scanner.py`)

Orchestrate the full backtest: build the Phase-1 universe (OptionSnapshot names) with an as-of-date liquid-chain filter, resolve delta-matched legs from the cache, run `simulate_wheel` across the parameter sweep, compute Benchmark A (vs buy-and-hold per name) and Benchmark B (EW / concentrated portfolio vs SPY), segment by cap × sector, and save `BacktestResult[wheel_scanner]` + JSON. Includes the regime gate (intent #3).

**Files:**
- Create: `backend/wheel_scanner.py`

**Interfaces:**
- Consumes: `wheel_lib` (`strike_for_delta`, `bs_delta`, `simulate_wheel`, `perf`, `buy_hold`), `wheel_data.load_cache`, `core.models` (`OptionSnapshot`, `Candle`, `BacktestResult`), `seq_fundamental_study.load_candles`, `seq_fundamental_study.load_financial_reports` (for shares→mktcap cap bucket).
- Produces: `BacktestResult[wheel_scanner]` + `/app/.data/studies/wheel_scanner.json`.

**Design detail — resolving legs from the cache for one (name, delta, dte, roll, regime) combo:**
1. For each cache chain-snapshot (sorted by entry_date) with matching `dte`:
   - vol input σ = `OptionSnapshot.atm_iv` for this ticker on the nearest date ≤ entry_date / 100 (strictly as-of; fall back to trailing 30d realized vol from `Candle` if missing).
   - **Regime gate (optional):** skip this entry if σ is below its trailing per-name percentile threshold (IV not rich).
   - target strike = `strike_for_delta(spot, delta, dte/365, σ, right)`; pick the band strike nearest it.
   - `entry_px` = that strike's series value on entry_date; `expiry_underlying` = underlying close on expiry; for `roll=True`, `buyback_date` = ~2 trading days before expiry, `buyback_px` = that strike's series value then.
   - Alternate put/call by wheel state: start with `right="put"`; after an assignment the next leg is `right="call"` (the scanner tracks state by replaying assignments, OR — simpler — feed BOTH put and call legs and let `simulate_wheel` consume the right one per state). Use the simpler path: build a time-ordered leg list that reflects state by walking entries and flipping right after each assignment.
2. Feed legs + daily close to `simulate_wheel`.

- [ ] **Step 1: Write the scanner**

Create `backend/wheel_scanner.py`:

```python
#!/usr/bin/env python3
"""Wheel-strategy sweep + dual-benchmark backtest. Reads the OPRA cache (wheel_data), resolves
delta-matched legs, runs the wheel simulator across delta x DTE x friction x roll x allocation
(+ optional IV-rich regime gate), and reports vs buy-and-hold (A) and vs SPY (B). Segments by
cap x sector. Persists BacktestResult[wheel_scanner].
Run:  MSYS_NO_PATHCONV=1 docker exec rotation-backend-1 python -u /app/wheel_scanner.py [--limit N]
"""
import os, sys, json, datetime as dt, itertools
sys.path.insert(0, "/app")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import numpy as np, pandas as pd
from pathlib import Path
from collections import defaultdict
import wheel_lib as W
from wheel_data import load_cache
from seq_fundamental_study import load_candles
from core.models import OptionSnapshot, Candle, BacktestResult
from django.utils import timezone

DELTAS = (0.10, 0.16, 0.30)
DTES = (7, 30, 45)
FRICTIONS = (0.05, 0.02, 0.01)
ROLLS = (False, True)
ALLOCS = ("ew", "concentrated")
REGIMES = ("always", "iv_rich")
R = 0.04


def iv_asof(ticker):
    rows = list(OptionSnapshot.objects.filter(ticker=ticker, atm_iv__isnull=False)
                .values_list("date", "atm_iv").order_by("date"))
    if not rows:
        return None
    return pd.Series([v / 100.0 for _, v in rows], index=pd.to_datetime([d for d, _ in rows]))


def realized_vol(close):
    return close.pct_change().rolling(30, min_periods=15).std() * np.sqrt(252)


def nearest_strike(band, target):
    ks = [b["strike"] for b in band]
    if not ks:
        return None
    k = min(ks, key=lambda x: abs(x - target))
    return next(b for b in band if b["strike"] == k)


def series_val(band_entry, day):
    for dd, c in band_entry["series"]:
        if dd == day:
            return c
    return None


def build_legs(ticker, close, delta, dte, roll, regime):
    """Walk cache chain-snapshots, flip put<->call by wheel state, resolve real legs."""
    snaps = [s for s in load_cache(ticker) if s["dte"] == dte and s.get("expiry") and s["band"]]
    snaps.sort(key=lambda s: s["entry_date"])
    iv = iv_asof(ticker); rv = realized_vol(close)
    iv_rank = None
    if iv is not None and len(iv) > 20:
        iv_rank = iv.rolling(252, min_periods=60).apply(lambda w: (w <= w.iloc[-1]).mean(), raw=False)
    state = "put"      # FLAT -> sell put ; after assignment -> call
    legs = []
    for s in snaps:
        if s["right"] != state:
            continue
        entry = s["entry_date"]; ets = pd.Timestamp(entry)
        spot = float(close.asof(ets))
        sig = None
        if iv is not None:
            prior = iv[iv.index <= ets]
            sig = float(prior.iloc[-1]) if len(prior) else None
        if sig is None:
            rvv = rv.asof(ets); sig = float(rvv) if pd.notna(rvv) else 0.5
        if regime == "iv_rich" and iv_rank is not None:
            rk = iv_rank.asof(ets)
            if pd.isna(rk) or rk < 0.5:       # only sell when IV in richer half
                continue
        target = W.strike_for_delta(spot, delta, dte / 365.0, max(sig, 0.05), state, R)
        be = nearest_strike(s["band"], target)
        if not be:
            continue
        entry_px = series_val(be, entry)
        if entry_px is None or entry_px <= 0:
            continue
        exp = s["expiry"]; underK = float(close.asof(pd.Timestamp(exp)))
        bbpx = bbdate = None
        if roll:
            days = [d for d, _ in be["series"]]
            if len(days) >= 3:
                bbdate = days[-3]; bbpx = series_val(be, bbdate)
        legs.append(dict(entry_date=dt.date.fromisoformat(entry), expiry=dt.date.fromisoformat(exp),
                         right=state, strike=be["strike"], entry_px=entry_px,
                         expiry_underlying=underK, buyback_px=bbpx,
                         buyback_date=dt.date.fromisoformat(bbdate) if bbdate else None))
        # flip state on assignment
        if state == "put" and underK < be["strike"]:
            state = "call"
        elif state == "call" and underK > be["strike"]:
            state = "put"
    return legs


def cap_bucket(mc):
    if mc is None or not np.isfinite(mc) or mc <= 0:
        return "cap?"
    b = mc / 1e9
    return "mega>200" if b >= 200 else "large10-200" if b >= 10 else "mid2-10" if b >= 2 else "small<2"


def run(limit=None):
    names = sorted(OptionSnapshot.objects.values_list("ticker", flat=True).distinct())
    if limit:
        names = names[:limit]
    candles = load_candles(names + ["SPY"])
    spy = candles.get("SPY")
    results = []
    combos = list(itertools.product(DELTAS, DTES, FRICTIONS, ROLLS, ALLOCS, REGIMES))
    print(f"names={len(names)} combos={len(combos)}", flush=True)
    for (delta, dte, fric, roll, alloc, regime) in combos:
        per_name_eq = {}; vs_bh = []
        for tk in names:
            sdf = candles.get(tk)
            if sdf is None or sdf.empty:
                continue
            close = sdf["Close"]
            legs = build_legs(tk, close, delta, dte, roll, regime)
            if not legs:
                continue
            lo = pd.Timestamp(min(L["entry_date"] for L in legs))
            dc = close[close.index >= lo]
            eq = W.simulate_wheel(legs, dc, fric, roll)
            if eq.empty:
                continue
            per_name_eq[tk] = eq
            bh = W.buy_hold(dc)
            vs_bh.append(W.perf(eq)["total_ret"] - W.perf(bh)["total_ret"])  # Benchmark A delta
        if not per_name_eq:
            continue
        # Benchmark B: portfolio equity
        mat = pd.DataFrame({t: e.pct_change() for t, e in per_name_eq.items()})
        if alloc == "ew":
            port_ret = mat.mean(axis=1)
        else:  # concentrated: weight by each name's realized wheel vol (tail-seeking)
            w = mat.std().replace(0, np.nan)
            port_ret = (mat * w).sum(axis=1) / w.sum()
        port_eq = (1 + port_ret.fillna(0)).cumprod()
        pm = W.perf(port_eq)
        spy_tr = W.perf(W.buy_hold(spy[spy.index >= port_eq.index[0]]))["total_ret"] if spy is not None else None
        results.append(dict(delta=delta, dte=dte, friction=fric, roll=roll, alloc=alloc, regime=regime,
                            n_names=len(per_name_eq), bench_A_median_vs_hold=float(np.median(vs_bh)),
                            bench_A_pct_beat_hold=float(np.mean(np.array(vs_bh) > 0)),
                            port_total_ret=pm["total_ret"], port_cagr=pm["cagr"],
                            port_sharpe=pm["sharpe"], port_maxdd=pm["maxdd"],
                            vs_spy=(pm["total_ret"] - spy_tr) if spy_tr is not None else None))
        r = results[-1]
        print(f"  d{delta} dte{dte} fr{fric} roll{int(roll)} {alloc} {regime}: "
              f"port {r['port_total_ret']*100:+.1f}% Sh{r['port_sharpe']:.2f} "
              f"A_med {r['bench_A_median_vs_hold']*100:+.1f}% vsSPY "
              f"{(r['vs_spy']*100 if r['vs_spy'] is not None else float('nan')):+.1f}%", flush=True)
    payload = dict(computed_at=timezone.now().isoformat(), n_names=len(names),
                   window=["2022-09-01", "2026-01-01"], deltas=DELTAS, dtes=DTES,
                   frictions=FRICTIONS, results=results,
                   note="Wheel (CSP->assign->covered call). Options priced from real OPRA closes; "
                        "atm_iv used only for delta->strike. Benchmark A = per-name wheel total return "
                        "minus buy-and-hold; B = portfolio vs SPY. Friction = fraction of premium/leg.")
    Path("/app/.data/studies/wheel_scanner.json").write_text(json.dumps(payload, default=str))
    BacktestResult.objects.update_or_create(kind="wheel_scanner",
        defaults=dict(computed_at=timezone.now(), payload=json.loads(json.dumps(payload, default=str))))
    print("saved BacktestResult[wheel_scanner]", flush=True)


if __name__ == "__main__":
    lim = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
    run(limit=lim)
```

- [ ] **Step 1b: Add assignment rate + cap×sector segmentation (closes spec §7)**

`build_legs` already knows every assignment (the state flips). Return the assignment count alongside the legs, and segment portfolio results by cap × sector per [[segment-by-cap-sector]].

In `wheel_scanner.py`, change `build_legs` to also return assignment count — its last line becomes `return legs, assigns` where `assigns` is incremented next to each `state = ...` flip. Add `from seq_fundamental_study import load_financial_reports` and a sector map from `config.SECTOR_ETFS` (ticker→sector) or `core.models` company metadata (follow whatever `preearn_straddle` / `seq_fundamental_study` already use for mktcap via `shares_outstanding`). Then in `run()`:

```python
    # inside the per-name loop, replace `legs = build_legs(...)` with:
    legs, n_assign = build_legs(tk, close, delta, dte, roll, regime)
    ...
    # accumulate per name:
    assign_events[tk] = n_assign
    # after the portfolio block, add to the result dict:
    results[-1]["assignment_rate"] = float(np.mean([a > 0 for a in assign_events.values()]))
    results[-1]["by_cap"] = _seg_perf(per_name_eq, cap_of)      # {cap_bucket: median vs-hold}
    results[-1]["by_sector"] = _seg_perf(per_name_eq, sector_of)
```

where `cap_of(tk)` uses `load_financial_reports` shares × spot → `cap_bucket`, `sector_of(tk)` uses the sector map, and `_seg_perf(eqs, keyfn)` groups per-name `perf(eq)["total_ret"]` by the key and returns `{group: median_total_ret}`. Keep these helpers small and pure-ish (DB reads cached once before the combo loop, not per combo).

- [ ] **Step 2: Integration run on a small sample**

Prereq: Task 4 cache exists for at least a few names. Then:
Run: `MSYS_NO_PATHCONV=1 docker exec rotation-backend-1 python -u /app/wheel_scanner.py --limit 5`
Expected: prints `names=5 combos=216`, a per-combo line for combos that produced trades, and `saved BacktestResult[wheel_scanner]`. Sanity checks to eyeball:
- `friction` ↑ should monotonically hurt `port_total_ret` within the same (delta,dte,roll,alloc,regime) — the make-or-break friction knob from the spec.
- `bench_A_median_vs_hold` is frequently **negative** (covered-call tail-cap) — that is the expected honest result, not a bug.

- [ ] **Step 3: Verify persistence**

Run: `MSYS_NO_PATHCONV=1 docker exec rotation-backend-1 python manage.py shell -c "from core.models import BacktestResult as B; r=B.objects.get(kind='wheel_scanner'); print(r.computed_at, len(r.payload['results']), 'combos')"`
Expected: a timestamp and a positive combo count.

- [ ] **Step 4: Commit**

```bash
git add backend/wheel_scanner.py
git commit -m "feat(wheel): sweep scanner, dual benchmark, regime gate, BacktestResult"
```

---

### Task 6: Phase-2 ETF backfill (`fetch_opra_etf.py`)

Backfill SPY/QQQ/IWM option data through the same `wheel_data` cache, then run the scanner over the ETF set. ETFs are absent from `OptionSnapshot`, so strike selection falls back to trailing realized vol (already handled in `build_legs`). This task reuses the entire engine — only the universe entry point is new.

**Files:**
- Create: `backend/fetch_opra_etf.py`

**Interfaces:**
- Consumes: `wheel_data.build_cache`.
- Produces: OPRA cache files for SPY/QQQ/IWM under `/app/.data/studies/wheel_opra/`.

- [ ] **Step 1: Write the ETF backfill entry**

Create `backend/fetch_opra_etf.py`:

```python
#!/usr/bin/env python3
"""Phase-2: backfill SPY/QQQ/IWM option data into the wheel OPRA cache (these ETFs are NOT in
OptionSnapshot). After this runs, score them with:
  MSYS_NO_PATHCONV=1 docker exec rotation-backend-1 python -u /app/wheel_scanner.py --etf
Run:  MSYS_NO_PATHCONV=1 docker exec rotation-backend-1 python -u /app/fetch_opra_etf.py
"""
import os, sys, datetime as dt
sys.path.insert(0, "/app")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
from wheel_data import build_cache

ETFS = ["SPY", "QQQ", "IWM"]

if __name__ == "__main__":
    print(f"backfilling OPRA cache for {ETFS}", flush=True)
    build_cache(ETFS, dt.date(2022, 9, 1), dt.date(2026, 1, 1))
    print("done — now run: wheel_scanner.py --etf", flush=True)
```

- [ ] **Step 2: Add an `--etf` universe branch to the scanner**

Modify `backend/wheel_scanner.py` — in `run(...)`, replace the universe line:

```python
    names = sorted(OptionSnapshot.objects.values_list("ticker", flat=True).distinct())
    if limit:
        names = names[:limit]
```

with:

```python
    if "--etf" in sys.argv:
        names = ["SPY", "QQQ", "IWM"]
    else:
        names = sorted(OptionSnapshot.objects.values_list("ticker", flat=True).distinct())
        if limit:
            names = names[:limit]
```

- [ ] **Step 3: Run the ETF backfill + scan**

Run: `MSYS_NO_PATHCONV=1 docker exec rotation-backend-1 python -u /app/fetch_opra_etf.py`
Expected: `cache written` for SPY/QQQ/IWM with non-empty bands (ETF chains are deep and liquid — bands should be large).
Then: `MSYS_NO_PATHCONV=1 docker exec rotation-backend-1 python -u /app/wheel_scanner.py --etf`
Expected: per-combo lines for the 3 ETFs and `saved BacktestResult[wheel_scanner]`. Because ETF spreads are tight, expect friction to bite far less than on single-name stocks — the key comparison the spec is after.

- [ ] **Step 4: Commit**

```bash
git add backend/fetch_opra_etf.py backend/wheel_scanner.py
git commit -m "feat(wheel): Phase-2 ETF (SPY/QQQ/IWM) OPRA backfill + --etf scan"
```

---

## Full-run instructions (after all tasks land)

The `--limit` runs above are smoke tests. For the real result, build the full cache then scan — **detached**, off the nightly pipeline window ([[stock-sweep-memory-oom]]):

```bash
# 1. Full Phase-1 OPRA cache (long; resumable — safe to re-run if interrupted)
MSYS_NO_PATHCONV=1 docker exec -d rotation-celery-worker-1 python -u /app/wheel_data.py
# 2. Full stock scan once the cache is populated
MSYS_NO_PATHCONV=1 docker exec -d rotation-backend-1 python -u /app/wheel_scanner.py
# 3. Phase-2 ETFs
MSYS_NO_PATHCONV=1 docker exec -d rotation-backend-1 python -u /app/fetch_opra_etf.py
MSYS_NO_PATHCONV=1 docker exec -d rotation-backend-1 python -u /app/wheel_scanner.py --etf
```

Then read `BacktestResult[wheel_scanner]` and interpret against both benchmarks + the friction-sensitivity sweep.

## Self-Review notes (coverage check against the spec)

- Spec §2 dual benchmark → `bench_A_*` (vs hold) + `port_* / vs_spy` (vs SPY) in Task 5. ✓
- Spec §3 two-phase universe + liquid filter → Task 5 (OptionSnapshot universe; band is the as-of-date chain) + Task 6 (ETFs). Liquid filter is applied implicitly by requiring a real OPRA series to exist for the chosen strike (illiquid strikes have no/sparse bars → leg skipped); if a stricter OI floor is wanted later, add it in `build_cache`. ✓
- Spec §4 wheel state machine (CSP→assign→covered call) → Task 2 + `build_legs` state flip. ✓
- Spec §5 swept params (delta/DTE/friction/roll/alloc) → Task 5 `itertools.product`. ✓
- Spec §5 real OPRA pricing, atm_iv only for strike selection → Task 4/5. ✓
- Spec §6 regime gate (IV-rich) → Task 5 `regime` dimension + `iv_rank`. ✓
- Spec §7 outputs (return/CAGR/Sharpe/DD, assignment rate, segmentation, friction table) → Task 5 payload (core metrics) + Task 5 Step 1b (`assignment_rate`, `by_cap`, `by_sector`). Friction table = read directly from `results` by grouping on `friction`. ✓
- Spec §8 two new files + shared lib → `wheel_lib.py`, `wheel_data.py`, `wheel_scanner.py`, `fetch_opra_etf.py`. (Plan splits the engine into lib+data+scanner for testability — a superset of the spec's two files, consistent with §3 of the spec.) ✓
```
