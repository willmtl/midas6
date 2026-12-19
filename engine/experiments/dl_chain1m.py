"""Download 1-minute 0DTE chains (ThetaData) for SPXW (zerodte_breakeven_ic days) and QQQ (daily expiries 2022-11-14+)."""
import pandas as pd
from engine import data

spy = data.bars('SPY')['close']
spx = [d for d in spy.index[spy.index >= '2021-01-01'] if d >= pd.Timestamp('2022-05-16') or d.weekday() in (0, 2, 4)]
qqq = list(spy.index[spy.index >= '2022-11-14'])
for tk, days in (('QQQ', qqq), ('SPXW', spx)):
    ok = 0
    for i, d in enumerate(days):
        try:
            ok += data.chain_5m(tk, d, d, '1m') is not None
        except Exception as e:
            print(tk, f'{d:%Y-%m-%d}', type(e).__name__, str(e)[:80], flush=True)
        if i % 50 == 0:
            print(tk, i, '/', len(days), 'ok', ok, flush=True)
    print(tk, 'done ok', ok, flush=True)
