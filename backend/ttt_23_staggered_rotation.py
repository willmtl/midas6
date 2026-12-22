"""Items 23 (staggered rotation) and 24 (ranking confidence / incumbent hysteresis). The live accel-sector value engine
(rebalance_timing_study.py) cannot run in this checkout (config.py and sector_holdings.py are empty), so two fixed,
pre-declared rotation books stand in:
  ETF: 11 SPDR sector ETFs (DB closes, price only, XLC from 2018), score = 126-session return, hold top 3 equal weight.
  STK: PIT top 500 (delisted kept), score = 12-1 momentum, hold top 20 equal weight.
Monthly rebalance; signal at the close of the anchor session (first session on/after day 1, 8, 15 or 22 of the month),
traded at the next close; holdings drift between rebalances; 5 bp a side (ETF) / 10 bp (STK) on traded notional.
23: single-anchor books (each anchor) vs a staggered book (four independent quarter tranches, one per anchor).
    Timing sensitivity = spread of results across single anchors. Test: monthly return of staggered minus the mean of
    the single-anchor books (the expected value of picking one date at random) and minus the best/worst anchor.
24: on the day-1 anchor, incumbents are kept unless a challenger clears a margin: ETF score margin 0/2/5/10 points of
    126-session return; STK rank buffer (keep while ranked within top 20+b), b = 0/10/20/40. Turnover saved vs return.
IS 2020-2023, OOS 2024+; last full month Nov 2026."""
import numpy as np, pandas as pd, ttt_common as C

P = C.panel()
END = "2026-11-30"
def daily(px):
    return px.pct_change(fill_method=None).fillna(0).loc[:END]
def anchors(idx, day):
    s = pd.Series(idx, idx)
    a = s[s.dt.day >= day].groupby(s[s.dt.day >= day].dt.to_period("M")).min()
    return [idx.get_loc(x) for x in a.values]
def sim(R, targets, cost):
    """R: T x N daily returns; targets: {signal_index: weight vector}; executed at close of signal_index+1."""
    T, N = R.shape; w = np.zeros(N); out = np.zeros(T); turn = np.zeros(T)
    ex = {i + 1: v for i, v in targets.items() if i + 1 < T}
    for t in range(T):
        g = w * (1 + R[t]); tot = 1 + (w * R[t]).sum() if w.sum() else 1.0
        out[t] = tot - 1; w = g / tot if w.sum() else w
        if t in ex:
            tw = ex[t]; tr = np.abs(tw - w).sum(); turn[t] = tr; out[t] -= tr * cost; w = tw.copy()
    return out, turn
def topk(score, k, inc=None, margin=None, buf=None):
    s = score.copy(); ok = np.isfinite(s); w = np.zeros(len(s))
    if not ok.sum(): return w
    order = np.argsort(-np.where(ok, s, -np.inf)); top = list(order[:k])
    if inc is not None and (margin is not None or buf is not None):
        keep = [j for j in inc if ok[j] and ((margin is not None and s[j] >= s[order[k - 1]] - margin) or
                                              (buf is not None and np.where(order == j)[0][0] < k + buf))]
        new = [j for j in order if j not in keep][: max(0, k - len(keep))]
        top = (keep + new)[:k]
    w[top] = 1 / len(top); return w
