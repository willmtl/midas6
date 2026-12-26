"""Polymarket market-structure ideas (2026-12-26): 12-25 #92 favorite-longshot (buy 90-98c favorites 48 h before the
scheduled end), 12-26 #81 category calibration (buy 10-40c YES in categories that resolve YES more than priced, IS by
year), #86 late-market momentum (15c+ move over the last 72 h -> continue or revert), #87 earnings beat markets vs the
option-implied move (buy the cheaper side with buy-only debit spreads).
Prices: data-api 12-hour points (pmh.py). Cost: 1c per contract on entry (half the typical spread; Polymarket charged no
taker fee on these markets), held to resolution. Return per trade = payout / (price + cost) - 1.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/ideas100b/n_pm_markets.py"""
import sys, glob, os, re
sys.path.insert(0, 'engine/experiments/ideas100b')
from _lib import *
from pmh import load, at
M, PX = load()
CO = .01
M = M[M.yn & M.yes.notna() & M.end_date.notna()].copy()
M['yr'] = M.end_date.dt.year
say(f'markets with Yes/No outcome, clean resolution and price history: {len(M)}; by end year {M.yr.value_counts().sort_index().to_dict()}')
say(f'by category: {M.cat.value_counts().to_dict()}')

def stats(lbl, r, win, p, ev=None):
    """r: return per trade, win 0/1, p: price paid (incl. cost). De-clustered by event: mean per event first."""
    r, win, p = map(lambda x: pd.Series(np.asarray(x, float)), (r, win, p))
    if len(r) < 5: say(f'{lbl:44s} n {len(r)}'); return
    t = (f'{lbl:44s} n {len(r):5d} hit {win.mean()*100:5.1f}% vs paid {p.mean()*100:5.1f}c edge {(win-p).mean()*100:+5.2f}c'
         f' | ret/trade mean {r.mean()*100:+6.2f}% (t {r.mean()/r.std()*len(r)**.5:+4.1f})')
    if ev is not None:
        e = pd.Series(np.asarray(r)).groupby(np.asarray(ev)).mean()
        t += f' | per event n {len(e)} mean {e.mean()*100:+6.2f}% median {e.median()*100:+6.2f}%'
        x = e.drop(e.nlargest(10).index); t += f' ex best 10 events {x.mean()*100:+6.2f}%'
    say(t)

# ---- 12-25 #92 favorite-longshot: buy the 90-98c side 48 h before the scheduled end ----
say('\n#92 favourite-longshot: entry = last 12h price at end_date - 48h; market still open (closed_time > entry); either side')
E = M.end_date - pd.Timedelta(hours=48)
p = at(PX, M.tok.values, E.values)
F = M.assign(p=p, E=E)
F = F[F.closed_time > F.E].dropna(subset=['p'])
fy = (F.p >= .90) & (F.p <= .98); fn = (1 - F.p >= .90) & (1 - F.p <= .98)
fav = pd.concat([F[fy].assign(pp=F.p[fy], w=F.yes[fy]), F[fn].assign(pp=1 - F.p[fn], w=1 - F.yes[fn])])
fav['paid'] = fav.pp + CO; fav['r'] = fav.w / fav.paid - 1
for lbl, g in [('all', fav)] + [(f'end {y}', g) for y, g in fav.groupby('yr')] + [(f'cat {c}', g) for c, g in fav.groupby('cat')] + \
        [(f'band {a:.2f}-{a+.02:.2f}', fav[(fav.pp >= a) & (fav.pp < a + .02 + 1e-9)]) for a in (.90, .92, .94, .96)]:
    stats(f'#92 {lbl}', g.r, g.w, g.paid, g.event_id)
stats('#92 IS (end <= 2024)', *[fav[fav.yr <= 2024][c] for c in ('r', 'w', 'paid', 'event_id')])
stats('#92 OOS (end 2025+)', *[fav[fav.yr >= 2025][c] for c in ('r', 'w', 'paid', 'event_id')])
say(f'#92 losses: {int((fav.w == 0).sum())} of {len(fav)}; one loss costs ~{fav.paid.median()/(1-fav.paid.median()):.0f} wins')

