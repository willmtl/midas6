#!/usr/bin/env python3
"""BLUE-CHIP DIP PREMIUM-SELLING study (v1, single-put event test). Thesis: after a quality large-cap
drops hard, IV spikes and the name tends to bounce ([[vol-shock-study]], [[shortterm-gapdown-overnight]]);
selling a cash-secured put INTO the drop harvests the fat premium (+ the bounce), and if assigned you
own a blue chip at a discount. This measures ONE put per trigger, held to expiry, priced from REAL
Polygon OPRA closes, vs just buying the stock at the dip (the capital alternative).

At a single expiry the three structures (CSP-only / assign-and-hold / wheel) are economically IDENTICAL
— they diverge only AFTER this expiry (that's the v2 multi-cycle study). So v1 is the decisive core test.

Universe: mega+large cap (>=$10B) AND profitable, optionable (in OptionSnapshot).
Triggers (entry at the trigger day's CLOSE, OPRA era 2022-10+): 1-day drop <=-5%, tagged with
  thr5 / thr10 (<=-10%) / twoday (2-day <=-8%) / oversold (RSI10<30 on the drop). Modes are tags on
  the same fetched event, so no extra fetches.
Resumable: appends one JSON line per (ticker,trigger,dte,delta) to .data/studies/wheel_shock.jsonl.
Run:  MSYS_NO_PATHCONV=1 docker exec rotation-backend-1 python -u /app/wheel_shock.py [--limit N]
      MSYS_NO_PATHCONV=1 docker exec rotation-backend-1 python -u /app/wheel_shock.py --summarize
"""
import os, sys, json, datetime as dt
sys.path.insert(0, "/app")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import numpy as np, pandas as pd
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import wheel_lib as W
import price_basis
from api.tasks import _polygon_get, _polygon_paginate
from seq_fundamental_study import load_candles
from core.models import OptionSnapshot, Fundamental

OUT = Path("/app/.data/studies/wheel_shock.jsonl")
OPT_START = dt.date(2022, 10, 1)          # OPRA aggs 403 before ~2022-10
DROP_1D = -0.05                           # fetch trigger: single-day close-to-close <= -5%
DROP_2D = -0.08                           # or 2-day cumulative <= -8%
DTES = (7, 30, 45)                        # add 7d weeklies — best tenor for fading an IV spike
DELTAS = (0.16, 0.30)
HORIZONS = (90, 180)                       # v2: hold-structure horizons (calendar days from the dip)
R = 0.04
MAX_TRIG_PER_NAME = 40                    # cap (most-recent) to bound the fetch


def blue_chips():
    optuniv = set(OptionSnapshot.objects.values_list("ticker", flat=True).distinct())
    bc = []
    for tk in (Fundamental.objects.filter(market_cap__gte=10e9, profit_margin__gt=0)
               .values_list("ticker", flat=True).distinct()):
        if tk in optuniv:
            bc.append(tk)
    return sorted(set(bc))


def rsi(close, n=10):
    d = close.diff(); up = d.clip(lower=0); dn = -d.clip(upper=0)
    ru = up.ewm(alpha=1 / n, adjust=False).mean(); rd = dn.ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + ru / rd.replace(0, np.nan))


def iv_asof_map():
    m = {}
    for tk, d, iv in OptionSnapshot.objects.filter(atm_iv__isnull=False).values_list("ticker", "date", "atm_iv"):
        m.setdefault(tk, []).append((d, iv / 100.0))
    for tk in m:
        m[tk].sort()
    return m


def triggers_for(tk, close):
    """List of trigger dicts (entry at trigger day close), OPRA era, tagged with modes/thresholds."""
    r1 = close.pct_change()
    r2 = close.pct_change(2)
    rs = rsi(close, 10)
    out = []
    for i in range(2, len(close)):
        d = close.index[i].date()
        if d < OPT_START:
            continue
        a = float(r1.iloc[i]); b = float(r2.iloc[i])
        if not (a <= DROP_1D or b <= DROP_2D):
            continue
        out.append(dict(date=d.isoformat(), ret1d=round(a, 4), ret2d=round(b, 4),
                        spot=round(float(close.iloc[i]), 4), rsi=round(float(rs.iloc[i]), 1),
                        thr5=a <= -0.05, thr10=a <= -0.10, twoday=(b <= DROP_2D and a > -0.05),
                        oversold=(a <= -0.05 and float(rs.iloc[i]) < 30)))
    return out[-MAX_TRIG_PER_NAME:]


