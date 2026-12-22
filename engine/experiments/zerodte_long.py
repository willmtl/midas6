"""Buying SPXW 0DTE calls / puts on intraday signals, standalone (the X 0DTE directional styles, late 2026).
Contract: first strike out of the money (1 strike OTM) at entry, call for up, put for down. ThetaData 1-minute NBBO
(cache from dl_chain1m.py). Entry at mid (IBKR, liquid SPXW; ENTRY=ask for the pessimistic case); exits: take-profit
limits fill at the TP price once the bid reaches it, stops / time exits sell at that minute's bid. $0.65 a contract a side.
Signals
  orbN   N-minute opening range (5/15/30) on SPY 5-min bars: first 5-min close beyond it before 12:00, enter at its close
  ema    1-minute EMA 9 / 21 cross of SPX (parity spot), 10:00-15:00, one position at a time, every cross
Exits: hold (15:55 bid), rng (orb only: SPY 5-min close back beyond the range's other side), and TP/SL % of premium
10/10, 25/25, 50/50, 100/50.
Book: premium = 2% of the account a trade; daily return = sum of 0.02 x trade return. IS <= 2023 | OOS 2024+.
  deck-stack exec backend -- python -u -m engine.experiments.zerodte_long"""
import os
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.intraday import frame

FEE, RISK, ENTRY = .0065, .02, os.environ.get('ENTRY', 'mid')
EXITS = {'hold': None, '10/10': (.1, .1), '25/25': (.25, .25), '50/50': (.5, .5), '100/50': (1, .5)}
spy = data.bars('SPY')['close']
days = [d for d in spy.index[spy.index >= '2021-01-01'] if d >= pd.Timestamp('2022-05-16') or d.weekday() in (0, 2, 4)]


def trade(g, t0, side, exit_, out_t=None):
    """Return on premium of a 1-strike-OTM 0DTE option bought at minute t0; out_t = forced exit minute."""
    x0 = g[g.t == t0]
    if x0.empty:
        return None
    S, R = x0.S.iloc[0], 'C' if side > 0 else 'P'
    o = x0[(x0.strike - S) * side > 0]
    if o.empty:
        return None
    k = o.strike.iloc[0] if side > 0 else o.strike.iloc[-1]
    q = g[(g.strike == k) & (g.t >= t0)].set_index('t')
    b, a = q[R + 'b'], q[R + 'a']
    e = a.iloc[0] if ENTRY == 'ask' else (b.iloc[0] + a.iloc[0]) / 2
    if e <= .1:
        return None
    px, t = b.iloc[-1], q.index[0]  # 15:55 bid; t set for a 1-row q
    for t in q.index[1:]:
        if exit_ and b[t] >= e * (1 + exit_[0]):
            px = e * (1 + exit_[0]); break
        if exit_ and b[t] <= e * (1 - exit_[1]):
            px = b[t]; break
        if out_t and t >= out_t:
            px = b[t]; break
    return (px - e - 2 * FEE) / e, q.index.get_loc(t) if len(q) else 0


def day(d):
    try:
        g, b5 = frame('SPXW', d, d, '1m'), data.bars_5m('SPY', f'{d:%Y-%m-%d}')
    except Exception:
        return []
    if g is None or b5 is None or len(b5) < 70 or not (g.t == '15:55').any():
        return []
    rows, tt = [], b5.index.strftime('%H:%M')
    end = lambda i: (b5.index[i] + pd.Timedelta(minutes=5)).strftime('%H:%M')  # bar close minute
    for N in (5, 15, 30):
        rng = b5[b5.index < b5.index[0] + pd.Timedelta(minutes=N)]
        hi, lo = rng.high.max(), rng.low.min()
        for i in range(len(rng), len(b5)):
            if tt[i] >= '12:00':
                break
            side = 1 if b5.close.iloc[i] > hi else -1 if b5.close.iloc[i] < lo else 0
            if side:
                back = next((end(j) for j in range(i + 1, len(b5))
                             if (b5.close.iloc[j] < lo if side > 0 else b5.close.iloc[j] > hi)), None)
                for ex, v in list(EXITS.items()) + [('rng', None)]:
                    r = trade(g, end(i), side, v, back if ex == 'rng' else None)
                    if r:
                        rows.append(dict(d=d, s=f'orb{N}', ex=ex, side=side, ret=r[0]))
                break
    S = g.groupby('t').S.first()
    S = S[S.index <= '15:55']
    f, s = S.ewm(span=9, adjust=False).mean(), S.ewm(span=21, adjust=False).mean()
    cross = np.sign(f - s).diff().fillna(0)
    sig = cross[(cross != 0) & (cross.index >= '10:00') & (cross.index <= '15:00')]
    for ex, v in EXITS.items():
        busy = ''
        for t, c in sig.items():
            if t <= busy:
                continue
            r = trade(g, t, int(np.sign(c)), v)
            if r:
                rows.append(dict(d=d, s='ema', ex=ex, side=int(np.sign(c)), ret=r[0]))
                busy = S.index[min(S.index.get_loc(t) + r[1], len(S) - 1)]
    return rows


with ThreadPoolExecutor(4) as ex:
    df = pd.DataFrame([r for rs in ex.map(day, days) for r in rs])
_dst = f'engine/.cache/zerodte_long_{ENTRY}.parquet'
_tmp = str(_dst) + ".tmp"
df.to_parquet(_tmp)
os.replace(_tmp, _dst)
alld = spy.index[(spy.index >= df.d.min()) & (spy.index <= df.d.max())]   # every session (no-expiry days = 0) for sqrt(252)
sh = lambda r: r.mean() / r.std() * np.sqrt(252)
print(f"SPXW 0DTE long 1-strike OTM, entry at {ENTRY}, {df.d.nunique()} days. per trade mean/t/hit | daily book "
      f"(premium {RISK:.0%} a trade): CAGR, Sharpe all IS OOS, DD")
for (s, ex), x in df.groupby(['s', 'ex'], sort=False):
    ret = (RISK * x.groupby('d').ret.sum()).reindex(alld, fill_value=0)
    eq = (1 + ret).cumprod()
    yrs = (alld[-1] - alld[0]).days / 365.25
    print(f"  {s:5s} {ex:6s} n {len(x):5d} {x.ret.mean():+.3f} t {x.ret.mean() / x.ret.std() * np.sqrt(len(x)):+5.1f} "
          f"hit {(x.ret > 0).mean():.0%} | CAGR {100 * (eq.iloc[-1] ** (1 / yrs) - 1):+6.1f}% Sh {sh(ret):+.2f} "
          f"{sh(ret[alld.year <= 2023]):+.2f} {sh(ret[alld.year >= 2024]):+.2f} DD {100 * (eq / eq.cummax().clip(lower=1) - 1).min():.0f}%")
