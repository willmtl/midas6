"""Stock buys of the mix replaced by an at-the-money ~45 DTE call, trade by trade (2026-12-24).
Stock-buying parts: 4%-day pullback swing sleeve (single stocks, swing_entry.csv), RSI(2) dip-buy (15 ETFs, as
stack_rsi2_mix.py), OI-reset BTC sleeve on IBIT (real-quote episodes from reports/btc_oi_reset_sleeve_deep.md).
Call: expiration nearest 45 DTE (30-60), strike nearest spot, bought at the ask and sold at the bid on the stock's
entry / exit session (mid shown too). 15:50 quotes where cached (chain_1550), else 16:15 EOD (chain_eod).
Per trade, as % of the stock notional: stock close to close (split/dividend adjusted), 1 call per 100 shares
(rest in bills, not credited), 2 calls per 100 shares (~delta matched). No roll needed: holds <= 33 days.
Run: deck-stack exec backend -- sh -c "PYTHONPATH=/app python engine/experiments/swing_wheel/atm_call_swap.py"
shortcut: RSI(2) and IBIT options priced at 15:50 on the signal close (stock fills at the close)."""
import os, re, functools, numpy as np, pandas as pd
import engine.data as D
K = 'engine/.cache/'
IS, OOS = slice('2020-01-01', '2023-12-31'), slice('2024-01-01', None)

@functools.lru_cache(None)
def eod(tk, y):
    p = f'{K}chain_eod/{tk}/{y}.parquet'
    return pd.read_parquet(p).set_index('date').sort_index() if os.path.exists(p) else None

def chain(tk, d):
    p = f'{K}chain_1550/{tk}/days/{d:%Y%m%d}.parquet'
    if os.path.exists(p):
        return pd.read_parquet(p), '15:50'
    c = eod(tk, d.year)
    return (c.loc[[d]].reset_index(), 'EOD') if c is not None and d in c.index else (None, None)

@functools.lru_cache(None)
def bars(tk):
    return D.bars(tk, '2019-06-01', '2026-12-20')

def call_trade(tk, d0, d1):
    b = bars(tk)
    if d0 not in b.index or d1 not in b.index:
        return None
    c0, src = chain(tk, d0); c1, _ = chain(tk, d1)
    if c0 is None or c1 is None:
        return None
    S0 = b.close[d0]
    c0 = c0[(c0.right == 'C') & (c0.bid > 0) & (c0.ask > 0)]
    dte = (c0.expiration - d0).dt.days
    c0 = c0[(dte >= 30) & (dte <= 60)]
    if c0.empty:
        return None
    e = c0.expiration.iloc[((c0.expiration - d0).dt.days - 45).abs().argmin()]
    c0 = c0[c0.expiration == e]; x = c0.iloc[(c0.strike - S0).abs().argmin()]
    y = c1[(c1.right == 'C') & (c1.expiration == e) & (c1.strike == x.strike)]
    if y.empty or y.bid.iloc[0] <= 0:
        return None
    y = y.iloc[0]
    return dict(tk=tk, d0=d0, d1=d1, src=src, stock=b.adj_close[d1] / b.adj_close[d0] - 1, prem=x.ask / S0,
                call=(y.bid - x.ask) / S0, call_mid=((y.bid + y.ask) - (x.bid + x.ask)) / 2 / S0)

def swing():
    T = pd.read_csv(f'{K}swing_entry.csv', parse_dates=['d_in', 'd_out'])
    T = T[(T.entry == 'pullback10') & T.rule.str.contains('4%') & (T.d_in >= '2020-01-01')]
    return [(r.t, r.d_in, r.d_out) for r in T.itertuples()]

def rsi2():
    E15 = ['SPY', 'QQQ', 'XLU', 'XLP', 'XLV', 'IWM', 'DIA', 'XLK', 'XLF', 'XLI', 'XLB', 'XLY', 'XLE', 'EFA', 'EEM']
    out = []
    for a in E15:
        C = bars(a).adj_close; d = C.diff()
        rs = 100 - 100 / (1 + d.clip(lower=0).ewm(alpha=.5).mean() / (-d).clip(lower=0).ewm(alpha=.5).mean())
        ent, ex = (rs < 10) & (C > C.rolling(200).mean()), C > C.rolling(5).mean()
        t0 = None
        for t in C.index:
            if t0 is None and ent[t]:
                t0 = t
            elif t0 is not None and ex[t]:
                out.append((a, t0, t)); t0 = None
    return [x for x in out if x[1] >= pd.Timestamp('2020-01-01')]

def ibit():
    txt = open('engine/reports/btc_oi_reset_sleeve_deep.md').read()
    days = bars('IBIT').index
    on = lambda d: days[days.searchsorted(pd.Timestamp(d))]
    return [('IBIT', on(a), on(b)) for a, b in re.findall(r'\| real \| (\S+) \| (\S+) \|', txt)]

def tails(s):
    s = s.sort_values(ascending=False) * 100
    return f"{s.sum():+7.1f} ex top5 {s.iloc[5:].sum():+7.1f} worst5 {s.iloc[-5:].sum():+6.1f} win {(s > 0).mean():.0%}"

for name, trades in (('4% pullback swing sleeve', swing()), ('RSI(2) dip-buy ETFs', rsi2()), ('IBIT OI-reset sleeve', ibit())):
    R = pd.DataFrame([r for r in (call_trade(*t) for t in trades) if r]).set_index('d0').sort_index()
    R['call2'] = 2 * R.call
    print(f'\n== {name}: {len(R)} of {len(trades)} trades priced ({(R.src == "15:50").sum()} at 15:50), '
          f'median premium {R.prem.median():.1%} of notional, median hold {(R.d1 - R.index).dt.days.median():.0f} days')
    for per, sl in (('all', slice(None)), ('IS 2020-23', IS), ('OOS 2024+', OOS)):
        g = R.loc[sl]
        if len(g):
            print(f'  {per:10s} n {len(g):3d}')
            for col, lab in (('stock', 'stock'), ('call', '1 call/100sh ask-bid'), ('call_mid', '1 call/100sh mid'), ('call2', '2 calls/100sh ask-bid')):
                print(f'    {lab:24s} sum {tails(g[col])}')
    up, dn = R[R.stock > 0], R[R.stock <= 0]
    print(f'  capture (1 call): up trades {up.call.sum() / up.stock.sum():.2f} of stock gain, down trades {dn.call.sum() / dn.stock.sum():.2f} of stock loss; '
          f'bid/ask cost median {(R.call_mid - R.call).median():.2%} of notional per round trip')
