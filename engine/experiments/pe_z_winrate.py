"""How far can the win rate of the P/E z + RSI-over-30 swing go, and what does it cost? Limit sell at a target (real intraday highs, open if it
gaps over), else the close at 30 calendar days; combined with the filters that passed pe_z_rsi_filters.py and an optional second buy.
Settings are ranked on entries to 2019 and read on 2020+. Benchmark for each target: the same exit on ordinary members. 15 bp a side.
  python -I engine/experiments/pe_z_winrate.py engine/.cache/pe_z engine/.cache/sse/SPY.json engine/.cache/sse/VIX.json"""
import contextlib, io, itertools, json, os, sys
import numpy as np
import pandas as pd

with contextlib.redirect_stdout(io.StringIO()): exec(open('engine/experiments/pe_z_rsi_filters.py', encoding='utf-8').read().split("print(f'base z")[0])
O_, Hi_, Lo_ = (np.full(V.shape, np.nan) for _ in range(3)); have = np.zeros(V.shape[1], bool)
for c, t in enumerate(X.columns):
    f = f'{P}/ohlc/{t}.json'
    if not os.path.exists(f): continue
    j = json.load(open(f)); d = pd.DataFrame({k: j[k] for k in 'aohlc'}, pd.to_datetime(j['t'], unit='s').normalize(), dtype=float); d = d[~d.index.duplicated(keep='last')].reindex(ix); k = d.a / d.c; O_[:, c], Hi_[:, c], Lo_[:, c] = (d.o * k).values, (d.h * k).values, (d.l * k).values; have[c] = True
# V (closes) and OHLC come from two downloads: rescale OHLC to V's adjustment


def trade(a, c, tg, add):   # returns net return on money committed, exit row, worst mark on the full planned position
    e = cap[a]; p0 = V[a, c]; units, cost = 1., p0; w = 0.
    for j in range(a + 1, e + 1):
        lim = cost / units * (1 + tg) if tg else np.inf
        if O_[j, c] >= lim: return O_[j, c] / (cost / units) - 1.003, j, w
        if add and units == 1 and Lo_[j, c] <= p0 * (1 - add): units, cost = 2., p0 + min(O_[j, c], p0 * (1 - add)); w = min(w, Lo_[j, c] / (cost / units) - 1); continue   # no target fill on the add day (order of prices unknown)
        if Hi_[j, c] >= lim: return tg - .003, j, w
        w = min(w, V[j, c] / (cost / units) - 1)
    return V[e, c] / (cost / units) - 1.003, e, w


def frame(sg, tg, add=None):
    o = []
    for i, c in sg:
        a = i + 1; z, j, w = trade(a, c, tg, add); o.append((ix[i], z, z - (sp[j] / sp[a] - 1), j - a, w))
    return pd.DataFrame(o, columns=['d', 'r', 'x', 'h', 'w']).dropna(subset=['r'])


SG_ = {lv: [(i, c) for i, c in sorted(fire(entries(Z, lv), base)[0]) if ix[i + 1] + pd.Timedelta(days=30) <= ix[-1] and have[c]] for lv in (-2, -2.5)}
vol35 = (vol >= .35).values; F2 = {'fresh 1y low': FL['fresh 1y low in last 10 sessions'], '>30% off high': FL['stock down > 30% from 1y high'], 'volatile': vol35, 'fell >10% in 10d': FL['fell > 10% in last 10 sessions']}
def desc(t): return f'n{len(t):3d} win {(t.r > 0).mean() * 100:3.0f}% mean {t.r.mean() * 100:+.1f}% vsSPY {t.x.mean() * 100:+.1f}% worst {t.r.min() * 100:3.0f}% {t.h.mean():.0f}d' if len(t) else 'n0'
rng = np.random.default_rng(3); okm = (M & (Z > -.5)).astype(float).reindex(ix, method='ffill').fillna(0).values > 0; volm = vol.values
ref = []   # ordinary member on the same dates with similar volatility (nearest of the not-cheap members)
for i, c in SG_[-2]:
    k = np.flatnonzero(okm[i] & have & np.isfinite(V[i + 1])); k = k[np.argsort(np.abs(volm[i, k] - volm[i, c]))[:10]]; ref += [(i, x) for x in k]
