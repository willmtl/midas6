# List 12 ideas 11-20: options on the 4% day pullback10 swing trades (+20% / 21 sessions / no stop), 2020-03+.
# EOD chains only (engine/.cache/chain_eod): buy at the ask, sell at the bid, expiry settles intrinsic. Option P&L is per $1 of
# the share position (entry open). IS 2020-03..2023, OOS 2024+. Run: python swing_options_l12.py [idea ...] from a dir that
# holds chain_eod/, bars/, earnings/, swing_entry.csv (or engine/.cache).
# shortcut: EOD quotes only (no 15:50 snapshot for these names); entries/exits use the trade's EOD of the same day.
import os, sys, glob, numpy as np, pandas as pd
from math import erf
class norm:                                                    # no scipy in the backend image
    cdf = staticmethod(lambda z: 0.5 * (1 + erf(z / 2 ** 0.5)))
spearmanr = lambda a, b: (pd.Series(list(a)).rank().corr(pd.Series(list(b)).rank()),)
def brentq(f, lo, hi):
    if f(lo) * f(hi) > 0: raise ValueError
    for _ in range(60):
        m = (lo + hi) / 2
        if f(lo) * f(m) <= 0: hi = m
        else: lo = m
    return (lo + hi) / 2
R = 'engine/.cache/' if os.path.exists('engine/.cache/chain_eod') else ''
COST = 0.001
ETFS = ['XLK', 'XLE', 'XLF', 'XLI', 'XLV', 'XLP', 'SMH', 'IWM', 'KRE', 'XOP', 'QQQ', 'SPY']
CH, BA = {}, {}
def chain(t, y):
    if (t, y) not in CH:
        f = f'{R}chain_eod/{t}/{y}.parquet'
        CH[t, y] = pd.read_parquet(f).set_index('date').sort_index() if os.path.exists(f) else None
    return CH[t, y]
def q(t, d):
    c = chain(t, d.year)
    return None if c is None or d not in c.index else c.loc[[d]]
def bars(t):
    if t not in BA:
        f = sorted(glob.glob(f'{R}bars/{t}_*'))
        b = pd.concat([pd.read_parquet(x) for x in f]) if f else None                   # cache holds overlapping date segments
        BA[t] = None if b is None else b[~b.index.duplicated(keep='last')].sort_index()
    return BA[t]
def pick(t, d, right, K, lo, hi, exp=None):
    """contract nearest strike K, first expiry with lo..hi days (or the given expiry); row or None."""
    x = q(t, d)
    if x is None: return None
    x = x[(x.right == right) & (x.ask > 0)]
    x = x[x.expiration == exp] if exp is not None else x[((x.expiration - d).dt.days >= lo) & ((x.expiration - d).dt.days <= hi)]
    if not len(x): return None
    x = x[x.expiration == x.expiration.min()]
    r = x.iloc[(x.strike - K).abs().argsort().iloc[0]]
    return r if abs(r.strike / K - 1) < 0.06 else None
def value(t, d, leg, side, S):
    """exit value of one long leg at date d: bid (side='bid') / ask / mid; intrinsic at or after expiry."""
    e, K, right = leg.expiration, leg.strike, leg.right
    intr = max(0, S - K) if right == 'C' else max(0, K - S)
    if d >= e: return intr
    x = q(t, d)
    x = None if x is None else x[(x.expiration == e) & (x.strike == K) & (x.right == right)]
    if x is None or not len(x): return intr
    v = x.iloc[0][side] if side != 'mid' else (x.iloc[0].bid + x.iloc[0].ask) / 2
    return max(v, intr) if side != 'bid' else max(v, 0)
def spread(t, d0, d1, right, K1, K2, lo, hi, S1):
    """long K1 / short K2 opened at d0 (pay ask, get bid), closed at d1 (get bid, pay ask). -> (cost, exit value) or None."""
    a, b = pick(t, d0, right, K1, lo, hi), None
    if a is None: return None
    if K2 is not None:
        b = pick(t, d0, right, K2, lo, hi, a.expiration)
        if b is None or b.strike == a.strike: return None
    cost = a.ask - (b.bid if b is not None else 0)
    ex = value(t, d1, a, 'bid', S1) - (value(t, d1, b, 'ask', S1) if b is not None else 0)
    return cost, ex, a, b
