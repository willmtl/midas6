"""Two candidates, pushed further (2026-12-19).
A. Weak gap-up close (gap_up_book.py: gap up, clv < 0.2, VIX up -> buy at the close, hold 5): it is in the market ~20% of
   the time, so trade it through the leveraged ETF (QLD 2x, TQQQ 3x, real prices, 2010+) instead of QQQ; pool the
   SPY / QQQ / IWM / DIA signals into one book (capital split among the sleeves in a trade that day); cash at T-bill.
B. beta3 top-50 at a 10% QQQ dip (topn_dip_iter.py: 38.5% / Sh 1.10 / DD -50.5, 2018+): the honest comparison it lacked,
   QQQ / QLD / TQQQ bought at the same 10% dip and held to the QQQ high.
2 bps per round trip. Columns CAGR / Sharpe / max DD / exposure, 2010+ and 2020+.
  deck-stack exec backend -- python -u engine/experiments/candidates_lever.py"""
import numpy as np, pandas as pd
import yfinance as yf

px = yf.download(['SPY', 'QQQ', 'IWM', 'DIA', 'QLD', 'TQQQ', 'SSO', 'UPRO', '^VIX'], start='2009-06-01',
                 auto_adjust=True, progress=False)
o, h, l, c = (px[k] for k in ('Open', 'High', 'Low', 'Close'))
ret = c.pct_change()
tb = yf.download('^IRX', start='2009-06-01', progress=False, multi_level_index=False)['Close'].reindex(c.index).ffill() / 100 / 252
COST = 0.0002


def stats(r, pos, start):
    r, pos = r[start:].fillna(0), pos[start:]
    eq = (1 + r).cumprod()
    yrs = len(r) / 252
    return f"{100 * (eq.iloc[-1] ** (1 / yrs) - 1):6.1f}% Sh {r.mean() / r.std() * np.sqrt(252):5.2f} " \
           f"DD {100 * (eq / eq.cummax().clip(lower=1) - 1).min():6.1f}% in {100 * (pos > 0).mean():3.0f}%"


def line(name, r, pos):
    print(f"  {name:34s} 2010+ {stats(r, pos, '2010')} | 2020+ {stats(r, pos, '2020')}")


# A. weak gap-up close
vixup = c['^VIX'] > c['^VIX'].shift()
def held(tk, hold=5):
    sig = (o[tk] > c[tk].shift()) & ((c[tk] - l[tk]) / (h[tk] - l[tk]) < .2) & vixup
    pos = pd.Series(0.0, c.index)
    for i in np.flatnonzero(sig.to_numpy()):
        pos.iloc[i + 1:i + 1 + hold] = 1  # bought at day i's close, earns days i+1..i+hold
    return pos, sig

print("A. weak gap-up close, hold 5, signal on the index ETF, traded in the instrument; idle cash 0 | T-bill")
for sig_tk, insts in (('QQQ', ('QQQ', 'QLD', 'TQQQ')), ('SPY', ('SPY', 'SSO', 'UPRO'))):
    pos, sig = held(sig_tk)
    for inst in insts:
        r = pos * ret[inst] - COST / 2 * pos.diff().abs()
        line(f"{sig_tk} signal -> {inst}", r, pos)
        line(f"{sig_tk} signal -> {inst} + T-bill", r + (1 - pos) * tb, pos)
ps = pd.DataFrame({tk: held(tk)[0] for tk in ('SPY', 'QQQ', 'IWM', 'DIA')})
w = ps.div(ps.sum(axis=1).replace(0, np.nan), axis=0).fillna(0)
r = (w * ret[ps.columns]).sum(axis=1) - COST / 2 * w.diff().abs().sum(axis=1)
on = (ps.sum(axis=1) > 0).astype(float)
line("pooled SPY/QQQ/IWM/DIA", r, on)
line("pooled + T-bill", r + (1 - on) * tb, on)
lev = {'QQQ': 'TQQQ', 'SPY': 'UPRO'}
r3 = sum(w[k] * ret[v] for k, v in lev.items()) + sum(w[k] * ret[k] for k in ('IWM', 'DIA'))
line("pooled, QQQ/SPY legs 3x + T-bill", r3 - COST / 2 * w.diff().abs().sum(axis=1) + (1 - on) * tb, on)
for tk in ('QQQ', 'SPY'):
    line(f"{tk} buy & hold", ret[tk], pd.Series(1.0, c.index))

# B. 10% QQQ dip, held to the QQQ high
q = c['QQQ']
pos, inn, hi = pd.Series(0.0, c.index), False, q.iloc[0]
for i in range(len(q)):
    hi = max(hi, q.iloc[i]) if not inn else hi
    if inn and q.iloc[i] >= hi:
        inn, hi = False, q.iloc[i]
    elif not inn and q.iloc[i] <= .9 * hi:
        inn = True
    if i + 1 < len(q):
        pos.iloc[i + 1] = float(inn)
print("\nB. buy at a 10% QQQ dip (close), hold to the QQQ high; idle cash 0 | T-bill. beta3 top-50 (2018+): 38.5% Sh 1.10 DD -50.5")
for inst in ('QQQ', 'QLD', 'TQQQ'):
    r = pos * ret[inst] - COST / 2 * pos.diff().abs()
    line(f"dip -> {inst}", r, pos)
    line(f"dip -> {inst} + T-bill", r + (1 - pos) * tb, pos)
    print(f"  {'':34s} 2018+ {stats(r, pos, '2018')}")
