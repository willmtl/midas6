"""Six "next level" option structures (user list 2026-12-19) on SPY, 2020-03 to 2026-12, one entry every 5th session.
Fills: natural (buy at ask, sell at bid) and mid; $0.65 a contract a leg. P&L in % of spot at entry; t counts overlapping
trades as n / overlap. Multi-day legs use ThetaData EOD closing bid/ask (Theta key rejected 2026-12-19, so no 15:50
re-fetch: recheck at 15:50 before acting). The 0DTE scalp uses the cached 5-minute 0DTE NBBO.
 fly    - iron fly ~7 DTE, ATM body, symmetric vs skewed wings (+1/-2%, +2/-1%), to expiry or 25% take profit
 cal    - straddle calendar: sell ~7d ATM straddle, buy ~30d same strike, close at the front expiry; inverted-term split
 zebra  - 2x 0.70-delta call, -1 ATM call, ~55 DTE, 20-session hold, vs 1 SPY share (price only, split-adjusted: no dividends)
 box    - see mispricing.py box / intraday.py box (re-run: python -m engine.experiments.mispricing box)
 gamma  - 0DTE ATM straddle bought 10:00, delta-hedged in shares at 0.1/0.25/0.5% bands, out at 12:00 or 15:50
 rr     - 30d risk reversal (+0.20d call, -0.20d put), all vs top-tercile put skew, unhedged / hedged / with 0.05d put
 rolls  - fly re-center, calendar front rolled weekly, zebra short call rolled up, risk reversal put rolled down/out
 Exits on every multi-day structure: hold, take profit 25/50% of the unit, stop at -unit, tp50 or stop, best (hindsight).
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore -m engine.experiments.six_structures [fly cal ...]"""
import sys
import numpy as np
import pandas as pd
from engine import data, vol
from engine.experiments.mispricing import wide, pick_exp, hedge, stats, show
from engine.experiments.intraday import frame

FEE = 0.0065                                    # $0.65 a contract, per share
W, B = wide('SPY')
W = W[W.date >= '2020-03-01']
Q = W.set_index(['date', 'expiration', 'strike']).sort_index()
SESS = pd.DatetimeIndex(sorted(W.date.unique()))
DAYS = SESS[::5]
YEARS = (SESS[-1] - SESS[0]).days / 365.25
COL = {('C', 1): 'Ca', ('C', -1): 'Cb', ('P', 1): 'Pa', ('P', -1): 'Pb'}


def cost(d, legs, mid=False):
    """Debit to open legs (qty, right, strike, expiration) on d; negative = credit. None if a quote is missing."""
    tot = 0.0
    for q, rt, k, e in legs:
        try:
            row = Q.loc[(d, e, k)]
        except KeyError:
            return None
        p = (row[rt + 'b'] + row[rt + 'a']) / 2 if mid else row[COL[rt, int(np.sign(q))]]
        tot += q * p
    return tot + FEE * sum(abs(l[0]) for l in legs)


def intrinsic(S, legs):
    return sum(q * max(0.0, (S - k) if rt == 'C' else (k - S)) for q, rt, k, _ in legs)


def walk(d, x1, legs, c, m, end, unit, S):
    """Exit variants in % of spot: 'hold' (end P&L at x1), first EOD mark strictly between d and x1 reaching
    +25% / +50% of unit (tp25, tp50), -unit (stop), tp50 or stop first, and the best mark incl. the end (hindsight)."""
    pn = [p for p in (cost(x, [(-q, rt, k, e) for q, rt, k, e in legs], m) for x in SESS if d < x < x1) if p is not None]
    return {k: v / S * 100 for k, v in exits([-p - c for p in pn], end, unit).items()}


def exits(pn, end, unit):
    """pn: P&L at each mark before the end, in order."""
    first = lambda f: next((p for p in pn if f(p)), end)
    return dict(hold=end, tp25=first(lambda p: p >= .25 * unit), tp50=first(lambda p: p >= .5 * unit),
                stop=first(lambda p: p <= -unit), tp50_stop=first(lambda p: p >= .5 * unit or p <= -unit),
                best=max(pn + [end]))


