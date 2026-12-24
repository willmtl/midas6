#!/usr/bin/env python3
"""LIVE H4 dip-buy scanner on the daily-C value basket.

Combines the two research wins into one actionable signal:
  1. WHAT to hold -> the live div_2x C basket (rotation_pick_scan.build(): cheapest-P/B value pick in each
     accelerating sector). This is the flagship's current names.
  2. WHEN to add  -> an OVERSOLD H4 (4-hour) dip firing NOW on the pick's own 4h bars (h4_study
     mean-reversion signals + the gap_dn->rsi_x combo). On C names the H4 edge is MEAN-REVERSION.
  3. HOW HARD     -> gated/ranked by point-in-time ANALYST implied-upside (target/price-1). The H4 dip-buy
     is monotone in upside: +0.26%/3b at 0-25% upside rising to +0.90% (50-100%) and +1.07% (>100%)
     — the dip pays hardest on high-upside deep-value C names (h4_c_upside study).

So a row FIRES when a current C name is in an H4 oversold dip AND carries analyst upside; conviction is the
study's own expected 3b return for that signal x upside-bucket. -> BacktestResult[h4_c_live] + JSON.
NOT a backtest — a live scan; directional, gross of fees, monthly-rebalance basket + intraday timing.
Run: MSYS_NO_PATHCONV=1 docker exec rotation-backend-1 python -u /app/h4_c_live_scan.py [--no-refresh]
"""
import os, json, warnings
warnings.filterwarnings("ignore")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django
django.setup()
import numpy as np
import pandas as pd
import ta
import h4_study as H
import intraday_data as ID
from h4_c_upside import load_targets, upside_asof, bucket_upside

# H4 oversold-dip signals that carry the mean-reversion edge on C names (h4-on-signals + h4_c_indicators).
OVERSOLD_SIGS = ["mr_rsi_os", "mr_newlow60", "mr_ndown", "mr_gap_dn"]
COMBO_SIG = "gap_dn__rsi_x"          # top dip->confirmation combo (h4_c_indicators)
RECENT_BARS = 2                       # "firing now" = triggered within the last N 4h bars (~1 trading day)
HIGH_3B, MED_3B = 0.8, 0.4            # conviction thresholds on the study's expected 3b return (%)
# steep_4x position weight by analyst-upside bucket — the FINAL backtest winner (C value-pick + H4 dip +
# steep_4x conviction + QQQ hedge = +1823%/DD -20.1%/Sharpe 1.80; h4_c_enhance/h4_c_ema). Size by conviction:
# a >100%-upside dip gets 64x a 0-25% dip; NEGATIVE-upside (value-trap) dips get 0 (not traded).
POSITION_WEIGHT = {"<0%": 0, "0-25%": 1, "25-50%": 4, "50-100%": 16, ">100%": 64, "no_target": 1}
HEDGE_PCT = 0.5                       # on a stress day: short QQQ ~50% of the deployed book (h4_c_ema: QQQ>SPY)


def _refresh_4h(ticker, years=1):
    """Force a fresh 1h->4h pull for one name and overwrite its parquet (the small C basket only).
    Falls back to the cached frame if egress/fetch is unavailable."""
    if ID.EOD:
        try:
            raw = ID.fetch_1h(f"{ticker}.US", years)
            if raw is not None and not raw.empty:
                df = ID.resample_ohlc(raw, 4, from_1h=True)
                if len(df) >= ID.MIN_BARS:
                    p = ID.DATA / "4h" / f"{ticker}.parquet"
                    try:
                        if p.exists():   # keep the older (5y) history the studies share; only the fetched window is replaced
                            old = pd.read_parquet(p)
                            df = pd.concat([old[old.index < df.index[0]], df])
                        _tmp = str(p) + ".tmp"
                        df.to_parquet(_tmp)
                        os.replace(_tmp, p)
                    except Exception:
                        pass
                    return df
        except Exception:
            pass
    return ID.get_4h(ticker, years=years, allow_fetch=False)      # cached fallback


