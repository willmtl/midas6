# List 9 shared helpers: EDGAR full-text 8-K events (buyback_8k.month, cached), daily forward returns vs SPY.
import time, numpy as np, pandas as pd
import engine.data as D
from engine.experiments import buyback_8k
MS = [str(p) for p in pd.period_range('2016-10', '2026-11', freq='M')]
def month(m, q, body, tries=5):   # efts throws transient 500s: retry, then skip the month
    for k in range(tries):
        try: return buyback_8k.month(m, q, body)
        except Exception as e: err = e; time.sleep(5 * (k + 1))
    print('skip', q, m, err, flush=True); return pd.DataFrame(columns=['name', 'filed'])
def filings(*qs, body=False):
    f = pd.concat([month(m, q, body) for q in qs for m in MS])
    f['ticker'] = f.name.str.extract(r'\(([A-Z]{1,5})[,)]')[0]
    return f.dropna().assign(filed=lambda x: pd.to_datetime(x.filed)).drop_duplicates(['ticker', 'filed']).sort_values('filed')
def dedupe(f, days=90):
    keep, last = [], {}
    for tk, d in zip(f.ticker, f.filed):
        ok = tk not in last or (d - last[tk]).days > days; keep.append(ok); last[tk] = d if ok else last[tk]
    return f[keep]
SPY = None
def bars(tk):
    try: b = D.bars(tk, start='2015-01-01')
    except Exception: return None
    return b if b is not None and len(b) > 300 else None
def spy():
    global SPY
    if SPY is None: SPY = D.bars('SPY', start='2015-01-01')
    return SPY
def fwd(b, i0, h, px='open'):
    """Return from bar i0's `px` to the close h-1 sessions later, minus SPY over the same dates."""
    if i0 + h - 1 >= len(b): return np.nan
    s = spy(); a, z = b.index[i0], b.index[i0 + h - 1]
    if a not in s.index or z not in s.index: return np.nan
    return (b.close.iloc[i0 + h - 1] / b[px].iloc[i0] - 1) - (s.close[z] / s[px][a] - 1)
def tails(v, label):
    v = pd.Series(v).dropna(); top = v.nlargest(max(1, len(v) // 10))
    return (f'{label} n {len(v):4d} median {v.median():+.2%} mean {v.mean():+.2%} win {(v > 0).mean():.0%} '
            f'p10 {v.quantile(.1):+.2%} p90 {v.quantile(.9):+.2%} | mean ex-top10% {v.drop(top.index).mean():+.2%}')
