"""Module 27 post-earnings event study: after each report, enter at the close of the session after the report
session (signal known at the report session's close, filled next close) and hold 1/5/10/20/30 sessions.
Compares stock (excess vs SPY), a cash-secured ~25-delta ~30-DTE put and a covered call (stock + ~20-delta
~30-DTE call), on real closing bid/ask, conditioned on EPS surprise, gap, reaction vs SPY and volume z.
Also: implied (straddle) vs realized report moves, and a sanity check of the EODHD EPS estimates.
  deck-stack exec backend -- python -m engine.experiments.post_earnings --start 2020-03-02"""
import os
import argparse
import numpy as np
import pandas as pd
from engine import data
from engine.backtest import Ticker, pick
from engine.config import Config, UNIVERSE
from engine.events import report_sessions, implied_event_move
from engine.run import md_table, OUT

HOLDS = (1, 5, 10, 20, 30)


def leg_returns(t, e, x, rate, costs):
    """(csp, cc) returns from session index e to x (fractions of strike / of spot), None if no contract."""
    S, day, xday = t.close.iloc[e], t.bars.index[e], t.bars.index[x]
    fee = costs.option_per_contract / 100
    out = []
    for right, delta in (("P", 0.25), ("C", 0.20)):
        row = pick(t.surface(day, right, rate), delta, 30, (delta - 0.07, delta + 0.07), costs)
        if row is None:
            out.append(np.nan)
            continue
        K, bid, exp = row.strike, row.bid, row.expiration
        if exp <= xday:                                                # settled at the expiration close
            Se = t.close.iloc[t.bars.index.searchsorted(exp, side="right") - 1]   # holiday expiry: the prior session
            if right == "P":
                out.append((bid - fee - max(0.0, K - Se)) / K)
            else:                                                      # called away, or keep stock to exit
                out.append((bid - fee + (K if Se >= K else t.close.iloc[x]) - S) / S)
            continue
        q = t.quote(xday, right, K, exp)
        if q is None:
            out.append(np.nan)
            continue
        out.append((bid - q[1] - 2 * fee) / K if right == "P" else (bid - q[1] - 2 * fee + t.close.iloc[x] - S) / S)
    return out


def study(tk, spy, cfg, rates, start):
    t = Ticker(tk, spy, cfg, range(2020, pd.Timestamp.today().year + 1))
    b, sess = t.bars, list(t.bars.index)
    adj, vz = b.adj_close, (b.volume - b.volume.shift(1).rolling(20).mean()) / b.volume.shift(1).rolling(20).std()
    e = data.earnings(tk)
    rows = []
    for _, r in e.iterrows():
        idx = report_sessions([(r.report_date, r.when)], [s.date() for s in sess])
        if not idx or idx[0] < 21 or sess[idx[0]] < pd.Timestamp(start):
            continue
        s0 = idx[0]
        p, d = sess[s0 - 1], sess[s0]
        if p not in spy.index or d not in spy.index:
            continue
        rate = float(rates.get(p, 0.0))
        g = t.chain.get(p)
        straddle, ev_move = implied_event_move(g, t.close[p], p, d, rate) if g is not None else (np.nan, np.nan)
        x = dict(tk=tk, day=d, surprise=pd.to_numeric(r.surprise_pct, errors="coerce"),
                 eps_actual=pd.to_numeric(r.eps_actual, errors="coerce"),
                 eps_estimate=pd.to_numeric(r.eps_estimate, errors="coerce"),
                 gap=b.adj_open[d] / adj[p] - 1, move=adj[d] / adj[p] - 1,
                 rs=adj[d] / adj[p] - spy[d] / spy[p], volz=vz[d], straddle=straddle, event_move=ev_move)
        en = s0 + 1
        for h in HOLDS:
            xi = en + h
            if xi >= len(sess) or sess[xi] not in spy.index:
                continue
            if not np.isclose(adj.iloc[xi] / t.close.iloc[xi], adj.iloc[en] / t.close.iloc[en], rtol=1e-3):
                continue                                               # split during the hold
            x[f"stock_{h}"] = adj.iloc[xi] / adj.iloc[en] - spy[sess[xi]] / spy[sess[en]]
            x[f"csp_{h}"], x[f"cc_{h}"] = leg_returns(t, en, xi, float(rates.get(sess[en], 0.0)), cfg.costs)
        rows.append(x)
    return pd.DataFrame(rows)


