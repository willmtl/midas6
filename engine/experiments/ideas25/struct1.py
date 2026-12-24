"""Ideas 1, 18, 19, 20, 22, 23, 25 (engine/reports/new_ideas_2026-12-24.md) on the weekly 0.20-delta put (Friday 15:50, 7 DTE,
cash-settled on the unadjusted close, mid -/+ 0.25 spread, $0.65/contract). IS 2020-23, OOS 2024+.
  /tmp/run.sh engine/experiments/ideas25/struct1.py"""
import sys; sys.path.insert(0, 'engine/experiments/ideas25')
from _h import *
from feats import load
s, D, px, adj, f = load()
days = sorted(D); fr = fridays(days)
W = weekly_puts(D, px, fr)
out = [stats(W.ret, label='base weekly 0.20-delta put')]
sh = lambda r: r.mean() / r.std() * 52 ** .5

# 1 fixed-premium strike: put whose sell price / S is closest to a target, target = IS median credit/S of the 0.20-delta put
W['cs'] = W.credit / W.S
c0 = W.cs[W.index <= IS_END].median()
out.append(f'\n== 1 fixed premium: IS median 0.20-delta credit/S = {c0*1e4:.1f}bp')
for m in (0.75, 1.0, 1.25):
    tgt = c0 * m
    def sf(d, g, exp, tgt=tgt):
        x = g[(g.right == 'P') & (g.expiration == exp)]
        return x.strike.values[np.abs((x.mid - SLIP * (x.ask - x.bid)) / x.S - tgt).argmin()]
    w = weekly_puts(D, px, fr, strike_fn=sf)
    out.append(stats(w.ret, label=f'fixed premium {m:.2f}x ({tgt*1e4:.0f}bp)') + f' | delta med {w.delta.median():.3f} p10 {w.delta.quantile(.1):.3f} p90 {w.delta.quantile(.9):.3f}')

# 25 conformal strike: z = 5-day log return / (EWMA vol * sqrt(5/252)), lower alpha-quantile of the trailing 3y of z (known at d)
lr = np.log(adj).diff()
ew = np.sqrt((lr ** 2).ewm(alpha=0.06).mean() * 252).shift(1)   # RiskMetrics EWMA from 2013, lagged a day
z5 = (np.log(adj).shift(-5) - np.log(adj)) / (ew * np.sqrt(5 / 252))       # realised z for an entry at d (known at d+5)
out.append('\n== 25 split-conformal strike (trailing 3y calibration, known 5 sessions after each calibration point)')
for a in (0.03, 0.05, 0.075, 0.10):
    def sf(d, g, exp, a=a):
        cal = z5[(z5.index < d - pd.Timedelta(days=8)) & (z5.index >= d - pd.Timedelta(days=3 * 365))].dropna()
        T = (exp - d).days / 365
        k = g.S.iloc[0] * np.exp(cal.quantile(a) * ew.get(d, np.nan) * np.sqrt(T * 365 / 7 * 5 / 252))
        x = g[(g.right == 'P') & (g.expiration == exp)]
        if not np.isfinite(k):
            k = 0.0                    # no calibration yet: deepest strike (fails the delta guard below)
        return x.strike.values[np.abs(x.strike - k).argmin()]
    w = weekly_puts(D, px, fr, strike_fn=sf)
    out.append(stats(w.ret, label=f'conformal alpha {a}') + f' | delta med {w.delta.median():.3f} breach {(w.pay > 0).mean():.1%} (0.20d: {(W.pay > 0).mean():.1%})')

# 18 weekend theta: Monday 15:50 -> same Friday (4 DTE) vs Friday -> Friday; and mark P&L of the Fri-entered put per span
out.append('\n== 18 weekend theta')
mons = pd.Series(days, days); mons = mons.groupby(mons.dt.to_period('W-FRI')).min().tolist()
wm = weekly_puts(D, px, mons, dte=4)
out.append(stats(wm.ret, label='Monday entry, 4 DTE to Friday'))
out.append(f'  per calendar day held: Fri 7d {W.ret.mean()/7*1e4:.2f}bp  Mon 4d {wm.ret.mean()/4*1e4:.2f}bp; per week both: Fri {W.ret.mean()*1e4:.1f} Mon {wm.ret.mean()*1e4:.1f}')
sp = []
for d, r in W.iterrows():
    path = [x for x in days if d <= x <= r.exp]
    prev = None
    for x in path:
        q = quote(D[x], 'P', r.exp, r.k) if x < r.exp else None
        v = q.mid if q is not None else settle(px, 'P', r.k, r.exp) if x == r.exp else np.nan
        if prev is not None and not np.isnan(v):
            sp.append(dict(d0=prev[0], d1=x, cal=(x - prev[0]).days, pnl=(prev[1] - v) / r.S))
        prev = (x, v)
