"""Covered call on the flagship's picks with REAL 15:50 option quotes (ThetaData, engine.data.chain_day), the follow-up to
flagship_covered_call.py (frictionless Black-Scholes, whose answer flips on the implied-vol assumption).
Each pick is held from its month-end formation session d0 to the next month-end d1. On d0 sell 1 call per 100 shares:
strike at delta 0.50 (nearest the spot, at the money) / 0.30 / 0.20 (Black-Scholes delta from the quote's mid implied vol,
out-of-the-money strikes only), expiration nearest d0 + 7 days (re-sold on each expiry until d1), d0 + 14 days (likewise)
or nearest d1 (sold once). A call expiring before d1 is settled at intrinsic on its expiry close (called away and the shares
bought back at that close); a call still open on d1 is bought back at d1's 15:50 quote. Fills: sell at the bid / buy at the
ask (touch) and both at the mid. Only the quote days used are fetched (cached per day in engine/.cache/chain_1550).
Spot: put-call parity at d0 15:50 (unadjusted, same units as the strikes), moved by the Candle close ratio afterwards.
CHAIN=eod uses only the cached 16:15 end-of-day chains (chain_eod years on disk), never a fetch.
Picks with no option chain on d0, no parity, or no quote for a needed buy-back are counted and left out of every column,
the no-call column included (same picks). PICKS=n keeps the n most liquid picks by dvol_usd (fetch budget).
  deck-stack exec backend -- timeout 7200 env PYTHONPATH=/app THREADS=1 FLAGSHIP_JSON=/app/engine/.cache/flagship_history.json python -W ignore flagship_covered_call_quotes.py"""
import json
import math
import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import numpy as np
import pandas as pd
from engine import data, vol
from flagship_atm_options import load_close

DELTAS = [0.50, 0.30, 0.20]
EXPIRIES = [7, 14, 0]          # calendar days; 0 = nearest the month end, sold once


CHAIN = os.environ.get("CHAIN", "1550")   # eod: only the cached 16:15 chain_eod years, never a fetch
_eod = {}


def chain(tk, d):
    if CHAIN == "eod":
        if (tk, d.year) not in _eod:
            f = sorted((data.ROOT / "chain_eod" / tk).glob(f"{d.year}.parquet")) or sorted((data.ROOT / "chain_eod" / tk).glob(f"{d.year}_2*.parquet"))[-1:]
            _eod[tk, d.year] = pd.read_parquet(f[0]).assign(date=lambda x: pd.to_datetime(x.date)) if f else pd.DataFrame()
        df = _eod[tk, d.year]
        df = df[df.date == d] if len(df) else df
    else:
        df = data.chain_day(tk, d)
    if not len(df):
        return df
    df = df.astype({"expiration": "datetime64[ns]", "strike": float, "bid": float, "ask": float})
    return df[(df.ask > 0) & (df.expiration > d)]


def parity(df):
    """Spot from the call-put pair with the closest mids on the nearest expiration that has one."""
    for e in sorted(df.expiration.unique()):
        g = df[df.expiration == e].pivot_table(index="strike", columns="right", values=["bid", "ask"])
        if not {("bid", "C"), ("bid", "P")} <= set(g.columns):
            continue
        c = (g["bid"]["C"] + g["ask"]["C"]) / 2; p = (g["bid"]["P"] + g["ask"]["P"]) / 2
        ok = (g["bid"]["C"] > 0) & (g["bid"]["P"] > 0)
        if ok.any():
            k = (c - p)[ok].abs().idxmin()
            return k + c[k] - p[k]
    return None


def pick(calls, e, s, t, dl):
    g = calls[(calls.expiration == e) & (calls.bid > 0)].set_index("strike").sort_index()
    if dl == 0.5:
        return g.index[np.argmin(np.abs(g.index - s))] if len(g) else None
    g = g[g.index > s]
    if not len(g):
        return None
    T = max((e - t).days, 1) / 365
    dlt = vol.bs_delta(s, g.index.values, T, vol.implied_vol(((g.bid + g.ask) / 2).values, s, g.index.values, T, "C"), "C")
    ok = ~np.isnan(dlt)
    return g.index[ok][np.argmin(np.abs(dlt[ok] - dl))] if ok.any() else None