def summarize(ev):
    groups = {"all": ev.index == ev.index, "surprise > 0": ev.surprise > 0, "surprise < 0": ev.surprise < 0,
              "gap up": ev.gap > 0, "gap down": ev.gap < 0, "beat SPY on report": ev.rs > 0,
              "lagged SPY on report": ev.rs < 0, "volume z > 1": ev.volz > 1,
              "surprise>0 & beat SPY": (ev.surprise > 0) & (ev.rs > 0)}
    out = {}
    for name, m in groups.items():
        g = ev[m]
        row = {"n": len(g)}
        for h in HOLDS:
            s = g.get(f"stock_{h}", pd.Series(dtype=float)).dropna()
            row[f"stock_{h}"] = s.mean() * 100
            row[f"t_{h}"] = s.mean() / s.std() * np.sqrt(len(s)) if len(s) > 2 and s.std() else np.nan
            for leg in ("csp", "cc"):
                row[f"{leg}_{h}"] = g.get(f"{leg}_{h}", pd.Series(dtype=float)).mean() * 100
        out[name] = row
    return pd.DataFrame(out).T.rename_axis("group")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2020-03-02")
    ap.add_argument("--tickers", default=",".join(tk for tk in UNIVERSE if tk not in ("SPY", "QQQ", "IWM", "GLD")
                                                  and not tk.startswith("XL")))
    a = ap.parse_args()
    cfg = Config()
    spy = data.bars("SPY").adj_close
    rates = (data.fred("DTB3") / 100).asfreq("B").ffill().shift(1)   # every weekday; FRED daily posts the next day
    ev = pd.concat([study(tk, spy, cfg, rates, a.start) for tk in a.tickers.split(",")], ignore_index=True)
    out = OUT / "post_earnings"
    out.mkdir(parents=True, exist_ok=True)
    _dst = out / "events.csv"
    _tmp = str(_dst) + ".tmp"
    ev.to_csv(_tmp, index=False)
    os.replace(_tmp, _dst)
    t = summarize(ev)
    est = ev.dropna(subset=["eps_estimate", "eps_actual"])
    real = (ev.move.abs() / ev.straddle).dropna()
    md = ["# Post-earnings event study (Module 27)", "",
          f"Tickers {a.tickers}, reports from {a.start}. Entry at the close of the session after the report "
          "session; returns in % over the hold (stock = excess vs SPY; csp = % of strike; cc = % of spot, "
          "dividends ignored). t_h = t-stat of the stock excess. Generated by engine/experiments/post_earnings.py.", "",
          md_table(t, ".2f"), "",
          "## Implied vs realized report move", "",
          f"Reports with a straddle: {len(real)}; median |move| / straddle = {real.median():.2f}; "
          f"share of moves larger than the straddle = {(real > 1).mean():.2f}; median straddle {ev.straddle.median():.2%}, "
          f"median event move (two-expiry variance) {ev.event_move.median():.2%}.", "",
          "## EODHD EPS estimate check (point-in-time not verifiable from one source)", "",
          f"Reports {len(ev)}, with estimate {len(est)}; beat rate {(est.eps_actual > est.eps_estimate).mean():.2f}; "
          f"estimate == actual {(est.eps_actual == est.eps_estimate).mean():.2f}; median |surprise| "
          f"{ev.surprise.abs().median():.1f}%. A beat rate far above the ~70% industry norm, or many exact matches, "
          "would suggest revised (not as-of) estimates.", ""]
    _dst = out / "REPORT.md"
    _tmp = _dst.with_name(_dst.name + ".tmp")
    (_tmp).write_text("\n".join(md))
    os.replace(_tmp, _dst)
    print("\n".join(md))


if __name__ == "__main__":
    main()
