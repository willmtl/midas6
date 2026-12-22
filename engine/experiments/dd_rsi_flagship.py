"""Our DD score (indicators.independent: isortino, green = > 0) and RSI(14) vs its SMA14 applied to the flagship two ways:
  A. market timing: the signals on IWM / SPY / QQQ at formation vs the flagship's next month (rank IC, halves, on/off split)
  B. per pick: each pick's own DD / RSI state at formation vs its next-month return (filter or conviction candidate)
Closes from the DB (compute_news_effect.load_candles). Run: deck-stack exec backend -- python -u engine/experiments/dd_rsi_flagship.py"""
import os, sys, json, django
sys.path[:0] = ['backend', '.']; os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'rotation.settings'); django.setup()
import numpy as np, pandas as pd
from engine import indicators as ind
from engine.config import Config
from compute_news_effect import load_candles

d = json.load(open('/app/.data/studies/flagship_history.json'))
net = pd.Series(dict(d['monthly_net'])); net.index = pd.to_datetime(net.index)
cfg = Config().stock
picks = [(pd.Timestamp(m['date']), p) for m in d['months'] for p in m['picks'] if p.get('ticker')]
C = {t: x['Close'].astype(float) for t, x in load_candles(sorted({p['ticker'] for _, p in picks} | {'SPY', 'IWM', 'QQQ'})).items()}
for t in C: C[t].index = pd.to_datetime(C[t].index)
spy = C['SPY']


def state(t):
    """daily DD score (isortino) and RSI(14) minus its SMA14 for ticker t (independent vs SPY; SPY itself: plain dd_stock)"""
    c = C[t]
    r_ = c.pct_change()   # shortcut: daily moves >= 40% treated as splits and zeroed (raw closes); drops real 40% crashes too
    c = c.iloc[0] * (1 + r_.where(r_.abs() < 0.4, 0).fillna(0)).cumprod()
    x = ind.independent(c, spy, cfg)
    r = ind.rsi(c, cfg.rsi_len)
    return pd.DataFrame({'dd': x.dd_stock if t == 'SPY' else x.isortino, 'dd_raw': x.dd_stock, 'rsi': r, 'rsi_vs_ma': r - r.rolling(14).mean()})


def at(df, dt):
    df = df[df.index <= dt]
    return df.iloc[-1] if len(df) else None


h = len(net) // 2
ic = lambda s, f: s.rank().corr(f.rank())
print(f'A. market timing: signal at formation vs flagship next month ({len(net)} months, halves split at {net.index[h].date()})')
print(f"{'signal':26}{'IC':>7}{'H1':>7}{'H2':>7}   next month when on / off (months on)")
for t in ('IWM', 'SPY', 'QQQ'):
    S = state(t)
    M = pd.DataFrame({dt: at(S, dt) for dt in net.index}).T.astype(float)
    for k, s in (('DD score', M.dd), ('DD stock (raw)', M.dd_raw), ('RSI', M.rsi), ('RSI - SMA14', M.rsi_vs_ma)):
        s = s.dropna(); f = net.reindex(s.index)
        print(f"{t + ' ' + k:26}{ic(s, f):>+7.2f}{ic(s[:h], f[:h]):>+7.2f}{ic(s[h:], f[h:]):>+7.2f}")
    for lab, on in (('green DD', M.dd > 0), ('RSI > SMA14', M.rsi_vs_ma > 0), ('green DD + RSI > SMA14', (M.dd > 0) & (M.rsi_vs_ma > 0)),
                    ('red DD + RSI > SMA14', (M.dd <= 0) & (M.rsi_vs_ma > 0)), ('RSI < 40', M.rsi < 40)):
        f = net.reindex(on.index)
        print(f"  {t} {lab:24} {f[on].mean():+.1%} / {f[~on].mean():+.1%} ({int(on.sum())})   halves on-off {f[:h][on[:h]].mean() - f[:h][~on[:h]].mean():+.1%}"
              f" / {f[h:][on[h:]].mean() - f[h:][~on[h:]].mean():+.1%}")

print('\nB. per pick: own state at formation vs next-month return')
rows = []
cache = {}
for dt, p in picks:
    t = p['ticker']
    if t not in C or len(C[t].dropna()) < 80:
        continue
    if t not in cache:
        cache[t] = state(t)
    s = at(cache[t], dt)
    if s is None or (dt - s.name).days > 7:
        continue
    rows.append(dict(dt=dt, t=t, ret=p.get('ret') or 0, conv=bool(p.get('conviction')), **s.to_dict()))