TG = (.01, .02, .03, .04, .05, .07, .10, None); lab = lambda g: f'+{g * 100:.0f}%' if g else 'none'
print('\n=== 1. target alone, z <= -2.5 | z <= -2 | ordinary stocks of the same volatility on the same dates')
for g in TG: print(f'{lab(g):5s}', ' | '.join(desc(frame(s, g)) for s in (SG_[-2.5], SG_[-2], ref)))
print('\n=== 2. filter combinations x target x second buy: ranked on win rate to 2019 with mean vs SPY > +1% and n >= 15, read on 2020+')
rows = []
for lv in SG_:
    for r_ in (0, 1, 2, 3):
        for fs in itertools.combinations(F2, r_):
            s = [(i, c) for i, c in SG_[lv] if all(F2[f][i, c] for f in fs)]
            for g in TG:
                for add in (None, .08):
                    t = frame(s, g, add); a, b = t[t.d < '2020'], t[t.d >= '2020']
                    if len(a) >= 15 and len(b) >= 15: rows.append(dict(lv=lv, f=' + '.join(fs) or 'no filter', tg=lab(g), add='add at -8%' if add else '', wa=(a.r > 0).mean(), xa=a.x.mean(), wb=(b.r > 0).mean(), xb=b.x.mean(), A=desc(a), B=desc(b), w=(t.r > 0).mean(), mw=t.r.min(), n=len(t), m=t.r.mean(), x=t.x.mean()))
D_ = pd.DataFrame(rows); print(len(D_), 'settings; ', (D_.wa >= .9).sum(), 'reach 90% to 2019,', (D_.wb >= .9).sum(), 'on 2020+,', ((D_.wa >= .9) & (D_.wb >= .9)).sum(), 'in both')
for _, q in D_[D_.xa > .01].sort_values(['wa', 'xa'], ascending=False).head(12).iterrows(): print(f'z<={q.lv} {q.f} | target {q.tg} {q["add"]}\n      to 2019 {q.A}\n      2020+   {q.B}')
print('average of those 12: to 2019 win', round(D_[D_.xa > .01].sort_values(['wa', 'xa'], ascending=False).head(12).wa.mean() * 100), '-> 2020+', round(D_[D_.xa > .01].sort_values(['wa', 'xa'], ascending=False).head(12).wb.mean() * 100))
print('\n=== 3. the trade-off: best full-sample mean for each win-rate band (hindsight)')
for lo_, hi_ in ((.9, 1.01), (.85, .9), (.8, .85), (.75, .8), (.7, .75), (.6, .7)):
    q = D_[(D_.w >= lo_) & (D_.w < hi_)].sort_values('x', ascending=False).head(2)
    for _, v in q.iterrows(): print(f'win {v.w * 100:.0f}% (halves {v.wa * 100:.0f}/{v.wb * 100:.0f}) mean {v.m * 100:+.1f}% vs SPY {v.x * 100:+.1f}% worst {v.mw * 100:.0f}% n{v.n} | z<={v.lv} {v.f} | target {v.tg} {v["add"]}')
D_.to_csv(f'{P}/winrate_grid.csv', index=False)

