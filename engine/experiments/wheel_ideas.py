"""Four ideas on the best wheel ('down+intra +roll', 7-day, 0.20-delta puts, 0.50-delta calls, resale at the expiry close),
on QQQ and SPY: (1) put delta by regime, (2) 3-tranche put ladder, (3) no new put when FOMC / CPI / mega-cap earnings fall
inside its life, (4) part of the account in the parked one-name rule (engine/experiments/one_dip.py writes its curve).
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/wheel_ideas.py [QQQ] [SPY]"""
import dataclasses, json, os, sys, urllib.parse
import pandas as pd
from engine import data, indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats

CAP = 208623   # 300k CAD in USD on 2026-12-11


def events():   # US CPI and Fed rate decisions from the EODHD economic calendar
    def build():
        out = []
        for m in pd.date_range('2020-01-01', '2027-01-01', freq='MS')[:-1]:
            q = urllib.parse.urlencode({'api_token': os.environ['EODHD_API_KEY'], 'fmt': 'json', 'country': 'US', 'limit': 1000,
                                        'from': f'{m:%Y-%m-%d}', 'to': f'{m + pd.offsets.MonthEnd():%Y-%m-%d}'})
            out += [(e['date'][:10], e['type']) for e in json.loads(data._get('https://eodhd.com/api/economic-events?' + q))
                    if e['type'] in ('CPI', 'Fed Interest Rate Decision')]
        return pd.DataFrame(sorted(set(out)), columns=['date', 'type'])
    return data._cached('events_us', build)


bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
ev = events(); macro = pd.to_datetime(ev.date)
earn = pd.to_datetime(pd.concat([data.earnings(k).report_date for k in ('AAPL', 'MSFT', 'NVDA', 'AMZN', 'META', 'GOOGL')]))
earn = pd.concat([earn, earn + pd.Timedelta(days=1)])   # after-close reports move the next day
one = pd.read_parquet('engine/.cache/one_name_eq.parquet')['eq']
res = {}
for tk in sys.argv[1:] or ('QQQ', 'SPY'):
    if tk == 'SPY':   # its DD score vs SPY is always 0: use its own (absolute) DD score for the call signal and the trend
        bt.t[tk].ind['isortino'] = bt.t[tk].ind['dd_stock']
    x, sess = bt.t[tk].ind, pd.DatetimeIndex(bt.sessions)
    W = lambda **k: wheel(bt, tk, rules(bt, tk)['down+intra'], True, **{'pd_': 0.20, 'dte': 7, 'exp_same': True, 'cd': 0.5, 'cap': CAP, **k})[0]
    up = (x.adj > ind.ema(x.adj, 50)) & (x.isortino > 0)
    near = lambda dates: pd.Series([((dates > d) & (dates <= d + pd.Timedelta(days=10))).any() for d in sess], sess)   # inside the next put's life
    V = {'baseline': W()}
    for a, b in ((0.30, 0.20), (0.40, 0.20), (0.30, 0.15)):
        V[f'(1) put {a:.2f} delta in uptrend, {b:.2f} otherwise'] = W(pd_=up.map({True: a, False: b}))
    V['(2) ladder: 3 tranches started 0/2/4 sessions apart'] = sum(W(cap=CAP / 3, puts=pd.Series(sess >= sess[j], sess)) for j in (0, 2, 4))
    for name, m in (('FOMC + CPI', near(macro)), ('mega-cap earnings', near(earn)), ('FOMC + CPI + earnings', near(macro) | near(earn))):
        V[f'(3) no new put when {name} inside its life'] = W(puts=~m)
        V[f'(3) 0.10-delta put when {name} inside its life'] = W(pd_=m.map({True: 0.10, False: 0.20}))
    for w in (0.2, 0.3, 0.5):   # daily-rebalanced blend
        r = V['baseline'].pct_change().fillna(0) * (1 - w) + one.reindex(V['baseline'].index).ffill().pct_change().fillna(0) * w
        V[f'(4) {w:.0%} in the one-name rule'] = (1 + r).cumprod() * CAP
    for k, e in V.items():
        s = stats(e); res[(tk, k)] = dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100,
                                          c2020_22=s['cagr 2020-22'] * 100, c2023=s['cagr 2023+'] * 100)
print(len(ev), 'macro events', ev.date.min(), ev.date.max())
print(pd.DataFrame(res).T.round(2).to_string())