def _expected_lookup():
    """{sig: {bucket: {'avg_3b','n_3b','avg_6b','n_6b'}}} from BacktestResult[h4_c_upside] (the study),
    so live conviction is grounded in the backtested per-bucket edge. Empty if the study hasn't run."""
    out = {}
    try:
        from core.models import BacktestResult
        row = BacktestResult.objects.filter(kind="h4_c_upside").first()
        if not row:
            return out
        for sig, d in (row.payload.get("signals") or {}).items():
            bu = d.get("by_upside") or {}
            m = {}
            for bucket, rows in bu.items():
                r3 = next((x for x in rows if x.get("exit") == "3b"), None)
                r6 = next((x for x in rows if x.get("exit") == "6b"), None)
                m[bucket] = {"avg_3b": r3 and r3.get("avg_pct"), "n_3b": r3 and r3.get("trades"),
                             "avg_6b": r6 and r6.get("avg_pct"), "n_6b": r6 and r6.get("trades")}
            out[sig] = m
    except Exception:
        pass
    return out


def _fired(df, sig):
    """(fired_recently, bars_ago) for one signal on the 4h frame. bars_ago=0 is the most recent bar."""
    if sig == COMBO_SIG:
        from h4_c_indicators import combo_entries
        entry = combo_entries(df).get(COMBO_SIG)
    else:
        entry, _mag = H.SIGNALS[sig]["fn"](df)
    if entry is None or len(entry) == 0:
        return False, None
    tail = entry[-RECENT_BARS:]
    if not np.any(tail):
        return False, None
    off = int(np.argmax(tail[::-1]))            # most-recent True within the window
    return True, off


SELLOFF_THR = 1.5      # stress day: SPY 1-day <= -this %  -> HEDGE (short QQQ), do NOT skip the add
STRESS3D_THR = 4.0     # acute slide: SPY trailing 3-day <= -this %  -> HEDGE. Final config hedges through
                       # the stress instead of sitting out (h4_c_ema: on C the hedge ADDS return by catching
                       # the stress-day bounce; a cash gate / cooldown both LOSE — never sit out).


def _spy_stress():
    """(spy_1d_ret, spy_3d_ret) most-recent SPY daily + trailing-3-day % return. (None, None) if unavailable."""
    try:
        from seq_fundamental_study import load_candles
        spy = load_candles(["SPY"]).get("SPY")
        if spy is None or len(spy) < 4:
            return None, None
        c = spy["Close"]
        r1 = round(float(c.iloc[-1] / c.iloc[-2] - 1) * 100, 2)
        r3 = round(float(c.iloc[-1] / c.iloc[-4] - 1) * 100, 2)
        return r1, r3
    except Exception:
        return None, None


def _published_basket():
    """The LOCKED, published C basket = BacktestResult[rotation_picks] (pinned to the last completed month-end
    and freshness-gated by rotation_pick_scan.main). Falls back to re-running the engine only if nothing has
    been published yet. (Calling rotation_pick_scan.build() directly re-ran the flagship UNPINNED -> a partial-
    month preview basket that can differ from the one actually held, with no freshness gate, and it also
    overwrote live_flagship_picks.json.)"""
    try:
        from core.models import BacktestResult
        cur = BacktestResult.objects.filter(kind="rotation_picks").values_list("payload", flat=True).first()
        if cur and cur.get("picks"):
            return cur
    except Exception as e:
        print("h4_c_live: could not read published rotation_picks (falling back to engine run):", e, flush=True)
    import rotation_pick_scan
    return rotation_pick_scan.build()


def _last_market_date():
    """Latest SPY daily bar date (reference session) or None."""
    try:
        from seq_fundamental_study import load_candles
        spy = load_candles(["SPY"]).get("SPY")
        return spy.index[-1].date() if spy is not None and len(spy) else None
    except Exception:
        return None


