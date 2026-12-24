#!/usr/bin/env python3
"""Historical DARK-POOL backtest engine -> .data/studies/darkpool_backtest.json + Postgres.

Question: does a stock's OFF-EXCHANGE (ATS / dark-pool) share of volume carry a
tradeable signal? We build a monthly, equal-weight, point-in-time backtest over the
FINRA OTC-Transparency weekly ATS data (`core.models.DarkPoolWeek`) and compare four
baskets vs SPY, plus a bucketed forward-return table (does concentration matter?).

POINT-IN-TIME: every weekly off_pct is gated on `published_date` (the PUBLIC FINRA
disclosure date, which already bakes in FINRA's ~2-4wk lag). For each month-end we take
each stock's MOST-RECENT weekly off_pct published BEFORE the month's last session (forward-fill by
publish date; NaN before a stock's first publish). No lookahead.

Strategies (monthly rebalance, equal-weight, next-month realized return vs SPY):
  1. "High dark-pool share"   top-N by PIT off_pct, gated off_pct >= FLOOR.
  2. "Dark-pool accumulation" top-N by RISE in off_pct vs ~LOOKBACK months prior (>0).
  3. "Low dark-pool share"    bottom-N by off_pct (contrast arm).
  4. "All-with-data baseline" equal-weight every stock with a PIT off_pct that month.

Universe = stocks with BOTH DB candles AND DarkPoolWeek rows. Baskets realize next-month returns;
a name delisted mid-month exits at its last trade (_ret_delist), not dropped. The partial last
month is excluded. OBSERVATIONAL, not transaction-cost adjusted.

Run in the backend container:
  docker exec rotation-backend-1 python -u /app/darkpool_backtest.py
  docker exec rotation-backend-1 python -u /app/darkpool_backtest.py --limit 150   # quick subset
Options: --limit N (cap universe), --top N (basket size).
"""
import os, sys, json, argparse, warnings
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django
django.setup()

from pathlib import Path
import config
from studies import _tstat_from_returns
from seq_fundamental_study import load_candles
from trend_stock_studies import _ret_delist

OUT = Path(__file__).resolve().parent / ".data" / "studies" / "darkpool_backtest.json"
BENCH = getattr(config, "BENCHMARK", "SPY")

# --- knobs -------------------------------------------------------------------
TOP_N = 20            # basket size
FLOOR = 0.10          # min PIT off_pct to qualify for the "High dark-pool share" arm
LOOKBACK = 2          # months for the accumulation (rise-in-off_pct) trend
MIN_LEN = 60          # min daily bars for a stock to enter the monthly frame
MAX_STALE_DAYS = 60   # a PIT off_pct older than this (FINRA publishes weekly) is treated as missing
# forward-return buckets by off_pct level (does concentration matter?)
BUCKETS = [
    ("low (<5%)",       0.00, 0.05),
    ("mid (5-12%)",     0.05, 0.12),
    ("high (12-20%)",   0.12, 0.20),
    ("very-high (>=20%)", 0.20, np.inf),
]


# --- stats (mirror backtest_lowpb._stats / ._curve) --------------------------
def _stats(rets, spy_rets):
    r = np.array(rets, dtype=float)
    n = len(r)
    if n == 0:
        return {"total_return": 0, "spy_total": 0, "vs_spy": 0, "annual_return": 0,
                "sharpe": 0, "max_drawdown": 0, "t_stat": None, "periods": 0}
    total = float(np.prod(1 + r) - 1) * 100
    spy_total = float(np.prod(1 + np.array(spy_rets)) - 1) * 100
    ann = (float(np.prod(1 + r)) ** (12.0 / n) - 1) * 100
    sharpe = float(r.mean() / r.std() * np.sqrt(12)) if r.std() > 1e-9 else 0.0
    eq = np.cumprod(1 + r)
    dd = float(((eq / np.maximum.accumulate(np.maximum(eq, 1.0))) - 1).min() * 100)   # peak starts at the 1.0 base
    t = _tstat_from_returns(list(r))
    return {"total_return": round(total, 1), "spy_total": round(spy_total, 1),
            "vs_spy": round(total - spy_total, 1), "annual_return": round(ann, 1),
            "sharpe": round(sharpe, 2), "max_drawdown": round(dd, 1),
            "t_stat": round(t, 2) if t is not None else None, "periods": n}