# ---- 12-26 #81 category calibration: YES priced 10-40c, 7 days before the scheduled end ----
say('\n#81 category calibration: YES price at end_date - 7d in 10-40c; pick categories with edge > 0 on end <= 2024, test end 2025+')
E7 = M.end_date - pd.Timedelta(days=7)
K = M.assign(p=at(PX, M.tok.values, E7.values), E=E7)
K = K[(K.closed_time > K.E) & K.p.between(.10, .40)].copy()
K['paid'] = K.p + CO; K['r'] = K.yes / K.paid - 1
for c, g in K.groupby('cat'):
    for lbl, h in (('IS', g[g.yr <= 2024]), ('OOS', g[g.yr >= 2025])):
        stats(f'#81 {c} {lbl}', h.r, h.yes, h.paid, h.event_id)
pick = [c for c, g in K[K.yr <= 2024].groupby('cat') if (g.yes - g.paid).mean() > 0 and len(g) >= 30]
say(f'#81 IS-picked categories: {pick}')
h = K[(K.yr >= 2025) & K.cat.isin(pick)]; stats('#81 OOS picked categories', h.r, h.yes, h.paid, h.event_id)
stats('#81 OOS all categories', *[K[K.yr >= 2025][c] for c in ('r', 'yes', 'paid', 'event_id')])
# walk-forward (IS had too few non-politics markets): pick on end 2025, test end 2026
pick = [c for c, g in K[K.yr == 2025].groupby('cat') if (g.yes - g.paid).mean() > 0 and len(g) >= 30]
say(f'#81 2025-picked categories: {pick}')
for y in (2025, 2026):
    h = K[(K.yr == y) & K.cat.isin(pick)]; stats(f'#81 picked, end {y}', h.r, h.yes, h.paid, h.event_id)
    h = K[(K.yr == y)]; stats(f'#81 all categories, end {y}', h.r, h.yes, h.paid, h.event_id)
for c in pick:
    for y in (2025, 2026):
        h = K[(K.yr == y) & (K.cat == c)]; stats(f'#81 {c} end {y}', h.r, h.yes, h.paid, h.event_id)

# ---- 12-26 #86 late-market momentum ----
say('\n#86 late-market momentum: move = p(end-24h) - p(end-72h), |move| >= 15c; buy the rising side (continue) or the falling side (revert) at p(end-24h) + 1c')
a72 = at(PX, M.tok.values, (M.end_date - pd.Timedelta(hours=72)).values)
a24 = at(PX, M.tok.values, (M.end_date - pd.Timedelta(hours=24)).values)
L = M.assign(p0=a72, p1=a24)
L = L[(L.closed_time > L.end_date - pd.Timedelta(hours=24)) & (L.end_date - L.start_date > pd.Timedelta(days=3))].dropna(subset=['p0', 'p1'])
L['mv'] = L.p1 - L.p0
L = L[(L.mv.abs() >= .15) & L.p1.between(.03, .97)]
up = L.mv > 0
cont_paid = np.where(up, L.p1, 1 - L.p1) + CO; cont_w = np.where(up, L.yes, 1 - L.yes)
rev_paid = np.where(up, 1 - L.p1, L.p1) + CO; rev_w = 1 - cont_w
L = L.assign(cp=cont_paid, cw=cont_w, cr=cont_w / cont_paid - 1, rp=rev_paid, rw=rev_w, rr=rev_w / rev_paid - 1)
for lbl, g in [('all', L)] + [(f'end {y}', g) for y, g in L.groupby('yr')] + [(f'cat {c}', g) for c, g in L.groupby('cat')]:
    stats(f'#86 continue {lbl}', g.cr, g.cw, g.cp, g.event_id)
    stats(f'#86 revert   {lbl}', g.rr, g.rw, g.rp, g.event_id)

# ---- 12-26 #87 earnings beat markets vs option-implied move ----
say('\n#87 earnings: Polymarket P(beat EPS) at 12:00 UTC on the session before the report date (from the slug) vs options;'
    ' entry 15:50 that session, exit 15:50 the session after the report date (marked bid for longs, ask for shorts)')