def build(refresh=True):
    rp = _published_basket()                    # current live C basket (published, month-end-pinned picks)
    # stock picks only: skip ETF proxies and the bond-parking sleeve (ticker == its own ETF, e.g. TLT)
    picks = [p for p in rp.get("picks", []) if p.get("pick") and not p.get("is_etf_proxy")
             and p.get("pick") != p.get("etf")]
    mkt_date = _last_market_date()
    store = load_targets(pit=False)              # live: the latest published target, incl. today's
    exp = _expected_lookup()
    all_sigs = OVERSOLD_SIGS + [COMBO_SIG]
    spy_ret, spy_ret3d = _spy_stress()           # stress -> hedge (short QQQ), NOT skip
    market_stress = ((spy_ret is not None and spy_ret <= -SELLOFF_THR) or
                    (spy_ret3d is not None and spy_ret3d <= -STRESS3D_THR))

    rows, firing = [], 0
    for p in picks:
        t = p["pick"]
        df = _refresh_4h(t) if refresh else ID.get_4h(t, years=1, allow_fetch=False)
        row = {"ticker": t, "sector": p.get("sector"), "pb_ratio": p.get("pb_ratio"),
               "pct_alloc": p.get("pct_alloc"), "selection_basis": p.get("selection_basis"),
               "daily_close": p.get("last_close")}
        if df is None or len(df) < 60:
            row.update({"has_4h": False, "state": "no 4h data"})
            rows.append(row)
            continue
        close = df["Close"]
        last_close = float(close.iloc[-1])
        bar_time = df.index[-1]
        bar_ny_date = (bar_time.tz_convert("America/New_York") if bar_time.tzinfo else bar_time).date()
        if mkt_date is not None and bar_ny_date < mkt_date:
            # cached/failed-refresh 4h frame behind the market: a "dip in the last 2 bars" would be a stale one
            row.update({"has_4h": False, "state": f"stale 4h data (last bar {bar_ny_date}, market {mkt_date})",
                        "bar_time": bar_time.isoformat()})
            rows.append(row)
            continue
        rsi4h = ta.momentum.rsi(close, window=14).iloc[-1]
        rsi4h = round(float(rsi4h), 1) if pd.notna(rsi4h) else None
        upside = upside_asof(store, t, bar_time.date(), last_close)
        bucket = bucket_upside(upside)
        target = None
        rec = store.get(t)
        if rec:
            ds, pts = rec
            import bisect
            i = bisect.bisect_right(ds, bar_time.date()) - 1
            target = pts[i] if i >= 0 else None

        fired_sigs, best_exp = [], None
        for sig in all_sigs:
            ok, ago = _fired(df, sig)
            if not ok:
                continue
            e = (exp.get(sig, {}) or {}).get(bucket, {})
            avg3, n3 = e.get("avg_3b"), e.get("n_3b")
            nm = sig if sig == COMBO_SIG else H.SIGNALS[sig]["name"]
            fired_sigs.append({"key": sig, "name": nm, "bars_ago": ago,
                               "exp_3b": avg3, "exp_n": n3})
            if avg3 is not None and (best_exp is None or avg3 > best_exp):
                best_exp = avg3

        is_firing = bool(fired_sigs)
        if is_firing:
            firing += 1
        conviction = "—"
        hedge_on = bool(is_firing and market_stress)   # stress day: add the dip AND hedge (short QQQ), don't skip
        if is_firing and best_exp is not None:
            conviction = "HIGH" if best_exp >= HIGH_3B else ("MED" if best_exp >= MED_3B else "LOW")
        elif is_firing:
            conviction = "MED" if (upside is not None and upside >= 25) else "LOW"
        row.update({
            "has_4h": True, "last_4h_close": round(last_close, 2), "bar_time": bar_time.isoformat(),
            "rsi_4h": rsi4h, "analyst_target": round(float(target), 2) if target else None,
            "upside_pct": round(upside, 1) if upside is not None else None,
            "upside_bucket": bucket, "fired_signals": fired_sigs, "is_firing": is_firing,
            "expected_3b": best_exp, "conviction": conviction,
            "position_weight": POSITION_WEIGHT.get(bucket, 0),   # steep_4x sizing (final backtest winner)
            "hedge_on": hedge_on,
            "state": ("DIP FIRING — add + hedge QQQ" if hedge_on else
                      ("DIP FIRING — add" if is_firing else "no H4 dip (hold)")),
        })
        rows.append(row)

    # rank: firing first, then by conviction (expected 3b), then by analyst upside
    conv_rank = {"HIGH": 3, "MED": 2, "LOW": 1, "—": 0}
    rows.sort(key=lambda r: (r.get("is_firing", False), conv_rank.get(r.get("conviction"), 0),
                             r.get("expected_3b") if r.get("expected_3b") is not None else -9,
                             r.get("upside_pct") if r.get("upside_pct") is not None else -9),
              reverse=True)

    return {
        "computed_at": pd.Timestamp.now("UTC").isoformat(),
        "n_basket": len(rows), "n_firing": firing,
        "spy_ret_1d": spy_ret, "spy_ret_3d": spy_ret3d, "market_stress": market_stress,
        "hedge_index": "QQQ", "hedge_pct": HEDGE_PCT,
        "rows": rows,
        "params": {"oversold_signals": OVERSOLD_SIGS, "combo": COMBO_SIG, "recent_bars": RECENT_BARS,
                   "conviction": f"study expected 3b return: HIGH>= {HIGH_3B}% / MED>= {MED_3B}%",
                   "sizing": "steep_4x by analyst-upside bucket (0/1/4/16/64) — final backtest winner",
                   "hedge": f"on a stress day (SPY <= -{SELLOFF_THR}%/1d or -{STRESS3D_THR}%/3d), short QQQ ~{int(HEDGE_PCT*100)}% of the deployed book — add the dip, don't sit out",
                   "rule": ("live C basket (rotation_pick_scan div_2x) -> for each name, an H4 oversold dip "
                            "firing within the last %d 4h bars, ranked by the h4_c_upside study's expected 3b "
                            "return for that signal x analyst-upside bucket." % RECENT_BARS)},
        "note": ("Live scan (not a backtest). FINAL config: C div_2x picks -> H4 oversold dip -> steep_4x "
                 "conviction sizing by analyst upside -> QQQ stress-hedge (backtest +1823%/DD -20.1%/Sharpe "
                 "1.80). On a stress day you ADD the dip and short QQQ ~50% of the book (the hedge catches the "
                 "bounce — sitting out loses). Directional, gross of fees; cached-4h fallback if no egress."),
    }


