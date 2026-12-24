"""Rerun + perfect the Sharpe-3 lead "p4 + .5 earnings yield" (round 20) after the repaired_avail_dates fix.
Reuses sharpe3_factors.py (loads DB candles incl. delisted, EDGAR fundamentals) and sharpe3.py up to round 4 (w = live stack
"A+3D take 4x, wait", p4 = round-4 pick). Variants: quantile cut (.1/.2/.33), universe (top 500/1000/2000 by dollar volume),
leg (long/short, long minus SPY), rebalance (monthly, quarterly). Pick on 2020-03..2022 (the Sharpe-3 IS), judge on 2023+.
Writes nothing to the repo. Run (exec mounts the project folder): deck-stack exec backend -- python -c "$(cat sharpe3_ey_perfect.py)"
"""
import os, itertools
os.chdir("/app") if os.path.exists("/app/sharpe3.py") else None
src = open("sharpe3_factors.py").read().replace('"_eq_factor.csv"', '"/tmp/_eqf.csv"')
src = src.replace("nlargest(1000)", "nlargest(2000)").split("out = {}")[0]  # keep the top-2000 snapshot; weights rebuilt below
src = src.replace("for k in W:", "SNAP.append((d, sig['earnings yield'].copy(), DV.loc[d][uni].copy()))\n    for k in ():")
SNAP = []
exec(compile(src, "sharpe3_factors.py", "exec"))
import numpy as np, pandas as pd

SPYR = R["SPY"] if "SPY" in R else None
print("SPY in candles:", SPYR is not None)


def ey_book(cut, n_uni, leg, every):
    ws = []
    for j, (d, s, dv) in enumerate(SNAP):
        if j % every:
            continue
        s = s[dv.nlargest(n_uni).index].dropna()
        lo, hi = s.quantile(cut), s.quantile(1 - cut)
        w_ = pd.Series(0., index=s.index)
        w_[s >= hi] = 1 / (s >= hi).sum()
        if leg == "long/short":
            w_[s <= lo] = -1 / (s <= lo).sum()
        ws.append(w_.rename(d))
    Wt = pd.concat(ws, axis=1).T.fillna(0).reindex(C.index).ffill().shift().fillna(0).loc["2020-02-01":]
    turn = Wt.diff().abs().sum(1)
    x = (Wt * R.reindex(Wt.index)[Wt.columns].fillna(0)).sum(1) - turn * .001
    if leg == "long minus SPY":
        x = x - SPYR.reindex(x.index).fillna(0) - (Wt.sum(1) != 0) * 0  # hedge 1:1, hedge cost ignored (futures)
    return x


EYV = {}
for cut, n_uni, leg, every in itertools.product((.1, .2, .33), (500, 1000, 2000), ("long/short", "long minus SPY"), (1, 3)):
    if leg == "long minus SPY" and SPYR is None:
        continue
    EYV[(cut, n_uni, leg, "monthly" if every == 1 else "quarterly")] = ey_book(cut, n_uni, leg, every)
print("variants:", len(EYV))

CE, RE = C, R  # sharpe3.py reuses the names C, R
src2 = open("sharpe3.py").read().split("# round 5")[0]
exec(compile(src2, "sharpe3.py", "exec"))
sr = lambda x: x.mean() / x.std() * 252 ** .5
I, O = slice("2020-03-03", "2022"), slice("2023", None)


def blend(base, z, ks=(0, .25, .5, .75, 1)):
    kb = max(ks, key=lambda q: sr((base + q * z)[I]))
    return kb, base + kb * z


