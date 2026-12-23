"""Research Q3: does intraday IV timing beat a fixed entry time for selling a ~25-delta, ~30-DTE cash-secured
put? Every rule sells the same kind of contract (|delta| nearest 0.25 in the expiry nearest 30 DTE chosen at
the prior close), at the 5-minute NBBO bid, held to expiry (assigned if ITM at the expiration close).

Rules: fixed 10:00, fixed 15:45 (~ the daily backtest), directional (first VWAP reclaim after a dip),
IV z > 1 / 2 / 3 (matched slot+delta+DTE bucket vs the previous 20 sampled sessions), peak-then-contract
(IV turns down after a z>1 high), IV > HAR-RV forecast. A rule that never triggers = missed trade.
Sampling every --every sessions bounds ThetaData calls (one whole-chain 5m request per sample).
  deck-stack exec backend -- python -m engine.experiments.iv_timing --tickers SPY,AAPL,NVDA,MSFT --start 2021-01-04"""
import os
import argparse
import datetime as dt
from pathlib import Path
import numpy as np
import pandas as pd
from engine import data, vol, indicators as ind
from engine.config import Config
from engine.run import md_table

OUT = Path(__file__).resolve().parent.parent / "reports" / "iv_timing"
SLOTS = [f"{h:02d}:{m:02d}" for h in range(9, 16) for m in range(0, 60, 5) if "09:35" <= f"{h:02d}:{m:02d}" <= "15:55"]


def slot_series(tk, day, exp, rate, costs):
    """Per 5-minute slot: the ~25-delta put (strike, bid, ask, iv, |delta|) plus spot and session VWAP."""
    q = data.chain_5m(tk, day, exp)
    b = data.bars_5m(tk, day)
    if q.empty or b.empty:
        return None
    px = b.close.copy()
    px.index = px.index + pd.Timedelta(minutes=5)                 # price known at the end of each bar
    vw = ind.vwap(b)
    vw.index = vw.index + pd.Timedelta(minutes=5)
    q = q[(q.right == "P") & (q.bid > 0) & (q.ask >= q.bid)]
    q = q[(q.ask - q.bid) <= costs.max_spread_pct * (q.bid + q.ask) / 2 + 0.05]
    q = q[q.timestamp.isin(px.index)]
    if q.empty:
        return None
    q = q.assign(S=px.reindex(q.timestamp).to_numpy(), vwap=vw.reindex(q.timestamp).to_numpy())
    T = (pd.Timestamp(exp).tz_localize("America/New_York") + pd.Timedelta(hours=16) - q.timestamp).dt.total_seconds() / vol.YEAR_SECONDS
    q = q.assign(T=T.to_numpy())
    q["iv"] = vol.implied_vol((q.bid + q.ask) / 2, q.S, q.strike, q["T"], "P", rate)
    q = q.dropna(subset=["iv"])
    q["ad"] = np.abs(vol.bs_delta(q.S, q.strike, q["T"], q.iv, "P", rate))
    q = q[(q.ad >= 0.18) & (q.ad <= 0.32)]
    if q.empty:
        return None
    best = q.loc[(q.ad - 0.25).abs().groupby(q.timestamp).idxmin()]
    best["slot"] = best.timestamp.dt.strftime("%H:%M")
    return best.set_index("slot")[["strike", "bid", "ask", "iv", "ad", "S", "vwap", "T"]]


def choose(rule, s, z, rvf):
    """Slot index chosen by a rule for one session, or None (missed)."""
    slots = list(s.index)
    after10 = [k for k in slots if k >= "10:00"]
    if rule == "fixed_1000":
        return "10:00" if "10:00" in s.index else None
    if rule == "fixed_1545":
        return "15:45" if "15:45" in s.index else None
    if rule == "directional":                                       # dip below VWAP, then reclaim
        below = False
        for k in after10:
            if s.S[k] < s.vwap[k]:
                below = True
            elif below:
                return k
        return None
    if rule.startswith("z>"):
        th = float(rule[2:])
        return next((k for k in after10 if z.get(k, np.nan) > th), None)
    if rule == "peak_contract":
        peak = -np.inf
        for a, b in zip(slots, slots[1:]):
            peak = max(peak, s.iv[a])
            if b >= "10:00" and z.get(a, np.nan) > 1 and s.iv[a] >= peak and s.iv[b] < s.iv[a]:
                return b
        return None
    if rule == "iv_gt_rv":
        return next((k for k in after10 if s.iv[k] > rvf), None) if np.isfinite(rvf) else None
    raise ValueError(rule)


RULES = ["fixed_1000", "fixed_1545", "directional", "z>1", "z>2", "z>3", "peak_contract", "iv_gt_rv"]