def trades():
    T = pd.read_csv(f'{R}swing_entry.csv', parse_dates=['d_in', 'd_out'])
    K0 = {(a, b): c for a, b, c in T[T.entry == 'k0'][['t', 'dd', 'd_in']].values}   # k0 enters the session after the 4% day
    G = T[T.rule.str.contains('4%') & (T.entry == 'pullback10') & (T.d_in >= '2020-03-02')].sort_values('d_in').copy()
    out = []
    for _, x in G.iterrows():
        b = bars(x.t)
        if b is None or chain(x.t, x.d_in.year) is None or x.d_in not in b.index: continue
        idx = b.index[b.index.get_loc(x.d_in):][:len(x.path.split())]
        p = np.array(x.path.split(), float); p[-1] = 1 + x.r
        if idx[-1] != x.d_out and x.d_out in b.index: idx = b.index[b.index.get_loc(x.d_in):b.index.get_loc(x.d_out) + 1]
        if len(idx) != len(p): continue
        o = b.open.loc[x.d_in]; S = b.close.reindex(idx).values
        a = pick(x.t, x.d_in, 'C', S[0], 0, 400)
        if a is None or abs(a.strike / S[0] - 1) > 0.05: continue      # split / bad chain guard
        out.append(dict(t=x.t, d_in=x.d_in, d_out=idx[-1], idx=idx, p=p, o=o, S=S, r=x.r, oos=x.d_in.year >= 2024, mkt_share=x.mkt_share, day=x.day, sig=K0.get((x.t, x.dd))))
    return out
def tails(v, lbl, fmt='{:7.2f}'):
    v = pd.Series(v).dropna() * 100
    if not len(v): return f'{lbl:44s} n 0'
    return (f'{lbl:44s} n {len(v):3d} mean ' + fmt.format(v.mean()) + ' med ' + fmt.format(v.median()) + ' q05 ' + fmt.format(v.quantile(.05))
            + ' worst ' + fmt.format(v.min()) + ' best ' + fmt.format(v.max()) + f' >=15% {(v >= 15).mean():4.0%}')
def split(rows, key, lbl, fn=None):
    for o, nm in ((False, 'IS'), (True, 'OOS')):
        print(tails([r[key] for r in rows if r['oos'] == o and r.get(key) is not None], f'{lbl} {nm}'))
def bs_iv(px, S, K, T, right):
    if T <= 0 or px <= 0: return np.nan
    f = lambda s: (S * norm.cdf(d1 := (np.log(S / K) + s * s * T / 2) / (s * np.sqrt(T))) - K * norm.cdf(d1 - s * np.sqrt(T))
                   if right == 'C' else K * norm.cdf(-(d1 := (np.log(S / K) + s * s * T / 2) / (s * np.sqrt(T))) + s * np.sqrt(T)) - S * norm.cdf(-d1)) - px
    try: return brentq(f, 1e-3, 5)
    except ValueError: return np.nan
def iv_at(t, d, S, m, right, lo=20, hi=50):
    r = pick(t, d, right, S * m, lo, hi)
    if r is None or r.bid <= 0: return np.nan
    return bs_iv((r.bid + r.ask) / 2, S, r.strike, (r.expiration - d).days / 365, right)

