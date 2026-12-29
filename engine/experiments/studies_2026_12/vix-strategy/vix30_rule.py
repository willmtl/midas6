"""Round 7: the VIX>30 buy rule: episodes, thresholds, holding periods, and as an overlay (more QQQ / 3x QQQ / puts->stock).
Signal at close t, position from close t+1. Usage: python vix30_rule.py DATA_DIR"""
import sys, pathlib, numpy as np, pandas as pd
src = (pathlib.Path(__file__).parent / "vix_buy_scan.py").read_text().split("m20, sd20")[0].replace("OUT = sys.argv[1:3]", "OUT = sys.argv[1], ''")
exec(compile(src, "scan", "exec"))
nd, qa = load("NDX").reindex(ix), load("QQQ"); irx = load("IRX").reindex(ix).ffill() / 25200
# episodes: first close >30 after 60 sessions without one; enter next close, hold 60 sessions
def episodes(th, H=60, px=nd, gap=60):
    hit = (v > th).values; last = -999; out = []
    for i in np.flatnonzero(hit):
        if i - last > gap and i + 1 < len(ix) and not np.isnan(px.iloc[i + 1]):
            j = min(i + 1 + H, len(ix) - 1); w = px.iloc[i + 1:j + 1]; out.append((ix[i].date(), v.iloc[i], 100 * (w.iloc[-1] / w.iloc[0] - 1), 100 * (w.min() / w.iloc[0] - 1), j - i - 1))
        last = i if i - last > gap else last
    return pd.DataFrame(out, columns=["first_close_above", "vix", "ret", "worst_dip", "days"])
e = episodes(30); print("Nasdaq-100, one buy per 60 sessions, first close >30\n", e.round(1).to_string())
print("\nthreshold x hold (Nasdaq-100): buys / mean return / win rate; base = any-day mean")
for H in (20, 60, 120, 250):
    base = 100 * (nd.shift(-H) / nd - 1).mean(); print(H, "base %.1f |" % base, " ".join(f">{t}: {len(x)}/{x.ret.mean():.1f}/{(x.ret > 0).mean():.0%}" for t in (22, 25, 28, 30, 35, 40) for x in [episodes(t, H, gap=H)]))
def met(r): r = r.dropna(); e = (1 + r).cumprod(); x = r - irx.reindex(r.index); return f"cagr {100 * (e.iloc[-1]**(252 / len(r)) - 1):.1f} sharpe {x.mean() / x.std() * 252**.5:.2f} dd {100 * (e / e.cummax() - 1).min():.0f}"
rq = nd.pct_change(); r3 = 3 * rq - 2 * irx - .0095 / 252 - .0004; rng = np.random.default_rng(0)
def on(th, H): return (v > th).astype(float).rolling(H, min_periods=1).max().shift(2).fillna(0)   # signal t, enter close t+1, first return t+2
def sh(r): x = r - irx.reindex(r.index); return x.mean() / x.std()
print()
for lab, lo, hi in (("1990-2012", "1990", "2013"), ("2013-2026", "2013", "2100"), ("all", "1990", "2100")):
    S = lambda s: s[(s.index >= lo) & (s.index < hi)]
    print(lab, "\n  hold Nasdaq-100:", met(S(rq)), "\n  hold 3x:", met(S(r3)))
    for th, H in ((25, 60), (30, 20), (30, 60), (30, 120), (35, 60)):
        w = on(th, H); f = lambda w: rq * (1 - w / 3) + r3 * w / 3
        a = f(w); m = f(pd.Series(S(w).mean(), ix)); s0 = S(w).values
        P = [sh(pd.Series(S(rq).values * (1 - u / 3) + S(r3).values * u / 3, S(rq).index)) for u in (np.roll(s0, o) for o in rng.integers(100, len(s0) - 100, 400))]
        print(f"  1/3 of account to 3x fund, {H}d after VIX>{th} (on {s0.mean():.0%}):", met(S(a)), "| same average leverage always:", met(S(m)), f"| p {np.mean(np.array(P) >= sh(S(a))):.3f}")
        if (th, H) == (30, 60): print("  only own Nasdaq in window, else cash:", met(S(rq * w + irx * (1 - w))))
# puts vs stock after VIX>30
g = {"__name__": "x"}; exec(compile((pathlib.Path(__file__).parent / "vix_put_timing.py").read_text().split("pd.set_option")[0].replace("OUT = sys.argv[1], sys.argv[2]", "OUT = sys.argv[1], ''"), "t", "exec"), g)
d = g["df"].dropna(subset=["VXN", "IRX"]); ent, M = g["ladder"](d); q = d.q.values; H = 20
put = 100 * M.sum(1); st = np.array([100 * (q[i + H] / q[i] - 1) for i in ent]); w = d.VIX.values[ent]; half = d.index[ent] < "2013"
print("\n28-day QQQ 0.30-delta put (model) vs just owning QQQ, by VIX at entry")
for lo, hi in ((0, 15), (15, 20), (20, 25), (25, 30), (30, 100)):
    k = (w >= lo) & (w < hi); print(f"VIX {lo}-{hi}: weeks {k.sum()} put {put[k].mean():.2f} stock {st[k].mean():.2f} | before 2013 {put[k & half].mean():.2f}/{st[k & half].mean():.2f} | since {put[k & ~half].mean():.2f}/{st[k & ~half].mean():.2f}")