def split_f(splits, tk, day):
    """Candle closes are split-adjusted: product of the splits AFTER `day` puts them back on that day's as-traded basis
    (the basis of the option strikes listed then)."""
    f = 1.0
    for d, r in (splits.get(tk) or {}).items():
        if pd.Timestamp(d).date() > day:
            f *= r
    return f


def bar_close(opt_ticker, day):
    d = _polygon_get(f"/v2/aggs/ticker/{opt_ticker}/range/1/day/{day}/{day}", adjusted="true")
    if d and d.get("results"):
        return float(d["results"][0]["c"])
    return None


def fetch_trigger(tk, trig, sig, close, f=1.0):
    """For one trigger, fetch a put at each (dte,delta) from the chain as-of the trigger date.
    Returns list of leg records with entry premium (trigger-day close) and expiry underlying."""
    date_iso = trig["date"]; spot = trig["spot"] * f; td = dt.date.fromisoformat(date_iso)   # f: as-traded basis of the trigger day
    recs = []
    for dte in DTES:
        exp_lo = td + dt.timedelta(days=max(1, dte - 7)); exp_hi = td + dt.timedelta(days=dte + 10)
        lo, hi = round(spot * 0.55, 1), round(spot * 1.02, 1)       # puts sit below spot
        contracts = _polygon_paginate(
            "/v3/reference/options/contracts", cap=1500, underlying_ticker=tk, as_of=date_iso,
            limit=1000, contract_type="put",
            **{"expiration_date.gte": exp_lo.isoformat(), "expiration_date.lte": exp_hi.isoformat(),
               "strike_price.gte": lo, "strike_price.lte": hi})
        if not contracts:
            continue
        exps = sorted(set(c["expiration_date"] for c in contracts),
                      key=lambda e: abs((dt.date.fromisoformat(e) - td).days - dte))
        exp = exps[0]
        cands = [c for c in contracts if c["expiration_date"] == exp]
        if pd.Timestamp(exp) > close.index[-1]:   # expiry past the data: asof would book the last close
            continue
        try:
            underK = float(close.asof(pd.Timestamp(exp))) * f          # same basis as the strike
        except Exception:
            continue
        if not np.isfinite(underK):
            continue
        T = max((dt.date.fromisoformat(exp) - td).days, 1) / 365.0   # the chosen expiry, not the dte target
        for delta in DELTAS:
            target = W.strike_for_delta(spot, delta, T, max(sig, 0.05), "put", R)
            c0 = min(cands, key=lambda c: abs(c["strike_price"] - target))
            px = bar_close(c0["ticker"], date_iso)
            if px is None or px <= 0 or px > 0.6 * c0["strike_price"]:
                continue
            recs.append(dict(tk=tk, date=date_iso, dte=dte, delta=delta, strike=c0["strike_price"],
                             entry_px=px, spot=round(spot, 4), split_f=f, expiry=exp, expiry_underlying=round(underK, 4),
                             ret1d=trig["ret1d"], ret2d=trig["ret2d"], rsi=trig["rsi"],
                             thr5=trig["thr5"], thr10=trig["thr10"], twoday=trig["twoday"],
                             oversold=trig["oversold"]))
    return recs


def load_done():
    done = set()
    if OUT.exists():
        for line in OUT.read_text().splitlines():
            try:
                r = json.loads(line); done.add((r["tk"], r["date"]))
            except Exception:
                pass
    return done


def run_fetch(limit=None, workers=10):
    names = blue_chips()
    if limit:
        names = names[:limit]
    print(f"blue chips: {len(names)}", flush=True)
    ivmap = iv_asof_map()
    candles = load_candles(names)
    done = load_done()
    splits = price_basis.refresh_splits(names)
    fh = OUT.open("a")
    got = 0; nt = 0
    for tk in names:
        sdf = candles.get(tk)
        if sdf is None or sdf.empty:
            continue
        close = sdf["Close"]
        trigs = [t for t in triggers_for(tk, close) if (tk, t["date"]) not in done]
        if not trigs:
            continue
        # IV-LAG FIX: atm_iv is 30-day and lags a fresh crash, so it understates the spiked vol and
        # places strikes too close to spot. Use max(atm_iv_asof, 10-day realized vol) — right after a
        # >=5% day the short realized vol spikes well above the stale atm_iv, giving the TRUE post-shock
        # delta->strike mapping. (Pricing is still the real OPRA fill; only strike selection uses this.)
        rv10 = close.pct_change().rolling(10, min_periods=5).std() * np.sqrt(252)
        ivser = ivmap.get(tk, [])

        def sig_for(d):
            iv = [v for (dd, v) in ivser if dd <= dt.date.fromisoformat(d)]
            iv = iv[-1] if iv else 0.0
            r = rv10.asof(pd.Timestamp(d)); r = float(r) if pd.notna(r) else 0.0
            return max(iv, r, 0.10)        # capture the post-shock vol spike; floor 10%

        def work(t):
            try:
                return fetch_trigger(tk, t, sig_for(t["date"]), close, split_f(splits, tk, dt.date.fromisoformat(t["date"])))
            except Exception:
                return []
        with ThreadPoolExecutor(max_workers=workers) as ex:
            for recs in ex.map(work, trigs):
                for r in recs:
                    fh.write(json.dumps(r) + "\n"); got += 1
            nt += len(trigs)
        fh.flush()
        print(f"  {tk}: {len(trigs)} new triggers (legs so far {got})", flush=True)
    fh.close()
    print(f"DONE fetch: {got} legs from {nt} triggers", flush=True)