def main():
    fj = json.load(open(os.environ.get("FLAGSHIP_JSON", "/app/.data/studies/flagship_history.json")))
    months = [m for m in fj.get("months", []) if m.get("date", "") >= "2022-08-01"]
    picks = [(pd.Timestamp(a["date"]), pd.Timestamp(b["date"]), p["ticker"], p.get("dvol_usd") or 0)
             for a, b in zip(months, months[1:]) for p in a.get("picks", []) if p.get("ticker")]
    close = load_close({p[2] for p in picks})
    end = max(s.index.max() for s in close.values())
    all_months = sorted({p[0] for p in picks if p[1] <= end})
    picks = sorted([p for p in picks if p[1] <= end and p[2] in close], key=lambda p: -p[3])
    if os.environ.get("PICKS"):
        picks = picks[:int(os.environ["PICKS"])]
    cnt = dict(picks=len(picks), no_chain=0, no_parity=0, no_buyback=0, no_strike_legs=0, legs=0, called=0)
    rows, spreads = [], []
    for n, (d0, d1, tk, dv) in enumerate(picks):
        c = close[tk]; sess = c.index
        last = lambda d: sess[sess.searchsorted(d, side="right") - 1]
        a, b = last(d0), last(d1)
        if a >= b:
            continue
        day0 = chain(tk, a)
        print(f"{n + 1}/{len(picks)} {tk} {a.date()} quotes {len(day0)}", flush=True)
        if not len(day0):
            cnt["no_chain"] += 1; continue
        s0 = parity(day0)
        if not s0 or s0 <= 0:
            cnt["no_parity"] += 1; continue
        spot = lambda t: s0 * float(c[last(t)]) / float(c[a])
        r = {"d0": d0, "tk": tk, "dvol": dv, "stock": float(c[b]) / float(c[a]) - 1}
        ok = True
        for dl in DELTAS:
            for T in EXPIRIES:
                pt = pm = 0.0; t = a
                while t < b and ok:
                    calls = chain(tk, t)
                    calls = calls[calls.right == "C"] if len(calls) else calls
                    if not len(calls):
                        cnt["no_strike_legs"] += 1; break          # no quote that day: uncovered to d1
                    exps = pd.DatetimeIndex(calls.expiration.unique())
                    tgt = t + pd.Timedelta(days=T) if T else b
                    e = exps[np.argmin(np.abs((exps - tgt).days))]
                    s = spot(t); k = pick(calls, e, s, t, dl)
                    if k is None:
                        cnt["no_strike_legs"] += 1; break
                    q = calls[(calls.expiration == e) & (calls.strike == k)].iloc[0]
                    cnt["legs"] += 1
                    pt += q.bid; pm += (q.bid + q.ask) / 2
                    if dl == 0.5:
                        spreads.append((q.ask - q.bid) / ((q.ask + q.bid) / 2))
                    es = last(e)
                    if es < b:                                     # expires first: settle at intrinsic on its close
                        x = max(spot(es) - k, 0); pt -= x; pm -= x; cnt["called"] += x > 0
                        if T == 0 or es <= t:
                            break
                        t = es; continue
                    q1 = chain(tk, b)                              # still open on d1: buy back
                    q1 = q1[(q1.right == "C") & (q1.expiration == e) & (q1.strike == k)] if len(q1) else q1
                    if not len(q1):
                        ok = False; break
                    pt -= q1.ask.iloc[0]; pm -= (q1.bid.iloc[0] + q1.ask.iloc[0]) / 2
                    break
                r[("t", dl, T)] = r["stock"] + pt / s0
                r[("m", dl, T)] = r["stock"] + pm / s0
        if not ok:
            cnt["no_buyback"] += 1; continue
        rows.append(r)
    report(pd.DataFrame(rows), all_months, cnt, spreads)


def report(df, all_months, cnt, spreads):
    keys = [(f, dl, T) for dl in DELTAS for T in EXPIRIES for f in ("t", "m")]
    cols = ["stock"] + keys
    m = df.groupby("d0")[cols].mean().reindex(all_months).fillna(0)   # a month with no usable pick sits in cash
    lab = lambda k: "no call" if k == "stock" else f"delta {k[1]:.2f} " + (f"{k[2]}d" if k[2] else "monthly") + (" touch" if k[0] == "t" else " mid")
    df.to_csv(f"/app/engine/reports/data/flagship_covered_call_quotes_{CHAIN}.csv", index=False)

    def stat(r):
        eq = (1 + r).cumprod(); yrs = len(r) / 12
        return (f"total {(eq.iloc[-1] - 1) * 100:7.0f}%  CAGR {(eq.iloc[-1] ** (1 / yrs) - 1) * 100:6.1f}  Sharpe {r.mean() / r.std() * math.sqrt(12):5.2f}"
                f"  DD {(eq / eq.cummax() - 1).min() * 100:6.1f}  best3 mo {r.nlargest(3).sum() * 100:6.1f}  worst3 mo {r.nsmallest(3).sum() * 100:6.1f}")
    print(f"\ncounts {cnt}; usable picks {len(df)} in {df.d0.nunique()} of {len(all_months)} months "
          f"({df.tk.nunique()} tickers); median at-the-money spread {np.median(spreads) * 100:.0f}% of mid")
    for k in cols:
        print(f"{lab(k):>26}  {stat(m[k])}")
    print("\nper-pick return %: median, win %, share of the summed return from the best 5% of picks, call P&L median (pts of the pick)")
    for k in cols:
        x = df[k].sort_values()
        print(f"{lab(k):>26}  median {x.median() * 100:6.2f}  win {(x > 0).mean() * 100:4.0f}  top-5% share {x.iloc[-max(1, len(x) // 20):].sum() / x.sum() * 100:6.0f}%"
              + (f"  call P&L median {(df[k] - df.stock).median() * 100:6.2f}" if k != "stock" else ""))
    print("\nCAGR % by half: 2022-09..2024-08, 2024-09 on; then the call P&L sum (pts) on picks whose shares rose vs fell")
    h = m.index >= "2024-09-01"; up = df.stock > 0
    for k in cols:
        cagr = "  ".join(f"{((1 + m[k][s]).prod() ** (12 / s.sum()) - 1) * 100:7.1f}" for s in (~h, h))
        print(f"{lab(k):>26}  {cagr}" + (f"   rose {(df[k] - df.stock)[up].sum() * 100:7.1f}  fell {(df[k] - df.stock)[~up].sum() * 100:7.1f}" if k != "stock" else ""))


if __name__ == "__main__":
    main()