EXITS = ('hold', 'tp25', 'tp50', 'stop', 'tp50_stop', 'best')


def settle(e):
    return float(B.close.asof(e))


def near(g, x):
    return float(g.strike.iloc[np.argmin(np.abs(g.strike.to_numpy() - x))])


def chain(d, target, lo, hi):
    p = pick_exp(W[W.date == d], target, lo, hi)
    if p.empty or p.expiration.iloc[0] > SESS[-1]:   # expiry past the data: no settle
        return None, None
    e = p.expiration.iloc[0]
    return e, W[(W.date == d) & (W.expiration == e)]


def deltas(g):
    """Mid-IV call/put deltas per strike row."""
    a = [g[c].to_numpy() for c in ('S', 'strike', 'T', 'r')]
    ivc = vol.implied_vol(((g.Cb + g.Ca) / 2).to_numpy(), *a[:3], 'C', a[3])
    ivp = vol.implied_vol(((g.Pb + g.Pa) / 2).to_numpy(), *a[:3], 'P', a[3])
    return g.assign(ivc=ivc, ivp=ivp, dc=vol.bs_delta(*a[:3], ivc, 'C', a[3]), dp=vol.bs_delta(*a[:3], ivp, 'P', a[3]))


def row(name, x, overlap=1, years=YEARS):
    s = stats(x, years * overlap, overlap)   # Sharpe/yr: overlapping trades are ~overlap correlated units at once
    return {'variant': name, 'n': s['n'], 'mean %': round(s['mean'], 3), 't': round(s['t'], 2), 'win %': round(s['win'], 1),
            'worst %': round(s['worst'], 2), 'sharpe/yr': round(s['sharpe'], 2)}


YIS = (pd.Timestamp('2023-12-31') - SESS[0]).days / 365.25
YOOS = (SESS[-1] - pd.Timestamp('2023-12-31')).days / 365.25


def split(name, x, overlap=1):
    x = pd.Series(x).dropna()
    return [row(name, x, overlap), row(name + ' IS<=2023', x[x.index <= '2023-12-31'], overlap, YIS),
            row(name + ' OOS 2024+', x[x.index >= '2024-01-01'], overlap, YOOS)]


# ---------------------------------------------------------------- 1. skewed iron fly

def fly():
    wings = {'sym 1.5/1.5': (.015, .015), 'bull +1/-2 (example)': (.01, .02), 'bear +2/-1': (.02, .01), 'sym 2/2': (.02, .02)}
    res = {(w, m, x): {} for w in wings for m in (False, True) for x in EXITS}
    for d in DAYS:
        e, g = chain(d, 7, 5, 9)
        if e is None:
            continue
        S = g.S.iloc[0]
        K0 = near(g, S)
        for w, (u, dn) in wings.items():
            legs = [(-1, 'C', K0, e), (-1, 'P', K0, e), (1, 'C', near(g, S * (1 + u)), e), (1, 'P', near(g, S * (1 - dn)), e)]
            for m in (False, True):
                c = cost(d, legs, m)
                if c is None:
                    continue
                for x, v in walk(d, e, legs, c, m, intrinsic(settle(e), legs) - c, -c, S).items():   # unit = credit
                    res[w, m, x][d] = v
    rows = []
    for (w, m, x), v in res.items():
        rows += split(f"{w} {'mid' if m else 'nat'} {x}", v)
    show('Iron fly SPY ~7 DTE, % of spot per trade; tp/stop in fractions of the credit', rows)


# ---------------------------------------------------------------- 2. straddle calendar

