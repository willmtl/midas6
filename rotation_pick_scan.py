#!/usr/bin/env python3
"""LIVE rotation-pick scanner — the ONLY sector-rotation strategy with real alpha, as a live signal.

The backtest verdict: rotating sector ETFs LOSES to SPY. The edge is using the rotation as a SECTOR-SELECTION
FILTER feeding a VALUE small-cap stock-pick: rank the sector ETFs by momentum ACCELERATION, take the top-10
inflecting sectors, and in each buy the cheapest DRIFT-P/B small-cap value name (with a tl_support entry),
div_4x conviction-weighted.

SINGLE SOURCE OF TRUTH (2026-08-19): this scanner no longer re-implements the selection. It DRIVES the
validated flagship engine (survivorship_smallcap_study.py) in LIVE_PICK mode and reshapes its output for the
dashboard. That engine IS the 112,950%/Sharpe 1.93/DD-23.4% honest backtest (2016-2026, survivorship-de-biased,
USD incl. FX, point-in-time), so the live picks match the backtest BY CONSTRUCTION — no dual implementation to
drift out of sync (an earlier hand-ported copy silently diverged: top-7 vs top-10, raw-P/B + analyst blend vs
drift-P/B + tl_support). The engine also runs a built-in RECONCILE (live picks == non-live backtest on the last
common month); we surface `reconciled` in the payload.

Flagship rules (all inside the engine): rank ~93 sector ETFs by 6mo-momentum ACCELERATION -> top-10; in each,
from the US+CA GICS pool, gate on positive book / $5M/day dollar-volume / value-trap filter / <$2B small-cap
preference; value metric = stale-book-DRIFT P/B (book nowcast: accrue TTM earnings since last filing);
among the 5 cheapest, tl_support entry (rising 9mo trendline, dipped below it); weight = div_4x if the name
shows A/D divergence (accumulation into weakness), renormalized; skip a sleeve with no qualifying US/CA name.

-> BacktestResult[rotation_picks] + JSON. Directional / no fees; monthly-rebalance basket, not intraday.
Run: docker exec rotation-backend-1 python -u /app/rotation_pick_scan.py
"""
import os, sys, json, subprocess, warnings
warnings.filterwarnings("ignore")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django
django.setup()
import pandas as pd
from pathlib import Path
import sector_holdings
from seq_fundamental_study import load_candles

HERE = Path(__file__).resolve().parent
ENGINE = str(HERE / "survivorship_smallcap_study.py")
LIVE_JSON = HERE / ".data" / "studies" / "live_flagship_picks.json"
LOOKBACK_D = 126          # ~6 trading months, for the sector's own 6mo-momentum display column
OUT = None


def _dvol(dfp):
    """20-day average dollar volume ($). None if no volume/data."""
    if dfp is None or "Volume" not in dfp or len(dfp) < 5:
        return None
    dv = (dfp["Close"] * dfp["Volume"]).tail(20).mean()
    return float(dv) if pd.notna(dv) else None


