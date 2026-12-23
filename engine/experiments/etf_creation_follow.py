# Idea: sector-ETF creations (actual daily shares-outstanding changes, Polygon dated ticker details) with a muted price
# response -> follow-through? Flow f_t = shares_t / shares_{t-1} - 1; z = f_t / trailing 60-session std of f.
# The issuer's count for day t reflects orders placed on t-1 or earlier, and it is published after the close, so the trade
# is entered at the close of t+1 (no look-ahead). Price response = ETF return t-2 -> t close; volume ratio = (t-1 + t) /
# trailing 20-session mean. Heavy creation: z >= 2. Muted: |response| <= the ETF's median |2-day return|.
# Control: ordinary-flow days (|z| < 1) in the same price-response tercile and volume-ratio tercile (per ETF).
# Outcome: ETF return from the t+1 close over 5/10/20 sessions, minus SPY (excess). Options are only priced if this holds.
# Output: engine/reports/etf_creation_follow.txt
import os, json, sys, urllib.parse, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
import engine.data as D
ETF = ['XLK', 'XLF', 'XLE', 'XLV', 'XLI', 'XLY', 'XLP', 'XLU', 'XLB', 'XLRE', 'XLC', 'SMH', 'KRE', 'XBI', 'XHB', 'XRT', 'XOP', 'GDX', 'IBB', 'ITB']
def shares(tk, year):
    def build():
        days = D.bars('SPY', f'{year}-01-01', f'{year}-12-31').index
        def one(d):
            u = f"https://api.polygon.io/v3/reference/tickers/{tk}?" + urllib.parse.urlencode(dict(date=str(d.date()), apiKey=os.environ['POLYGON_API_KEY']))
            try: return (json.loads(D._get(u)).get('results') or {}).get('share_class_shares_outstanding')
            except Exception: return None
        with ThreadPoolExecutor(8) as ex: v = list(ex.map(one, days))
        return pd.DataFrame({'date': days, 'shares': pd.array(v, dtype='Float64')})
    return D._cached(f'etf_shares/{tk}_{year}', build, year < pd.Timestamp.now().year)
YEARS = range(2019, 2027)
rows = []
for tk in ETF:
    s = pd.concat([shares(tk, y) for y in YEARS]).set_index('date').shares.astype(float)
    b = D.bars(tk, '2019-01-01'); spy = D.bars('SPY', '2019-01-01').adj_close
    df = pd.DataFrame({'sh': s}).join(b[['adj_close', 'volume']], how='inner').dropna()
    f = df.sh.pct_change(); f[(f.abs() > 0.5)] = np.nan          # data jumps (splits, bad prints)
    df['f'] = f; df['z'] = f / f.rolling(60, min_periods=40).std().shift(1)
    px = df.adj_close; df['resp'] = px / px.shift(2) - 1
    df['vr'] = (df.volume + df.volume.shift(1)) / 2 / df.volume.rolling(20).mean().shift(2)
    sp = spy.reindex(df.index)
    for h in (5, 10, 20):
        r = px.shift(-1 - h) / px.shift(-1) - 1; m = sp.shift(-1 - h) / sp.shift(-1) - 1
        df[f'x{h}'] = r - m; df[f'r{h}'] = r
    df['muted'] = df.resp.abs() <= df.resp.abs().rolling(250, min_periods=120).median().shift(1)
    df['rt'] = pd.qcut(df.resp.rank(method='first'), 3, labels=False); df['vt'] = pd.qcut(df.vr.rank(method='first'), 3, labels=False)
    df['t'] = tk; rows.append(df.dropna(subset=['z', 'x20']))
A = pd.concat(rows).reset_index().rename(columns={'index': 'date'}); A['oos'] = A.date >= '2024-01-01'
A = A[A.date >= '2020-01-01']
def line(lbl, g, c):
    v = g[c] * 1e4; top = v.nlargest(max(1, len(v) // 20)).sum()
    return (f'  {lbl:34s} n {len(g):5d} | median {v.median():+6.1f} bp mean {v.mean():+6.1f} win {(v > 0).mean():.0%} | IS mean {v[~g.oos].mean():+6.1f} (n{(~g.oos).sum()}) '
            f'OOS {v[g.oos].mean():+6.1f} (n{g.oos.sum()}) | ex-top5% mean {(v.sum() - top) / max(1, len(v) - len(v) // 20):+6.1f}')
out = [f'{len(ETF)} sector/industry ETFs, flow days with z: {len(A)} ({A.date.min().date()}..{A.date.max().date()}); z>=2 share {(A.z >= 2).mean():.1%}']
heavy = A[(A.z >= 2) & A.muted]
ctrl = A[(A.z.abs() < 1)]
for h in (5, 10, 20):
    c = f'x{h}'
    out.append(f'\n== excess over SPY, entry t+1 close, {h} sessions (bp)')
    out.append(line('heavy creation z>=2, muted', heavy, c))
    out.append(line('heavy creation z>=2, any price', A[A.z >= 2], c))
    out.append(line('heavy redemption z<=-2, muted', A[(A.z <= -2) & A.muted], c))
    # matched control: weight control cells to the heavy-day mix of (ETF, response tercile, volume tercile)
    key = ['t', 'rt', 'vt']; w = heavy.groupby(key).size().rename('w')
    cm = ctrl.groupby(key)[[c]].mean().join(w, how='inner'); cmo = ctrl.groupby(key + ['oos'])[[c]].mean()
    out.append(f'  {"matched ordinary-flow control":34s} mean {(cm[c] * cm.w).sum() / cm.w.sum() * 1e4:+6.1f} bp (cells {len(cm)})')
    d = heavy.join(ctrl.groupby(key)[c].mean().rename('cx'), on=key).dropna(subset=['cx']); dd = (d[c] - d.cx) * 1e4
    out.append(f'  heavy-muted minus its matched cell mean: n {len(d)} mean {dd.mean():+6.1f} t {dd.mean() / dd.std() * np.sqrt(len(dd)):+.2f} '
               f'median {dd.median():+6.1f} | IS {dd[~d.oos].mean():+6.1f} OOS {dd[d.oos].mean():+6.1f}')
# by-ETF, 20d, to see if one fund carries it
out.append('\n== heavy-muted 20-session excess by ETF (bp): ' + ', '.join(f'{t} {g.x20.mean() * 1e4:+.0f} (n{len(g)})' for t, g in heavy.groupby('t')))
# events overlap within an ETF (consecutive heavy days): count clusters
cl = heavy.sort_values(['t', 'date']).groupby('t').date.apply(lambda s: (s.diff().dt.days.fillna(99) > 7).sum()).sum()
out.append(f'independent heavy-muted clusters (>7 days apart per ETF): {cl}')
print('\n'.join(out)); open('engine/reports/etf_creation_follow.txt', 'w').write('\n'.join(out) + '\n')