def cal():
    res = {(m, f, x): {} for m in (False, True) for f in ('all', 'inverted', 'normal') for x in EXITS}
    for d in DAYS:
        e1, g1 = chain(d, 7, 5, 9)
        e2, g2 = chain(d, 30, 25, 40)
        if e1 is None or e2 is None:
            continue
        S = g1.S.iloc[0]
        ks = sorted(set(g1.strike) & set(g2.strike))
        K = ks[int(np.argmin(np.abs(np.array(ks) - S)))]
        iv1 = deltas(g1[g1.strike == K]).ivc.iloc[0]
        iv2 = deltas(g2[g2.strike == K]).ivc.iloc[0]
        x1 = SESS[SESS <= e1][-1]
        front, back = [(-1, 'C', K, e1), (-1, 'P', K, e1)], [(1, 'C', K, e2), (1, 'P', K, e2)]
        for m in (False, True):
            c, out = cost(d, front + back, m), cost(x1, [(-1, 'C', K, e2), (-1, 'P', K, e2)], m)
            if None in (c, out):
                continue
            for x, v in walk(d, x1, front + back, c, m, intrinsic(settle(e1), front) - c - out, c / 2, S).items():
                for f in ('all', 'inverted' if iv1 > iv2 else 'normal'):          # unit = half the debit
                    res[m, f, x][d] = v
    rows = []
    for (m, f, x), v in res.items():
        rows += split(f"{f} {'mid' if m else 'nat'} {x}", v)
    show('Straddle calendar SPY 7d/30d ATM, % of spot (debit ~ 2-3%); tp/stop in fractions of half the debit', rows)


# ---------------------------------------------------------------- 3. zebra

def zebra():
    res = {}
    dl = []
    for d in DAYS:
        e, g = chain(d, 55, 45, 60)
        j = SESS.get_loc(d) + 20
        if e is None or j >= len(SESS) or SESS[j] >= e:
            continue
        x1 = SESS[j]
        g = deltas(g).dropna(subset=['dc'])
        S = g.S.iloc[0]
        kl, ks = g.strike.iloc[np.argmin(np.abs(g.dc - 0.70))], near(g, S)
        legs = [(2, 'C', kl, e), (-1, 'C', ks, e)]
        dl.append(2 * g.dc[g.strike == kl].iloc[0] - g.dc[g.strike == ks].iloc[0])
        sh = B.adj_close.to_numpy()[B.index.get_loc(d):B.index.get_loc(x1) + 1] / B.adj_close.asof(d) * S - S
        pn = list(sh[1:-1])
        first = lambda f: next((p for p in pn if f(p)), sh[-1])
        u = .1 * S                                                            # unit = 10% of spot for both
        shv = dict(hold=sh[-1], tp25=first(lambda p: p >= .25 * u), tp50=first(lambda p: p >= .5 * u),
                   stop=first(lambda p: p <= -u), tp50_stop=first(lambda p: p >= .5 * u or p <= -u), best=max(sh[1:]))
        for x in EXITS:
            res.setdefault(('shares', x), {})[d] = shv[x] / S * 100
        for m, lab in ((False, 'nat'), (True, 'mid')):
            c, out = cost(d, legs, m), cost(x1, [(-q, rt, k, e) for q, rt, k, e in legs], m)
            if None in (c, out):
                continue
            for x, v in walk(d, x1, legs, c, m, -out - c, u, S).items():
                res.setdefault((f'zebra {lab}', x), {})[d] = v
                res.setdefault((f'zebra {lab} - shares', x), {})[d] = v - shv[x] / S * 100
    rows = []
    for (k, x), v in res.items():
        rows += split(f'{k} {x}', v, overlap=4)
    show(f'Zebra SPY ~55 DTE, 20-session hold, % of spot (entry delta mean {np.mean(dl):.2f}); tp/stop unit 10% of spot', rows)


# ---------------------------------------------------------------- 5. 0DTE gamma scalp