def main():
    import argparse
    from pathlib import Path
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-refresh", action="store_true", help="use cached 4h parquet, skip live fetch")
    args = ap.parse_args()
    payload = build(refresh=not args.no_refresh)
    out = Path(__file__).resolve().parent / ".data" / "studies" / "h4_c_live.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    _tmp = out.with_name(out.name + ".tmp")
    _tmp.write_text(json.dumps(payload, indent=2, default=str))
    os.replace(_tmp, out)
    try:
        from core.models import BacktestResult
        from django.utils import timezone
        BacktestResult.objects.update_or_create(
            kind="h4_c_live",
            defaults={"payload": json.loads(json.dumps(payload, default=str)), "computed_at": timezone.now()})
        print("Saved BacktestResult[h4_c_live]", flush=True)
    except Exception as e:
        print("DB save failed:", e, flush=True)
    hedge = (f"  ⚠ STRESS (SPY {payload['spy_ret_1d']}%/1d, {payload['spy_ret_3d']}%/3d) -> HEDGE: short QQQ ~{int(payload['hedge_pct']*100)}% of book"
             if payload.get("market_stress") else "")
    print(f"\n=== H4 DIP-BUY (live C basket) — {payload['n_firing']}/{payload['n_basket']} firing ==={hedge}", flush=True)
    for r in payload["rows"]:
        if not r.get("has_4h"):
            print(f"  {r['ticker']:8} {r['sector']:22} — {r['state']}", flush=True)
            continue
        up = f"{r['upside_pct']:>+6.1f}%" if r.get("upside_pct") is not None else "   n/a"
        sigs = ",".join(s["key"] for s in r.get("fired_signals", [])) or "-"
        exp = f"{r['expected_3b']:+.2f}%" if r.get("expected_3b") is not None else " n/a "
        print(f"  {r['ticker']:8} {r['sector']:20} RSI4h {str(r['rsi_4h']):>5}  upside {up} [{r['upside_bucket']:>8}]  "
              f"{r['conviction']:>4} exp3b {exp}  {r['state']:20} {sigs}", flush=True)


if __name__ == "__main__":
    main()
