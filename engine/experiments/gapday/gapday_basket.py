# Replay the live stack ('A+3D take 4x, wait') plus the 4%-day swing sleeve through actual gap-down opens. stack_hedge_pair.py
# repriced every leg at a hypothetical gap with the prior close's implied vol (no vol-up, no skew shift, no spread change).
# Here every QQQ gap-down day (open <= -1.5% vs prior close, 2020-03..) reprices each leg open at the prior 15:50 from the
# actual ThetaData NBBO at 09:35 and 10:00: mid-to-mid ("actual"), the same-iv model at the actual 09:35 spot ("model"),
# and what closing at the open would get (longs at the bid, shorts at the ask: "exit"). Held QQQ shares and swing names
# move by their actual open gap. Swing sleeve: each open pullback10 4%-day trade = 12% of equity (live 'slots 12%'), at
# most 4 at once (later entries skipped while full). Second part: fit the IV change per leg (vol points per 1% gap, by
# moneyness/tenor bucket) on those days and redo stack_hedge_pair's -3/-5/-10% instant gaps on every session with it.
# Fetch (serial ThetaData): `timeout 3h env THREADS=1 python -m engine.experiments.gapday.gapday_basket fetch`
# Output: engine/reports/gapday_basket.txt, rows engine/reports/gapday_basket_rows.csv
import sys, pickle, numpy as np, pandas as pd
import engine.data as D
from engine.vol import implied_vol, bs_price
NY, TH, SLOT, NSLOT = 'America/New_York', -0.015, 0.12, 4
Z = pickle.load(open('engine/.cache/studies/stack_ns.pkl', 'rb'))   # own cache from stack_orders_dump.py
sess, E, held, Q = Z['sess'], Z['e'], Z['held'], Z['Q']
L = pd.DataFrame(Z['legs'], columns=['sl', 'r', 'K', 'X', 'q', 'a', 'b']); L['X'] = pd.to_datetime(L.X)
B = D.bars('QQQ'); gap = (B.open / B.close.shift(1) - 1).reindex(sess)
GD = [d for d in sess[1:] if gap[d] <= TH]
prev = dict(zip(sess[1:], sess[:-1]))
def legs_on(p, d): return L[(L.a <= p) & (L.b > p) & (L.X >= d)]
def raw5(tk, d): return D.bars_5m(tk, str(d.date()))
def at(b, d, hm):   # bar open at hm (bar start)
    t = pd.Timestamp(d).tz_localize(NY) + pd.Timedelta(hm)
    return float(b.open[t]) if b is not None and t in b.index else np.nan
def chain(d, X, hm):
    q = D.chain_5m('QQQ', str(d.date()), str(X.date()))
    if q is None or not len(q): return {}
    q = q[q.timestamp == pd.Timestamp(d).tz_localize(NY) + pd.Timedelta(hm)]
    return {(r, float(k)): (b_, a_) for r, k, b_, a_ in q[['right', 'strike', 'bid', 'ask']].itertuples(index=False)}
if __name__ == '__main__' and sys.argv[1:] == ['fetch']:
    print('gap days', len(GD), flush=True)
    for i, d in enumerate(GD):
        p = prev[d]; raw5('QQQ', d); raw5('QQQ', p)
        for X in legs_on(p, d).X.drop_duplicates():
            try: D.chain_5m('QQQ', str(d.date()), str(X.date()))
            except Exception as err: print('skip', d.date(), X.date(), err, flush=True)
        print(i, d.date(), flush=True)
    print('done'); sys.exit()

# ---- swing sleeve positions (slots) ----
G = pd.read_csv('engine/.cache/swing_entry.csv', parse_dates=['d_in', 'd_out'])
G = G[(G.entry == 'pullback10') & G.rule.str.contains('4%') & (G.d_in >= '2020-03-02') & (G.t != 'FB_old')].sort_values('d_in')
SW, busy = [], []
for _, x in G.iterrows():
    busy = [o for o in busy if o > x.d_in]
    if len(busy) >= NSLOT: continue
    busy.append(x.d_out); SW.append((x.t, x.d_in, x.d_out))
SW = pd.DataFrame(SW, columns=['t', 'd_in', 'd_out'])