def gamma():
    days = sorted(pd.Timestamp(f.stem[:8]) for f in (data.ROOT / 'chain5m' / 'SPY').glob('*.parquet')
                  if f.stem[:8] == f.stem[9:])
    bands, times = (None, .001, .0025, .005), ('12:00', '15:50')
    rows, cheap = [], []
    for d in days:
        g = frame('SPY', d, d)
        if g is None or '10:00' not in set(g.t):
            continue
        g0 = g[g.t == '10:00']
        S0 = g0.S.iloc[0]
        K = near(g0, S0)
        a = g0[g0.strike == K].iloc[0]
        mid0 = (a.Cb + a.Ca + a.Pb + a.Pa) / 2
        sig = vol.implied_vol(np.array([(a.Cb + a.Ca) / 2]), np.array([S0]), np.array([K]), np.array([a['T']]), 'C', a.r)[0]
        k = g[g.strike == K].set_index('t')
        sp = g.groupby('t').S.first()
        cheap.append(mid0 / S0)
        for t1 in times:
            if t1 not in k.index:
                continue
            p = sp[(sp.index >= '10:00') & (sp.index <= t1)]
            Tt = k['T'].reindex(p.index).ffill().to_numpy()
            dl = (vol.bs_delta(p.to_numpy(), K, Tt, sig, 'C', a.r) + vol.bs_delta(p.to_numpy(), K, Tt, sig, 'P', a.r))
            b1 = k.loc[t1]
            for band in bands:
                h, last, pnl_h, fee, hp = 0.0, None, 0.0, 0.0, []
                for n, (S, dd) in enumerate(zip(p.to_numpy(), dl)):
                    if n:
                        pnl_h += h * (S - prev)
                    if band is not None and (last is None or abs(S / last - 1) >= band) and n < len(p) - 1:
                        fee += 0.005 * abs(-dd - h)      # half a cent spread per share traded
                        h, last = -dd, S
                    prev = S
                    hp.append(pnl_h - fee - 0.005 * abs(h))   # hedge P&L if unwound at this mark
                for m in (False, True):
                    buy = mid0 if m else a.Ca + a.Pa
                    o = k.reindex(p.index)
                    sell = ((o.Cb + o.Ca + o.Pb + o.Pa) / 2 if m else o.Cb + o.Pb).to_numpy()
                    pn = [v - buy - 4 * FEE + x for v, x in zip(sell, hp) if not np.isnan(v)]
                    cheap_ = mid0 / S0 < np.median(cheap[-61:-1]) if len(cheap) > 20 else np.nan
                    for x, v in exits(pn[1:-1], pn[-1], buy / 2).items():   # unit = half the debit, as cal
                        rows.append(dict(d=d, exit=t1, band=band or 0, fill='mid' if m else 'nat', x=x, cheap=cheap_,
                                         pnl=v / S0 * 100))
    r = pd.DataFrame(rows)
    yrs = (r.d.max() - r.d.min()).days / 365.25   # the 0DTE cache span, not the EOD one
    out = []
    for (t1, band, f, x), y in r.groupby(['exit', 'band', 'fill', 'x']):
        out.append(row(f'exit {t1} band {band:.2%} {f} {x}', y.set_index('d').pnl, years=yrs))
        if x == 'hold':
            out.append(row(f'exit {t1} band {band:.2%} {f} hold cheap IV', y[y.cheap == True].set_index('d').pnl, years=yrs))
    show(f'SPY 0DTE ATM straddle 10:00, delta-hedged, % of spot ({r.d.nunique()} days, 2021+)', out)


# ---------------------------------------------------------------- 6. risk reversal on skew

def rr():
    recs = []
    for d in DAYS:
        e, g = chain(d, 30, 25, 40)
        if e is None:
            continue
        g = deltas(g).dropna(subset=['dc', 'dp'])
        if g.empty:
            continue
        S, r = g.S.iloc[0], g.r.iloc[0]
        c = g.iloc[np.argmin(np.abs(g.dc - 0.20))]
        p = g.iloc[np.argmin(np.abs(g.dp + 0.20))]
        w = g.iloc[np.argmin(np.abs(g.dp + 0.05))]
        rec = dict(d=d, skew=p.ivp - c.ivc)
        legs = [(1, 'C', c.strike, e), (-1, 'P', p.strike, e)]
        wl = legs + [(1, 'P', w.strike, e)]
        hl = hedge(B, d, e, [(1, 'C', c.strike, c.ivc), (-1, 'P', p.strike, p.ivp)], r)
        ST = settle(e)
        for m, lab in ((False, 'nat'), (True, 'mid')):
            c0, cw = cost(d, legs, m), cost(d, wl, m)
            if None in (c0, cw):
                continue
            rec[f'hedged {lab} hold'] = (intrinsic(ST, legs) - c0 + hl) / S * 100
            for name, lg, cc in (('unhedged', legs, c0), ('+0.05d put', wl, cw)):     # unit = 3% of spot
                for x, v in walk(d, e, lg, cc, m, intrinsic(ST, lg) - cc, .03 * S, S).items():
                    rec[f'{name} {lab} {x}'] = v
        rec['SPY'] = (B.adj_close.asof(e) / B.adj_close.asof(d) - 1) * 100
        recs.append(rec)
    r = pd.DataFrame(recs).set_index('d')
    r['pct'] = r['skew'].expanding(26).apply(lambda s: (s[:-1] < s[-1]).mean(), raw=True)
    out = []
    for k in [c for c in r.columns if c not in ('skew', 'pct')]:
        out += split(f'{k} all', r[k], 4)
        out += split(f'{k} top tercile skew', r.loc[r.pct >= 2 / 3, k], 4)
    show('Risk reversal SPY 30d +0.20d C / -0.20d P, to expiry, % of spot', out)


