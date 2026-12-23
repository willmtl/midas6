"""19 daily futures strategies stacked (video SpyfHeZ0cNM "Here, Have My Holy Grail Trading Strategy", 2026-12-11: $1.28M on
1 contract each, 2008-2026, every year green, max drawdown $17k; the 19 were picked from 42 for the smoothest stacked curve),
2026-12-23. No futures data here, so ETF / ETN proxies: ZN IEF, ZB TLT, 6J FXY, corn CORN, soybeans SOYB, cotton BAL and coffee JO
(2017-2023 only, delisted), sugar CANE, crude USO, natgas UNG, gold GLD, Dow DIA, Nasdaq QQQ. Daily split-adjusted bars.
Rules as read out: signal at the daily close, market order at the next open, stop (and target) intrabar from the fill (a gap
through fills at the open, stop checked first), close-based exits at the next open. "Strong close exit" = a close above the prior
bar's high. Dollar stops / targets become % of a typical contract notional (shortcut: fixed %, the futures' $ amount is a smaller %
when prices are high; ETF price levels can't stand in because USO / UNG decay): ZN 125k, ZB 150k, 6J 105k, corn 25k, soy 60k,
cotton 40k, coffee 55k, sugar 19k, crude 70k, natgas 35k, gold 160k; the Dow ($5/pt) and Nasdaq (250 pt) stops use DIA x 100 and
QQQ x 40.6 at the fill. Cost 2 bp a side (commodity ETNs / small ETFs 5 bp). Bars not dividend-adjusted (bond funds' coupons
missing: the long-bond legs are understated by ~3%/yr of their in-market time).
Each strategy holds 1x notional while in a trade (daily mark to market); the stack sums them, scaled to 10% annual vol.
'drift' = the proxy's mean daily return x direction over all days, so in-market mean minus drift is the timing edge.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/holy_grail19.py"""
import numpy as np
import pandas as pd
from engine import data

NOT = dict(IEF=125e3, TLT=150e3, FXY=105e3, CORN=25e3, SOYB=60e3, BAL=40e3, JO=55e3, CANE=19e3, USO=70e3, UNG=35e3, GLD=160e3)
WIDE = {'CORN', 'SOYB', 'BAL', 'JO', 'CANE'}


def load(tk):
    b = data.bars(tk, '2007-01-01')
    return pd.DataFrame({'o': b.adj_open, 'h': b.adj_high, 'l': b.adj_low, 'c': b.adj_close})


sma = lambda x, n: x.rolling(n).mean()
ema = lambda x, n: x.ewm(span=n, adjust=False).mean()
xup = lambda a, b: (a > b) & (a.shift() <= (b.shift() if hasattr(b, 'shift') else b))
xdn = lambda a, b: (a < b) & (a.shift() >= b.shift())
outside = lambda d: (d.h > d.h.shift()) & (d.l < d.l.shift())
dwidth = lambda d, n: (d.h.rolling(n).max() - d.l.rolling(n).min()) / d.c
lower_lows = lambda d, n: (d.l < d.l.shift()).rolling(n).sum()
strong = lambda d: d.c > d.h.shift()


def tr(d):
    return pd.concat([d.h - d.l, (d.h - d.c.shift()).abs(), (d.l - d.c.shift()).abs()], axis=1).max(axis=1)


def adx(d, n):
    up, dn = d.h.diff(), -d.l.diff()
    pdm, mdm = up.where((up > dn) & (up > 0), 0.0), dn.where((dn > up) & (dn > 0), 0.0)
    a = tr(d).ewm(alpha=1 / n, adjust=False).mean()
    pdi, mdi = 100 * pdm.ewm(alpha=1 / n, adjust=False).mean() / a, 100 * mdm.ewm(alpha=1 / n, adjust=False).mean() / a
    return (100 * (pdi - mdi).abs() / (pdi + mdi)).ewm(alpha=1 / n, adjust=False).mean()