EP = pd.read_parquet(C + 'polymarket_hist/earnings_prices.parquet'); EP['ts'] = pd.to_datetime(EP.t, unit='s', utc=True)
EP = EP.sort_values(['token', 'ts'])
m0 = pd.read_parquet(C + 'polymarket_hist/markets.parquet', columns=['question', 'slug', 'clob_token_ids', 'outcome_prices', 'volume', 'event_id'])
m0 = m0[m0.question.str.contains('quarterly earnings|EPS estimate', case=False)].copy()
m0['tok'] = m0.clob_token_ids.str.extract(r'\["?(\d+)')[0]
m0['tk'] = m0.question.str.extract(r'\(([A-Z.]+)\)')[0]
m0['rd'] = pd.to_datetime(m0.slug.str.extract(r'(\d{4}-\d{2}-\d{2})')[0], errors='coerce').fillna(
    pd.to_datetime(m0.slug.str.extract(r'(\d{2}-\d{2}-\d{4})')[0], format='%m-%d-%Y', errors='coerce'))
m0['yes'] = m0.outcome_prices.map(lambda s: 1. if s.startswith('["1"') else 0. if s.startswith('["0"') else np.nan)
m0 = m0.dropna(subset=['tk', 'rd', 'tok'])
DAYS = pd.to_datetime(px('SPY').index)
def q1550(tk, d):
    f = f'{C}chain_1550/{tk}/days/{d:%Y%m%d}.parquet'
    if os.path.exists(f): x = pd.read_parquet(f, columns=['date', 'expiration', 'strike', 'right', 'bid', 'ask'])
    else:
        fs = sorted(glob.glob(f'{C}chain_1550/{tk}/{d.year}*.parquet'))
        if not fs: return None
        x = pd.read_parquet(fs[-1], columns=['date', 'expiration', 'strike', 'right', 'bid', 'ask'], filters=[('date', '==', pd.Timestamp(d))])
    return x if len(x) else None
rows = []
for _, e in m0.iterrows():
    i = DAYS.searchsorted(e.rd)
    if i < 1 or i + 1 >= len(DAYS): continue
    d0, d1 = DAYS[i - 1], DAYS[i + 1] if DAYS[i] == e.rd else DAYS[i]
    pb = at(EP, [e.tok], [pd.Timestamp(d0).tz_localize('UTC') + pd.Timedelta(hours=12)], stale_h=48)[0]
    try: S0, S1 = spot(e.tk, d0), spot(e.tk, d1)
    except Exception: S0 = S1 = np.nan
    r = dict(tk=e.tk, rd=e.rd, d0=d0, pb=pb, yes=e.yes, ev=e.event_id, mv=S1 / S0 - 1 if S0 == S0 else np.nan)
    x = q1550(e.tk, d0)
    if x is not None and S0 == S0:
        x = x[(x.bid > 0) & (x.ask > 0)].copy(); x['expiration'] = pd.to_datetime(x.expiration)
        ex = x.expiration[x.expiration >= d1].min()
        if ex == ex and (ex - d0).days <= 21:
            g = x[x.expiration == ex].copy(); g['mid'] = (g.bid + g.ask) / 2
            T = max((ex - d0).days, .5) / 365; cp = np.where(g.right == 'C', 1, -1)
            g['iv'] = ivs(g.mid.values, S0, g.strike.values, T, .04, cp); g['dl'] = bs(S0, g.strike.values, T, g.iv.values, .04, cp)[1]
            K0 = g.strike.iloc[(g.strike - S0).abs().argmin()]
            c, p_ = g[(g.strike == K0) & (g.right == 'C')], g[(g.strike == K0) & (g.right == 'P')]
            if len(c) and len(p_):
                r['im'] = (c.ask.iloc[0] + p_.ask.iloc[0]) / S0
                y = at_ex = q1550(e.tk, d1)
                legs = {}
                for nm, rt, dl in (('c50', 'C', .5), ('c25', 'C', .25), ('p50', 'P', .5), ('p25', 'P', .25)):
                    h = g[g.right == rt]; h = h[h.dl.notna()]
                    if len(h): legs[nm] = h.loc[(h.dl.abs() - dl).abs().idxmin()]
                if y is not None and len(legs) == 4:
                    y = y.copy(); y['expiration'] = pd.to_datetime(y.expiration); y = y.set_index(['expiration', 'strike', 'right'])
                    def ex_px(L, side):
                        k = (ex, L.strike, L.right)
                        if k in y.index: q = y.loc[k]; q = q.iloc[0] if isinstance(q, pd.DataFrame) else q; return q.bid if side > 0 else q.ask
                        return max(S1 - L.strike, 0) if L.right == 'C' else max(L.strike - S1, 0)
                    for nm, a, b in (('bull', 'c50', 'c25'), ('bear', 'p50', 'p25')):
                        A, B = legs[a], legs[b]
                        if A.strike == B.strike: continue
                        debit = A.ask - B.bid
                        if debit > 0: r[nm] = (ex_px(A, 1) - ex_px(B, -1)) / debit - 1
                    # option-implied P(up) from the call spread nearest ATM: (C(K1) - C(K2)) / (K2 - K1)
                    h = g[g.right == 'C'].sort_values('strike'); k1 = h[h.strike <= S0].tail(1); k2 = h[h.strike > S0].head(1)
                    if len(k1) and len(k2): r['pup'] = (k1.mid.iloc[0] - k2.mid.iloc[0]) / (k2.strike.iloc[0] - k1.strike.iloc[0])
    rows.append(r)