def _v2_structures(df, fr=0.02):
    """v2 — the 3 structures OVER A HORIZON (where they diverge), computed from candles (no new
    option fetches). Per leg, capital = strike K; held to the put's expiry, then:
      buy_dip     : deploy K in the stock at the dip spot, hold to entry+H. (the benchmark)
      csp_only    : realize the put at expiry, then CASH to H (never owns stock).
      assign_hold : keep premium; if ITM-at-expiry own 1 share (basis K), hold to H; else cash.
      wheel       : <= assign_hold by construction (covered calls only cap the held share further).
    Shows WHY the family loses: assignment (participation in the bounce) is rare, so most of the time
    assign_hold sits in cash while buy_dip rides the bounce."""
    names = sorted(df["tk"].unique())
    cds = load_candles(list(names))
    closes = {tk: (cds[tk]["Close"] if tk in cds and not cds[tk].empty else None) for tk in names}
    recs = []
    for r in df.itertuples():
        c = closes.get(r.tk)
        if c is None:
            continue
        K = r.strike; prem = r.entry_px * (1 - fr); spot = r.spot
        underK_exp = r.expiry_underlying
        assigned = underK_exp < K
        intrinsic = max(0.0, K - underK_exp)
        for H in HORIZONS:
            ch = c.asof(pd.Timestamp(r.date) + pd.Timedelta(days=H))
            if pd.isna(ch) or pd.Timestamp(r.date) + pd.Timedelta(days=H) > c.index[-1]:   # horizon past the data
                continue
            ch = float(ch) * (r.split_f if "split_f" in df and pd.notna(r.split_f) else 1.0)   # strike/spot basis of the trigger day
            buy_dip = ch / spot - 1.0
            csp_only = (prem - intrinsic * (1 + fr)) / K                      # realized at expiry, flat after
            assign_hold = ((prem + ch) / K - 1.0) if assigned else (prem / K)  # own share to H, else cash
            recs.append(dict(delta=r.delta, dte=r.dte, H=H, assigned=assigned,
                             buy_dip=buy_dip, csp_only=csp_only, assign_hold=assign_hold))
    v = pd.DataFrame(recs)
    if v.empty:
        return {}
    out = {}
    print(f"\n=== v2 STRUCTURES over horizon (friction {int(fr*100)}%/leg) — mean return on capital ===", flush=True)
    print(f"  {'seg':16}{'n':>6}{'buy_dip%':>10}{'csp_only%':>11}{'assign_hold%':>14}{'assign%':>9}", flush=True)
    for H in HORIZONS:
        for de in DELTAS:
            sub = v[(v["H"] == H) & (v["delta"] == de)]
            if len(sub) < 20:
                continue
            b = dict(n=int(len(sub)), buy_dip=round(float(sub["buy_dip"].mean()) * 100, 2),
                     csp_only=round(float(sub["csp_only"].mean()) * 100, 2),
                     assign_hold=round(float(sub["assign_hold"].mean()) * 100, 2),
                     assign_rate=round(float(sub["assigned"].mean()) * 100, 1),
                     ah_beat_dip=round(float((sub["assign_hold"] > sub["buy_dip"]).mean()) * 100, 1))
            key = f"H{H}_d{de}"; out[key] = b
            print(f"  {key:16}{b['n']:>6}{b['buy_dip']:>10.2f}{b['csp_only']:>11.2f}"
                  f"{b['assign_hold']:>14.2f}{b['assign_rate']:>9.1f}", flush=True)
    out["_note"] = ("wheel <= assign_hold (covered calls cap the held share). assign_hold beats buy_dip "
                    "ONLY when assigned (rare), so on average it sits in cash and misses the bounce.")
    return out