rows, ivr = [], []
for d in GD:
    p = prev[d]; e = E[p]
    bq, bp = raw5('QQQ', d), raw5('QQQ', p)
    s0, s1, s2 = at(bp, p, '15h50min'), at(bq, d, '9h35min'), at(bq, d, '10h00min')
    if not np.isfinite(s0 * s1): continue
    rec = dict(d=d, gap=gap[d], g935=s1 / s0 - 1, g10=s2 / s0 - 1, miss=0, legs=0)
    for c in ('wheel', 'A', 'D', 'H'):
        for k in ('act', 'mod', 'exit', 'act10'): rec[f'{c}_{k}'] = 0.0
    for X, g in legs_on(p, d).groupby('X'):
        c1, c2 = chain(d, X, '9h35min'), chain(d, X, '10h00min')
        T0, T1 = max((X - p).days, .5) / 365, max((X - d).days, .5) / 365
        for x in g.itertuples():
            q0 = Q.get((p, x.r, x.K, X)); qn = c1.get((x.r, float(x.K))); qt = c2.get((x.r, float(x.K)))
            if q0 is None or qn is None or not (qn[1] > 0) or not (q0[1] > 0): rec['miss'] += 1; continue
            m0, m1 = np.mean(q0), np.mean(qn); n = x.q * 100
            iv0 = float(implied_vol(m0, s0, x.K, T0, x.r)); iv1 = float(implied_vol(m1, s1, x.K, T1, x.r))
            mod = float(bs_price(s1, x.K, T1, iv0 if np.isfinite(iv0) else .3, x.r))
            rec[f'{x.sl}_act'] += n * (m1 - m0) / e; rec[f'{x.sl}_mod'] += n * (mod - m0) / e
            rec[f'{x.sl}_exit'] += n * ((qn[0] if x.q > 0 else qn[1]) - m0) / e
            rec[f'{x.sl}_act10'] += n * ((np.mean(qt) if qt and qt[1] > 0 else m1) - m0) / e
            rec['legs'] += 1
            ivr.append(dict(d=d, g=s1 / s0 - 1, sl=x.sl, r=x.r, mny=x.K / s0 - 1, dte=(X - p).days, iv0=iv0, iv1=iv1,
                            spr0=(q0[1] - q0[0]) / max(m0, .01), spr1=(qn[1] - qn[0]) / max(m1, .01)))
    rec['shares'] = (s1 / s0 - 1) if held.get(p, False) else 0.0
    sw = SW[(SW.d_in <= p) & (SW.d_out > p)]; rec['n_swing'] = len(sw); rec['swing'] = 0.0
    for t in sw.t:
        try:
            g1 = at(raw5(t, d), d, '9h35min') / at(raw5(t, p), p, '15h50min') - 1
            rec['swing'] += SLOT * g1 if np.isfinite(g1) else 0
        except Exception as err: print('swing skip', t, d.date(), err, file=sys.stderr)
    rows.append(rec)
R = pd.DataFrame(rows).set_index('d')
for k in ('act', 'mod', 'exit', 'act10'):
    R[f'book_{k}'] = R[[f'{c}_{k}' for c in ('wheel', 'A', 'D', 'H')]].sum(1) + R.shares + R.swing
    R[f'rest_{k}'] = R[f'book_{k}'] - R[f'H_{k}']
R.to_csv('engine/reports/gapday_basket_rows.csv')
V = pd.DataFrame(ivr); V['div'] = V.iv1 - V.iv0
P = lambda v: f'{v * 100:+6.2f}'
out = [f'QQQ gap-down opens <= {TH:.1%} 2020-03..: {len(GD)} days, {len(R)} priced; legs priced {int(R.legs.sum())}, missing quotes {int(R.miss.sum())}',
       'all % of equity at the prior close; act = mid 15:50 -> mid 09:35; mod = same iv at actual 09:35 spot; exit = close at open (bid/ask); act10 = mid at 10:00',
       f"\n{'day':10s} {'gap':>6s} {'swN':>3s} | {'H act':>6s} {'H mod':>6s} {'H exit':>6s} | {'wheel':>6s} {'A':>6s} {'D':>6s} {'shares':>6s} {'swing':>6s} | {'book act':>8s} {'book mod':>8s} {'book exit':>9s} | H covers"]
for d, x in R.sort_values('gap').iterrows():
    cov = -x.H_act / x.rest_act if x.rest_act < 0 else np.nan
    out.append(f"{d.date()} {x.gap * 100:+6.2f} {int(x.n_swing):3d} | {P(x.H_act)} {P(x.H_mod)} {P(x.H_exit)} | {P(x.wheel_act)} {P(x.A_act)} {P(x.D_act)} {P(x.shares)} {P(x.swing)} | "
               f"{P(x.book_act):>8s} {P(x.book_mod):>8s} {P(x.book_exit):>9s} | {cov:5.0%}")
out.append('\nsums (pt of equity) | IS 2020-23 | OOS 2024+ | worst day')
for c in ('H', 'wheel', 'A', 'D', 'book', 'rest'):
    for k in ('act', 'mod', 'exit'):
        v = R[f'{c}_{k}'] * 100
        out.append(f"  {c:6s} {k:5s} {v.sum():+7.2f} | {v[:'2023'].sum():+7.2f} | {v['2024':].sum():+7.2f} | {v.min():+6.2f}")
for c in ('shares', 'swing'):
    v = R[c] * 100; out.append(f"  {c:12s} {v.sum():+7.2f} | {v[:'2023'].sum():+7.2f} | {v['2024':].sum():+7.2f} | {v.min():+6.2f}")
err = (R.book_act - R.book_mod) * 100; herr = (R.H_act - R.H_mod) * 100
out.append(f"\nmodel error (act - mod), pt: book sum {err.sum():+.2f} median {err.median():+.3f} worst {err.min():+.2f}; H sum {herr.sum():+.2f} median {herr.median():+.3f}")
cv = (-R.H_act / R.rest_act)[R.rest_act < -0.005]; cm = (-R.H_mod / R.rest_mod)[R.rest_mod < -0.005]
out.append(f"H coverage of the rest's loss (days rest < -0.5%): actual median {cv.median():.0%} (n {len(cv)}), same-iv model median {cm.median():.0%}; "
           f"H zero (no spread on) on {(R.H_act == 0).sum()} of {len(R)} days")