# ---------------------------------------------------------------- ideas
def i11(TR):
    """put spread ATM / -10% bought at entry close: sold after 2 sessions vs held to exit."""
    print('\n== 11 protect first two nights vs whole swing (put spread ATM/-10%, 25-45 dte) ==')
    worst_k = []
    rows = []
    for x in TR:
        p, S, o, idx = x['p'], x['S'], x['o'], x['idx']
        dd = p.min() - 1; k = int(p.argmin())
        if dd < -0.05: worst_k.append((k, dd, x['oos']))
        k2 = min(2, len(idx) - 1)
        a = spread(x['t'], idx[0], idx[k2], 'P', S[0], S[0] * .9, 25, 45, S[k2])
        b = spread(x['t'], idx[0], idx[-1], 'P', S[0], S[0] * .9, 25, 45, S[-1])
        if a is None or b is None: continue
        sh = p[-1] - 1 - 2 * COST
        rows.append(dict(oos=x['oos'], sh=sh, two=sh + (a[1] - a[0]) / o, full=sh + (b[1] - b[0]) / o, prem=a[0] / o,
                         two_cost=(a[0] - a[1]) / o, full_cost=(b[0] - b[1]) / o,
                         worst2=p[:k2 + 1].min() - 1, worst=p.min() - 1))
    k = pd.DataFrame(worst_k, columns=['k', 'dd', 'oos'])
    print(f'trades with intratrade drawdown < -5%: {len(k)}; trough session (0 = entry day) quantiles: {k.k.quantile([.25, .5, .75]).tolist()}; '
          f'trough within first 2 sessions: {(k.k <= 2).mean():.0%}')
    print(f'trades with a put spread quote: {len(rows)}')
    for key, lbl in (('sh', 'shares'), ('two', 'shares + put spread 2 nights'), ('full', 'shares + put spread whole swing')): split(rows, key, lbl)
    D = pd.DataFrame(rows)
    for o, nm in ((False, 'IS'), (True, 'OOS')):
        d = D[D.oos == o]
        print(f'{nm}: premium paid {d.prem.mean():.2%} of position; net cost 2 nights {d.two_cost.mean():.2%} (median {d.two_cost.median():.2%}), '
              f'whole swing {d.full_cost.mean():.2%} (median {d.full_cost.median():.2%}); worst 2-night move {d.worst2.min():.2%} vs worst intratrade {d.worst.min():.2%}')
    return D

def earn_dates(t):
    s = set()
    for f in glob.glob(f'{R}earnings/{t}_*'):
        e = pd.read_parquet(f)
        for _, r in e.iterrows(): s.add((pd.Timestamp(r.report_date), str(r.when)))
    return s
def i12(TR):
    """report inside an open swing: hold shares vs hold + put spread over the report vs close before and re-enter after."""
    print('\n== 12 earnings inside an open swing ==')
    rows = []
    for x in TR:
        idx, p, S, o = x['idx'], x['p'], x['S'], x['o']
        for d, when in earn_dates(x['t']):
            react = d if 'Before' in when else (idx[idx > d][0] if (idx > d).any() else None)   # first session priced after the report
            if react is None or react not in idx: continue
            k = idx.get_loc(react)
            if k < 1 or k >= len(idx) - 1: continue                                            # need a close before and one after
            kb = k - 1
            hold = p[-1] - 1 - 2 * COST
            a = spread(x['t'], idx[kb], idx[k], 'P', S[kb], S[kb] * .92, 1, 40, S[k])
            hedge = None if a is None else hold + (a[1] - a[0]) / o - 2 * COST * a[0] / o
            reent = p[kb] * (p[-1] / p[k]) - 1 - 4 * COST                                       # flat over the report, back in at the next close
            rows.append(dict(oos=x['oos'], t=x['t'], d=react, hold=hold, hedge=hedge, reent=reent, gap=p[k] / p[kb] - 1,
                             prem=None if a is None else a[0] / o))
            break
    D = pd.DataFrame(rows)
    print(f'swing trades with a report inside: {len(D)} of {len(TR)}; with put spread quotes: {D.hedge.notna().sum()}')
    for key, lbl in (('hold', 'hold shares through'), ('hedge', 'hold + put spread ATM/-8% over report'), ('reent', 'close before, re-enter after')): split(rows, key, lbl)
    print(tails(D.gap, 'report gap (close before -> close after)'))
    print(f'mean put spread premium {D.prem.mean():.2%} of position')
    return D