P = pd.DataFrame(rows).dropna(subset=['dd', 'rsi_vs_ma'])
print(f'{len(P)} of {len(picks)} picks scored; mean ret {P.ret.mean():+.2%}, median {P.ret.median():+.2%}')
H = P.dt < net.index[h]
for k in ('dd', 'dd_raw', 'rsi', 'rsi_vs_ma'):
    print(f"  IC {k:10}{ic(P[k], P.ret):+.3f}  H1 {ic(P[k][H], P.ret[H]):+.3f}  H2 {ic(P[k][~H], P.ret[~H]):+.3f}")
for lab, on in (('green DD', P.dd > 0), ('RSI > SMA14', P.rsi_vs_ma > 0), ('green DD + RSI > SMA14', (P.dd > 0) & (P.rsi_vs_ma > 0)),
                ('red DD + RSI < SMA14', (P.dd <= 0) & (P.rsi_vs_ma <= 0)), ('RSI < 30', P.rsi < 30), ('RSI > 70', P.rsi > 70)):
    print(f"  {lab:24} n {int(on.sum()):4}  mean {P.ret[on].mean():+.2%} vs {P.ret[~on].mean():+.2%}  median {P.ret[on].median():+.2%} vs {P.ret[~on].median():+.2%}"
          f"  halves diff {P.ret[on & H].mean() - P.ret[~on & H].mean():+.2%} / {P.ret[on & ~H].mean() - P.ret[~on & ~H].mean():+.2%}")

# C. what-if from the trace (no engine rerun): gross month = weighted mean pick ret; dropped picks' weight goes to the rest
sh = lambda x: x.mean() / x.std() * 12 ** .5
comp = lambda x: (1 + x).prod() - 1
W = {(pd.Timestamp(m['date']), p['ticker']): float(p.get('weight') or 1) for m in d['months'] for p in m['picks'] if p.get('ticker')}
P['w'] = [W[(a, b)] for a, b in zip(P.dt, P.t)]
def book(keep):
    g = P[keep].groupby('dt').apply(lambda x: (x.w * x.ret).sum() / x.w.sum())
    return g.reindex(net.index).fillna(0.0)                   # whole book dropped: cash
def show(lab, x):
    print(f"  {lab:34} total {comp(x):+8.0%}  Sharpe {sh(x):.2f}  halves {comp(x[:h]):+6.0%} / {comp(x[h:]):+6.0%}  DD {((1 + x).cumprod() / (1 + x).cumprod().cummax().clip(lower=1) - 1).min():.0%}")
print('\nC. pick filters (gross, from the trace) and IWM RSI timing')
base = book(P.ret.notna()); show('all picks (gross)', base)
show('skip RSI < 30', book(~(P.rsi < 30)))
show('skip RSI > 70', book(~(P.rsi > 70)))
show('skip RSI < 30 or > 70', book(~((P.rsi < 30) | (P.rsi > 70))))
show('skip red DD + RSI < SMA14', book(~((P.dd <= 0) & (P.rsi_vs_ma <= 0))))
S = state('IWM'); M = pd.DataFrame({dt: at(S, dt) for dt in net.index}).T.astype(float)
on = (M.rsi_vs_ma > 0).reindex(net.index).fillna(False)
on2 = ((M.dd > 0) & (M.rsi_vs_ma > 0)).reindex(net.index).fillna(False)
show('net 1x', net)
for lab, o in (('IWM RSI > SMA14', on), ('IWM green DD + RSI > SMA14', on2)):
    show(f'{lab}: 1.5x on', net * np.where(o, 1.5, 1.0))
    show(f'{lab}: 0.5x off', net * np.where(o, 1.0, 0.5))

# D. the opposite: hold the flagship only in "special" months, cash (0%) otherwise
iw = C['IWM'].where(C['IWM'].pct_change().abs() < 0.65).ffill()
ddi = pd.Series({dt: at(iw / iw.rolling(252).max() - 1, dt) for dt in net.index})
m1 = pd.Series({dt: at(iw.pct_change(21), dt) for dt in net.index})
print('\nD. flagship only when on, cash otherwise (cash earns 0)')
for lab, o in (('rebound 10% (IWM >=10% off high, up 1m)', (ddi <= -0.10) & (m1 > 0)), ('rebound 5%', (ddi <= -0.05) & (m1 > 0)),
               ('IWM RSI > SMA14', on), ('IWM green DD + RSI > SMA14', on2), ('IWM RSI > SMA14 or rebound 10%', on | ((ddi <= -0.10) & (m1 > 0)))):
    x = net * o.astype(float)
    show(f'{lab} ({int(o.sum())} mo on)', x)
    print(f"      off months it skips: avg {net[~o].mean():+.1%}, {int((net[~o] > 0).sum())} of {int((~o).sum())} positive, compounded {comp(net[~o]):+.0%}")
