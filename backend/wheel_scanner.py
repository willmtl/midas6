#!/usr/bin/env python3
"""Wheel-strategy sweep + dual-benchmark backtest. Reads the OPRA cache (wheel_data), resolves
delta-matched legs, runs the wheel simulator across delta x DTE x friction x roll x allocation
(+ optional IV-rich regime gate), and reports vs buy-and-hold (A) and vs SPY (B). Segments by
cap x sector. Persists BacktestResult[wheel_scanner].
Run (stocks):  MSYS_NO_PATHCONV=1 docker exec rotation-backend-1 python -u /app/wheel_scanner.py [--limit N]
Run (ETFs):    MSYS_NO_PATHCONV=1 docker exec rotation-backend-1 python -u /app/wheel_scanner.py --etf

KNOWN SIMPLIFICATION: the covered-call leg (after an assignment) is priced as-of the month anchor,
not re-fetched as-of the actual assignment date — the plan's "simpler path". The simulator still
runs one leg at a time (no P&L overlap); only the call premium's as-of timing is approximate. Good
enough for research screening; refine if the strategy clears the benchmarks.
"""
import os, sys, json, datetime as dt, itertools
sys.path.insert(0, "/app")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import numpy as np, pandas as pd
from pathlib import Path
import wheel_lib as W
from wheel_data import load_cache
from seq_fundamental_study import load_candles
from core.models import OptionSnapshot, Fundamental, BacktestResult
from django.utils import timezone

DELTAS = (0.10, 0.16, 0.30)
DTES = (7, 30, 45)
FRICTIONS = (0.05, 0.02, 0.01)
EXIT_MODES = ("assign", "close_exp", "close_early", "roll_all")  # at-assignment vs sell-before (3 ways)
ALLOCS = ("ew", "concentrated")
REGIMES = ("always", "iv_rich")
R = 0.04
WINDOW = (dt.date(2022, 10, 1), dt.date(2026, 1, 1))

_iv_cache, _cache_cache, _fund_cache, _rank_cache, _rv_cache = {}, {}, {}, {}, {}


def iv_asof(ticker):
    if ticker not in _iv_cache:
        rows = list(OptionSnapshot.objects.filter(ticker=ticker, atm_iv__isnull=False)
                    .values_list("date", "atm_iv").order_by("date"))
        _iv_cache[ticker] = (pd.Series([v / 100.0 for _, v in rows],
                             index=pd.to_datetime([d for d, _ in rows])) if rows else None)
    return _iv_cache[ticker]


def cached_snaps(ticker):
    if ticker not in _cache_cache:
        _cache_cache[ticker] = load_cache(ticker)
    return _cache_cache[ticker]


def fundamentals():
    """ticker -> sector, from the latest Fundamental row per name. Sector is a static classification
    label (only used for segmentation); valuation/cap come from the point-in-time panels below."""
    if not _fund_cache:
        for tk, sec in (Fundamental.objects.order_by("ticker", "-date").values_list("ticker", "sector")):
            if tk not in _fund_cache:
                _fund_cache[tk] = sec or "sector?"
    return _fund_cache


def pit_panels(names, candles):
    """Month-end x ticker POINT-IN-TIME (P/B, market cap): latest FinancialReport with avail_date <= month-end
    (trend_stock_studies._pit_monthly_panel) x AS-TRADED close (price_basis; undoes future-split back-adjustment).
    Replaces the latest-Fundamental-snapshot P/B / market_cap (look-ahead in ranking and segmentation)."""
    from seq_fundamental_study import load_financial_reports
    from trend_stock_studies import _pit_monthly_panel
    import price_basis
    mpx = pd.DataFrame({t: candles[t]["Close"].resample("ME").last() for t in names
                        if candles.get(t) is not None and not candles[t].empty}).sort_index()
    if mpx.empty:
        return pd.DataFrame(), pd.DataFrame()
    midx = mpx.index
    reps = load_financial_reports(list(mpx.columns))
    shares_p = _pit_monthly_panel(reps, "shares_outstanding", midx)
    equity_p = _pit_monthly_panel(reps, "total_equity", midx)
    common = mpx.columns.intersection(shares_p.columns).intersection(equity_p.columns)
    px_at = price_basis.as_traded_close(mpx[common], price_basis.refresh_splits(list(common)))
    mcap = px_at * shares_p[common]
    pb = mcap / equity_p[common].where(equity_p[common] != 0)
    return pb, mcap


def cap_bucket(mc):
    if mc is None or not np.isfinite(mc) or mc <= 0:
        return "cap?"
    b = mc / 1e9
    return "mega>200" if b >= 200 else "large10-200" if b >= 10 else "mid2-10" if b >= 2 else "small<2"


