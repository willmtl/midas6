"""Dale Perryman SPX 0DTE iron flies (Theta Profits, 2026-10-11 article): ATM iron fly once the ATM straddle
("expected move") has fallen to 83% of its 09:35 value; wings 50 points early, narrowing to 20 by 15:00; stop = close the
whole fly when SPX is `credit` points from the short strike; no profit target, held to the close. Overlapping flies:
when SPX moves credit - 5 points from the latest fly's strike, open another fly `credit` points away in that direction
(article's 20 -> 15/20 and 15 -> 10/15 examples). Skips 3rd Wednesday, last trading day of the month, FOMC days.
SPXW 1-minute NBBO (dl_chain1m.py), sell bid / buy ask, $0.65 a leg. Stop fills: "trigger" at the trigger minute's
quotes, "next" at the next minute's. ENV: EM (0.83), MAXF (max flies a day, 6), LAST (no new fly after, 15:30).
Discretion variants (all configs in one pass, next-minute fills): WC = wings by cost, narrowest of 50..20
with both longs at ask <= WC (his ~0.40 target; 0 = time schedule); ROLL = after a stop, open a fresh ATM fly
(more time value); K = remove distance in credits (1 = his rule).
Book: 1 lot per fly on a $100k account (his stated minimum; flies ~25-30% of it), so day return = pts / 1000."""
import os
import re
from pathlib import Path
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.intraday import frame

FILL = os.environ.get('FILL', 'next')  # trigger: stop fills at the trigger minute's quotes
EM, MAXF, LAST = float(os.environ.get('EM', .83)), int(os.environ.get('MAXF', 6)), os.environ.get('LAST', '15:30')
FEE = .0065
FOMC = set(pd.to_datetime(re.search(r'FOMC = """(.*?)"""', (Path(__file__).parent / 'event_straddles.py')
                                    .read_text(), re.S).group(1).split()))
spy = data.bars('SPY')['close']
idx = spy.index[spy.index >= '2021-01-01']
month_end = set(pd.Series(idx, index=idx).groupby([idx.year, idx.month]).max()) - (
    {idx[-1]} if idx[-1] < idx[-1] + pd.offsets.BMonthEnd(0) else set())   # data end mid-month is not a month end
CFG = os.environ.get('CFG', '0/0/1 .4/0/1 0/1/1 .4/1/1 .4/1/.5 .4/1/.75 .4/1/1.5 .4/1/2').split()  # wc/roll/k
days = [d for d in idx if (d >= pd.Timestamp('2022-05-16') or d.weekday() in (0, 2, 4))
        and d not in FOMC and d not in month_end and not (d.weekday() == 2 and 15 <= d.day <= 21)]


def wing(t):
    m = int(t[:2]) * 60 + int(t[3:]) - 575  # minutes after 09:35
    return max(20, 50 - 5 * round(30 * m / 325 / 5))  # 50 at 09:35 -> 20 at 15:00


def day(g, C, fill, wc=0, roll=0, k=1.0):
    ts = sorted(g.t.unique())
    x = {t: y.set_index('strike') for t, y in g.groupby('t')}
    S = {t: y.S.iloc[0] for t, y in x.items()}
    atm = lambda t: x[t].index[np.abs(x[t].index - S[t]).argmin()]
    em = lambda t: (x[t].loc[atm(t), ['Cb', 'Ca', 'Pb', 'Pa']].sum()) / 2
    em0, flies, out, rolled = em(ts[0]), [], [], 0
    for i, t in enumerate(ts[1:], 1):
        for f in flies:  # stops
            if f['open'] and abs(S[t] - f['K']) >= k * f['c']:
                j = min(i + 1, len(ts) - 1) if fill == 'next' else i
                K, W, cost = f['K'], f['W'], None
                for tf in ts[j::-1]:   # missing leg: the latest minute (back from the fill minute) quoting all four legs
                    q = x[tf]
                    try:
                        cost = q.loc[K, 'Ca'] + q.loc[K, 'Pa'] - q.loc[K + W, 'Cb'] - q.loc[K - W, 'Pb']
                        break
                    except KeyError:
                        continue
                if cost is None:
                    cost = min(abs(S[ts[j]] - K), W)  # never quoted: intrinsic of the fly
                f['open'], f['pnl'] = False, f['c'] - cost - 8 * FEE
                rolled = roll
        if t > LAST or len(flies) >= MAXF:
            continue
        if not flies or rolled:
            rolled = 0
            if not flies and em(t) > EM * em0:
                continue
            K = atm(t)
        else:
            last = flies[-1]
            if abs(S[t] - last['K']) < max(last['c'] - 5, 5):
                continue
            K = last['K'] + np.sign(S[t] - last['K']) * last['c']
            K = x[t].index[np.abs(x[t].index - K).argmin()]
            if any(f['open'] and f['K'] == K for f in flies):
                continue
        W, q = wing(t), x[t]
        if wc:
            ok = [w for w in range(20, 55, 5) if {K - w, K + w} <= set(q.index)
                  and max(q.loc[K + w, 'Ca'], q.loc[K - w, 'Pa']) <= wc]
            W = ok[0] if ok else 50
        if not {K - W, K + W} <= set(q.index):
            continue
        cb, pb, ca, pa = ('Cm', 'Pm', 'Cm', 'Pm') if 'Cm' in q else ('Cb', 'Pb', 'Ca', 'Pa')
        c = q.loc[K, cb] + q.loc[K, pb] - q.loc[K + W, ca] - q.loc[K - W, pa]
        if c > 0:
            flies.append(dict(K=K, W=W, c=c, t=t, open=True))
    for f in flies:
        if f['open']:  # settle: credit - |C - K| capped at the wing
            f['pnl'] = f['c'] - min(abs(C - f['K']), f['W']) - 4 * FEE
        out.append(dict(t=f['t'], K=f['K'], W=f['W'], credit=f['c'], stopped=not f['open'], pnl=f['pnl']))
    return out


