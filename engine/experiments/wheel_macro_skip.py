"""Live wheel (mega-cap earnings skip) plus a skip of new puts when one US macro event falls inside the put's life (next
7 calendar days), event by event: FOMC, CPI, PPI, payrolls, PCE, GDP, retail sales, ISM, jobless claims. Also a
0.10-delta put instead of a skip, and a skip only when the event is the next session. EODHD economic calendar 2020+."""
import json, os, urllib.parse
import pandas as pd
from engine import data
from engine.experiments.wheel import wheel, rules, earnings_block
from engine.experiments.wheel_overlay_mtm import bt, sess, edge, fs, IS, OOS


def build():
    out = []
    for m in pd.date_range('2020-01-01', '2027-01-01', freq='MS')[:-1]:
        q = urllib.parse.urlencode({'api_token': os.environ['EODHD_API_KEY'], 'fmt': 'json', 'country': 'US', 'limit': 1000,
                                    'from': f'{m:%Y-%m-%d}', 'to': f'{m + pd.offsets.MonthEnd():%Y-%m-%d}'})
        out += [(e['date'][:10], e['type']) for e in json.loads(data._get('https://eodhd.com/api/economic-events?' + q))]
    return pd.DataFrame(sorted(set(out)), columns=['date', 'type'])


ev = data._cached('events_us_all', build)
ev['date'] = pd.to_datetime(ev.date)
print('most frequent event types:', ev.type.value_counts().head(40).to_dict(), flush=True)
GROUPS = {'FOMC': r'^Fed Interest Rate Decision$', 'CPI': r'^CPI$|Core Inflation Rate MoM|^Inflation Rate MoM', 'PPI': r'^PPI|Producer Price',
          'payrolls': r'Non Farm Payrolls|Nonfarm Payrolls', 'PCE': r'PCE', 'GDP': r'^GDP Growth Rate', 'retail sales': r'^Retail Sales MoM',
          'ISM': r'^ISM', 'jobless claims': r'Initial Jobless Claims'}
earn = ~pd.Series(earnings_block(bt.sessions), sess)
run = lambda **kw: wheel(bt, 'QQQ', **(dict(calls=rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=208_627, puts=earn) | kw))[0].reindex(sess).ffill().dropna()
row = lambda name, e: print(f"{name:48s} {fs(e)} edge {edge(e, 'all'):+6.2f} IS {edge(e[IS], 'is'):+6.2f} OOS {edge(e[OOS], 'oos'):+6.2f}", flush=True)
row('live wheel (earnings skip)', run())
nxt = pd.Series(list(sess[1:]) + [sess[-1] + pd.Timedelta(days=1)], sess)
for name, rx in GROUPS.items():
    dates = pd.DatetimeIndex(ev[ev.type.str.contains(rx)].date.unique())
    life = pd.Series([((dates > d) & (dates <= d + pd.Timedelta(days=7))).any() for d in sess], sess)
    nx = nxt.isin(dates)
    print(f"{name}: {len(dates)} dates, in put life {life.mean():.0%} of days, next session {nx.mean():.0%}", flush=True)
    row(f"  skip if {name} in put life", run(puts=earn & ~life))
    row(f"  skip if {name} next session", run(puts=earn & ~nx))
    row(f"  0.10 delta if {name} in put life", run(pd_=life.map({True: 0.10, False: 0.20})))

# Volatility around each event: QQQ |close-to-close| and high-low range on the event day vs other days; live puts with the
# event inside their life vs not: premium / strike, QQQ move to expiry, premium - intrinsic at expiry (per strike).
import numpy as np
S = bt.t['QQQ'].close.reindex(sess)
b = bt.t['QQQ'].bars.reindex(sess)
rng = (b.adj_high - b.adj_low) / b.adj_close
ar = S.pct_change().abs()
log = wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5, cap=208_627, puts=earn)[1]
P = pd.DataFrame([(pd.Timestamp(l[0]), l[2], l[3], pd.Timestamp(l[4])) for l in log if l[1] == 'sold P'], columns=['d', 'k', 'prem', 'x'])
P = P[P.x <= sess[-1]]
P['pp'], P['mv'] = P.prem / P.k, S[P.x].values / S[P.d].values - 1
P['net'] = (P.prem - np.maximum(P.k - S[P.x].values, 0)) / P.k
print('volatility: event day vs other days | live puts with the event in their life vs not')
for name, rx in GROUPS.items():
    dates = pd.DatetimeIndex(ev[ev.type.str.contains(rx)].date.unique())
    on = sess.isin(dates)
    if not on.any():
        continue
    a0, z0 = ar[on].dropna(), ar[~on].dropna()
    tt = (a0.mean() - z0.mean()) / np.sqrt(a0.var() / len(a0) + z0.var() / len(z0))
    inl = np.array([((dates > d) & (dates <= x)).any() for d, x in zip(P.d, P.x)])
    a, z = P[inl], P[~inl]
    print(f"{name:14s} |ret| {ar[on].mean():.2%} vs {ar[~on].mean():.2%} (t {tt:+.1f}), range {rng[on].mean():.2%} vs {rng[~on].mean():.2%} | "
          f"puts {len(a)}/{len(z)}: premium {a.pp.mean():.2%} vs {z.pp.mean():.2%}, QQQ to expiry {a.mv.mean():+.2%} vs {z.mv.mean():+.2%}, "
          f"assigned {(a.mv < a.k / S[a.d].values - 1).mean():.0%} vs {(z.mv < z.k / S[z.d].values - 1).mean():.0%}, "
          f"premium - ITM {a.net.mean():+.2%} vs {z.net.mean():+.2%}", flush=True)