big = R[R.gap <= -0.03]
out.append(f"gaps <= -3%: n {len(big)}, book act {big.book_act.sum() * 100:+.2f} vs mod {big.book_mod.sum() * 100:+.2f}; H act {big.H_act.sum() * 100:+.2f} vs mod {big.H_mod.sum() * 100:+.2f}")
# ---- fitted vol shift: vol points per 1% gap, by moneyness/tenor bucket ----
V = V[np.isfinite(V['div'])]
MB = lambda m: pd.cut(pd.Series(m), [-1, -.06, -.02, .02, 1], labels=['<-6%', '-6..-2%', 'atm', '>+2%']).astype(str).values
V['mb'] = MB(V.mny.values); V['tb'] = np.where(V.dte <= 10, '<=10d', '>10d')
fit = V.groupby(['mb', 'tb']).apply(lambda g: pd.Series(dict(n=len(g), b=(g['div'] * g.g).sum() / (g.g ** 2).sum(),
                                                       med=g['div'].median(), spr0=g.spr0.median(), spr1=g.spr1.median())))
out.append('\nIV change prior 15:50 -> 09:35 by moneyness (at the prior close) / tenor: n, slope (vol pt per -1% gap), median change, median spread/mid before -> after')
for (mb, tb), f in fit.iterrows():
    out.append(f"  {mb:8s} {tb:5s} n {int(f.n):4d} slope {-f.b:+.4f} median d-iv {f.med * 100:+5.1f} vol pt | spread {f.spr0:.1%} -> {f.spr1:.1%}")
# ---- every session, -3/-5/-10% instant gap with the fitted vol shift (vs same iv) ----
rows2 = []
for x in L.itertuples():
    for d in sess[(sess >= x.a) & (sess < x.b)]:
        q = Q.get((d, x.r, x.K, x.X))
        if q is not None and q[1] > 0: rows2.append((x.sl, d, x.r, x.K, x.X, x.q, np.mean(q)))
A2 = pd.DataFrame(rows2, columns=['sl', 'd', 'r', 'K', 'X', 'q', 'mid'])
s = B.close.reindex(A2.d).values   # raw close: strikes are raw (Z['S'] is dividend-adjusted)
T = np.maximum((A2.X - A2.d).dt.days.values, .5) / 365
iv = implied_vol(A2.mid.values, s, A2.K.values, T, A2.r.values); iv = np.where(np.isfinite(iv), iv, .3)
tb = np.where((A2.X - A2.d).dt.days.values <= 10, '<=10d', '>10d')
slope = np.array([fit.b.get((m, t), np.nan) for m, t in zip(MB(A2.K.values / s - 1), tb)]); slope = np.where(np.isfinite(slope), slope, np.nanmedian(fit.b))
out.append(f"\nevery session 2020-03.., instant gap, % of equity (median / p5 / worst); legs-sessions priced {len(A2)} (QQQ shares at the gap, swing sleeve at the gap x beta 1)")
ev = E.reindex(A2.d).values
nsw = pd.Series([((SW.d_in <= d) & (SW.d_out > d)).sum() for d in sess], sess)
for g in (-.03, -.05, -.10):
    res = {}
    for nm, ivn in (('same iv', iv), ('fitted vol', np.maximum(iv + slope * g, .01))):
        pnl = A2.q.values * 100 * (bs_price(s * (1 + g), A2.K.values, T, ivn, A2.r.values) - A2.mid.values) / ev
        P2 = pd.DataFrame({'sl': A2.sl.values, 'd': A2.d.values, 'v': pnl}).pivot_table(index='d', columns='sl', values='v', aggfunc='sum').reindex(sess).fillna(0)
        P2['shares'] = np.where(held.reindex(sess).fillna(False), g, 0); P2['swing'] = nsw * SLOT * g
        P2['book'] = P2.sum(1); res[nm] = P2
        b, h = P2.book * 100, P2.H * 100
        out.append(f"  gap {g:+.0%} {nm:10s} book {b.median():+6.2f} / {b.quantile(.05):+6.2f} / {b.min():+6.2f} | H {h.median():+5.2f} / {h.quantile(.05):+5.2f} | "
                   f"wheel {P2.wheel.median() * 100:+5.2f} A {P2.A.median() * 100:+5.2f} D {P2.D.median() * 100:+5.2f} swing {P2.swing.median() * 100:+5.2f}")
    dd = (res['fitted vol'].book - res['same iv'].book) * 100
    out.append(f"    fitted - same iv: book median {dd.median():+.2f} worst {dd.min():+.2f}; H median {(res['fitted vol'].H - res['same iv'].H).median() * 100:+.2f}")
print('\n'.join(out)); open('engine/reports/gapday_basket.txt', 'w').write('\n'.join(out) + '\n')