def realized_vol(ticker, close):
    """Trailing 30d annualized realized vol — memoized per ticker (independent of sweep combo)."""
    if ticker not in _rv_cache:
        _rv_cache[ticker] = close.pct_change().rolling(30, min_periods=15).std() * np.sqrt(252)
    return _rv_cache[ticker]


def iv_rank_of(ticker, iv):
    """Trailing 252d percentile rank of atm_iv — memoized per ticker (the slow bit; was recomputed
    once per sweep combo before). raw=True for a C-speed rolling apply."""
    if ticker not in _rank_cache:
        _rank_cache[ticker] = (iv.rolling(252, min_periods=60).apply(
            lambda a: (a <= a[-1]).mean(), raw=True) if iv is not None and len(iv) > 20 else None)
    return _rank_cache[ticker]


def nearest_strike(band, target):
    if not band:
        return None
    k = min((b["strike"] for b in band), key=lambda x: abs(x - target))
    return next(b for b in band if b["strike"] == k)


def series_val(band_entry, day):
    for dd, c in band_entry["series"]:
        if dd == day:
            return c
    return None


def build_legs(ticker, close, delta, dte, exit_mode, regime, months_allowed=None):
    """Walk cache chain-snapshots and resolve real legs. In 'assign' mode the state flips put<->call
    (full wheel, owns stock); in the sell-before-assignment modes it stays all-puts (never owns stock).
    `months_allowed` (set of 'YYYY-MM') restricts entries to those months — used by the flagship
    selector to only sell when the name is a current value pick. Returns (legs, n_assignments)."""
    snaps = [s for s in cached_snaps(ticker) if s["dte"] == dte and s.get("expiry") and s["band"]]
    snaps.sort(key=lambda s: s["entry_date"])
    iv = iv_asof(ticker); rv = realized_vol(ticker, close)
    iv_rank = iv_rank_of(ticker, iv)
    state = "put"; legs = []; n_assign = 0; last_exp = None
    for s in snaps:
        if s["right"] != state:
            continue
        if months_allowed is not None and s["entry_date"][:7] not in months_allowed:
            continue
        if not (WINDOW[0] <= dt.date.fromisoformat(s["entry_date"]) < WINDOW[1]):   # bound legs to the reported window
            continue
        entry = s["entry_date"]; ets = pd.Timestamp(entry)
        spot = float(close.asof(ets))
        if not np.isfinite(spot) or spot <= 0:
            continue
        sig = None
        if iv is not None:
            prior = iv[iv.index <= ets]
            sig = float(prior.iloc[-1]) if len(prior) else None
        if sig is None or not np.isfinite(sig):
            rvv = rv.asof(ets); sig = float(rvv) if pd.notna(rvv) else 0.5
        if regime == "iv_rich" and iv_rank is not None:
            rk = iv_rank.asof(ets)
            if pd.isna(rk) or rk < 0.5:          # only sell when IV in the richer half of its history
                continue
        if last_exp and entry <= last_exp:       # previous leg still open: no overlapping legs
            continue
        T = (dt.date.fromisoformat(s["expiry"]) - dt.date.fromisoformat(entry)).days / 365.0   # the chosen expiry, not the dte target
        target = W.strike_for_delta(spot, delta, max(T, 1 / 365), max(sig, 0.05), state, R)
        be = nearest_strike(s["band"], target)
        if not be:
            continue
        entry_px = series_val(be, entry)
        # guard against bad OPRA prints: a 0.10-0.30-delta premium above 60% of strike is impossible
        if entry_px is None or entry_px <= 0 or entry_px > 0.6 * be["strike"]:
            continue
        exp = s["expiry"]
        if pd.Timestamp(exp) > close.index[-1]:       # expires after the data end: unresolved, asof would use a stale close
            continue
        underK = float(close.asof(pd.Timestamp(exp)))
        if not np.isfinite(underK):
            continue
        bbpx = bbdate = bbund = None
        if exit_mode in ("close_early", "roll_all"):     # need the ~2d-early market price (+ its spot)
            days = [d for d, _ in be["series"]]
            if len(days) >= 3:
                bbdate = days[-3]; bbpx = series_val(be, bbdate)
                bu = close.asof(pd.Timestamp(bbdate)); bbund = float(bu) if pd.notna(bu) else None
        legs.append(dict(entry_date=dt.date.fromisoformat(entry), expiry=dt.date.fromisoformat(exp),
                         right=state, strike=be["strike"], entry_px=entry_px,
                         expiry_underlying=underK, buyback_px=bbpx, buyback_underlying=bbund,
                         buyback_date=dt.date.fromisoformat(bbdate) if bbdate else None))
        last_exp = exp
        if exit_mode == "assign":                 # only the full wheel flips state / takes stock
            if state == "put" and underK < be["strike"]:
                state = "call"; n_assign += 1
            elif state == "call" and underK > be["strike"]:
                state = "put"
    return legs, n_assign


