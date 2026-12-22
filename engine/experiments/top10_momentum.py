"""Does momentum in a top-10 S&P stock continue, and for how long? Point-in-time top 10 S&P 500 names by market cap
(engine/.cache/top10_sp_pit.json from top10_pit.py). Signal on the close of t, forward return from the close of t+1
(next-close fill), excess over SPY (removes the market move). Run in backend: PYTHONPATH=/app python engine/experiments/top10_momentum.py
1. time series: past-L return in its top / bottom quintile (per name, expanding, no look-ahead) -> forward excess at h
2. cross section: top 3 minus bottom 3 of the top 10 ranked by past-L return -> spread at h (when does it peak / die)
3. per name: winner-minus-loser at L=20/60/252
4. trade: hold the top 3 by past-L momentum, rebalanced every H sessions, vs equal-weight top 10
Medians and win rates beside every mean, IS (2019-22) / OOS (2023+), without NVDA (one name carries megacap momentum)."""
import json, numpy as np, pandas as pd
from engine import data
from engine.experiments.wheel import stats

TOP = {pd.Timestamp(d): [k.replace('-', '.') for k in v] for d, v in json.load(open('engine/.cache/top10_sp_pit.json')).items()}
fresh = lambda b: b[(g := b.index.to_series().diff().dt.days > 20).cumsum() == g.sum()]   # ticker reused: bars after the last gap
names = sorted({k for v in TOP.values() for k in v})
P = pd.DataFrame({k: fresh(data.bars(k, start='2017-06-01')).adj_close for k in names})
spy = data.bars('SPY', start='2017-06-01').adj_close
P = P.reindex(spy.index).ffill(limit=5)
M = pd.DataFrame(False, P.index, names)   # in the top 10 that day
for d, v in TOP.items():
    if d in M.index: M.loc[d, v] = True
M = M[M.any(axis=1)]
LS = {'5d': (5, 0), '20d': (20, 0), '60d': (60, 0), '126d': (126, 0), '12-1': (252, 21)}
HS = (1, 5, 10, 20, 40, 60, 120, 250)
past = {n: (P.shift(s) / P.shift(L) - 1).sub(spy.shift(s) / spy.shift(L) - 1, axis=0) for n, (L, s) in LS.items()}
fwd = {h: (P.shift(-1 - h) / P.shift(-1) - 1).sub(spy.shift(-1 - h) / spy.shift(-1) - 1, axis=0) for h in HS}
per = lambda d: np.where(d < pd.Timestamp('2023-01-01'), 'IS 19-22', 'OOS 23+')
pct = lambda x: f'{x * 100:+.2f}'

def tstat(s, h):   # non-overlapping: every h-th date only
    s = s.dropna().iloc[::h]
    return s.mean() / s.std() * len(s) ** .5 if len(s) > 2 else np.nan

def long(n, h):   # one row per (date, name in top 10): past excess, its expanding quintile within the name, forward excess
    x = pd.DataFrame({'past': past[n].where(M).stack(), 'fwd': fwd[h].where(M).stack()}).dropna()
    q = past[n].apply(lambda c: c.expanding(250).rank(pct=True)).where(M).stack()   # rank vs the name's own history
    return x.join(q.rename('q')).dropna()

out = ['# Top-10 S&P momentum persistence\n', f'{M.index[0].date()} .. {M.index[-1].date()}, {len(names)} names: {", ".join(names)}. '
       'Forward excess return vs SPY, % (signal at close t, entry close t+1). t on non-overlapping samples.\n']

out.append('\n## 1. Time series: name in its own top vs bottom quintile of past-L excess return\n')
out.append('| L | h | top q mean / median / win | bottom q mean / median / win | top-bottom | t (same-day pairs) | IS 19-22 | OOS 23+ | ex-NVDA |\n|' + '---|' * 9)
for n in LS:
    for h in HS:
        x = long(n, h); top, bot = x[x.q >= .8], x[x.q <= .2]
        sp = lambda a, b: a.fwd.mean() - b.fwd.mean()
        daily = top.fwd.groupby(level=0).mean().sub(bot.fwd.groupby(level=0).mean()).dropna()
        p = per(top.index.get_level_values(0)), per(bot.index.get_level_values(0))
        nv = lambda z: z[z.index.get_level_values(1) != 'NVDA']
        out.append(f'| {n} | {h} | {pct(top.fwd.mean())} / {pct(top.fwd.median())} / {(top.fwd > 0).mean():.0%} | '
                   f'{pct(bot.fwd.mean())} / {pct(bot.fwd.median())} / {(bot.fwd > 0).mean():.0%} | {pct(sp(top, bot))} | {tstat(daily, h):.1f} | '
                   + ' | '.join(pct(top[p[0] == k].fwd.mean() - bot[p[1] == k].fwd.mean()) for k in ('IS 19-22', 'OOS 23+'))
                   + f' | {pct(sp(nv(top), nv(bot)))} |')