sp = pd.DataFrame(sp); sp['wk'] = sp.cal >= 3
for per, m in (('IS', sp.d0 <= IS_END), ('OOS', sp.d0 > IS_END)):
    g = sp[m].groupby('wk').pnl
    out.append(f'  {per}: short-put mark P&L per span: weekday spans mean {g.mean()[False]*1e4:+.2f}bp med {g.median()[False]*1e4:+.2f} n {g.size()[False]}'
               f' | weekend spans mean {g.mean()[True]*1e4:+.2f}bp med {g.median()[True]*1e4:+.2f} n {g.size()[True]}')

# 19 / 20 quarterly witching and Nasdaq-100 reconstitution (December witching) weeks; expiry Friday = 3rd Friday of Mar/Jun/Sep/Dec
third = lambda x: x.weekday() == 4 and 15 <= x.day <= 21
qw = W.exp.map(lambda x: third(x) and x.month in (3, 6, 9, 12))
dec = W.exp.map(lambda x: third(x) and x.month == 12)
after = W.index.map(lambda x: x.month == 12 and 15 <= x.day <= 21 and x.weekday() == 4)   # entry on the Dec witching Friday (week after)
out.append('\n== 19 quarterly witching expiry weeks / 20 Nasdaq-100 reconstitution')
for lbl, m in (('witching weeks', qw), ('other weeks', ~qw), ('Dec witching (recon. week)', dec), ('week after Dec recon.', pd.Series(after, W.index))):
    r = W.ret[m.values]
    out.append(f'  {lbl:28s} n {len(r):3d} mean {r.mean()*1e4:+6.1f}bp med {r.median()*1e4:+5.1f} hit {(r > 0).mean():.0%} worst {r.min()*1e2:+.2f}% '
               f'| IS mean {r[r.index <= IS_END].mean()*1e4:+.1f} OOS mean {r[r.index > IS_END].mean()*1e4:+.1f}')
sp23 = W[(W.index >= '2023-07-14') & (W.index <= '2023-07-28')]
out.append('  2023 special rebalance (effective 2023-07-24) weeks: ' + ', '.join(f'{d:%m-%d} {r*1e4:+.0f}bp' for d, r in sp23.ret.items()))

# 22 / 23 mega-cap earnings clusters and buyback blackout share
TOP = ['AAPL', 'MSFT', 'NVDA', 'AMZN', 'GOOGL', 'META', 'AVGO', 'TSLA']
E = {}
for tk in TOP:
    e = data.earnings(tk); E[tk] = pd.to_datetime(e['report_date']).dropna().sort_values().unique()
nrep = W.apply(lambda r: sum(((E[t] > r.name) & (E[t] <= r.exp)).any() for t in TOP), axis=1)
rv = lambda a, b: np.log(adj[(adj.index >= a) & (adj.index <= b)]).diff().std() * 252 ** .5
W['rv'] = [rv(a, b) for a, b in zip(W.index, W.exp)]
out.append('\n== 22 mega-cap earnings cluster weeks (reports of the top-8 between entry and expiry)')
for lbl, m in (('0 reports', nrep == 0), ('1-2 reports', nrep.between(1, 2)), ('3+ reports', nrep >= 3)):
    r = W[m]
    for per, mm in (('IS', r.index <= IS_END), ('OOS', r.index > IS_END)):
        x = r[mm]
        out.append(f'  {lbl:11s} {per:3s} n {len(x):3d} mean {x.ret.mean()*1e4:+6.1f}bp med {x.ret.median()*1e4:+5.1f} worst {x.ret.min()*1e2:+.2f}% '
                   f'IV {x.iv.mean():.3f} RV {x.rv.mean():.3f} IV/RV med {(x.iv / x.rv).median():.2f}')
def blackout(d):
    qe = pd.Timestamp(d.year, ((d.month - 1) // 3) * 3 + 1, 1) - pd.Timedelta(days=1)    # last quarter end
    n = 0
    for t in TOP:
        nx = E[t][E[t] > qe]
        rep = nx[0] if len(nx) else pd.NaT
        qe_next = pd.Timestamp(d.year, ((d.month - 1) // 3) * 3 + 1, 1) + pd.offsets.QuarterEnd(0)
        n += (pd.notna(rep) and d <= rep + pd.Timedelta(days=2)) or d >= qe_next - pd.Timedelta(days=14)
    return n / len(TOP)
W['bb'] = [blackout(d) for d in W.index]
fw = (adj.shift(-5) / adj - 1).reindex(W.index)
q1, q2 = W.bb[W.index <= IS_END].quantile([1 / 3, 2 / 3])
b = np.where(W.bb <= q1, 0, np.where(W.bb <= q2, 1, 2))
out.append(f'\n== 23 buyback-blackout share of the top-8 (approx: 14d before quarter end to 2d after report); IS cuts {q1:.2f}/{q2:.2f}')
for k in range(3):
    for per, mm in (('IS', W.index <= IS_END), ('OOS', W.index > IS_END)):
        m = (b == k) & mm
        out.append(f'  b{k} {per:3s} n {m.sum():3d} put mean {W.ret[m].mean()*1e4:+6.1f}bp worst {W.ret[m].min()*1e2:+.2f}% | QQQ next 5d mean {fw[m].mean()*1e2:+.2f}% med {fw[m].median()*1e2:+.2f}%')
report('struct1', out)