def summarize():
    rows = [json.loads(l) for l in OUT.read_text().splitlines() if l.strip()]
    df = pd.DataFrame(rows)
    if df.empty:
        print("no data"); return
    df["hold_days"] = (pd.to_datetime(df["expiry"]) - pd.to_datetime(df["date"])).dt.days
    # single-put held to expiry, per unit of cash collateral (strike):
    #   intrinsic loss if ITM = max(0, K - underK); ROR = (prem*(1-f) - intrinsic*(1+f)) / K
    #   stock alternative over same window = underK/spot - 1  (buying the dip)
    print(f"\nTotal legs: {len(df)}  ({df['date'].min()}..{df['date'].max()})  names {df['tk'].nunique()}", flush=True)
    out = {}
    for fr in (0.05, 0.02, 0.01):
        d = df.copy()
        intr = (d["strike"] - d["expiry_underlying"]).clip(lower=0)
        d["ror"] = (d["entry_px"] * (1 - fr) - intr * (1 + fr)) / d["strike"]
        d["stock_ret"] = d["expiry_underlying"] / d["spot"] - 1.0
        d["excess"] = d["ror"] - d["stock_ret"]
        d["assigned"] = d["expiry_underlying"] < d["strike"]

        def blk(sub):
            if len(sub) < 20:
                return None
            return dict(n=int(len(sub)), ror=round(float(sub["ror"].mean()) * 100, 2),
                        ror_med=round(float(sub["ror"].median()) * 100, 2),
                        win=round(float((sub["ror"] > 0).mean()) * 100, 1),
                        stock=round(float(sub["stock_ret"].mean()) * 100, 2),
                        excess=round(float(sub["excess"].mean()) * 100, 2),
                        beat_stock=round(float((sub["excess"] > 0).mean()) * 100, 1),
                        assign=round(float(sub["assigned"].mean()) * 100, 1),
                        hold=int(sub["hold_days"].median()))
        segs = {"ALL": d}
        for m in ("thr5", "thr10", "twoday", "oversold"):
            segs[m] = d[d[m]]
        for dte in DTES:
            segs[f"dte{dte}"] = d[d["dte"] == dte]
        for de in DELTAS:
            segs[f"delta{de}"] = d[d["delta"] == de]
        seg_out = {k: blk(v) for k, v in segs.items() if blk(v)}
        out[f"friction_{fr}"] = seg_out
        if fr == 0.02:
            print(f"\n=== friction {int(fr*100)}%/leg — ROR = put return on collateral, held to expiry ===", flush=True)
            print(f"  {'segment':10}{'n':>6}{'ROR%':>8}{'win%':>7}{'stock%':>8}{'excess%':>9}{'beatStk%':>9}{'assign%':>8}", flush=True)
            for k, b in seg_out.items():
                print(f"  {k:10}{b['n']:>6}{b['ror']:>8.2f}{b['win']:>7.1f}{b['stock']:>8.2f}"
                      f"{b['excess']:>9.2f}{b['beat_stock']:>9.1f}{b['assign']:>8.1f}", flush=True)
    v2 = _v2_structures(df)

    payload = dict(computed_at=pd.Timestamp.now("UTC").isoformat(), n_legs=int(len(df)),
                   n_names=int(df["tk"].nunique()), window=[df["date"].min(), df["date"].max()],
                   deltas=DELTAS, dtes=DTES, by_friction=out, v2_structures=v2,
                   note="Blue-chip dip CSP, single put held to expiry, real OPRA. ROR=(prem(1-f)-"
                        "max(0,K-underK)(1+f))/K. stock=buy-the-dip return to expiry. excess=ROR-stock. "
                        "thr5/thr10/twoday/oversold are trigger tags. v1: 3 structures coincide at one expiry.")
    _dst = Path("/app/.data/studies/wheel_shock.json")
    _tmp = _dst.with_name(_dst.name + ".tmp")
    _tmp.write_text(json.dumps(payload, default=str))
    os.replace(_tmp, _dst)
    try:
        from core.models import BacktestResult
        from django.utils import timezone
        BacktestResult.objects.update_or_create(kind="wheel_shock",
            defaults=dict(computed_at=timezone.now(), payload=json.loads(json.dumps(payload, default=str))))
        print("\nsaved BacktestResult[wheel_shock]", flush=True)
    except Exception as e:
        print("DB save failed:", e, flush=True)


if __name__ == "__main__":
    if "--summarize" in sys.argv:
        summarize()
    else:
        lim = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
        run_fetch(limit=lim)
        summarize()