def run_ticker(tk, start, end, every, cfg, rates):
    b = data.bars(tk)
    sessions = [d for d in b.index if d >= pd.Timestamp(start) and (end is None or d <= pd.Timestamp(end))]
    rvf = vol.har_rv_forecast(b["adj_close"])
    years = range(sessions[0].year, min(sessions[-1].year + 1, dt.date.today().year) + 1)
    ch = pd.concat([data.chain_eod(tk, y) for y in years], ignore_index=True)
    ch = ch[ch.right == "P"]
    exps_by_day = ch.groupby("date").expiration.unique()
    paths = {k: g.set_index("date")[["bid", "ask"]] for k, g in ch.groupby(["expiration", "strike"])}
    idx = {d: i for i, d in enumerate(b.index)}
    samples = []
    for d in sessions[::every]:
        i = idx[d]
        if i == 0:                                                  # no prior close to choose from
            continue
        p = b.index[i - 1]
        exps = exps_by_day.get(p)
        if exps is None:
            continue
        exps = pd.DatetimeIndex(exps)
        exp = exps[np.argmin(np.abs((exps - d).days - 30))]
        if exp not in idx:                                          # expiry not yet settled in the data
            continue
        if not np.isclose(b.adj_close[exp] / b.close[exp], b.adj_close[d] / b.close[d], rtol=1e-3):
            continue                                                # split during the hold: strike units change
        s = slot_series(tk, d.date(), exp.date(), float(rates.asof(p)) if p >= rates.index[0] else 0.0, cfg.costs)   # asof: a FRED holiday (stocks open) is not a 0% rate
        if s is not None:
            samples.append((d, p, exp, s))
    if not samples:
        return pd.DataFrame(columns=["tk", "day", "rule", "traded"])
    # matched-bucket z (one delta bucket by construction, DTE bucket varies a little)
    long = pd.concat([s.assign(session=d, slot=s.index, right="P", dbucket=2,
                               tbucket=vol.bucket(s["T"].to_numpy() * 365, cfg.iv.dte_buckets))
                      for d, _, _, s in samples], ignore_index=True).sort_values(["session", "slot"])
    long["z"] = vol.iv_zscore(long, cfg.iv.lookback_sessions, cfg.iv.min_samples, cfg.iv.robust, smooth=0).to_numpy()
    zmap = {d: g.set_index("slot").z.to_dict() for d, g in long.groupby("session")}
    fee = cfg.costs.option_per_contract / 100
    trades = []
    for d, p, exp, s in samples:
        for rule in RULES:
            k = choose(rule, s, zmap.get(d, {}), rvf.get(p, np.nan))
            if k is None:
                trades.append(dict(tk=tk, day=d, rule=rule, traded=False))
                continue
            K, bid = s.strike[k], s.bid[k]
            S_exp = b.close[exp]
            path = paths.get((exp, K))
            path = path[(path.index > d) & (path.index <= exp)] if path is not None else pd.DataFrame(columns=["ask"])
            trades.append(dict(tk=tk, day=d, rule=rule, traded=True, slot=k, strike=K,
                               prem_bp=bid / K * 1e4, pnl_bp=(bid - fee - max(0.0, K - S_exp)) / K * 1e4,
                               assigned=S_exp < K, mae_bp=max(0.0, (path.ask.max() - bid) / K * 1e4) if len(path) else np.nan,
                               mfe_bp=max(0.0, (bid - path.ask.min()) / K * 1e4) if len(path) else np.nan))
    return pd.DataFrame(trades)


def summarize(tr):
    rows = {}
    base = tr[(tr.rule == "fixed_1000") & tr.traded].set_index(["tk", "day"])
    for rule in RULES:
        g = tr[tr.rule == rule]
        t = g[g.traded]
        paired = t.set_index(["tk", "day"]).prem_bp.sub(base.prem_bp).dropna()
        pp = t.set_index(["tk", "day"]).pnl_bp.sub(base.pnl_bp).dropna()
        rows[rule] = dict(samples=len(g), missed=1 - g.traded.mean(), prem_bp=t.prem_bp.mean(), pnl_bp=t.pnl_bp.mean(),
                          win=(t.pnl_bp > 0).mean(), assigned=t.assigned.mean(), mae_bp=t.mae_bp.mean(),
                          mfe_bp=t.mfe_bp.mean(), d_prem_vs_1000=paired.mean(),
                          t_prem=paired.mean() / paired.std() * np.sqrt(len(paired)) if len(paired) > 2 and paired.std() else np.nan,
                          d_pnl_vs_1000=pp.mean(),
                          t_pnl=pp.mean() / pp.std() * np.sqrt(len(pp)) if len(pp) > 2 and pp.std() else np.nan)
    return pd.DataFrame(rows).T.rename_axis("rule")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tickers", default="SPY,AAPL,NVDA,MSFT")
    ap.add_argument("--start", default="2021-01-04")
    ap.add_argument("--end")
    ap.add_argument("--every", type=int, default=5)
    a = ap.parse_args()
    cfg = Config()
    rates = (data.fred("DTB3") / 100).ffill().shift(1)   # FRED posts a day's rate the next business day: not known at p's 10:00 fill on d
    tr = pd.concat([run_ticker(tk, a.start, a.end, a.every, cfg, rates) for tk in a.tickers.split(",")], ignore_index=True)
    OUT.mkdir(parents=True, exist_ok=True)
    _dst = OUT / "trades.csv"
    _tmp = str(_dst) + ".tmp"
    tr.to_csv(_tmp, index=False)
    os.replace(_tmp, _dst)
    t = summarize(tr)
    md = ["# Q3 intraday IV timing (cash-secured ~25-delta put, ~30 DTE, held to expiry)", "",
          f"Tickers {a.tickers}, sessions from {a.start}, one sample every {a.every} sessions. Entry at the 5-minute "
          "NBBO bid; P&L net of 0.65/contract; bp of strike (collateral). Paired columns = same ticker-day vs "
          "fixed 10:00 (premium t-stat). Generated by engine/experiments/iv_timing.py.", "", md_table(t, ".3f"), ""]
    _dst = OUT / "REPORT.md"
    _tmp = _dst.with_name(_dst.name + ".tmp")
    (_tmp).write_text("\n".join(md))
    os.replace(_tmp, _dst)
    print("\n".join(md))


if __name__ == "__main__":
    main()