# ---------------------------------------------------------------- rolling scenarios (all structures)

def sim(d, legs, m, x_end, rule):
    """EOD path from d to x_end. Legs expiring on a session settle at intrinsic; rule(x, S, legs) returns the new
    leg list (or None): legs dropped are closed, legs added are opened, at that session's quotes. At x_end the rest
    settle (expired) or close. Returns (P&L per share, rolls), None if a quote is missing."""
    c = cost(d, legs, m)
    if c is None:
        return None
    cash, n = -c, 0
    x_end = SESS[SESS <= x_end][-1]                  # holiday expiry: the prior session (else x == x_end never hits)
    for x in SESS[(SESS > d) & (SESS <= x_end)]:
        S = float(B.close[x])
        nx = SESS[SESS > x]
        dead = [l for l in legs if l[3] <= x or (len(nx) and nx[0] > l[3])]   # expires today or before the next session
        cash += intrinsic(S, dead)
        legs = [l for l in legs if l not in dead]
        if x == x_end:
            out = cost(x, [(-q, rt, k, e) for q, rt, k, e in legs], m) if legs else 0.0
            return (None if out is None else cash - out), n
        new = rule(x, S, legs)
        if new is None or set(new) == set(legs):
            continue
        out = [(-q, rt, k, e) for q, rt, k, e in legs if (q, rt, k, e) not in new]
        inn = [l for l in new if l not in legs]
        co, ci = (cost(x, out, m) if out else 0.0), (cost(x, inn, m) if inn else 0.0)
        if co is None or ci is None:
            continue                     # no quote: keep the old legs
        cash -= co + ci
        legs, n = list(new), n + 1
    return None


def strikes(x, e):
    return W[(W.date == x) & (W.expiration == e)]


def fly_legs(g, S, e, u, dn):
    K0 = near(g, S)
    return [(-1, 'C', K0, e), (-1, 'P', K0, e), (1, 'C', near(g, S * (1 + u)), e), (1, 'P', near(g, S * (1 - dn)), e)]


