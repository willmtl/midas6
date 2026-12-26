"""New idea 5 (engine/reports/new_ideas_2026-12-26.md): component put basket vs the index put, 2026-12-26.
Each Friday at 15:50 (chain_1550): sell the 0.20-delta put in the expiry nearest 7 DTE (5-9) on each of the five largest
QQQ holdings of that year, sized by approximate start-of-year index weight (normalised over the five; Alphabet = GOOGL
for both share classes), cash-secured (capital = strike), bid fills, settled on the 16:00 expiry close in entry-day shares
(split factor). Base: the QQQ 0.20-delta put, same rule. Weekly return = weighted sum of (bid - payoff) / strike.
Variant with an earnings filter (the live wheel skips names reporting within the trade): a name with a report date in
[entry, expiry] is replaced by the QQQ put for its weight (EODHD report dates, engine/.cache/earnings).
Implied-correlation proxy: QQQ ATM IV / weighted mean of the five names' ATM IVs (same expiry rule); terciles and a gate.
Weights are approximate (no point-in-time holdings file cached); names fixed for the calendar year."""
import sys; sys.path.insert(0, 'engine/experiments/ideas100b')
from _lib import *
W = {2020: dict(AAPL=.11, MSFT=.11, AMZN=.09, GOOGL=.08, META=.04),
     2021: dict(AAPL=.11, MSFT=.10, AMZN=.09, GOOGL=.07, TSLA=.05),
     2022: dict(AAPL=.13, MSFT=.10, AMZN=.07, GOOGL=.07, TSLA=.05),
     2023: dict(AAPL=.11, MSFT=.10, GOOGL=.06, AMZN=.05, NVDA=.04),
     2024: dict(MSFT=.09, AAPL=.09, NVDA=.06, AMZN=.05, META=.04),
     2025: dict(AAPL=.09, NVDA=.085, MSFT=.08, AMZN=.06, AVGO=.05),
     2026: dict(NVDA=.09, AAPL=.08, MSFT=.08, GOOGL=.06, AMZN=.055)}
NAMES = sorted({k for w in W.values() for k in w})
Q = {'QQQ': byday(chain('QQQ', dmax=12, lo=.75, hi=1.05, wd=[4], rights='P'))}
for t in NAMES: Q[t] = byday(chain(t, dmax=12, lo=.6, hi=1.05, wd=[4], rights='P'))
ER = {}
for t in NAMES:
    f = sorted(glob.glob(f'{C}earnings/{t}_eps_2026122*.parquet'))[-1]
    ER[t] = pd.DatetimeIndex(pd.to_datetime(pd.read_parquet(f).report_date)).normalize()
fri = sorted(Q['QQQ'])
say(f'Fridays: {len(fri)} ({fri[0].date()} .. {fri[-1].date()}); names {NAMES}')

def put(t, d, e):
    g = Q[t].get(d)
    if g is None: return None
    x = by_delta(g, e, 'P', .20, .01); a = by_delta(g, e, 'P', .50, .01)
    if x is None or a is None: return None
    ST = settle(t, d, e)
    if np.isnan(ST): return None
    return dict(ret=(x.bid - max(x.name - ST, 0)) / x.name, cred=x.bid / x.name, iv=a.iv, mv=ST / x.S - 1)

rows = []
for d in fri:
    e = nearest_exp(Q['QQQ'][d], d, 7, 5, 9)
    if e is None: continue
    q = put('QQQ', d, e)
    if q is None: continue
    w = W[d.year]; tot = sum(w.values()); r = dict(d=d, q=q['ret'], qc=q['cred'], qiv=q['iv'], qmv=q['mv'])
    parts = {}
    for t, wt in w.items():
        if e not in Q[t].get(d, pd.DataFrame(index=pd.MultiIndex.from_tuples([], names=['expiration', 'strike', 'right']))).index.get_level_values(0):
            break
        p = put(t, d, e)
        if p is None: break
        parts[t] = (wt / tot, p, bool(((ER[t] >= d) & (ER[t] <= e)).any()))
    else:
        r['b'] = sum(a * p['ret'] for a, p, _ in parts.values())
        r['bc'] = sum(a * p['cred'] for a, p, _ in parts.values())
        r['bx'] = sum(a * (q['ret'] if er else p['ret']) for a, p, er in parts.values())
        r['ner'] = sum(er for _, _, er in parts.values())
        r['biv'] = sum(a * p['iv'] for a, p, _ in parts.values())
        r['worst_name'] = min(p['ret'] for _, p, _ in parts.values())
        rows.append(r)
X = pd.DataFrame(rows).set_index('d')
say(f'weeks with all five names on the same expiry: {len(X)}; weeks with a name reporting: {(X.ner > 0).mean()*100:.0f}%')
X['corr'] = X.qiv / X.biv
show('QQQ 0.20d put (base)', X.q)
show('component basket, 5 names', X.b)
show('component basket, earnings names -> QQQ put', X.bx)
say(f"  credit / capital median: QQQ {X.qc.median()*1e4:.1f} bp, basket {X.bc.median()*1e4:.1f} bp | "
    f"worst single-name week {X.worst_name.min()*100:.1f}%")
for nm, a, b in (('2020-02..04', '2020-02', '2020-04'), ('2022', '2022', '2022'), ('2025-03..05', '2025-03', '2025-05'),
                 ('2024-07..08', '2024-07', '2024-08')):
    s = X[a:b]
    say(f'  {nm:12s} QQQ put sum {s.q.sum()*100:6.2f}% worst {s.q.min()*100:6.2f} | basket {s.b.sum()*100:6.2f}% worst {s.b.min()*100:6.2f}'
        f' | basket ex-earnings {s.bx.sum()*100:6.2f}% worst {s.bx.min()*100:6.2f}')
say(f'== implied-correlation proxy (QQQ ATM IV / weighted name ATM IV): median {X["corr"].median():.2f}')
X['terc'] = pd.qcut(X['corr'], 3, labels=['low', 'mid', 'high'])
for k, g in X.groupby('terc', observed=True):
    say(f"  {k:4s} n {len(g):3d} | QQQ put med {g.q.median()*1e4:6.1f} bp p10 {g.q.quantile(.1)*1e4:7.1f} worst {g.q.min()*1e4:7.1f} | "
        f"basket ex-earn med {g.bx.median()*1e4:6.1f} bp p10 {g.bx.quantile(.1)*1e4:7.1f} worst {g.bx.min()*1e4:7.1f} | basket-QQQ med {(g.bx-g.q).median()*1e4:6.1f}"
        f" | IS diff med {(g.bx-g.q)[:'2023'].median()*1e4:6.1f} OOS {(g.bx-g.q)['2024':].median()*1e4:6.1f}")
thr = X['corr'][:'2023'].median()
show(f'gate: basket ex-earn when corr proxy < IS median {thr:.2f}', X.bx.where(X['corr'] < thr, X.q))
show(f'gate: basket ex-earn when corr proxy > IS median {thr:.2f}', X.bx.where(X['corr'] > thr, X.q))
save('ideas100b_05_basket', 'New idea 5: component put basket vs the index put (2026-12-26)', 'VERDICT')