R = pd.DataFrame(rows)
say(f'#87 earnings markets {len(m0)}; with P(beat) price {R.pb.notna().sum()}; with stock move {R.mv.notna().sum()}; with options + exit quotes {R.get("bull", pd.Series()).notna().sum()}')
R = R.dropna(subset=['pb', 'mv'])
R['h'] = np.where(R.rd < '2026-01-01', 'H1 2025', 'H2 2026')
say(f'#87 P(beat) median {R.pb.median():.2f}; realised beat rate {R.yes.mean():.2f}; P(beat) calibration: '
    + ' '.join(f'{a:.1f}-{a+.2:.1f}: n {len(g)} beat {g.yes.mean():.2f}' for a in (.0, .2, .4, .6, .8) for g in [R[R.pb.between(a, a + .2 - 1e-9)]]))
for h, g in R.groupby('h'):
    hi = g.pb > g.pb.median()
    say(f'#87 {h}: stock move session before -> session after report, high vs low P(beat): median {g.mv[hi].median()*100:+.2f}% vs {g.mv[~hi].median()*100:+.2f}%'
        f' hit up {(g.mv[hi] > 0).mean():.2f} vs {(g.mv[~hi] > 0).mean():.2f} (n {hi.sum()}/{(~hi).sum()})')
O = R.dropna(subset=['bull', 'bear', 'pup']).copy()
if len(O):
    O['div'] = O.pb - O.pup                                     # beat odds above the option-implied up-probability
    for h, g in O.groupby('h'):
        cut = g['div'].median(); hi = g['div'] > cut
        pick = np.where(hi, g.bull, g.bear)
        for nm, s in (('cheaper side (bull call if beat odds > option P(up), median split)', pd.Series(pick)), ('always bull call spread', g.bull), ('always bear put spread', g.bear)):
            s = pd.Series(np.asarray(s, float))
            say(f'#87 {h} {nm:66s} n {len(s):3d} median {s.median()*100:+6.1f}% mean {s.mean()*100:+6.1f}% hit {(s > 0).mean():.2f} ex best 5 mean {s.drop(s.nlargest(5).index).mean()*100:+6.1f}%')
    say(f'#87 implied move (ATM straddle at ask / spot) median {O.im.median()*100:.1f}%, realised |move| median {O.mv.abs().median()*100:.1f}%')
save('ideas100b_92_81_86_87_polymarket_markets', 'Polymarket market-structure ideas (12-25 #92, 12-26 #81 #86 #87)', 'see report')
