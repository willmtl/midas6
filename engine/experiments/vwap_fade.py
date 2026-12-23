"""Failed opening-range breakout back through the 9:30 VWAP (IQCapital video Hk2kAEa9phM, Dan Cooke, NQ/ES scalper,
claims 70-80% win rate at negative R), 2026-12-23. QQQ / SPY 1-minute bars stand in for MNQ / MES. Mechanical "newbie" version:
opening range = 9:30-9:44 high/low; from 9:45 the first 1-minute close beyond one side is the break (trapped traders);
then the first 1-minute close back across the VWAP anchored at 9:30, against the break, enters at that close (no entry after
11:00, one trade per ticker a day). Stop = the session extreme on the break side (filled at the stop, or the bar open if it
gaps through); target = the other side of the opening range; else out at the 15:59 close. 1 bp a side.
Variants: 'm7' = NVDA and AAPL also on the trade's side of their own 9:30 VWAP at the entry minute; 'm7x4' = 4+ of the
Magnificent 7; 'nochase' = skip when the entry close is more than a third of the opening range past VWAP.
Equity: 1% of equity risked on the stop distance, leverage capped at 4x (as orb.py). Columns all | IS 2020-23 | OOS 2024+.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/vwap_fade.py"""
import numpy as np
import pandas as pd
from engine import data

COST, RISK, LEV = 1e-4, .01, 4.0
M7 = ('NVDA', 'AAPL', 'MSFT', 'AMZN', 'GOOGL', 'META', 'TSLA')


def bars1(tk):
    """Regular-session 1-minute bars with the VWAP anchored at 9:30, fetched a month at a time (cached)."""
    out = []
    for m in pd.period_range('2020-01', '2026-11', freq='M'):
        sym = 'FB' if tk == 'META' and m < pd.Period('2022-06', 'M') else tk   # META traded as FB until 2022-06-09
        def build(a=m.start_time.date(), b=m.end_time.date(), sym=sym):
            df = pd.DataFrame(data._polygon(f"/v2/aggs/ticker/{sym}/range/1/minute/{a}/{b}", adjusted="false", limit=50000),
                              columns=['t', 'o', 'h', 'l', 'c', 'v', 'vw'])
            df.index = pd.to_datetime(df.t, unit='ms', utc=True).dt.tz_convert('America/New_York')
            return df.rename(columns={'o': 'open', 'h': 'high', 'l': 'low', 'c': 'close', 'v': 'vol'})[['open', 'high', 'low', 'close', 'vol', 'vw']]
        out.append(data._cached(f"bars1m_m/{tk}/{m}", build).between_time('09:30', '15:59'))
    df = pd.concat(out)
    day = df.index.date
    pv = (df.vw * df.vol).groupby(day).cumsum()
    df['vwap'] = pv / df.vol.groupby(day).cumsum()
    return df


def trades(g, side_ok, nochase):
    """[(entry time, direction, return, R)] for one session, at most one trade."""
    if len(g) < 120 or g.index[0].strftime('%H:%M') != '09:30':
        return []
    orh, orl = g.high.iloc[:15].max(), g.low.iloc[:15].min()
    brk, d = None, 0
    for i in range(15, len(g)):
        t, b = g.index[i], g.iloc[i]
        if t.strftime('%H:%M') > '11:00':
            return []
        if brk is None:
            brk = 1 if b.close > orh else -1 if b.close < orl else None
            continue
        d = -brk                                            # trade against the break
        if d * (b.close - b.vwap) > 0 and d * (g.close.iloc[i - 1] - g.vwap.iloc[i - 1]) <= 0:
            if nochase and d * (b.close - b.vwap) > (orh - orl) / 3:
                return []
            if not side_ok(t, d):
                continue
            entry = b.close
            stop = g.low.iloc[:i + 1].min() if d == 1 else g.high.iloc[:i + 1].max()
            tgt = orh if d == 1 else orl
            if d * (tgt - entry) <= 0 or d * (entry - stop) <= 0:
                return []
            ex = g.close.iloc[-1]
            for _, x in g.iloc[i + 1:].iterrows():
                if d * (x.low if d == 1 else x.high) <= d * stop:
                    ex = min(stop, x.open) if d == 1 else max(stop, x.open)
                    break
                if d * (x.high if d == 1 else x.low) >= d * tgt:
                    ex = max(tgt, x.open) if d == 1 else min(tgt, x.open)
                    break
            risk = abs(entry - stop) / entry
            r = d * (ex / entry - 1) - 2 * COST
            return [(t, d, r, r / risk, risk)]
    return []


def stats(T, sess):
    T = T.sort_values('t')
    pos = np.minimum(RISK / T.risk, LEV)
    eq = (pos * T.r).groupby(T.t.dt.date).sum().reindex(sess, fill_value=0.0)
    yrs = len(eq) / 252
    c = (1 + eq).prod() ** (1 / yrs) - 1
    sh = eq.mean() / eq.std() * np.sqrt(252) if eq.std() > 0 else 0
    dd = ((1 + eq).cumprod() / (1 + eq).cumprod().cummax() - 1).min()
    return f"n {len(T):4d} win {(T.r > 0).mean() * 100:3.0f}% meanR {T.R.mean():+.2f} CAGR {c * 100:+5.1f} Sh {sh:+.2f} DD {dd * 100:5.1f}"


if __name__ == '__main__':
    B = {tk: bars1(tk) for tk in ('QQQ', 'SPY') + M7}
    above = pd.DataFrame({tk: np.sign(B[tk].close - B[tk].vwap) for tk in M7})
    rules = {
        'base': lambda t, d: True,
        'm7': lambda t, d: t in above.index and (above.loc[t, ['NVDA', 'AAPL']] == d).all(),
        'm7x4': lambda t, d: t in above.index and (above.loc[t] == d).sum() >= 4,
    }
    out = []
    for tk in ('QQQ', 'SPY'):
        days = {k: g for k, g in B[tk].groupby(B[tk].index.date)}
        sess = sorted(days)
        for nm, ok in rules.items():
            for nc in (False, True):
                T = pd.DataFrame([x for g in days.values() for x in trades(g, ok, nc)], columns=['t', 'd', 'r', 'R', 'risk'])
                if T.empty:
                    continue
                T['t'] = pd.to_datetime(T.t.astype(str).str[:19])
                lab = f"{tk} {nm}{' nochase' if nc else ''}"
                IS = T[T.t.dt.year <= 2023]; OOS = T[T.t.dt.year >= 2024]
                si = [d for d in sess if d.year <= 2023]; so = [d for d in sess if d.year >= 2024]
                out.append(f"\n{lab}\n  all {stats(T, sess)}\n  IS  {stats(IS, si)}\n  OOS {stats(OOS, so)}")
                q = T.r.quantile([.01, .05, .25, .5, .75, .95, .99]) * 100
                top = T.r.nlargest(max(1, len(T) // 20)).sum() / T.r.sum() if T.r.sum() > 0 else float('nan')
                out.append("  trade % q01/05/25/50/75/95/99 " + ' '.join(f"{v:+.2f}" for v in q)
                           + f" | top 5% of trades = {top * 100:.0f}% of total | long {(T.d == 1).mean() * 100:.0f}%"
                           + f" long mean {T.r[T.d == 1].mean() * 100:+.3f} short {T.r[T.d == -1].mean() * 100:+.3f}")
    txt = '\n'.join(out)
    print(txt)
    open('engine/reports/vwap_fade.txt', 'w').write(__doc__ + txt + '\n')
