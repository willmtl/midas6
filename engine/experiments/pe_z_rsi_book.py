"""Account simulation of pe_z_rsi.py's rule: P/E z <= -2.5 at month-end, RSI(14) back over 30 within 63 sessions, buy next close,
sell after 21 (or 42) sessions. Fixed weight per trade, max gross 100%, Covid included. Idle money in cash (0%) or in SPY.
  python -I engine/experiments/pe_z_rsi_book.py engine/.cache/pe_z engine/.cache/sse/SPY.json"""
import contextlib, io, json, sys
import numpy as np
import pandas as pd

with contextlib.redirect_stdout(io.StringIO()): exec(open('engine/experiments/pe_z_rsi.py', encoding='utf-8').read())
q = json.load(open(sys.argv[2]))['chart']['result'][0]; spy = pd.Series(q['indicators']['adjclose'][0]['adjclose'], pd.to_datetime(q['timestamp'], unit='s').normalize()).dropna(); spy = spy[~spy.index.duplicated(keep='last')].reindex(ix).ffill(); sr = spy.pct_change().fillna(0).values
sig = sorted(fire(entries(Z, -2.5), K['RSI over 30'])[0]); s0 = ix.searchsorted(pd.Timestamp('2013-02-01')); dr = np.nan_to_num(pd.DataFrame(V).pct_change(fill_method=None).values)


def met(x):
    e = (1 + x).cumprod(); return f'{(e.iloc[-1] ** (252 / len(x)) - 1) * 100:+5.1f}%/yr Sh {x.mean() / x.std() * 252 ** .5:.2f} DD {(e / e.cummax() - 1).min() * 100:4.0f}%'


def book(hold, w, bp, stop=None):
    W = np.zeros((n, V.shape[1])); tr = []; skipped = 0
    for i, c in sig:
        a = i + 1
        if a + 1 >= n: continue
        if W[a + 1].sum() + w > 1.0001 or W[a + 1, c] > 0: skipped += 1; continue
        b = min(a + hold, n - 1)
        if stop: k = np.flatnonzero(V[a + 1:b + 1, c] / V[a, c] - 1 <= -stop); b = min(a + 1 + k[0] + 1, b) if len(k) else b   # out at the close after the stop is hit
        W[a + 1:b + 1, c] = w; tr.append((ix[a], V[b, c] / V[a, c] - 1 - 2 * bp / 1e4, spy.iloc[b] / spy.iloc[a] - 1))
    g = W.sum(axis=1); to = np.abs(np.diff(W, axis=0, append=W[-1:])).sum(axis=1); R_ = (W * dr).sum(axis=1) - to * bp / 1e4
    return pd.Series(R_, ix)[s0:], pd.Series(R_ + (1 - g) * sr - to * 1e-4, ix)[s0:], pd.Series(g, ix)[s0:], pd.DataFrame(tr, columns=['d', 'r', 'spy']), skipped


S_ = pd.Series(sr, ix)[s0:]; print('SPY', met(S_), '| to 2019', met(S_[:'2019']), '| 2020+', met(S_['2020':]))
for hold in (21, 42):
    for w in (.1, .2):
        for bp in (5, 15, 30):
            c, m, g, t, sk = book(hold, w, bp)
            if bp == 5 or (hold == 21): print(f'hold {hold} size {w:.0%} cost {bp}bp/side: idle in cash {met(c)} | idle in SPY {met(m)} [{met(m[:"2019"])} | {met(m["2020":])}] | invested {g.mean() * 100:.0f}% of the time-weight, trades {len(t)}, skipped {sk}')
c, m, g, t, sk = book(21, .1, 15); x = t.r - t.spy; print(f'\ntrades at 15bp: mean {t.r.mean() * 100:+.1f}%, median {t.r.median() * 100:+.1f}%, win {(t.r > 0).mean() * 100:.0f}%; vs SPY mean {x.mean() * 100:+.1f}% beat {(x > 0).mean() * 100:.0f}%; worst 5 {[round(v * 100) for v in sorted(t.r)[:5]]}, best 5 {[round(v * 100) for v in sorted(t.r)[-5:]]}; days with no position {(g == 0).mean() * 100:.0f}%')
d = m - S_; mo = d.resample('ME').sum(); print('gain over SPY (idle in SPY, 10% size): ', f'{d.mean() * 25200:+.2f}%/yr, monthly t {mo.mean() / mo.std() * len(mo) ** .5:.1f}; by year', {int(y): round(float(v) * 100, 1) for y, v in d.groupby(d.index.year).sum().items()})
for s_ in (.1, .15, .2): c, m, g, t, sk = book(21, .1, 15, s_); print(f'stop {s_:.0%}: idle in SPY {met(m)}, trade mean {t.r.mean() * 100:+.1f}%, worst {t.r.min() * 100:.0f}%')
c1, m1, *_ = book(21, .1, 15); print('correlation of the cash version with SPY', round(c1.corr(S_), 2))