def _seg_perf(per_name_eq, keyfn):
    """Group per-name total return by keyfn(ticker) -> {group: median_total_ret}."""
    groups = {}
    for tk, eq in per_name_eq.items():
        g = keyfn(tk)
        groups.setdefault(g, []).append(W.perf(eq)["total_ret"])
    return {g: float(np.median(v)) for g, v in groups.items()}


def _selector():
    """--selector value|flagship|none (default none = whole options universe)."""
    return sys.argv[sys.argv.index("--selector") + 1] if "--selector" in sys.argv else "none"


def run(limit=None):
    etf = "--etf" in sys.argv
    selector = _selector()
    if etf:
        names = ["SPY", "QQQ", "IWM"]
    else:
        names = sorted(OptionSnapshot.objects.values_list("ticker", flat=True).distinct())
        if limit:
            names = names[:limit]
    candles = load_candles(names + ["SPY"])
    _spy_df = candles.get("SPY")
    spy = _spy_df["Close"] if _spy_df is not None and not _spy_df.empty else None
    fmap = fundamentals()
    pb_p, mcap_p = pit_panels(names, candles)
    first_entry = {}                                 # per combo: ticker -> first leg entry (cap is read as of then)

    def cap_of(tk):
        if tk not in mcap_p.columns or tk not in first_entry:
            return "cap?"
        m = mcap_p[tk][mcap_p.index < first_entry[tk]].dropna()   # last month-end strictly before the first entry
        return cap_bucket(float(m.iloc[-1])) if len(m) else "cap?"
    sector_of = lambda tk: fmap.get(tk, "sector?")

    # --- pick selection (intent #1 / value gate). membership = per-ticker allowed 'YYYY-MM' months ---
    membership = None
    if selector == "value":
        from collections import defaultdict
        pm = defaultdict(set)
        for d, row in pb_p.iterrows():               # formation at each month-end: cheap half by PIT P/B,
            pbs = row[row > 0].dropna()              # sell in the FOLLOWING month only (flagship convention)
            if len(pbs):
                nd = (d + pd.offsets.MonthEnd(1)).strftime("%Y-%m")
                for tk in pbs.index[pbs <= pbs.median()]:
                    pm[tk].add(nd)
        membership = pm
        names = [tk for tk in names if tk in pm]
        print(f"selector=value: point-in-time monthly cheap half by P/B -> {len(names)} names ever picked", flush=True)
    elif selector == "flagship":
        H = json.load(open("/app/.data/studies/flagship_history.json"))
        from collections import defaultdict
        pm = defaultdict(set)
        for mo in H.get("months", []):
            # formation-labelled: picked at the `date` month-end, held to `ndate` -> sell in the holding month only
            nd = mo.get("ndate") or (pd.Timestamp(mo["date"]) + pd.offsets.MonthEnd(1)).date() if mo.get("date") else ""
            d = str(nd)[:7]
            for p in (mo.get("picks") or []):
                if p.get("ticker") and d:
                    pm[p["ticker"]].add(d)
        membership = pm
        names = [tk for tk in names if tk in pm]        # only names the flagship ever picked (+ cached)
        print(f"selector=flagship: {len(names)} optionable+cached value picks", flush=True)

    results = []
    combos = list(itertools.product(DELTAS, DTES, FRICTIONS, EXIT_MODES, ALLOCS, REGIMES))
    print(f"names={len(names)} combos={len(combos)}", flush=True)

    def _port(ret_mat, alloc):                       # combine per-name daily returns into one curve
        if alloc == "ew":
            pr = ret_mat.mean(axis=1)
        else:                                        # concentrated = weight by realized vol
            # trailing vol known at the prior close (not the full-sample std = look-ahead); weights only
            # over names live that day (an inactive name is not a 0-return holding)
            w = ret_mat.rolling(63, min_periods=20).std().shift(1).replace(0, np.nan)
            w = w.where(ret_mat.notna())
            pr = (ret_mat * w).sum(axis=1, min_count=1) / w.sum(axis=1).replace(0, np.nan)
        return (1 + pr.fillna(0)).cumprod()

    for (delta, dte, fric, exit_mode, alloc, regime) in combos:
        per_name_eq = {}; per_name_hold = {}; vs_bh = []; assign_events = {}
        for tk in names:
            sdf = candles.get(tk)
            if sdf is None or sdf.empty:
                continue
            close = sdf["Close"]
            legs, n_assign = build_legs(tk, close, delta, dte, exit_mode, regime,
                                        membership.get(tk) if membership else None)
            if not legs:
                continue
            # bound to the wheel's ACTIVE window [first entry, last expiry] so benchmarks are
            # measured over the same span (else a partial cache compares a short wheel to a long hold)
            lo = pd.Timestamp(min(L["entry_date"] for L in legs))
            first_entry[tk] = lo
            hi = pd.Timestamp(max(L["expiry"] for L in legs))
            dc = close[(close.index >= lo) & (close.index <= hi)]
            eq = W.simulate_wheel(legs, dc, fric, exit_mode)
            if eq.empty:
                continue
            per_name_eq[tk] = eq
            per_name_hold[tk] = W.buy_hold(dc)
            assign_events[tk] = n_assign
            vs_bh.append(W.perf(eq)["total_ret"] - W.perf(W.buy_hold(dc))["total_ret"])  # Benchmark A (per name)
        if not per_name_eq:
            continue
        # Benchmark B: wheel portfolio equity (EW or vol-weighted/concentrated)
        port_eq = _port(pd.DataFrame({t: e.pct_change() for t, e in per_name_eq.items()}), alloc)
        pm = W.perf(port_eq)
        # Beta-stripped: buy-and-hold PORTFOLIO of the SAME names, same alloc & windows
        hold_port = _port(pd.DataFrame({t: h.pct_change() for t, h in per_name_hold.items()}), alloc)
        hold_tr = W.perf(hold_port)["total_ret"]
        spy_tr = None
        if spy is not None and len(port_eq):
            spy_win = spy[(spy.index >= port_eq.index[0]) & (spy.index <= port_eq.index[-1])]
            spy_tr = W.perf(W.buy_hold(spy_win))["total_ret"]
        results.append(dict(
            delta=delta, dte=dte, friction=fric, exit_mode=exit_mode, alloc=alloc, regime=regime,
            n_names=len(per_name_eq),
            bench_A_median_vs_hold=float(np.median(vs_bh)),
            bench_A_pct_beat_hold=float(np.mean(np.array(vs_bh) > 0)),
            vs_hold_portfolio=float(pm["total_ret"] - hold_tr),   # beta-stripped: wheel vs hold same names
            assignment_rate=float(np.mean([a > 0 for a in assign_events.values()])),
            port_total_ret=pm["total_ret"], port_cagr=pm["cagr"],
            port_sharpe=pm["sharpe"], port_maxdd=pm["maxdd"],
            vs_spy=(pm["total_ret"] - spy_tr) if spy_tr is not None else None,
            by_cap=_seg_perf(per_name_eq, cap_of),
            by_sector=_seg_perf(per_name_eq, sector_of)))
        r = results[-1]
        print(f"  d{delta} dte{dte} fr{fric} {exit_mode:11} {alloc:12} {regime:8}: "
              f"port {r['port_total_ret']*100:+7.1f}% Sh{r['port_sharpe']:5.2f} "
              f"vsHOLD {r['vs_hold_portfolio']*100:+6.1f}% assign {r['assignment_rate']*100:3.0f}% "
              f"vsSPY {(r['vs_spy']*100 if r['vs_spy'] is not None else float('nan')):+7.1f}%", flush=True)
    payload = dict(computed_at=timezone.now().isoformat(), universe=("etf" if etf else "stocks"),
                   selector=selector,
                   n_names=len(names), window=[WINDOW[0].isoformat(), WINDOW[1].isoformat()],
                   deltas=DELTAS, dtes=DTES, frictions=FRICTIONS, exit_modes=EXIT_MODES, results=results,
                   note="Wheel. Options priced from real OPRA closes; atm_iv only for delta->strike. "
                        "exit_mode: assign=full wheel owns stock; close_exp/close_early=sell before "
                        "assignment (pure short-put, never owns stock); roll_all=blanket roll. "
                        "bench_A_median_vs_hold=per-name wheel vs hold; vs_hold_portfolio=BETA-STRIPPED "
                        "(wheel portfolio vs buy-hold portfolio of SAME names); vs_spy vs SPY.")
    tag = "wheel_scanner_etf" if etf else ("wheel_scanner" if selector == "none" else f"wheel_scanner_{selector}")
    _dst = Path(f"/app/.data/studies/{tag}.json")
    _tmp = _dst.with_name(_dst.name + ".tmp")
    _tmp.write_text(json.dumps(payload, default=str))
    os.replace(_tmp, _dst)
    BacktestResult.objects.update_or_create(kind=tag,
        defaults=dict(computed_at=timezone.now(), payload=json.loads(json.dumps(payload, default=str))))
    print(f"saved BacktestResult[{tag}] ({len(results)} combos)", flush=True)


if __name__ == "__main__":
    lim = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
    run(limit=lim)