def i13(TR, K=10):
    """call-spread-implied odds of the +20% target at session K vs price / time alone."""
    print(f'\n== 13 option-implied odds of the +20% target at session {K} ==')
    rows = []
    for x in TR:
        idx, p, S, o = x['idx'], x['p'], x['S'], x['o']
        if len(idx) <= K + 1: continue                                               # already exited
        d, Sk, tgt = idx[K], S[K], 1.2 * o
        a = pick(x['t'], d, 'C', tgt * .97, 7, 45);
        b = None if a is None else pick(x['t'], d, 'C', tgt * 1.03, 7, 45, a.expiration)
        if a is None or b is None or b.strike <= a.strike: continue
        prob = ((a.bid + a.ask) / 2 - (b.bid + b.ask) / 2) / (b.strike - a.strike)      # risk-neutral P(S_T > ~target)
        rows.append(dict(oos=x['oos'], prob=float(np.clip(prob, 0, 1)), cur=p[K] - 1, rest=p[-1] / p[K] - 1, hit=x['r'] >= .195))
    D = pd.DataFrame(rows)
    print(f'trades open at session {K} with quotes: {len(D)}')
    for o, nm in ((False, 'IS'), (True, 'OOS')):
        d = D[D.oos == o]
        if len(d) < 5: continue
        print(f'{nm} n {len(d)}: spearman rest-of-trade return vs implied odds {spearmanr(d.prob, d.rest)[0]:+.2f}, vs current return '
              f'{spearmanr(d.cur, d.rest)[0]:+.2f}; target hit rate {d.hit.mean():.0%}')
        for col in ('prob', 'cur'):
            cut = D[D.oos == False][col].quantile(1 / 3)                              # exit the bottom third, threshold from IS
            ex, hd = d[d[col] <= cut], d[d[col] > cut]
            print(f'   exit bottom third by {col:4s} (<= {cut:+.3f}): exited n {len(ex):2d} rest med {ex.rest.median():+.2%} mean {ex.rest.mean():+.2%} '
                  f'worst {ex.rest.min():+.2%} | kept n {len(hd):2d} rest med {hd.rest.median():+.2%} mean {hd.rest.mean():+.2%}')
    return D

def i14(TR):
    """downside skew jump while the stock is flat -> cut half; vs cutting half on a matched stock decline."""
    print('\n== 14 downside skew jump as exit ==')
    rows = []
    for x in TR:
        idx, p, S, t = x['idx'], x['p'], x['S'], x['t']
        sk = []
        for k, d in enumerate(idx[:-1]):
            sk.append(iv_at(t, d, S[k], .9, 'P') - iv_at(t, d, S[k], 1.0, 'P'))
        for k in range(3, len(sk)):
            rows.append(dict(oos=x['oos'], t=t, k=k, dsk=sk[k] - sk[k - 3], ds=S[k] / S[k - 3] - 1, rest=p[-1] / p[k] - 1, key=(t, x['d_in'])))
    D = pd.DataFrame(rows).dropna()
    th = D[~D.oos].dsk.quantile(.9)
    flat = D[(D.ds.abs() < .02) & (D.dsk >= th)].groupby('key').head(1)               # first trigger per trade
    dth = D[~D.oos].ds.quantile(len(flat[~flat.oos]) / max(1, D[~D.oos].key.nunique()) / 2)
    dec = D[D.ds <= D[~D.oos].ds.quantile(.1)].groupby('key').head(1)
    base = D.groupby('key').head(1)
    print(f'trade-days with skew: {len(D)}; skew jump threshold (IS 90th pct of 3-session change) {th * 100:+.1f} vol pts')
    for o, nm in ((False, 'IS'), (True, 'OOS')):
        for g, lbl in ((flat, 'skew jump, stock within +-2%'), (dec, 'stock 3-session drop (IS worst decile)')):
            v = g[g.oos == o].rest
            print(f'{nm} {lbl:40s} triggers {len(v):3d}: rest-of-trade med {v.median():+.2%} mean {v.mean():+.2%} q05 {v.quantile(.05):+.2%} '
                  f'share < 0 {(v < 0).mean():.0%} (cutting half saves -rest/2 when rest < 0)')
        v = D[D.oos == o].rest
        print(f'{nm} all trade-days                                rest med {v.median():+.2%} mean {v.mean():+.2%}')
    return D, flat, dec

def best_etf(t, d):
    b = bars(t); r = b.close.loc[:d].pct_change().tail(250)
    c = {e: r.corr(bars(e).close.loc[:d].pct_change().reindex(r.index)) for e in ETFS if e not in ('SPY', 'QQQ') and bars(e) is not None}
    return max(c, key=c.get), r