def _stock_accel(dfp):
    """Per-stock momentum ACCELERATION (3mo-now minus 3mo-3ago), display only. We FADE this at the stock
    level — the value pick reverts hardest on deeper weakness (lower/negative is the better quadrant)."""
    if dfp is None or len(dfp) < LOOKBACK_D + 1:
        return None
    c = dfp["Close"]
    m3n = c.iloc[-1] / c.iloc[-1 - LOOKBACK_D // 2] - 1
    m3p = c.iloc[-1 - LOOKBACK_D // 2] / c.iloc[-1 - LOOKBACK_D] - 1
    return round(float((m3n - m3p) * 100), 1)


def _mom6(dfp):
    """Sector ETF's own 6mo momentum % (display column; the ranking signal is acceleration, from the engine)."""
    if dfp is None or len(dfp) < LOOKBACK_D + 1:
        return None
    c = dfp["Close"]
    return round(float((c.iloc[-1] / c.iloc[-1 - LOOKBACK_D] - 1) * 100), 1)


def _alt_signals(tickers):
    """Insider / Congress BUYING confirmation flags per ticker (informational overlay, NOT a selection driver:
    a cheap value pick that ALSO has insiders or a legislator buying is higher-conviction, 56-62% win)."""
    from core.models import InsiderBuy, CongressTrade
    from django.db.models import Sum, Count
    from datetime import datetime, timedelta
    from zoneinfo import ZoneInfo
    out = {t: {"insider_buying": False, "congress_buying": False} for t in tickers}
    if not tickers:
        return out
    today = datetime.now(ZoneInfo("America/New_York")).date()   # NY date (container clock is UTC)
    ins_cut = today - timedelta(days=90)
    cong_cut = today - timedelta(days=180)
    for r in (InsiderBuy.objects.filter(ticker__in=tickers, filed_date__gte=ins_cut)
              .values("ticker").annotate(b=Sum("buy_value"), s=Sum("sell_value"))):
        if (r["b"] or 0) > (r["s"] or 0):
            out[r["ticker"]]["insider_buying"] = True
    for r in (CongressTrade.objects.filter(ticker__in=tickers, transaction_type="buy", report_date__gte=cong_cut)
              .values("ticker").annotate(n=Count("id"))):
        if r["n"] > 0:
            out[r["ticker"]]["congress_buying"] = True
    return out


def _run_engine_live():
    """Drive the validated flagship engine in LIVE_PICK mode (single source of truth). It writes
    live_flagship_picks.json with the current-month picks + the full sector trace + a reconcile flag."""
    env = dict(os.environ, LIVE_PICK="1")
    print("running flagship engine (LIVE_PICK) — single source of truth, this takes a few minutes...", flush=True)
    r = subprocess.run([sys.executable, "-u", ENGINE], env=env)   # inherit stdout: engine progress streams live
    if r.returncode != 0:
        raise RuntimeError(f"flagship engine LIVE_PICK failed (rc={r.returncode}); see output above")
    if not LIVE_JSON.exists():
        raise RuntimeError(f"engine did not write {LIVE_JSON}")
    return json.loads(LIVE_JSON.read_text())


def build():
    live = _run_engine_live()
    date = live.get("date")
    reconciled = live.get("reconciled")
    recon_month = live.get("reconcile_month")
    tps = live.get("top_sectors", [])                     # the top-10 ranked sleeves this month (accel + etf)
    accel_by_etf = {s["etf"]: s.get("accel") for s in tps}
    rank_by_etf = {s["etf"]: i for i, s in enumerate(tps)}   # 0-based accel rank (for top-5 conviction flag)
    raw_picks = [p for p in live.get("picks", []) if p.get("ticker")]
    print(f"flagship LIVE picks for {date}: {len(raw_picks)} names "
          f"(reconcile vs backtest on {recon_month}: {'OK ✓' if reconciled else 'DIFFERS ✗'})", flush=True)

    tickers = [p["ticker"] for p in raw_picks]
    etfs = [p["etf"] for p in raw_picks if p.get("etf")]
    px = load_candles(sorted({*tickers, *etfs}))
    alt = _alt_signals(tickers)
    from profitability_guard import guard_flags
    gflags = guard_flags(tickers) if tickers else {}

    picks = []
    for rank, p in enumerate(raw_picks, 1):
        t = p["ticker"]; etf = p.get("etf") or ""
        dfp = px.get(t); dv = _dvol(dfp); g = gflags.get(t, {})
        pb = p.get("pb")                                   # DRIFT-P/B (book nowcast) — the flagship value metric
        # Display conviction 0-5 (derived from the flagship's OWN fields — NOT a selection input, just a UI badge):
        flags = []
        if pb is not None and pb < 1:                flags.append("deep value (drift-P/B<1)")
        if (p.get("ni") or 0) > 0:                   flags.append("profitable (TTM NI>0)")
        if p.get("de") is not None and p["de"] < 0.5: flags.append("low debt (D/E<0.5)")
        if p.get("conviction"):                      flags.append("A/D accumulation (4x weight)")
        if rank_by_etf.get(etf, 99) < 5:             flags.append("top-5 sector")
        picks.append({
            "rank": rank, "sector": p.get("sector"), "etf": etf,
            "momentum_6m": _mom6(px.get(etf)), "acceleration": accel_by_etf.get(etf),
            "pick": t, "company": p.get("company"), "is_etf_proxy": False,
            "pb_ratio": (round(pb, 2) if pb is not None else None),
            "selection_basis": "drift_pb_tl_support",       # top-5 cheapest drift-P/B -> tl_support entry
            "guard_status": g.get("status"), "margin_pct": g.get("margin"),
            "debt_to_equity": (round(p["de"], 2) if p.get("de") is not None else g.get("debt_to_equity")),
            "net_income": p.get("ni"), "improving": g.get("improving"),
            "last_close": round(float(dfp["Close"].iloc[-1]), 2) if dfp is not None and len(dfp) else None,
            "dollar_vol_m": round(dv / 1e6, 1) if dv else None,
            "stock_acceleration": _stock_accel(dfp),
            "accumulating": bool(p.get("conviction")),      # A/D divergence -> div_4x conviction weight
            "market_cap": p.get("mktcap_usd"),              # USD (engine already FX-converted)
            "pe_ratio": p.get("pe"), "forward_pe": None,
            "profit_margin": None, "revenue_growth": p.get("rev_g"),
            "conviction": len(flags), "conviction_flags": flags,
            "insider_buying": alt.get(t, {}).get("insider_buying", False),
            "congress_buying": alt.get(t, {}).get("congress_buying", False),
            "_weight": p.get("weight") or 0.0,              # engine's div_4x weight (renormalized below)
            "pick_sectors": sector_holdings.get_sectors_for_ticker(t),
        })

    # Alloc % = the engine's div_4x conviction weight (A/D-divergence names already carry 4x), renormalized to
    # the engine's EXPOSURE: the flagship half-sizes the book when SPY < 50d but >= 200d at formation
    # (spy200="pullback" -> exposure 0.5), so the deployable weights then sum to 50% with 50% cash — exactly what
    # the backtest holds. (Previously always summed to 100%, i.e. 2x the backtested size in pullback months.)
    try:
        exposure = float(live.get("exposure", 1.0))
    except (TypeError, ValueError):
        exposure = 1.0
    if not (0.0 <= exposure <= 1.0):
        exposure = 1.0
    tot_w = sum(p["_weight"] for p in picks) or 1.0
    for p in picks:
        p["pct_alloc"] = round(p.pop("_weight") / tot_w * 100 * exposure, 1)
    n_accum = sum(1 for p in picks if p["accumulating"])

    picked_etfs = {p["etf"] for p in picks}
    skipped = [{"rank": rank_by_etf.get(s["etf"], 99) + 1, "sector": s.get("sector"), "etf": s["etf"],
                "acceleration": s.get("accel")}
               for s in tps if s["etf"] not in picked_etfs]
    deactivated_now = live.get("deactivated", []) or []
    if skipped:
        print(f"skipped {len(skipped)} sleeve(s) with no qualifying US/CA value stock: "
              f"{[s['etf'] for s in skipped]}", flush=True)

    payload = {
        "computed_at": pd.Timestamp.now("UTC").isoformat(),
        "as_of_month": date,
        "reconciled": reconciled, "reconcile_month": recon_month,
        "n_accumulating": n_accum,
        "exposure": exposure,                              # engine book size (0.5 = SPY-pullback half size)
        "cash_pct": round((1.0 - exposure) * 100, 1),
        "params": {
            "lookback_days": LOOKBACK_D, "top_n_sectors": 10, "flagship": "usca_small drift+div4x+tl_support",
            "universe": ("US+Canada GICS pool per top core-sector ETF (survivorship-de-biased incl. delisted, "
                         "USD incl. FX, point-in-time) — the exact engine universe, not a live re-derivation"),
            "sector_signal": "momentum ACCELERATION (3mo-now minus 3mo-3ago) — catches the inflection, not the 6mo run",
            "size_tilt": "prefer cheapest names <$2B USD (small-cap size premium is the biggest lever); $5M/day dvol floor",
            "conviction_weighting": ("div_4x: equal-weight basket, but A/D-divergence names (ADL rising ~3mo while "
                                     "price fell ~3mo = accumulation into weakness) get 4x weight, renormalized; "
                                     "pct_alloc per pick is the deployable weight."),
            "value_metric": ("stale-book-DRIFT P/B: market cap ÷ book NOWCAST (accrue TTM earnings since the last "
                             "filing so the multiple reflects today's price vs an up-to-date book, not a 4-month-"
                             "stale one). Among the 5 cheapest, tl_support entry: the name in a rising 9-month "
                             "trendline that has dipped below it."),
            "rule": ("rank sectors by momentum ACCELERATION -> top-10 -> within each, from the US+CA GICS pool, "
                     "candidates pass positive-book + value-trap filter + $5M/day dvol; size-tilt to <$2B; value "
                     "pick = cheapest DRIFT-P/B among the 5, tl_support entry; A/D-divergence names get 4x weight; "
                     "if a sleeve has NO qualifying US/CA value stock (pure commodity/bond/foreign) SKIP it and "
                     "renormalize the rest (proxy-holding is strongly negative)."),
            "backtest": ("usca_small flagship (div4x + stale-book drift + tl_support): +112,950% total / Sharpe 1.93 "
                         "/ DD -23.4% / honest 2016-2026 (survivorship-de-biased incl. delisted, USD incl. FX, "
                         "point-in-time; survivorship_smallcap_study.py). Live picks are produced by that SAME "
                         "engine (LIVE_PICK) — they match the backtest by construction."),
        },
        "picks": picks,
        "n_sectors_skipped": len(skipped),
        "skipped_sectors": skipped,
        "deactivated_sectors": deactivated_now,
        "note": (("⚠️ live/backtest reconcile MISMATCH on " + str(recon_month) + " — investigate before trusting. ")
                 if reconciled is False else "")
                 + ("Value picks are the alpha; sleeves with no qualifying US/CA value stock are SKIPPED, not held "
                    "via ETF. Weights are the engine's div_4x conviction weights, renormalized. Picks come from the "
                    "validated flagship engine (LIVE_PICK) so they match the honest backtest by construction. "
                    "Monthly-rebalance; directional, no fees."),
    }
    return payload


def _freshness_gate(min_cov=0.90):
    """GUARD (2026-09): refuse to publish a basket when the candle feed is behind the market or grossly
    incomplete — the exact failure that produced a bogus September basket (feed frozen at 08-28 while the
    market was at 08-31, so the engine ranked candidates on stale prices). Raises SystemExit (non-zero)
    rather than clobber the last good BacktestResult[rotation_picks]. Set ROTATION_SKIP_GATE=1 to override."""
    import os as _os, datetime as _dt
    if _os.environ.get("ROTATION_SKIP_GATE"):
        print("freshness gate: SKIPPED (ROTATION_SKIP_GATE set)", flush=True); return
    from core.models import Candle
    from django.db.models import Max
    frontier = Candle.objects.filter(interval="1d").aggregate(m=Max("date"))["m"]
    if frontier is None:
        raise SystemExit("FRESHNESS GATE: no candles at all — refusing to publish.")
    # The bar the pool must have reached = EODHD's true last COMPLETED trading day (SPY, external truth).
    # (Not our own max date — a handful of intraday-partial bars can push that a day ahead of the market.)
    target = None
    try:
        from api.tasks import _eodhd_eod
        spy = _eodhd_eod("SPY.US", (_dt.date.today() - _dt.timedelta(days=12)).isoformat())
        target = _dt.date.fromisoformat(spy[-1]["date"]) if spy else None
    except Exception as e:
        print("freshness gate: could not fetch true LTD; falling back to DB frontier:", e, flush=True)
    if target is None:
        target = frontier
    # US/CA candidate coverage at/after the target trading day (chronically-dead names tolerated by the ratio)
    try:
        from seq_fundamental_study import build_universe
        cand = [t for t in build_universe() if ("." not in t) or t.rsplit(".", 1)[-1] in ("TO", "V")]
        agg = Candle.objects.filter(interval="1d", ticker__in=cand).values("ticker").annotate(mx=Max("date"))
        cur = sum(1 for r in agg if r["mx"] and r["mx"] >= target)
        cov = cur / max(len(cand), 1)
        print(f"freshness gate: target(true LTD)={target}, db_frontier={frontier}, "
              f"US/CA coverage {cur}/{len(cand)} = {cov:.1%}", flush=True)
        if cov < min_cov:
            raise SystemExit(f"FRESHNESS GATE FAILED: only {cov:.1%} of US/CA candidates reached the market's "
                             f"last trading day {target} (<{min_cov:.0%}) — feed stale/half-updated. Run the EODHD "
                             f"updater before publishing; NOT overwriting the last good basket.")
    except SystemExit:
        raise
    except Exception as e:
        print("freshness gate: completeness check skipped (infra):", e, flush=True)
    print("freshness gate: PASS", flush=True)


def _pin_gate():
    """PIN (2026-09): the flagship REBALANCES MONTHLY at month-end. The live basket must be the pick from the
    last COMPLETED month-end and stay LOCKED for the rest of the month — otherwise the nightly scan overwrites
    it with an in-progress (partial-month) ranking that keeps churning as new daily bars land (the exact thing
    that made the September basket look unstable). Two guarantees:
      1. Pin the engine to the last completed month-end via AS_OF -> the pick is DETERMINISTIC all month
         (ranks on the finalized month, never on the partial current month).
      2. Publish a rebalance ONCE per period: if the already-published basket is for this same month, don't
         re-run at all (LOCK it, immune to any mid-month data drift); only recompute when a NEW month-end has
         both passed AND landed in the feed.
    Returns the pinned month-end (also exported as AS_OF), or raises SystemExit(0) to keep the last-good basket.
    Override with ROTATION_SKIP_PIN=1 to publish the live partial-month preview instead."""
    import os as _os, datetime as _dt
    from zoneinfo import ZoneInfo
    today = _dt.datetime.now(ZoneInfo("America/New_York")).date()   # NY session date, not the UTC container date
    this_me = (_dt.date(today.year, 12, 31) if today.month == 12
               else _dt.date(today.year, today.month + 1, 1) - _dt.timedelta(days=1))
    last_me = this_me if today >= this_me else (today.replace(day=1) - _dt.timedelta(days=1))
    if _os.environ.get("ROTATION_SKIP_PIN"):
        print(f"pin gate: SKIPPED (ROTATION_SKIP_PIN) — publishing live partial-month preview, "
              f"NOT pinned to {last_me}", flush=True)
        return None
    # Already locked for this rebalance period? -> do not re-run, do not overwrite.
    try:
        from core.models import BacktestResult
        cur = BacktestResult.objects.filter(kind="rotation_picks").values_list("payload", flat=True).first()
        aom = (cur or {}).get("as_of_month")
        if aom:
            d = _dt.date.fromisoformat(str(aom)[:10])
            if (d.year, d.month) == (last_me.year, last_me.month):
                print(f"pin gate: basket for {last_me:%Y-%m} already LOCKED (as_of {d}) — not re-running "
                      f"mid-month; last-good basket preserved.", flush=True)
                raise SystemExit(0)
    except SystemExit:
        raise
    except Exception as e:
        print("pin gate: could not read existing basket (will proceed):", e, flush=True)
    # New rebalance period — but only publish once the month-end bar has actually landed in the feed, so we
    # rebalance on the FINAL month-end close, not a half-posted one.
    try:
        from api.tasks import _eodhd_eod
        spy = _eodhd_eod("SPY.US", (today - _dt.timedelta(days=12)).isoformat())
        ltd = _dt.date.fromisoformat(spy[-1]["date"]) if spy else None
        # the month's last SESSION, not its calendar last day: a month ending Sat/Sun never gets a bar dated
        # last_me, so comparing against the calendar date held the rebalance back an extra session
        last_sess = last_me - _dt.timedelta(days=max(0, last_me.weekday() - 4))
        if ltd and ltd < last_sess:
            print(f"pin gate: rebalance to {last_me} PENDING — month-end bar not in feed yet "
                  f"(market LTD={ltd}); keeping last-good basket until it posts.", flush=True)
            raise SystemExit(0)
    except SystemExit:
        raise
    except Exception as e:
        print("pin gate: LTD check skipped (infra):", e, flush=True)
    _os.environ["AS_OF"] = last_me.isoformat()
    print(f"pin gate: NEW rebalance -> pinning engine to month-end {last_me} (AS_OF={last_me.isoformat()})",
          flush=True)
    return last_me


def main():
    global OUT
    OUT = HERE / ".data" / "studies" / "rotation_picks.json"
    _pin_gate()          # lock the basket to the last completed month-end (monthly rebalance); may exit 0
    _freshness_gate()
    payload = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    _tmp = OUT.with_name(OUT.name + ".tmp")
    _tmp.write_text(json.dumps(payload, indent=2, default=str))
    os.replace(_tmp, OUT)
    try:
        from core.models import BacktestResult
        from django.utils import timezone
        BacktestResult.objects.update_or_create(
            kind="rotation_picks",
            defaults={"payload": json.loads(json.dumps(payload, default=str)),
                      "computed_at": timezone.now()})
        print("Saved BacktestResult[rotation_picks]", flush=True)
    except Exception as e:
        print("DB save failed:", e, flush=True)
    rec = payload.get("reconciled")
    print(f"\n=== ROTATION PICKS {payload.get('as_of_month')} (drift-P/B + tl_support + div_4x; SAME engine as "
          f"backtest) — {payload['n_accumulating']} accumulating | reconcile "
          f"{'OK ✓' if rec else ('MISMATCH ✗' if rec is False else '?')} ===", flush=True)
    for p in payload["picks"]:
        pb = f"{p['pb_ratio']:>5}" if p.get("pb_ratio") is not None else "  n/a"
        acc = "  🔵 ACCUMULATING (4x)" if p.get("accumulating") else ""
        _sec = (p.get("sector") or "?")[:22]
        _ac = f"{p['acceleration']:>+6.1f}" if p.get("acceleration") is not None else "   n/a"
        print(f"  #{p['rank']:>2} {_sec:22} accel {_ac}  ->  "
              f"{p['pick']:8} driftP/B {pb}  ${p.get('last_close')}  alloc {p.get('pct_alloc')}%{acc}", flush=True)


if __name__ == "__main__":
    main()
