"""
Beta-adjusted dip study: should a high-beta stock need a bigger dip than a low-beta one?

At every month-end where SPY sits >= MKT_DD below its 52w high (a market dip), for each stock:
  - dd      : stock drawdown from its own 52w high
  - beta    : beta vs SPY measured on a PRE-dip window (t-BETA_WIN-BETA_LAG .. t-BETA_LAG),
              since beta itself jumps inside a crash
  - expected: beta * SPY drawdown            (the part of the dip the market explains)
  - resid   : dd - expected                  (< 0 = fell MORE than beta implies = stock-specific)
Forward: stock return minus SPY over +21 / +63 trading days. Delisted names keep their last close
(no survivorship drop).

Hypothesis: beta-explained dips (resid ~ 0) rebound; stock-specific dips (resid << 0) keep falling.
Compared against the naive rule (bucket on raw dd). Both cuts within each beta bucket answer
"does a high-beta stock need a bigger dip". "dates>SPY" = share of event dates where the cohort's
mean forward excess was > 0 (event dates overlap little; stocks on one date do not).

Run:  docker compose exec -T backend python -u beta_dip_study.py
"""
import django, os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings"); django.setup()
import numpy as np, pandas as pd
from seq_fundamental_study import build_universe, load_candles, load_financial_reports
from pit_fundamentals import repaired_avail_dates

FWD = [21, 63]
HI_WIN = 252
BETA_WIN, BETA_LAG = 252, 63
MKT_DD = -0.05          # SPY at least 5% under its 52w high = market dip
MIN_PRICE = 3.0
SMALL_MAX, MIN_DVOL = 2e9, 5e6   # flagship universe filter (params in flagship_history.json)


def beta_bucket(b):
    if b < 0.8:  return "lobeta"
    if b <= 1.2: return "midbeta"
    return "hibeta"


def main():
    tks = build_universe()
    print("loading candles + SPY ...", flush=True)
    cds = load_candles(tks + ["SPY"])
    spy = cds.pop("SPY")["Close"]
    spy_dd = spy / spy.rolling(HI_WIN).max() - 1.0
    spy_ret = spy.pct_change()
    last_day = spy.index[-1]
    me = spy.groupby(spy.index.to_period("M")).tail(1).index      # month-end trading days
    events_dates = [d for d in me if spy_dd.get(d, 0) <= MKT_DD and spy.index.get_loc(d) + max(FWD) < len(spy)]
    print(f"market-dip month-ends: {len(events_dates)}  ({events_dates[0].date()} .. {events_dates[-1].date()})"
          if events_dates else "no dip dates", flush=True)
    print("loading financial reports (PIT shares) ...", flush=True)
    reports = load_financial_reports(tks)

    rows = []
    for tk, df in cds.items():
        if df is None or len(df) < HI_WIN + BETA_LAG:
            continue
        c = df["Close"].reindex(spy.index)
        live = c.last_valid_index()
        delisted = live is not None and (last_day - live).days > 10
        c = c.ffill() if delisted else c
        dd = c / c.rolling(HI_WIN, min_periods=200).max() - 1.0
        r = c.pct_change()
        beta = (r.rolling(BETA_WIN).cov(spy_ret) / spy_ret.rolling(BETA_WIN).var()).shift(BETA_LAG)
        dvol = (df["Close"] * df["Volume"]).rolling(20).mean().reindex(spy.index)
        rep = reports.get(tk)
        if rep is not None and len(rep):
            rep = rep.assign(avail_date=repaired_avail_dates(rep["period_end"], rep["avail_date"]).values)  # raw avail_date can be <= period_end
            r2 = rep.dropna(subset=["avail_date", "shares_outstanding"]).sort_values("avail_date")
            pdd = pd.DatetimeIndex(pd.to_datetime(r2["avail_date"]).to_numpy())
            sh = r2["shares_outstanding"].to_numpy(float)
        else:
            pdd, sh = None, None
        for d in events_dates:
            p0 = c.get(d)
            if p0 is None or not np.isfinite(p0) or p0 < MIN_PRICE or (delisted and d > live):
                continue
            b, x = beta.get(d), dd.get(d)
            if not (np.isfinite(b) and np.isfinite(x)):
                continue
            b = min(max(b, 0.0), 3.0)
            i = spy.index.get_loc(d)
            fwd = {}
            for k in FWD:
                p1 = c.iloc[i + k]
                if not np.isfinite(p1):          # live ticker with a data gap
                    break
                fwd[k] = ((p1 / p0 - 1.0) - (spy.iloc[i + k] / spy.iloc[i] - 1.0)) * 100
            if len(fwd) < len(FWD):
                continue
            j = int(pdd.searchsorted(d, "right")) - 1 if pdd is not None and len(pdd) else -1
            mcap = sh[j] * p0 if j >= 0 else np.nan
            dv = dvol.get(d)
            rows.append(dict(date=d, tk=tk, dd=x * 100, beta=b, mkt_dd=spy_dd[d] * 100,
                             resid=(x - b * spy_dd[d]) * 100, bb=beta_bucket(b), delisted=delisted,
                             flag=bool(mcap <= SMALL_MAX and dv is not None and dv >= MIN_DVOL),
                             **{f"f{k}": v for k, v in fwd.items()}))

    t = pd.DataFrame(rows)
    print(f"stock-events: {len(t)}  names: {t.tk.nunique()}  dates: {t.date.nunique()}  "
          f"delisted names: {t[t.delisted].tk.nunique()}\n", flush=True)

    def report(sub, col, label):
        if len(sub) < 150:
            print(f"  {label:<30} n={len(sub)} (too few)"); return
        # terciles per date, so one deep crash does not own a whole bucket
        q = sub.groupby("date")[col].transform(
            lambda s: pd.qcut(s.rank(method="first"), 3, labels=False) if len(s) >= 3 else s * np.nan)
        print(f"  {label}  (n={len(sub)}, by {col} tercile; Q1 = most negative)")
        for k, nm in enumerate(["Q1 deepest", "Q2", "Q3 shallowest"]):
            g = sub[q == k]
            cells = []
            for f in FWD:
                a = g[f"f{f}"]
                per_date = g.groupby("date")[f"f{f}"].mean()
                cells.append(f"+{f}d med={a.median():+5.1f}% mean={a.mean():+5.1f}% win={(a > 0).mean()*100:2.0f}% "
                             f"dis={(a < -20).mean()*100:2.0f}% dates>SPY={(per_date > 0).mean()*100:3.0f}%")
            print(f"      {nm:<14} {col}={g[col].median():+6.1f}  n={len(g):<6} " + " | ".join(cells))

    for uni, sub in [("ALL", t), ("FLAGSHIP universe (<=$2B, >=$5M/day)", t[t.flag])]:
        print(f"=== {uni} ===")
        report(sub, "dd", "naive: raw dip from 52w high")
        report(sub, "resid", "beta-adjusted: dip - beta*SPY dip")
        for bb in ("lobeta", "midbeta", "hibeta"):
            s = sub[sub.bb == bb]
            report(s, "dd", f"{bb}: raw dip")
            report(s, "resid", f"{bb}: resid")
        print()


if __name__ == "__main__":
    main()