def i15(TR):
    """two open swing positions moving together -> replace half of both with one sector ETF call spread."""
    print('\n== 15 consolidate correlated swing positions into one ETF call spread ==')
    rows = []
    for i, x in enumerate(TR):
        for y in TR[:i]:
            if y['t'] == x['t'] or not (y['d_in'] < x['d_in'] < y['d_out']): continue
            d0 = x['d_in']; d1 = min(x['d_out'], y['d_out'])
            ex, rx = best_etf(x['t'], d0); ey, ry = best_etf(y['t'], d0)
            rho = rx.tail(60).corr(ry.tail(60).reindex(rx.tail(60).index))
            if rho < .6 or ex != ey: continue
            E = bars(ex); S0, S1 = E.close.loc[d0], E.close.loc[d1]
            s = spread(ex, d0, d1, 'C', S0, S0 * 1.05, 20, 50, S1)
            if s is None: continue
            bx, by = bars(x['t']).close, bars(y['t']).close
            shares = (bx.loc[d1] / bx.loc[d0] + by.loc[d1] / by.loc[d0]) / 2 - 1       # half of each position, d0 -> first exit
            # ETF spread sized to the same ETF dollar delta as the released half: n spreads = position / (S0 * delta~0.5)
            n = 1 / (S0 * .5)
            rows.append(dict(oos=d0.year >= 2024, pair=f"{y['t']}+{x['t']}", etf=ex, d0=d0, d1=d1, rho=rho, shares=shares,
                             etf_sh=S1 / S0 - 1, spr=n * (s[1] - s[0]), cash=1 - n * s[0]))
    D = pd.DataFrame(rows).drop_duplicates(['pair', 'd0'])
    print(f'overlapping pairs, same best-fit ETF, 60d corr >= 0.6: {len(D)}')
    if len(D):
        print(D.groupby('etf').size().to_dict())
        for key, lbl in (('shares', 'keep both halves (shares)'), ('etf_sh', 'ETF shares instead'), ('spr', 'ETF call spread ATM/+5% (same delta)')):
            split(D.to_dict('records'), key, lbl)
        print(f'cash released by the spread: {D.cash.mean():.0%} of the replaced capital; stock-specific upside lost (shares - ETF shares) '
              f'med {(D.shares - D.etf_sh).median():+.2%}, best {(D.shares - D.etf_sh).max():+.2%}')
    return D

def i16_17(TR):
    """shares vs ATM call vs ATM/+20% call spread; value of the +20% wing; butterfly centred on the +20% target."""
    print('\n== 16 call wing beyond the target / 17 butterfly at the target ==')
    rows = []
    for x in TR:
        idx, S, o, t, p = x['idx'], x['S'], x['o'], x['t'], x['p']
        tgt = 1.2 * o
        c = spread(t, idx[0], idx[-1], 'C', S[0], None, 25, 45, S[-1])
        v = spread(t, idx[0], idx[-1], 'C', S[0], tgt, 25, 45, S[-1])
        w = spread(t, idx[0], idx[-1], 'C', tgt, None, 25, 45, S[-1])                     # the wing alone
        lo = spread(t, idx[0], idx[-1], 'C', 1.1 * o, tgt, 25, 45, S[-1])
        hi = spread(t, idx[0], idx[-1], 'C', tgt, 1.3 * o, 25, 45, S[-1])
        if c is None or v is None: continue
        fly = None
        if lo is not None and hi is not None and lo[2].expiration == hi[2].expiration:
            fc = lo[0] - (hi[2].bid - hi[3].ask)                                           # long 1.1 / short 2x 1.2 / long 1.3; middle sold at bid, wing bought at ask
            fx = lo[1] - (value(t, idx[-1], hi[2], 'ask', S[-1]) - value(t, idx[-1], hi[3], 'bid', S[-1]))
            fly = (fx - fc) / fc if fc > 0 else None
        rows.append(dict(oos=x['oos'], sh=p[-1] - 1 - 2 * COST, call=(c[1] - c[0]) / c[0], vert=(v[1] - v[0]) / v[0],
                         wing=None if w is None or w[0] <= 0 else (w[1] - w[0]) / w[0], wing_pnl=None if w is None else (w[1] - w[0]) / o,
                         fly=fly, over=S[-1] / o - 1, maxp=max(S) / o - 1, hit=x['r'] >= .195))
    D = pd.DataFrame(rows)
    print(f'trades with call quotes: {len(D)} (returns per $ of premium for options, per $ of position for shares)')
    for key, lbl in (('sh', 'shares'), ('call', 'ATM call'), ('vert', 'ATM / +20% call spread'), ('wing', '+20% call alone (the wing)'), ('fly', 'butterfly 1.10/1.20/1.30')):
        split(rows, key, lbl)
    for o, nm in ((False, 'IS'), (True, 'OOS')):
        d = D[D.oos == o]
        print(f'{nm}: wing P&L per $ position mean {d.wing_pnl.mean():+.2%} med {d.wing_pnl.median():+.2%}; trades closing above +30% (fly dead zone) '
              f'{(d.over > .30).mean():.0%}, inside 10-30% {((d.over > .10) & (d.over <= .30)).mean():.0%}; target hit {d.hit.mean():.0%}')
    return D