rows = []
for key, x in EYV.items():
    x = x.reindex(w.index).fillna(0)
    z = x * .1 / (x[I].std() * 252 ** .5)
    kb, bl = blend(p4, z)
    ks, bs = blend(w, z)
    o = bl[O]
    rows.append(dict(cut=key[0], uni=key[1], leg=key[2], rebal=key[3], S_IS=round(sr(z[I]), 2), S_OOS=round(sr(z[O]), 2), corr_p4=round(z.corr(p4), 2),
                     corr_stack=round(z.corr(w), 2), k_p4=kb, p4_IS=round(sr(bl[I]), 2), p4_OOS=round(sr(o), 2), p4_OOS_ex10=round(sr(o.drop(o.nlargest(10).index)), 2),
                     k_stack=ks, stack_IS=round(sr(bs[I]), 2), stack_OOS=round(sr(bs[O]), 2)))
T = pd.DataFrame(rows)
pd.set_option("display.width", 250)
print(f"\np4 alone IS {sr(p4[I]):.2f} OOS {sr(p4[O]):.2f} ex10 {sr(p4[O].drop(p4[O].nlargest(10).index)):.2f} | stack alone IS {sr(w[I]):.2f} OOS {sr(w[O]):.2f}")
print(T.sort_values("p4_IS", ascending=False).to_string(index=False))

# original cell (cut .2, top 1000, long/short, monthly, k .5) and the IS pick: tails, by year, CAGR/DD of the stack blend
st3 = lambda x: (round(((1 + x).prod() ** (252 / len(x)) - 1) * 100, 1), round(sr(x), 2), round(((1 + x).cumprod() / (1 + x).cumprod().cummax() - 1).min() * 100, 1))
best = tuple(T.sort_values("p4_IS", ascending=False).iloc[0][["cut", "uni", "leg", "rebal"]])
for key in ((.2, 1000, "long/short", "monthly"), best):
    x = EYV[key].reindex(w.index).fillna(0)
    z = x * .1 / (x[I].std() * 252 ** .5)
    print(f"\n== {key} ==  standalone by year {dict((y, round(sr(v), 2)) for y, v in z['2020-03-03':].groupby(z['2020-03-03':].index.year))}")
    for lab, base in (("p4", p4), ("stack", w)):
        for k in (0, .25, .5, 1):
            b = base + k * z
            print(f"  {lab} + {k} EY: all {st3(b['2020-03-03':])} IS {st3(b[I])} OOS {st3(b[O])} OOS ex10 {sr(b[O].drop(b[O].nlargest(10).index)):.2f} weekly OOS {sr(b[O].resample('W').sum()) / 252 ** .5 * 52 ** .5:.2f}")
    # placebo: shuffle the EY ranks within each snapshot (same names, same counts) 200x, p4 + .5 OOS
    sims = []
    rs = np.random.default_rng(1)
    for _ in range(100):
        ws = []
        for d, s, dv in SNAP:
            s = s[dv.nlargest(key[1]).index].dropna()
            s = pd.Series(rs.permutation(s.to_numpy().copy()), index=s.index)
            lo, hi = s.quantile(key[0]), s.quantile(1 - key[0])
            w_ = pd.Series(0., index=s.index); w_[s >= hi] = 1 / (s >= hi).sum(); w_[s <= lo] = -1 / (s <= lo).sum()
            ws.append(w_.rename(d))
        Wt = pd.concat(ws, axis=1).T.fillna(0).reindex(CE.index).ffill().shift().fillna(0).loc["2020-02-01":]
        xx = ((Wt * RE.reindex(Wt.index)[Wt.columns].fillna(0)).sum(1) - Wt.diff().abs().sum(1) * .001).reindex(w.index).fillna(0)
        zz = xx * .1 / (xx[I].std() * 252 ** .5)
        sims.append(sr((p4 + .5 * zz)[O]))
    real = sr((p4 + .5 * z)[O])
    print(f"  placebo (shuffled EY ranks, 100x, L/S quintile): p4 + .5 OOS real {real:.2f}, random 50/95th {np.percentile(sims, 50):.2f} / {np.percentile(sims, 95):.2f}, p {(np.array(sims) >= real).mean():.2f}")
    if key == best:
        break