print('\n=== 4. data check: share of days the close sits inside the adjusted low-high, tickers below 97%')
ins = np.where(np.isfinite(Hi_) & np.isfinite(V), (Hi_ >= V * .999) & (Lo_ <= V * 1.001), np.nan); share = np.nanmean(ins, axis=0); badc = [c for c in np.flatnonzero(have) if not share[c] > .97]; used = {c for s in SG_.values() for _, c in s}
print('tickers with OHLC', have.sum(), 'below 97%:', [(X.columns[c], round(float(share[c]), 2), 'traded' if c in used else '') for c in badc])
i_ = np.array([(ins[i + 1:cap[i + 1] + 1, c]).mean() for i, c in SG_[-2]]); print('trades whose window has any bad day:', int((i_ < 1).sum()), 'of', len(i_))
print('\n=== 5. candidates vs ordinary stocks with the SAME exit; Wilson 95% range; without Covid; worst paper loss on the way')
def wil(k, n_, z=1.96): p = k / n_; d = 1 + z * z / n_; m_ = (p + z * z / 2 / n_) / d; h = z * (p * (1 - p) / n_ + z * z / 4 / n_ / n_) ** .5 / d; return f'{(m_ - h) * 100:.0f}-{(m_ + h) * 100:.0f}%'
okf = {f: v for f, v in F2.items()}
for lv, fs, g, add in ((-2.5, ('fresh 1y low', 'volatile'), .05, .08), (-2, ('fresh 1y low', 'volatile'), .05, .08), (-2, ('fresh 1y low', 'volatile'), .02, .08), (-2, ('fresh 1y low', 'volatile'), .03, .08), (-2, ('fresh 1y low', 'volatile'), .02, None), (-2.5, ('fresh 1y low', 'volatile'), .10, .08), (-2.5, ('>30% off high',), None, .08), (-2.5, ('>30% off high',), None, None)):
    s = [(i, c) for i, c in SG_[lv] if all(F2[f][i, c] for f in fs)]; t = frame(s, g, add); nc = t[[not covid(i) for i, _ in s]]; k = int((t.r > 0).sum())
    rf = [q for i, c in s for q in [(i, x) for x in (lambda k_: k_[np.argsort(np.abs(volm[i, k_] - volm[i, c]))[:20]])(np.flatnonzero(okm[i] & have & np.isfinite(V[i + 1])))]]; u = frame(rf, g, add); m_ = t.d.dt.to_period('M').nunique()
    print(f'z<={lv} {" + ".join(fs)} | target {lab(g)} {"add -8%" if add else ""}: {desc(t)} range {wil(k, len(t))} in {m_} months | no Covid {desc(nc)} | worst paper loss: median {t.w.median() * 100:.0f}%, worst {t.w.min() * 100:.0f}%\n      ordinary, same exit: {desc(u)}, losing trades average {u.r[u.r <= 0].mean() * 100:.0f}%')
print('\n=== 6. nearby settings of z <= -2.5 / fresh low + volatile / +5% / add -8%: win and mean')
for lv in (-2.25, -2.5, -2.75):
    s0_ = [(i, c) for i, c in sorted(fire(entries(Z, lv), base)[0]) if ix[i + 1] + pd.Timedelta(days=30) <= ix[-1] and have[c]]
    for vv in (.30, .35, .40): s = [(i, c) for i, c in s0_ if F2['fresh 1y low'][i, c] and volm[i, c] >= vv]; print(f'z<={lv} vol>={vv:.0%} n{len(s)}: ', '  '.join(f'+{g * 100:.0f}%/add{ad * 100:.0f}: {(t.r > 0).mean() * 100:.0f}% {t.r.mean() * 100:+.1f}% w{t.r.min() * 100:.0f}' for g in (.04, .05, .06) for ad in (.06, .08, .10) for t in [frame(s, g, ad)]))

print('\n=== 7. signals of the last 40 sessions, z <= -2'); L_ = n - 1
for i, c in sorted(fire(entries(Z, -2), base)[0]):
    if i >= n - 40: print(X.columns[c], ix[i].date(), f'z {day(Z).values[i, c]:.1f}', 'fresh low' if F2['fresh 1y low'][i, c] else 'no fresh low', f'vol {volm[i, c]:.0%}', f'since buy {(V[L_, c] / V[min(i + 1, L_), c] - 1) * 100:+.1f}%', 'QUALIFIES' if F2['fresh 1y low'][i, c] and vol35[i, c] else '')