def i18(TR, W=21, GAP=63):
    """option on the first qualifying signal vs only on a second signal in the same stock within W sessions."""
    print(f'\n== 18 second 4% day signal within {W} sessions ==')
    T = pd.read_csv(f'{R}swing_entry.csv', parse_dates=['d_in', 'd_out'])
    T = T[T.rule.str.contains('4%') & (T.d_in >= '2020-01-01')].drop_duplicates(['t', 'd_in']).sort_values('d_in')
    rows = []
    for t, g in T.groupby('t'):
        b = bars(t)
        if b is None: continue
        pos = {d: b.index.get_loc(d) for d in g.d_in if d in b.index}
        ds = sorted(pos)
        for i, d in enumerate(ds):
            prev = [e for e in ds[:i] if pos[d] - pos[e] <= GAP]
            kind = 'first' if not prev else ('second' if pos[d] - pos[prev[-1]] <= W and len([e for e in prev if pos[d] - pos[e] <= W]) == 1 else None)
            if kind is None: continue
            x = g[g.d_in == d].iloc[0]
            S0, S1 = b.close.loc[d], b.close.get(x.d_out, np.nan)
            if np.isnan(S1): continue
            v = spread(t, d, x.d_out, 'C', S0, S0 * 1.2, 25, 45, S1)
            if v is None or abs(v[2].strike / S0 - 1) > .05: continue
            rows.append(dict(oos=d.year >= 2024, kind=kind, t=t, d=d, sh=x.r - 2 * COST, vert=(v[1] - v[0]) / v[0]))
    D = pd.DataFrame(rows)
    F = D[D.kind == 'first']
    print(f"first signals {len(F)}, second signals {len(D[D.kind == 'second'])}")
    for kind in ('first', 'second'):
        r = D[D.kind == kind].to_dict('records')
        split(r, 'vert', f'{kind:6s} ATM/+20% call spread'); split(r, 'sh', f'{kind:6s} shares')
    return D