def build(name):
    if name == "ETF":
        tk = ["XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "XLRE", "XLC"]
        px = C.closes(tk).reindex(P["close"].index).ffill()
        return px, daily(px), (px / px.shift(126) - 1) * 100, None, 3, .0005
    c = P["cf"]; sc = (c.shift(21) / c.shift(252) - 1).where(P["live"]) * 100
    return c, daily(c), sc, P["live"], 20, .0010


def run(name):
    px, R, sc, live, k, cost = build(name)
    idx = R.index; Rv = R.values; S = sc.loc[:END].values
    res, turns = {}, {}
    for day in (1, 8, 15, 22):
        tg = {i: topk(S[i], k) for i in anchors(idx, day) if i >= 252}
        r, tr = sim(Rv, tg, cost); res[f"day {day}"] = pd.Series(r, idx); turns[f"day {day}"] = pd.Series(tr, idx)
    res["staggered 4x25%"] = sum((1 + res[f"day {d}"]).cumprod() for d in (1, 8, 15, 22)) / 4
    res["staggered 4x25%"] = res["staggered 4x25%"].pct_change().fillna(0)
    turns["staggered 4x25%"] = sum(turns[f"day {d}"] for d in (1, 8, 15, 22)) / 4
    hyst, ht = {}, {}
    grid = [("margin", m) for m in (0, 2, 5, 10)] if name == "ETF" else [("buffer", b) for b in (0, 10, 20, 40)]
    for kind, v in grid:
        inc, tg = None, {}
        for i in anchors(idx, 1):
            if i < 252: continue
            w = topk(S[i], k, inc, margin=v if kind == "margin" else None, buf=v if kind == "buffer" else None)
            tg[i] = w; inc = list(np.nonzero(w)[0])
        r, tr = sim(Rv, tg, cost); hyst[f"{kind} {v}"] = pd.Series(r, idx); ht[f"{kind} {v}"] = pd.Series(tr, idx)
    return res, turns, hyst, ht

def mret(r):
    return (1 + r).groupby(r.index.to_period("M")).prod() - 1

def table(series, turns):
    lines = [C.MHEAD.replace("| book |", "| book (turnover x/yr) |")]
    for k, r in series.items():
        for lab, (a, b) in {"IS": C.IS, "OOS": C.OOS}.items():
            yrs = len(r[a:b]) / 252
            lines.append(C.fmt_metrics(f"{k} {lab}", r[a:b]))
        lines.append(f"| {k}: turnover {turns[k][C.IS[0]:].sum() / (len(r[C.IS[0]:]) / 252):.1f}x per year (sum of |weight changes|, buys + sells) |")
    return "\n".join(lines)

rows23, rows24, out23, out24 = [], [], [], []
for name in ("ETF", "STK"):
    res, turns, hyst, ht = run(name)
    res = {k: v[C.IS[0]:] for k, v in res.items()}; hyst = {k: v[C.IS[0]:] for k, v in hyst.items()}
    M = pd.DataFrame({k: mret(v) for k, v in res.items()})
    singles = M[[f"day {d}" for d in (1, 8, 15, 22)]]
    for lab, other in {"mean single": singles.mean(1), "worst single": singles.min(1), "day 1": singles["day 1"]}.items():
        d = M["staggered 4x25%"] - other
        rows23.append(dict(item=23, test=f"{name} staggered - {lab} (monthly)", d_is=d[:C.IS[1]].mean() * 100, t_is=C.tstat(d[:C.IS[1]]),
                           d_oos=d[C.OOS[0]:].mean() * 100, t_oos=C.tstat(d[C.OOS[0]:]), d_all=d.mean() * 100, t_all=C.tstat(d), nA=len(d), nB=np.nan))
    cagr = {k: C.metrics(v[a:b])["CAGR"] for k, v in res.items() for lab, (a, b) in [("x", C.IS)]}
    spread = pd.DataFrame({lab: {k: C.metrics(v[a:b])["CAGR"] for k, v in res.items()} for lab, (a, b) in {"IS": C.IS, "OOS": C.OOS}.items()})
    out23.append(f"### {name}\n\nCAGR % by anchor (timing sensitivity = range of single anchors):\n```\n{spread.round(2).to_string()}\n```\n\n" + table(res, turns))
    H = pd.DataFrame({k: mret(v) for k, v in hyst.items()}); base = H.columns[0]
    for c in H.columns[1:]:
        d = H[c] - H[base]
        rows24.append(dict(item=24, test=f"{name} {c} - {base} (monthly)", d_is=d[:C.IS[1]].mean() * 100, t_is=C.tstat(d[:C.IS[1]]),
                           d_oos=d[C.OOS[0]:].mean() * 100, t_oos=C.tstat(d[C.OOS[0]:]), d_all=d.mean() * 100, t_all=C.tstat(d), nA=len(d), nB=np.nan))
    out24.append(f"### {name}\n\n" + table(hyst, ht))
R23, R24 = C.judge(rows23), C.judge(rows24)
C.write("ttt_23_staggered_rotation", __doc__, "## Tests (monthly return difference, % per month)\n\n```\n" + R23.round(3).to_string() + "\n```\n\n" + "\n\n".join(out23) + "\n")
C.write("ttt_24_ranking_confidence", __doc__, "## Tests (monthly return difference vs no margin, % per month)\n\n```\n" + R24.round(3).to_string() + "\n```\n\n" + "\n\n".join(out24) + "\n")
