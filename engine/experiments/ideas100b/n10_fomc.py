"""New idea 10 (engine/reports/new_ideas_2026-12-26.md): post-FOMC afternoon put sale, 2026-12-26.
QQQ chain_1550 (15:50 quotes, i.e. after the 14:00 statement and press conference), 0.20-delta put, sold at the bid,
cash-secured, settled on the 16:00 close of expiry.
Per event: on each Fed decision day sell the put expiring the Friday of the next week (6-10 DTE), vs selling the same
expiry the session before (the sale the idea skips); control = the same Wednesday-vs-Tuesday pair in non-FOMC weeks.
Weekly book (as n03_04): base = Friday put nearest 7 DTE; when a Fed decision falls inside the Friday trade,
  A: skip that Friday, sell on the decision day the expiry ~9 DTE out (Friday of the next week), next entry after it;
  B: skip that Friday, sell on the decision day the put expiring that Friday (2 DTE), normal Friday entry after.
Idle days earn 0 (same for all variants)."""
import sys; sys.path.insert(0, 'engine/experiments/ideas100b')
from _lib import *
P = chain('QQQ', rights='P', dmax=12, lo=.75, hi=1.02)
P = P[P.bid > .01]
Q = byday(P); days = pd.DatetimeIndex(sorted(Q))
EC = pd.read_parquet(f'{C}econ/us_events_2020_2026.parquet')
F = pd.DatetimeIndex(pd.to_datetime(EC[EC.type == 'Fed Interest Rate Decision'].date).dt.tz_localize(None).dt.normalize().unique()).sort_values()
F = F[F.isin(days)]
say(f'Fed decision days with a 15:50 chain: {len(F)} ({F[0].date()} .. {F[-1].date()})')

def sell(d, ex):
    x = by_delta(Q[d], ex, 'P', .2, .01)
    if x is None: return None
    ST = settle('QQQ', d, ex)
    if np.isnan(ST): return None
    return dict(d=d, ex=ex, K=x.name, cred=x.bid / x.name, ret=(x.bid - max(x.name - ST, 0)) / x.name, days=(ex - d).days,
                S=x.S, iv=x.iv)

def pair(f):
    i = days.searchsorted(f)
    if i == 0: return None
    pr = days[i - 1]; ex = nearest_exp(Q[f], f, 9, 6, 10)
    if ex is None: return None
    a, b = sell(f, ex), sell(pr, ex)
    if a is None or b is None: return None
    return dict(f=f, ret_f=a['ret'], ret_p=b['ret'], cred_f=a['cred'], cred_p=b['cred'], day_f=a['ret'] / a['days'],
                day_p=b['ret'] / b['days'], iv_f=a['iv'], iv_p=b['iv'], move=a['S'] / b['S'] - 1)

def table(nm, X):
    X = X.set_index('f')
    say(f'== {nm}: n {len(X)}')
    for c in ('cred_f', 'cred_p', 'ret_f', 'ret_p', 'day_f', 'day_p'):
        v = X[c] * 1e4
        say(f"  {c:7s} bp: median {v.median():7.2f} mean {v.mean():7.2f} p10 {v.quantile(.1):8.2f} worst {v.min():8.2f} "
            f"| IS med {v[:'2023'].median():7.2f} OOS med {v['2024':].median():7.2f}")
    dd = (X.ret_f - X.ret_p) * 1e4
    say(f"  decision-day minus prior-day ret bp: median {dd.median():6.2f} mean {dd.mean():6.2f} p10 {dd.quantile(.1):7.2f} p90 {dd.quantile(.9):6.2f}"
        f" | decision day better {(dd > 0).mean() * 100:4.1f}% | IS med {dd[:'2023'].median():6.2f} OOS med {dd['2024':].median():6.2f}")
    say(f"  ATM-ish put IV change prior->decision day (0.20d put iv): median {(X.iv_f - X.iv_p).median() * 100:5.2f} vol pts; QQQ move median {X.move.median() * 100:5.2f}%")
    return X

E = pd.DataFrame([p for f in F if (p := pair(f))])
table('FOMC: decision-day 15:50 sale vs prior-day 15:50 sale, same expiry (Friday of next week)', E)
W = days[(days.weekday == 2) & ~days.isin(F)]
Cn = pd.DataFrame([p for f in W if (p := pair(f))])
table('control: non-FOMC Wednesday vs Tuesday, same rule', Cn)

fri = days[days.weekday == 4]
def run(nm, mode=None):
    wk, i, n = pd.Series(0., fri), 0, 0
    while i < len(fri):
        d = fri[i]; ex = nearest_exp(Q[d], d, 7, 5, 9)
        if ex is None: i += 1; continue
        ev = F[(F > d) & (F <= ex)]
        if mode and ev.size:
            f = ev[0]
            ex2 = nearest_exp(Q[f], f, 9, 6, 10) if mode == 'A' else nearest_exp(Q[f], f, 2, 1, 3)
            if ex2 is not None: d, ex = f, ex2; n += 1
        x = sell(d, ex)
        if x is None: i += 1; continue
        j = fri.searchsorted(ex)
        if j >= len(fri): break
        wk.iloc[j] += x['ret']; i = max(j, i + 1)
    show(f'{nm} ({n} swaps)' if mode else nm, wk)
    return wk
say('== weekly book (Friday-to-Friday, bid fills)')
b = run('base: Friday 0.20d put ~7 DTE')
a = run('A: FOMC week -> decision-day sale ~9 DTE', 'A')
c = run('B: FOMC week -> decision-day sale to Friday', 'B')
save('ideas100b_10_fomc', 'New idea 10: post-FOMC afternoon put sale (2026-12-26)', 'VERDICT')