def _curve(rets, spy_rets, index):
    eq = np.cumprod(1 + np.array(rets)) if rets else []
    seq = np.cumprod(1 + np.array(spy_rets)) if spy_rets else []
    return [{"date": str(pd.Timestamp(d).date()), "strat": round(float(s), 4), "spy": round(float(sp), 4)}
            for d, s, sp in zip(index, eq, seq)]


def _arm(select_fn, index, spy_fwd, warmup):
    """Monthly loop: at rebalance i, select_fn(i) returns the realized (index[i]->index[i+1])
    equal-weight basket return, or None to skip the period (no candidates)."""
    rets, spy_rets, idx = [], [], []
    for i in range(warmup, len(index) - 1):
        sp = spy_fwd.iloc[i]
        if pd.isna(sp):
            continue
        pr = select_fn(i)
        if pr is None:
            continue
        rets.append(float(pr)); spy_rets.append(float(sp)); idx.append(index[i + 1])
    return {"summary": _stats(rets, spy_rets), "curve": _curve(rets, spy_rets, idx)}


# --- data --------------------------------------------------------------------
def _monthly_close(daily, min_len=MIN_LEN):
    cols = {t: df["Close"].resample("ME").last() for t, df in daily.items() if len(df) > min_len}
    return pd.DataFrame(cols).sort_index()


def _darkpool_universe():
    """Distinct DarkPoolWeek tickers that also have DB candles."""
    from core.models import DarkPoolWeek, Candle
    have_dp = set(DarkPoolWeek.objects.values_list("ticker", flat=True).distinct())
    have_candles = set(Candle.objects.values_list("ticker", flat=True).distinct())
    return sorted(have_dp & have_candles)


def _pit_offpct_panel(tickers, monthly_index, asof=None):
    """Month x ticker panel of the MOST-RECENT weekly off_pct whose published_date is BEFORE the
    month's last session `asof` (default: the label itself). Calendar month-end labels are often
    weekends after the rebalance close, and a same-day publish is not known at that close, so the
    ffill is done on asof - 1 day. NaN before first publish. Lookahead-safe."""
    asof = pd.DatetimeIndex(monthly_index if asof is None else asof)
    cut = asof - pd.Timedelta(days=1)
    from core.models import DarkPoolWeek
    qs = (DarkPoolWeek.objects.filter(ticker__in=list(tickers), off_pct__isnull=False,
                                      published_date__isnull=False)
          .values_list("ticker", "published_date", "off_pct"))
    big = pd.DataFrame.from_records(list(qs), columns=["ticker", "published_date", "off_pct"])
    out = {}
    if big.empty:
        return pd.DataFrame(out)
    big["published_date"] = pd.to_datetime(big["published_date"])
    for tk, g in big.groupby("ticker", sort=False):
        s = g.set_index("published_date")["off_pct"].sort_index()
        # multiple weeks can share a publish date -> keep the last (most recent week_start order lost
        # here, but same publish date means simultaneously-disclosed; last is a safe tie-break).
        s = s[~s.index.duplicated(keep="last")]
        v = s.reindex(s.index.union(cut)).ffill().reindex(cut).values
        # last publish date in effect at each cut: a name FINRA stopped publishing (delisted /
        # no ATS volume) must not carry its final off_pct forever -> stale beyond MAX_STALE is NaN
        pub = pd.Series(s.index, index=s.index).reindex(s.index.union(cut)).ffill().reindex(cut)
        stale = np.asarray((cut - pd.DatetimeIndex(pub.values)) > pd.Timedelta(days=MAX_STALE_DAYS))
        v = np.where(stale, np.nan, v)
        out[tk] = pd.Series(v, index=monthly_index)
    return pd.DataFrame(out, index=monthly_index)