rows, seen = [], []   # seen: days with 1m data (book days; days without data are not zero-return days)
for d in days:
    try:
        g, b5 = frame('SPXW', d, d, '1m'), data.bars_5m('SPY', f'{d:%Y-%m-%d}')
    except Exception:
        continue
    if g is None or b5 is None or not len(b5) or not (g.t == '15:55').any():
        continue
    seen.append(d)
    if os.environ.get('MID'):  # IBKR-style mid fills on every leg; MID=entry: opening orders only
        for r in 'CP':
            g[r + 'm'] = (g[r + 'b'] + g[r + 'a']) / 2
            if os.environ['MID'] != 'entry':
                g[r + 'b'] = g[r + 'a'] = g[r + 'm']
    C = g[g.t == '15:55'].S.iloc[0] * spy[d] / b5.open.iloc[-1]
    for cfg in CFG:
        rows += [dict(d=d, fill=cfg, n=i, **o) for i, o in enumerate(day(g, C, FILL, *map(float, cfg.split('/'))))]
df = pd.DataFrame(rows)
_dst = f'engine/.cache/dale_fly_disc_{EM}_{MAXF}' + ('_' + FILL if FILL != 'next' else '') + ('_mid' + os.environ['MID'] if os.environ.get('MID') else '') + '.parquet'
_tmp = str(_dst) + ".tmp"
df.to_parquet(_tmp)
os.replace(_tmp, _dst)

sh = lambda r: r.mean() / r.std() * np.sqrt(252)
print(f"Dale SPXW 0DTE iron flies, EM {EM}, max {MAXF} flies, last entry {LAST}, {df.d.nunique()} days traded")
for fill, x in df.groupby('fill'):
    print(f"\n[{fill}] flies {len(x)} ({len(x) / x.d.nunique():.1f}/day), credit {x.credit.mean():.2f}, wing {x.W.mean():.0f}, "
          f"P&L {x.pnl.mean():+.3f} pts/fly (t {x.pnl.mean() / x.pnl.std() * np.sqrt(len(x)):+.1f}), "
          f"stopped {x.stopped.mean():.0%}, stopped-fly loss {x[x.stopped].pnl.mean():+.2f}")
    print("  by fly #: " + " ".join(f"{n}:{y.pnl.mean():+.2f}(n{len(y)})" for n, y in x.groupby('n')))
    r = x.groupby('d').pnl.sum().reindex(pd.DatetimeIndex(seen), fill_value=0.0) / 1000
    print(f"  worst day {1000 * r.min():.1f} pts (${100000 * r.min():,.0f}/lot), best {1000 * r.max():.1f}")
    for name, m in (('all', r.index.year > 0), ('IS', r.index.year <= 2023), ('OOS', r.index.year >= 2024)):
        y = r[m]
        eq = (1 + y).cumprod()
        yrs = (y.index[-1] - y.index[0]).days / 365.25
        print(f"  book {name}: CAGR {100 * (eq.iloc[-1] ** (1 / yrs) - 1):+.1f}% Sharpe {sh(y):.2f} "
              f"DD {100 * (eq / eq.cummax().clip(lower=1) - 1).min():.1f}%")
    print("  by year %: " + " ".join(f"{k}:{100 * ((1 + y).prod() - 1):+.1f}" for k, y in r.groupby(r.index.year)))
