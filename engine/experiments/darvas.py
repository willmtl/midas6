"""Darvas box (youtube Q8DzFbBiC_4, Algo Street): claims NDX 1985+ DD never > 19% (in market 17%, far below B&H),
BTC 2014+ 'every box' $10k -> $3.96M vs B&H $1.1M. Box: a high not exceeded for the next 3 days = top; then the lowest
low that holds for 3 days = bottom. Buy the close above the top (next open), stop just under the bottom, trailed up to
each new box's bottom. 'his' = the top must be a 52-week high; 'every' = any top. Cost 0.1% a side, cash earns 0.
yfinance daily bars. IS <= 2023 | OOS 2024+. Three horizons: mean 3d/10d/40d forward return after entries vs all days."""
import numpy as np
import pandas as pd
import yfinance as yf

N, COST = 3, .001
TK = {'^NDX': '1985-10-01', '^GSPC': '1985-10-01', 'GLD': '2004-11-18', 'BTC-USD': '2014-09-17', 'QQQ': '1999-03-10'}


def boxes(h, l, new_high):
    """Completed box (top, bottom) known at each day's close, NaN while forming."""
    hh = pd.Series(h).rolling(252, min_periods=1).max()
    top = bot = np.nan
    ti, bi, state = None, None, 'top'
    out = np.full((len(h), 2), np.nan)
    box = (np.nan, np.nan)
    for i in range(len(h)):
        if state == 'top':
            if ti is None or h[i] > h[ti]:
                ti = i if (not new_high or h[i] >= hh.iloc[i]) else None
            elif i - ti >= N:
                top, state, bi = h[ti], 'bot', None
        if state == 'bot':
            if h[i] > top:  # broke out before the bottom formed: restart from this high
                ti, state = (i if (not new_high or h[i] >= hh.iloc[i]) else None), 'top'
            elif bi is None or l[i] < l[bi]:
                bi = i
            elif i - bi >= N:
                box, state, ti = (top, l[bi]), 'top', None
        out[i] = box
    return out


def run(df, new_high):
    o, h, l, c = (df[k].values for k in ('Open', 'High', 'Low', 'Close'))
    bx = boxes(h, l, new_high)
    pos, stop, used = np.zeros(len(c)), np.nan, None
    ret, entries = np.zeros(len(c)), []
    for i in range(1, len(c)):
        if pos[i - 1]:
            px = min(o[i], stop) if l[i] < stop else None
            if px is not None:
                ret[i] = px / c[i - 1] - 1 - COST
                continue
            ret[i], pos[i] = c[i] / c[i - 1] - 1, 1
            if bx[i, 1] > stop and bx[i, 0] != used:
                stop = bx[i, 1] * .995  # newer box higher up: trail the stop
        elif i >= 2 and not pos[i - 2] and c[i - 1] > bx[i - 1, 0] and bx[i - 1, 0] != used:
            used, stop, pos[i] = bx[i - 1, 0], bx[i - 1, 1] * .995, 1
            entries.append(df.index[i])
            ret[i] = c[i] / o[i] - 1 - COST if l[i] >= stop else min(o[i], stop) / o[i] - 1 - 2 * COST
            pos[i] = l[i] >= stop
    return pd.Series(ret, df.index), pos, entries


def stats(r, per):
    eq = (1 + r).cumprod()
    yrs = len(r) / per
    return eq.iloc[-1] ** (1 / yrs) - 1, r.mean() / r.std() * np.sqrt(per), (eq / eq.cummax() - 1).min(), eq.iloc[-1]


for tk, start in TK.items():
    df = yf.download(tk, start=start, auto_adjust=True, progress=False)
    df.columns = df.columns.get_level_values(0)
    df = df.dropna()
    per = 365 if tk.startswith('BTC') else 252
    bh = df.Close.pct_change().fillna(0)
    b = stats(bh, per)
    print(f"\n{tk} {df.index[0]:%Y}-{df.index[-1]:%Y}  B&H CAGR {b[0]:.1%} Sharpe {b[1]:.2f} DD {b[2]:.1%} x{b[3]:,.0f}")
    fwd = {k: df.Close.shift(-k) / df.Close - 1 for k in (3, 10, 40)}
    for nm, nh in (('his', True), ('every', False)):
        r, pos, ent = run(df, nh)
        s = stats(r, per)
        isr, oos = r[r.index.year <= 2023], r[r.index.year >= 2024]
        sh = lambda x: x.mean() / x.std() * np.sqrt(per)
        hz = ' '.join(f"{k}d {fwd[k].reindex(ent).mean():+.2%}/{fwd[k].mean():+.2%}" for k in (3, 10, 40))
        print(f"  {nm:5s}: CAGR {s[0]:.1%} Sharpe {s[1]:.2f} DD {s[2]:.1%} x{s[3]:,.0f} in mkt {pos.mean():.0%} "
              f"trades {len(ent)} | IS {sh(isr):.2f} OOS {sh(oos):.2f} B&H OOS {sh(bh[bh.index.year >= 2024]):.2f} "
              f"| fwd entry/all {hz}")
        yr = pd.DataFrame({'box': (1 + r).groupby(r.index.year).prod() - 1, 'bh': (1 + bh).groupby(bh.index.year).prod() - 1})
        bad = yr[yr.bh < -.2]
        if len(bad):
            print('    B&H down years: ' + ', '.join(f"{y} {x.bh:+.0%}/{x.box:+.0%}" for y, x in bad.iterrows()))
