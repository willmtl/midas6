"""Research Q3: does intraday IV timing beat a fixed entry time for selling a ~25-delta, ~30-DTE cash-secured
put? Every rule sells the same kind of contract (|delta| nearest 0.25 in the expiry nearest 30 DTE chosen at
the prior close), at the 5-minute NBBO bid, held to expiry (assigned if ITM at the expiration close).

Rules: fixed 10:00, fixed 15:45 (~ the daily backtest), directional (first VWAP reclaim after a dip),
IV z > 1 / 2 / 3 (matched slot+delta+DTE bucket vs the previous 20 sampled sessions), peak-then-contract
(IV turns down after a z>1 high), IV > HAR-RV forecast. Separate unavailable inputs from eligible rules that never trigger.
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
    b = b.sort_index()
    px = b.close.copy()
    px.index = px.index + pd.Timedelta(minutes=5)                 # price known at the end of each bar
    vw = ind.vwap(b)
    vw.index = vw.index + pd.Timedelta(minutes=5)
    q = q[(q.right == "P") & (q.bid > 0) & (q.ask >= q.bid) & np.isfinite(q.ask) & (q.strike > 0)]
    q = q[(q.ask - q.bid) <= costs.max_spread_pct * (q.bid + q.ask) / 2 + 0.05]
    q = q[q.timestamp.isin(px.index)]
    if q.empty:
        return None
    q = q.assign(S=px.reindex(q.timestamp).to_numpy(), vwap=vw.reindex(q.timestamp).to_numpy())
    q = q.assign(T=vol.year_frac(q.timestamp, exp))
    q["iv"] = vol.implied_vol((q.bid + q.ask) / 2, q.S, q.strike, q["T"], "P", rate)
    q = q.dropna(subset=["iv"])
    q["ad"] = np.abs(vol.bs_delta(q.S, q.strike, q["T"], q.iv, "P", rate))
    q = q[(q.ad >= 0.18) & (q.ad <= 0.32)]
    if q.empty:
        return None
    # Tie-break by spread and strike, independent of vendor row order.
    best = (q.assign(distance=(q.ad - .25).abs(), width=q.ask - q.bid)
            .sort_values(["timestamp", "distance", "width", "strike", "bid"])
            .drop_duplicates("timestamp").copy())
    best["slot"] = best.timestamp.dt.strftime("%H:%M")
    return best.set_index("slot")[["strike", "bid", "ask", "iv", "ad", "S", "vwap", "T"]]


def choose(rule, s, z, rvf):
    """Slot index chosen by a rule for one session, or None (missed)."""
    slots = sorted(s.index)
    after10 = [k for k in slots if k >= "10:00"]
    if rule == "fixed_1000":
        return "10:00" if "10:00" in s.index else None
    if rule == "fixed_1545":
        return "15:45" if "15:45" in s.index else None
    if rule == "directional":                                       # dip below VWAP, then reclaim
        below = False
        for k in after10:
            if not (np.isfinite(s.S[k]) and np.isfinite(s.vwap[k])):
                continue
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


COLUMNS = ["tk", "day", "rule", "traded", "status", "expiry", "slot", "strike",
           "prem_bp", "pnl_bp", "assigned", "mae_bp", "mfe_bp", "path_marks"]


def unavailable(rule, s, z, forecast):
    """A missing observation cannot establish that a rule chose to wait."""
    slots = sorted(k for k in s.index if k >= "10:00")
    if rule.startswith("fixed_"):
        return "missing_fixed_slot"
    if not slots:
        return "no_decision_slots"
    if rule == "iv_gt_rv" and not np.isfinite(forecast):
        return "no_forecast"
    if rule.startswith("z>") and not any(np.isfinite(z.get(k, np.nan)) for k in slots):
        return "no_zscore"
    if rule == "peak_contract":
        all_slots = sorted(s.index)
        if not any(b >= "10:00" and np.isfinite(z.get(a, np.nan))
                   for a, b in zip(all_slots, all_slots[1:])):
            return "no_peak_pair"
    if rule == "directional" and not np.isfinite(s.loc[slots, "vwap"]).any():
        return "no_vwap"
    return "no_trigger"


def rate_at(rates, p):
    """T-bill rate known at session p: last value on or before p for a Series (a FRED holiday, stocks open, is not a 0% rate); dict lookup otherwise."""
    if isinstance(rates, pd.Series):
        return float(rates.asof(p)) if len(rates) and p >= rates.index[0] else 0.0
    return float(rates.get(p, 0.0))


def run_ticker(tk, start, end, every, cfg, rates):
    if every < 1:
        raise ValueError("every must be positive")
    b = data.bars(tk).sort_index()
    sessions = [d for d in b.index if d >= pd.Timestamp(start) and (end is None or d <= pd.Timestamp(end))][::every]
    if not sessions:
        return pd.DataFrame(columns=COLUMNS)
    rvf = vol.har_rv_forecast(b["adj_close"])
    idx = {d: i for i, d in enumerate(b.index)}
    prior = b.index[max(0, idx[sessions[0]] - 1)]
    years = range(prior.year, min(sessions[-1].year + 1, dt.date.today().year) + 1)
    ch = pd.concat([data.chain_eod(tk, y) for y in years], ignore_index=True)
    ch = ch[ch.right == "P"]
    exps_by_day = ch.groupby("date").expiration.unique()
    marks = ch[(ch.bid >= 0) & (ch.ask >= ch.bid) & (ch.ask > 0) & np.isfinite(ch.ask)]
    paths = {k: g.groupby("date").ask.median() for k, g in marks.groupby(["expiration", "strike"])}
    samples, history, trades = [], [], []

    def skip(day, reason, expiry=None):
        trades.extend(dict(tk=tk, day=day, rule=r, traded=False, status=reason, expiry=expiry) for r in RULES)

    for d in sessions:
        i = idx[d]
        if i == 0:
            skip(d, "no_prior_close")
            continue
        p = b.index[i - 1]
        expiries = pd.DatetimeIndex(exps_by_day.get(p, [])).dropna().sort_values()
        # Same tolerance as the engine picker at a 30-day target.
        eligible = [x for x in expiries if abs((x - d).days - 30) <= 15]
        if not eligible:
            skip(d, "no_target_expiry")
            continue
        exp = min(eligible, key=lambda x: abs((x - d).days - 30))
        s = slot_series(tk, d.date(), exp.date(), rate_at(rates, p), cfg.costs)
        if s is None or s.empty:
            skip(d, "no_slots", exp)
            continue
        # Later settlement availability must not decide which past IV observations are known.
        history.append(s.assign(session=d, slot=s.index, right="P", dbucket=2,
                                tbucket=vol.bucket(s["T"].to_numpy() * 365, cfg.iv.dte_buckets)))
        if exp not in idx:
            skip(d, "unsettled", exp)
            continue
        if not all(0 < x < np.inf for x in (b.close[exp], b.adj_close[exp], b.close[d], b.adj_close[d])):
            skip(d, "invalid_settlement", exp)
            continue
        if not np.isclose(b.adj_close[exp] / b.close[exp], b.adj_close[d] / b.close[d], rtol=1e-3):
            skip(d, "changed_basis", exp)
            continue
        samples.append((d, p, exp, s))
    if samples:
        long = pd.concat(history, ignore_index=True).sort_values(["session", "slot"])
        long["z"] = vol.iv_zscore(long, cfg.iv.lookback_sessions, cfg.iv.min_samples, cfg.iv.robust,
                                  smooth=0, sessions=sessions)
        zmap = {d: g.set_index("slot").z.to_dict() for d, g in long.groupby("session")}
    fee = cfg.costs.option_per_contract / 100
    for d, p, exp, s in samples:
        z, forecast = zmap[d], rvf.get(p, np.nan)
        for rule in RULES:
            k = choose(rule, s, z, forecast)
            if k is None:
                trades.append(dict(tk=tk, day=d, rule=rule, traded=False, expiry=exp,
                                   status=unavailable(rule, s, z, forecast)))
                continue
            K, bid = s.strike[k], s.bid[k]
            S_exp = b.close[exp]
            path = paths.get((exp, K))
            asks = path[(path.index > d) & (path.index <= exp)] if path is not None else None
            n = len(asks) if asks is not None else 0
            trades.append(dict(tk=tk, day=d, rule=rule, traded=True, status="traded", expiry=exp, slot=k, strike=K,
                               prem_bp=bid / K * 1e4, pnl_bp=(bid - fee - max(0.0, K - S_exp)) / K * 1e4,
                               assigned=float(S_exp < K), path_marks=n,
                               mae_bp=max(0.0, (asks.max() - bid) / K * 1e4) if n else np.nan,
                               mfe_bp=max(0.0, (bid - asks.min()) / K * 1e4) if n else np.nan))
    return pd.DataFrame(trades, columns=COLUMNS).sort_values("day", kind="stable").reset_index(drop=True)


def summarize(tr):
    rows = {}
    tr = tr.reindex(columns=COLUMNS)
    base = tr[(tr.rule == "fixed_1000") & tr.traded.eq(True)].set_index(["tk", "day"])
    for rule in RULES:
        g = tr[tr.rule == rule]
        t = g[g.traded.eq(True)]
        misses = int(g.status.eq("no_trigger").sum())
        eligible = len(t) + misses
        paired = t.set_index(["tk", "day"]).prem_bp.sub(base.prem_bp).dropna()
        pp = t.set_index(["tk", "day"]).pnl_bp.sub(base.pnl_bp).dropna()
        rows[rule] = dict(samples=len(g), unavailable=len(g)-eligible, trades=len(t), pairs=len(pp),
                          missed=misses / eligible if eligible else np.nan,
                          prem_bp=t.prem_bp.mean(), pnl_bp=t.pnl_bp.mean(),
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
          "fixed 10:00 when both traded. The t-statistics assume independence and are descriptive only.", "",
          "Missed = no trigger / eligible observations. Unavailable inputs and unresolved outcomes are excluded. "
          "Excursions use valid end-of-day asks after the entry date. See trades.csv for coverage and status.", "",
          md_table(t, ".3f"), ""]
    _dst = OUT / "REPORT.md"
    _tmp = _dst.with_name(_dst.name + ".tmp")
    (_tmp).write_text("\n".join(md))
    os.replace(_tmp, _dst)
    print("\n".join(md))


if __name__ == "__main__":
    main()