def build(limit=None, top_n=TOP_N):
    universe = _darkpool_universe()
    if limit:
        universe = universe[:limit]
    print(f"Loading {len(universe)} dark-pool stocks + {BENCH} from DB...", flush=True)

    daily = load_candles(universe + [BENCH])
    spy_daily = daily.get(BENCH)
    stock_monthly = _monthly_close({t: d for t, d in daily.items() if t in universe})
    if stock_monthly.empty:
        raise SystemExit("no monthly stock data")
    if spy_daily is not None:
        _last = spy_daily.index[-1]
        if pd.offsets.BMonthEnd().rollforward(_last).normalize() > _last.normalize():   # partial last month -> never a full fwd month
            stock_monthly = stock_monthly[stock_monthly.index < _last.to_period("M").to_timestamp()]
    midx = stock_monthly.index
    spy_m = (spy_daily["Close"].resample("ME").last().reindex(midx) if spy_daily is not None
             else pd.Series(index=midx, dtype=float))
    # actual last session of each month (the rebalance close); falls back to the label
    last_sess = (pd.DatetimeIndex(spy_daily.index.to_series().resample("ME").last().reindex(midx).fillna(
        pd.Series(midx, index=midx)).values) if spy_daily is not None else midx)

    # PIT off_pct panel on the same monthly calendar.
    off_panel = _pit_offpct_panel(universe, midx, asof=last_sess)
    off_panel = off_panel.reindex(columns=[c for c in stock_monthly.columns if c in off_panel.columns])
    # only names with a live close at the rebalance are buyable; a dead name with a lingering off_pct
    # would take a top-N slot and then vanish from the basket (_ret_delist -> None)
    off_panel = off_panel.where(stock_monthly[off_panel.columns] > 0)
    off_rise = off_panel - off_panel.shift(LOOKBACK)

    stock_fwd = stock_monthly.pct_change().shift(-1)
    spy_fwd = spy_m.pct_change().shift(-1)

    n_with_dp = int((off_panel.notna().any(axis=0)).sum())
    print(f"months {len(midx)} | stocks {stock_monthly.shape[1]} | with dark-pool PIT {n_with_dp}",
          flush=True)

    warmup = max(LOOKBACK, 1)

    def _name_ret(tk, date):
        """Next-month return; a name delisted mid-month exits at its last trade (not dropped)."""
        ndate = midx[midx.get_loc(date) + 1]
        return _ret_delist(stock_monthly[tk], date, ndate,
                           daily=daily[tk]["Close"] if tk in daily else None)

    def _basket_ret(date, picks):
        cols = [p for p in picks if p in stock_monthly.columns]
        if not cols:
            return None
        rr = [r for r in (_name_ret(p, date) for p in cols) if r is not None]
        return float(np.mean(rr)) if rr else None

    # ---- strategy selectors -------------------------------------------------
    def _high(i):
        date = midx[i]
        row = off_panel.loc[date].dropna()
        row = row[row >= FLOOR]
        if not len(row):
            return None
        return _basket_ret(date, row.nlargest(top_n).index)

    def _accumulation(i):
        date = midx[i]
        row = off_rise.loc[date].dropna()
        row = row[row > 0]                       # trending UP only
        if not len(row):
            return None
        return _basket_ret(date, row.nlargest(top_n).index)

    def _low(i):
        date = midx[i]
        row = off_panel.loc[date].dropna()
        if not len(row):
            return None
        return _basket_ret(date, row.nsmallest(top_n).index)

    def _baseline(i):
        date = midx[i]
        row = off_panel.loc[date].dropna()
        if not len(row):
            return None
        return _basket_ret(date, row.index)

    strategies = {
        "High dark-pool share": _arm(_high, midx, spy_fwd, warmup),
        "Dark-pool accumulation": _arm(_accumulation, midx, spy_fwd, warmup),
        "Low dark-pool share": _arm(_low, midx, spy_fwd, warmup),
        "All-with-data baseline": _arm(_baseline, midx, spy_fwd, warmup),
    }

    # ---- bucketed forward-return table --------------------------------------
    # For each month & stock with a PIT off_pct, bucket by level, collect next-month return.
    buckets = {label: {"rets": []} for label, _, _ in BUCKETS}
    for i in range(warmup, len(midx) - 1):
        date = midx[i]
        row = off_panel.loc[date].dropna()
        if not len(row):
            continue
        for tk, ov in row.items():
            r = _name_ret(tk, date) if tk in stock_monthly.columns else None
            if r is None or pd.isna(r):
                continue
            for label, lo, hi in BUCKETS:
                if lo <= ov < hi:
                    buckets[label]["rets"].append(float(r))
                    break
    bucket_out = {}
    for label, _, _ in BUCKETS:
        rs = buckets[label]["rets"]
        bucket_out[label] = {
            "avg_ret_pct": round(float(np.mean(rs)) * 100, 3) if rs else None,
            "n": len(rs),
        }

    payload = {
        "computed_at": pd.Timestamp.now("UTC").isoformat(),
        "params": {"top_n": top_n, "floor": FLOOR, "lookback": LOOKBACK, "benchmark": BENCH,
                   "universe": {"stocks": int(stock_monthly.shape[1]), "months": int(len(midx))}},
        "strategies": strategies,
        "buckets": bucket_out,
        "note": ("Observational, NOT transaction-cost adjusted. PIT on FINRA published_date "
                 "(respects the ~2-4wk disclosure lag). off_pct = ATS share of consolidated volume."),
    }
    return payload