def rsi(c, n):
    g = c.diff()
    return 100 - 100 / (1 + g.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean() / (-g.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean())


def vhf(c, n):
    return (c.rolling(n).max() - c.rolling(n).min()) / c.diff().abs().rolling(n).sum()


def er(c, n):
    return (c - c.shift(n)).abs() / c.diff().abs().rolling(n).sum()


def rsq(c, n):
    t = pd.Series(np.arange(len(c)), c.index, dtype=float)
    return c.rolling(n).corr(t) ** 2


def chop(d, n):
    return 100 * np.log10(tr(d).rolling(n).sum() / (d.h.rolling(n).max() - d.l.rolling(n).min())) / np.log10(n)


def fvg_long(d):
    """Gap: bar k's low above bar k-2's high. Within 5 bars, a low into the gap bottom and a close back above it, no close below since."""
    h, l, c = d.h.values, d.l.values, d.c.values
    sig = np.zeros(len(d), bool)
    for k in range(2, len(d)):
        if l[k] <= h[k - 2]:
            continue
        bot = h[k - 2]
        for t in range(k + 1, min(k + 5, len(d))):
            if c[t] < bot:
                break
            if l[t] <= bot:
                sig[t] = True
                break
    return pd.Series(sig, d.index)


# name: (proxy, direction, signal(d), stop $, target $, exit(d, fill) -> close-based bool series or None, time exit in closes)
S = {
    '1 ZN ema65 cross': ('IEF', 1, lambda d: xup(d.c, ema(d.c, 65)) & (d.c > sma(d.c, 80)), 2000, 2000, None, 20),
    '2 ZB 5/140 cross': ('TLT', 1, lambda d: xup(sma(d.c, 5), sma(d.c, 140)) & (d.c > sma(d.c, 120)), 1000, None, strong, 0),
    '3 6J slope60 long': ('FXY', 1, lambda d: ((s := sma(d.c, 60)) - s.shift(2) > 0) & (s.shift(1) - s.shift(3) <= 0) & (d.c > s),
                          2000, 1000, strong, 0),
    '4 6J inside-bar short': ('FXY', -1, lambda d: (d.h.shift() < d.h.shift(2)) & (d.l.shift() > d.l.shift(2)) & (d.c < d.l.shift())
                              & (dwidth(d, 20) < .04), 2000, 1000, lambda d: d.c > d.c.shift(40), 0),
    '5 corn 4 down closes': ('CORN', 1, lambda d: (d.c < d.c.shift()).rolling(4).sum().eq(4) & (vhf(d.c, 80) < .2), 1000, 1000, strong, 0),
    '6 corn outside short': ('CORN', -1, lambda d: outside(d) & (d.c < d.c.shift()) & (lower_lows(d, 30) >= 13), 2000, None, None, 25),
    '7 soy 20d breakout': ('SOYB', 1, lambda d: d.c > d.h.rolling(20).max().shift(), 'atr2', None, None, 30),
    '8 soy sma45 short': ('SOYB', -1, lambda d: xdn(d.c, sma(d.c, 45)) & (d.c > sma(d.c, 100)), 2000, None, lambda d: d.c < ema(d.c, 50), 0),
    '9 cotton outside long': ('BAL', 1, lambda d: outside(d) & (d.c > d.c.shift()) & (d.c >= (lo := d.l.rolling(40).min())
                              + .6 * (d.h.rolling(40).max() - lo)), 1000, None, 'up1500', 0),
    '10 cotton failed bo short': ('BAL', -1, lambda d: (d.h > (hh := d.h.rolling(25).max().shift())) & (d.c < hh) & (adx(d, 10) < 30),
                                  500, 2000, lambda d: d.c < d.l.shift(), 0),
    '11 coffee ema60 short': ('JO', -1, lambda d: (d.h > (e := ema(d.c, 60))) & (d.c < e) & ((d.c > d.c.shift()).rolling(20).sum() >= 11),
                              2000, None, lambda d: d.c < d.l.shift(), 0),
    '12 sugar 50d breakout': ('CANE', 1, lambda d: (d.c > d.h.rolling(50).max().shift()) & (er(d.c, 50) < .2), 2000, 2000, strong, 0),
    '13 crude 70d high': ('USO', 1, lambda d: (d.h >= d.h.rolling(70).max().shift()) & (rsq(d.c, 20) < .7), 2000, None, strong, 0),
    '14 crude short dip': ('USO', -1, lambda d: (d.c < d.c.shift(15)) & (d.c > sma(d.c, 140)), 1000, None, lambda d: d.c < sma(d.c, 4), 0),
    '15 natgas weak close': ('UNG', 1, lambda d: ((d.c - d.l) <= .2 * (d.h - d.l)) & (lower_lows(d, 40) >= 23), 1000, None, strong, 0),
    '16 gold 120d up, chop': ('GLD', 1, lambda d: (d.c > d.c.shift(120)) & (chop(d, 10) < 55), 2000, None, strong, 0),
    '17 Dow rsi30 x50': ('DIA', 1, lambda d: xup(rsi(d.c, 30), 50) & (d.c > sma(d.c, 160)), 1000, 2000, strong, 0),
    '18 Nasdaq FVG long': ('QQQ', 1, fvg_long, 'nq250', 'nq250', None, 0),
    '19 Nasdaq outside short': ('QQQ', -1, lambda d: outside(d) & (d.c < d.c.shift()) & (dwidth(d, 180) < .26), 1000, None,
                                lambda d: d.c < ema(d.c, 8), 0),
}


def frac(tk, usd, p, atr):
    if usd == 'atr2':
        return 2 * atr / p
    if usd == 'nq250':
        return 250 / (p * 40.6)
    if tk == 'QQQ':
        return usd / 20 / (p * 40.6)
    if tk == 'DIA':
        return usd / 5 / (p * 100)
    return usd / NOT[tk]


def sim(tk, d, side, sig, stop, tgt, ex, hold):
    o, h, l, c = d.o.values, d.h.values, d.l.values, d.c.values
    atr = tr(d).rolling(14).mean().values
    sig = sig.fillna(False).values
    exc = ex(d).fillna(False).values if callable(ex) else None
    cost = 5e-4 if tk in WIDE else 2e-4
    day = np.zeros(len(d))
    T, t, n = [], 0, len(d)
    while t < n - 1:
        if not sig[t] or np.isnan(atr[t]):
            t += 1
            continue
        i, p = t + 1, o[t + 1]
        sp = p * (1 - side * frac(tk, stop, p, atr[t]))
        tp = None if tgt is None else p * (1 + side * frac(tk, tgt, p, atr[t]))
        up = p * (1 + frac(tk, 1500, p, 0)) if ex == 'up1500' else None
        prev, x, j = p, None, i
        while j < n:
            if j > i and side * (o[j] - sp) <= 0:
                x = o[j]
            elif side * ((l[j] if side == 1 else h[j]) - sp) <= 0:
                x = sp
            elif tp is not None and j > i and side * (o[j] - tp) >= 0:
                x = o[j]
            elif tp is not None and side * ((h[j] if side == 1 else l[j]) - tp) >= 0:
                x = tp
            if x is not None:
                day[j] += side * (x / prev - 1)
                break
            day[j] += side * (c[j] / prev - 1)
            prev = c[j]
            closes = j - i + 1
            if (hold and closes >= hold) or (exc is not None and exc[j]) or (up is not None and c[j] >= up):
                if j + 1 < n:
                    x, j = o[j + 1], j + 1
                    day[j] += side * (x / prev - 1)
                break
            j += 1
        if x is None:
            break                                            # still open at the end: marked to the last close, not counted
        day[i] -= cost
        day[j] -= cost
        T.append((d.index[j], side * (x / p - 1) - 2 * cost))
        t = j                                                # the exit day's close can signal a new entry
    return pd.Series(day, d.index), pd.DataFrame(T, columns=['t', 'r'])


def sh(x):
    return x.mean() / x.std() * np.sqrt(252) if x.std() > 0 else 0.0


if __name__ == '__main__':
    P = {tk: load(tk) for tk in {v[0] for v in S.values()}}
    per = (('08-16', '2008', '2016'), ('17-23', '2017', '2023'), ('24-26', '2024', '2026'))
    out, R = [], {}
    for nm, (tk, side, f, stop, tgt, ex, hold) in S.items():
        d = P[tk]
        day, T = sim(tk, d, side, f(d), stop, tgt, ex, hold)
        day = day[day.index >= '2008-01-01']
        T = T[T.t >= '2008-01-01']
        R[nm] = day
        live = (d.index >= '2008-01-01')
        inm = day != 0
        drift = side * d.c.pct_change()[live].mean()
        pnl = T.r.sort_values(ascending=False)
        top = pnl.iloc[:max(1, len(T) // 20)].sum()
        out.append(f"{nm:26s} {tk:4s} n {len(T):4d} win {(T.r > 0).mean() * 100:3.0f}% mean {T.r.mean() * 100:+5.2f}% "
                   f"total {T.r.sum() * 100:+6.1f}% top5% {top * 100:+6.1f}% rest {(pnl.sum() - top) * 100:+6.1f}% | "
                   f"in mkt {inm.mean() * 100:3.0f}% edge {(day[inm].mean() - drift) * 1e4:+5.1f}bp/d Sh {sh(day):+.2f} | "
                   + ' '.join(f"{p_} {sh(day[a:b]):+.2f}" for p_, a, b in per))
        print(out[-1], flush=True)
    A = pd.DataFrame(R).fillna(0.0)
    st = A.sum(axis=1)
    st = st * .10 / (st.std() * np.sqrt(252))
    eq = (1 + st).cumprod()
    dd = (eq / eq.cummax() - 1).min()
    yr = st.groupby(st.index.year).apply(lambda x: (1 + x).prod() - 1)
    srt = st.sort_values()
    k = max(1, len(st) // 100)
    out += ['', f"STACK (sum of 19 at 1x, scaled to 10% vol): Sh {sh(st):+.2f} CAGR {(eq.iloc[-1] ** (252 / len(st)) - 1) * 100:+.1f}% "
            f"DD {dd * 100:.1f}% | " + ' '.join(f"{p_} {sh(st[a:b]):+.2f}" for p_, a, b in per),
            f"  green years {(yr > 0).sum()}/{len(yr)}: " + ' '.join(f"{y}:{v * 100:+.0f}" for y, v in yr.items()),
            f"  top 1% days {srt.iloc[-k:].sum() / st.sum() * 100:.0f}% of total, bottom 1% {srt.iloc[:k].sum() / st.sum() * 100:.0f}%; "
            f"without top 1% days Sh {sh(st.drop(srt.index[-k:])):+.2f}",
            f"  strategies with Sh > 0: {sum(sh(A[c]) > 0 for c in A)}/19; 17-26 Sh > 0: {sum(sh(A[c]['2017':]) > 0 for c in A)}/19; "
            f"mean pairwise corr {A.corr().values[np.triu_indices(19, 1)].mean():+.2f}"]
    print('\n'.join(out[-4:]))
    open('engine/reports/holy_grail19.txt', 'w').write(__doc__ + '\n' + '\n'.join(out) + '\n')