def rolls():
    res, nroll = {}, {}
    def add(name, d, r, S):
        if r is not None and r[0] is not None:
            res.setdefault(name, {})[d] = r[0] / S * 100
            nroll.setdefault(name, []).append(r[1])
    for d in DAYS:
        e, g = chain(d, 7, 5, 9)
        e2, g2 = chain(d, 30, 25, 40)
        e3, g3 = chain(d, 55, 45, 60)
        if e is None:
            continue
        S0 = g.S.iloc[0]
        for m, lab in ((False, 'nat'), (True, 'mid')):
            # 1. fly (bull +1/-2): hold vs re-center when spot leaves body +-0.75% / +-1.5%, same expiry
            legs = fly_legs(g, S0, e, .01, .02)
            add(f'fly hold {lab}', d, sim(d, legs, m, e, lambda x, S, l: None), S0)
            for band in (.0075, .015):
                def recenter(x, S, l, band=band):
                    K0 = [k for q, rt, k, _ in l if q < 0][0]
                    if abs(S / K0 - 1) < band or (e - x).days < 2:
                        return None
                    return fly_legs(strikes(x, e), S, e, .01, .02)
                add(f'fly re-center at {band:.2%} {lab}', d, sim(d, legs, m, e, recenter), S0)
            # 2. straddle calendar: close at front expiry vs roll the front weekly (same strike / re-centered)
            if e2 is not None:
                ks = sorted(set(g.strike) & set(g2.strike))
                K = ks[int(np.argmin(np.abs(np.array(ks) - S0)))]
                legs = [(-1, 'C', K, e), (-1, 'P', K, e), (1, 'C', K, e2), (1, 'P', K, e2)]
                x1 = SESS[SESS <= e][-1]
                add(f'cal close at front expiry {lab}', d, sim(d, legs, m, x1, lambda x, S, l: None), S0)
                xb = SESS[SESS <= e2 - pd.Timedelta(days=8)][-1]
                for recentre in (False, True):
                    def front(x, S, l, recentre=recentre):
                        if any(q < 0 for q, *_ in l):
                            return None
                        p = pick_exp(W[W.date == x], 7, 5, 9)
                        if p.empty or p.expiration.iloc[0] >= e2:
                            return None
                        ef = p.expiration.iloc[0]
                        kk = near(strikes(x, ef), S) if recentre else K
                        return l + [(-1, 'C', kk, ef), (-1, 'P', kk, ef)]
                    add(f"cal roll front weekly{' re-centered' if recentre else ' same strike'} {lab}", d,
                        sim(d, legs, m, xb, front), S0)
            # 3. zebra: 20-session hold vs roll the short call up to ATM when spot > short strike +2% / +4%
            if e3 is not None:
                j = SESS.get_loc(d) + 20
                if j < len(SESS) and SESS[j] < e3:
                    z = deltas(g3).dropna(subset=['dc'])
                    kl = z.strike.iloc[np.argmin(np.abs(z.dc - 0.70))]
                    legs = [(2, 'C', kl, e3), (-1, 'C', near(z, S0), e3)]
                    add(f'zebra hold 20 {lab}', d, sim(d, legs, m, SESS[j], lambda x, S, l: None), S0)
                    for up in (.02, .04):
                        def roll_up(x, S, l, up=up):
                            ks_ = [k for q, _, k, _ in l if q < 0][0]
                            if S < ks_ * (1 + up):
                                return None
                            return [l_ for l_ in l if l_[0] > 0] + [(-1, 'C', near(strikes(x, e3), S), e3)]
                        add(f'zebra roll short up at +{up:.0%} {lab}', d, sim(d, legs, m, SESS[j], roll_up), S0)
            # 6. risk reversal: to expiry vs roll the short put down and out (~30d, 0.20d) when spot <= put strike
            if e2 is not None:
                z = deltas(g2).dropna(subset=['dc', 'dp'])
                c, pp = z.iloc[np.argmin(np.abs(z.dc - 0.20))], z.iloc[np.argmin(np.abs(z.dp + 0.20))]
                legs = [(1, 'C', c.strike, e2), (-1, 'P', pp.strike, e2)]
                add(f'rr hold {lab}', d, sim(d, legs, m, e2, lambda x, S, l: None), S0)
                for trig in (1.0, 1.02):
                    def roll_put(x, S, l, trig=trig):
                        sp = [(k, ex) for q, rt, k, ex in l if q < 0]
                        if not sp or S > sp[0][0] * trig:
                            return None
                        ne, ng = chain(x, 30, 25, 40)
                        if ne is None or ne <= sp[0][1]:
                            return None
                        ng = deltas(ng).dropna(subset=['dp'])
                        return [l_ for l_ in l if l_[0] > 0] + [(-1, 'P', ng.strike.iloc[np.argmin(np.abs(ng.dp + 0.20))], ne)]
                    # x_end stays e2: a rolled put still open then is closed at e2's quotes
                    add(f'rr roll put out at spot <= K x {trig} {lab}', d, sim(d, legs, m, SESS[SESS <= e2][-1], roll_put), S0)
    rows = []
    for k, v in res.items():
        o = 4 if k.startswith(('zebra', 'rr', 'cal roll')) else 1
        rows += [dict(**r, rolls=round(np.mean(nroll[k]), 2)) for r in split(k, v, o)]
    show('Rolling scenarios, SPY, % of spot per trade (rolls = mean rolls per trade)', rows)


if __name__ == '__main__':
    for name in sys.argv[1:] or ('fly', 'cal', 'zebra', 'gamma', 'rr', 'rolls'):
        globals()[name]()