def _line(tag, s):
    return (f"  {tag:26} total {s['total_return']:>8.1f}%  vs SPY {s['vs_spy']:>7.1f}%  "
            f"Sharpe {s['sharpe']:>5.2f}  DD {s['max_drawdown']:>7.1f}%  t={s['t_stat']}  n={s['periods']}")


def _save_db(payload):
    try:
        from core.models import BacktestResult
        from django.utils import timezone
        BacktestResult.objects.update_or_create(
            kind="darkpool_backtest",
            defaults={"payload": json.loads(json.dumps(payload, default=str)),
                      "computed_at": timezone.now()})
        print("Saved BacktestResult[darkpool_backtest] to DB", flush=True)
    except Exception as e:
        print(f"DB save failed for darkpool_backtest: {e}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None, help="cap universe for a light test")
    ap.add_argument("--top", type=int, default=TOP_N, help="basket size (top-N)")
    args = ap.parse_args()

    payload = build(limit=args.limit, top_n=args.top)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    _tmp = OUT.with_name(OUT.name + ".tmp")
    _tmp.write_text(json.dumps(payload, indent=2, default=str))
    os.replace(_tmp, OUT)
    _save_db(payload)

    print("\n=== DARK-POOL BACKTEST (monthly, equal-weight, PIT on published_date) ===", flush=True)
    for name, arm in payload["strategies"].items():
        print(_line(name, arm["summary"]), flush=True)

    print("\n=== OFF_PCT BUCKET -> next-month mean return (does concentration matter?) ===", flush=True)
    for label, _, _ in BUCKETS:
        b = payload["buckets"][label]
        av = f"{b['avg_ret_pct']:>7.3f}%" if b["avg_ret_pct"] is not None else "   n/a "
        print(f"  {label:20} avg {av}   n={b['n']}", flush=True)

    print("\nSaved ->", OUT, flush=True)


if __name__ == "__main__":
    main()