out.append('\n## 2. Cross section: top 3 minus bottom 3 of the day\'s top 10 by past-L excess return\n')
out.append('| L | ' + ' | '.join(f'h={h}' for h in HS) + ' |\n|' + '---|' * (len(HS) + 1))
spreads = {}
for n in LS:
    r = past[n].where(M).rank(axis=1, ascending=False); k = M.sum(axis=1)
    W, L_ = r.le(3), r.gt(k.sub(3), axis=0) & r.notna()
    row = []
    for h in HS:
        s = (fwd[h].where(W).mean(axis=1) - fwd[h].where(L_).mean(axis=1)).dropna(); spreads[n, h] = s
        row.append(f'{pct(s.mean())} med {pct(s.median())} t {tstat(s, h):.1f}<br>IS {pct(s[per(s.index) == "IS 19-22"].mean())} OOS {pct(s[per(s.index) == "OOS 23+"].mean())}')
    out.append(f'| {n} | ' + ' | '.join(row) + ' |')
out.append('\nBy year, h=20 (top 3 minus bottom 3, mean %):\n\n| L | ' + ' | '.join(str(y) for y in range(2019, 2027)) + ' |\n|' + '---|' * 9)
for n in LS:
    s = spreads[n, 20]; out.append(f'| {n} | ' + ' | '.join(pct(s[str(y)].mean()) if len(s[str(y)]) else '' for y in range(2019, 2027)) + ' |')

out.append('\n## 3. Per name: forward excess after past-L excess > 0 minus after < 0 (mean %, h = 20 / 60 / 120)\n')
out.append('| name | days in top 10 | ' + ' | '.join(f'L={n}' for n in ('20d', '60d', '12-1')) + ' |\n|' + '---|' * 5)
for k in names:
    cells = []
    for n in ('20d', '60d', '12-1'):
        c = []
        for h in (20, 60, 120):
            a, f = past[n][k].where(M[k]), fwd[h][k].where(M[k])
            c.append(pct(f[a > 0].mean() - f[a < 0].mean()) if (a > 0).sum() > 40 and (a < 0).sum() > 40 else 'n/a')
        cells.append(' / '.join(c))
    out.append(f'| {k} | {int(M[k].sum())} | ' + ' | '.join(cells) + ' |')

out.append('\n## 4. Trade: hold top 3 by past-L momentum (equal weight), rebalance every H sessions, vs equal-weight top 10\n')
out.append('Signal at close, trade next close, no costs. CAGR / Sharpe / max dd %; cagr by half.\n\n| rule | CAGR | Sharpe | max dd | 2020-22 | 2023+ |\n|---|---|---|---|---|---|')
R = P.pct_change().reindex(M.index)
def run(w, H):   # w: target weights frame (signal date); bought at the next close (shift 2: earns close t+1 -> t+2), refreshed every H sessions
    w = w.iloc[::H].reindex(M.index).ffill().shift(2).fillna(0)
    e = (1 + (w * R.fillna(0)).sum(axis=1)).cumprod()
    return e[T0:] / e[T0]   # base 1.0 at the prior close: stats() measures CAGR / dd from equity[0], keep 2020-03-02's return
T0 = M.index[M.index < '2020-03-02'][-1]
def row(lbl, e):
    s = stats(e); out.append(f'| {lbl} | {s["cagr"]:.2%} | {s["sharpe"]:.2f} | {s["max_dd"]:.2%} | {s["cagr 2020-22"]:.2%} | {s["cagr 2023+"]:.2%} |')
row('equal-weight top 10 (daily)', run(M.div(M.sum(axis=1), axis=0), 1))
row('SPY', spy.reindex(M.index)[T0:] / spy.reindex(M.index)[T0])
for n in LS:
    r = past[n].where(M).rank(axis=1, ascending=False)
    for H in (5, 20, 60):
        row(f'top 3 {n}, H={H}', run(r.le(3) / 3, H))
        row(f'bottom 3 {n}, H={H}', run((r.gt(M.sum(axis=1).sub(3), axis=0) & r.notna()) / 3, H))
# big-win check on the best rule (top 3 126d, H=5): P&L by name, and the rule with NVDA out of the universe
out.append('\n### Top 3 126d, H=5: where the return comes from\n')
w = past['126d'].where(M).rank(axis=1, ascending=False).le(3); w = w.div(w.sum(axis=1), axis=0).iloc[::5].reindex(M.index).ffill().shift(2).fillna(0)['2020-03-02':]
c = (w * R.fillna(0)['2020-03-02':]).sum().sort_values(ascending=False)
out.append('Sum of daily weighted returns by name (pts): ' + ', '.join(f'{k} {v * 100:.0f}' for k, v in c.items() if abs(v) > .005))
Mx = M.drop(columns='NVDA'); ew = Mx.div(Mx.sum(axis=1), axis=0)
for lbl, e in (('top 3 126d H=5, no NVDA', run(past['126d'].where(Mx).rank(axis=1, ascending=False).le(3).pipe(lambda b: b.div(b.sum(axis=1), axis=0)).fillna(0), 5)),
               ('equal-weight top 10, no NVDA', run(ew.reindex(columns=names, fill_value=0), 1))):
    s_ = stats(e); out.append(f'\n{lbl}: {s_["cagr"]:.2%} / {s_["sharpe"]:.2f} / {s_["max_dd"]:.2%}, 2020-22 {s_["cagr 2020-22"]:.2%}, 2023+ {s_["cagr 2023+"]:.2%}')
open('engine/reports/top10_momentum.md', 'w').write('\n'.join(out) + '\n'); print('\n'.join(out))