def i19(TR):
    """half-period spread renewed once if the trade is still open vs one full-period spread."""
    print('\n== 19 half-period spread renewed vs one full-period spread (ATM / +20% call spread) ==')
    rows = []
    for x in TR:
        idx, S, o, t, p = x['idx'], x['S'], x['o'], x['t'], x['p']
        full = spread(t, idx[0], idx[-1], 'C', S[0], 1.2 * o, 28, 45, S[-1])
        h1 = pick(t, idx[0], 'C', S[0], 10, 18)
        if full is None or h1 is None: continue
        e = h1.expiration
        if e >= idx[-1]:                                                                  # trade ends before the first expiry
            half = spread(t, idx[0], idx[-1], 'C', S[0], 1.2 * o, 10, 18, S[-1])
            if half is None: continue
            cost, ex = half[0], half[1]; renewed = False
        else:
            k = int(np.searchsorted(idx, e, side='right')) - 1                           # last session at/before expiry
            a = spread(t, idx[0], idx[k], 'C', S[0], 1.2 * o, 10, 18, S[k])
            b = spread(t, idx[k], idx[-1], 'C', S[k], 1.2 * o, 10, 25, S[-1]) if p[k] < 1.195 and k < len(idx) - 1 else None   # still qualifies: open, below target
            if a is None: continue
            cost = a[0] + (b[0] if b else 0); ex = a[1] + (b[1] if b else 0); renewed = b is not None
        late = len(idx) > 11 and x['r'] >= .195                                              # recovery that came in the second half
        rows.append(dict(oos=x['oos'], full=(full[1] - full[0]) / o, half=(ex - cost) / o, fc=full[0] / o, hc=cost / o, renewed=renewed, late=late,
                         fullr=(full[1] - full[0]) / full[0], halfr=(ex - cost) / cost))
    D = pd.DataFrame(rows)
    print(f'trades: {len(D)}, renewed {D.renewed.sum()}, late recoveries (target after session 10) {D.late.sum()}')
    for key, lbl in (('full', 'one 28-45d spread, P&L per $ position'), ('half', 'half-period 10-18d + renewal'), ('fullr', 'one spread, per $ premium'), ('halfr', 'half + renewal, per $ premium')):
        split(rows, key, lbl)
    for o, nm in ((False, 'IS'), (True, 'OOS')):
        d = D[D.oos == o]; l = d[d.late]
        print(f'{nm}: premium full {d.fc.mean():.2%} vs half+renew {d.hc.mean():.2%} of position; late recoveries n {len(l)} capture full {l.full.mean():+.2%} vs half {l.half.mean():+.2%}')
    return D

def i20(TR):
    """stock-specific 4% day -> stock call spread; sector-shared -> ETF call spread; each vs its own shares."""
    print('\n== 20 stock-specific rebound vs sector rally ==')
    rows = []
    for x in TR:
        idx, S, o, t, p = x['idx'], x['S'], x['o'], x['t'], x['p']
        b = bars(t); d0 = idx[0]; i0 = b.index.get_loc(d0)
        if x['sig'] is None or x['sig'] not in b.index: continue
        sig = b.index[b.index.get_loc(x['sig']) - 1]                                       # the 4% day (pullback10 enters later)
        etf, _ = best_etf(t, sig)
        E = bars(etf)
        if sig not in E.index or d0 not in E.index or idx[-1] not in E.index: continue
        sday = b.close.loc[sig] / b.close.shift(1).loc[sig] - 1
        eday = E.close.loc[sig] / E.close.shift(1).loc[sig] - 1
        share = eday / sday if sday > 0 else np.nan                                        # part of the move the sector shared
        sv = spread(t, d0, idx[-1], 'C', S[0], 1.2 * o, 25, 45, S[-1])
        E0, E1 = E.close.loc[d0], E.close.loc[idx[-1]]
        ev = spread(etf, d0, idx[-1], 'C', E0, E0 * 1.05, 20, 50, E1)
        rows.append(dict(oos=x['oos'], t=t, etf=etf, share=share, sh=p[-1] - 1 - 2 * COST, esh=E1 / E0 - 1 - 2 * COST,
                         sv=None if sv is None else (sv[1] - sv[0]) / sv[0], ev=None if ev is None else (ev[1] - ev[0]) / ev[0]))
    D = pd.DataFrame(rows)
    D['own'] = D.share < .5
    print(f'trades: {len(D)}; stock-specific (sector < half the move): {D.own.sum()}, shared: {(~D.own).sum()}')
    for own, nm in ((True, 'stock-specific'), (False, 'sector-shared')):
        r = D[D.own == own].to_dict('records')
        split(r, 'sh', f'{nm}: stock shares'); split(r, 'sv', f'{nm}: stock ATM/+20% call spread')
        split(r, 'esh', f'{nm}: ETF shares'); split(r, 'ev', f'{nm}: ETF ATM/+5% call spread')
    return D

if __name__ == '__main__':
    TR = trades()
    print(f'pullback10 4% day trades 2020-03+ with chains: {len(TR)} (IS {sum(not x["oos"] for x in TR)}, OOS {sum(x["oos"] for x in TR)})')
    want = sys.argv[1:] or ['11', '12', '13', '14', '15', '16', '18', '19', '20']
    F = {'11': i11, '12': i12, '13': i13, '14': i14, '15': i15, '16': i16_17, '18': i18, '19': i19, '20': i20}
    for w in want:
        F[w](TR); sys.stdout.flush()
