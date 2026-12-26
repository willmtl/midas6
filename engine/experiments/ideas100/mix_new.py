"""The 100-ideas leads as unlevered overlays in the main strategy (mix_sweep), 2026-12-26.
User: "distribute capital at the right moment, like when QQQ is low volatility and not profitable to sell puts, instead of
just adding leverage". Each lead becomes an overlay that takes weight x activity from the stack (as mix_sweep), never above
equity. Leads: crypto rotation while BTC > 50d (idea 87), SMH 0.20-delta weekly put while SMH > 200d (6), CALM while egg
price 3m > +20% (84), ITB while lumber PPI 3m < 0 (28 inverted). Triggers on top of each lead's own signal:
  none; QQQ put cheap = this Friday's 0.20-delta 5-9 day QQQ put premium (mid / strike, 15:50) below its trailing 52-week
  median; QQQ calm = QQQ 20d realized vol below its trailing 252d median. All known the day before.
Weights refit with mix_sweep's objective (max CAGR, IS Sharpe >= 3.1), from the main weights plus zeros; OOS 2024+ read once.
Usage: python -W ignore engine/experiments/ideas100/mix_new.py > engine/reports/ideas100_mix_new.txt"""
import sys; sys.path.insert(0, 'engine/experiments/ideas100')
src = open('engine/experiments/swing_wheel/mix_sweep.py').read()
exec(src[:src.index('print(f"overlay activity')])
import puts as P
O0, A0 = O.copy(), A.copy()
f = lambda s: s.reindex(ix.union(s.index)).ffill().reindex(ix)
pv = lambda s: f(s.astype(float)).shift(1).fillna(0)                 # known the day before
r_ = lambda t: P.px(t).pct_change().reindex(ix).fillna(0)
def mon(s):
    s = s.copy(); s.index = s.index + pd.offsets.MonthEnd(0) + pd.Timedelta(days=45); return s

# leads: per $1 excess-over-bills stream while active, activity 0/1 known the day before
bt = pd.read_parquet('engine/.cache/crypto/kl_spot_BTCUSDT.parquet').c; et = pd.read_parquet('engine/.cache/crypto/kl_spot_ETHUSDT.parquet').c
bt.index, et.index = pd.to_datetime(bt.index), pd.to_datetime(et.index)
br, er = f(bt).pct_change().fillna(0), f(et).pct_change().fillna(0)
cr = er.where(pv((et / bt).pct_change(14) > 0) > 0, br); L = {'crypto rotation': (cr, pv(bt > bt.rolling(50).mean()))}
c = P.pick(P.cycles('SMH', 'chain_eod')); sm = P.px('SMH'); g = (sm > sm.rolling(200).mean()).shift(1).reindex(c.index).fillna(False)
C0 = c[g.values]
def smh(tg):                                                         # trigger applied at entry: cycle P&L booked on expiry, active entry+1..expiry
    sp, sa = pd.Series(0., ix), pd.Series(0., ix)
    for d, x in C0.iterrows():
        i0, i1 = ix.searchsorted(d, 'right'), min(ix.searchsorted(x.expiration, 'right') - 1, len(ix) - 1)
        if i1 < i0 or tg.iloc[i0] <= 0: continue
        sa.iloc[i0:i1 + 1] = 1; sp.iloc[i1] += x.ret - bill.iloc[i0:i1 + 1].sum()
    return sp + sa * bill, sa                                         # run() subtracts bill while active, so add it back here
L['smh put'] = None
L['calm eggs'] = (r_('CALM'), pv(mon(P.fred('APU0000708111').pct_change(3) > .2)))
L['itb lumber'] = (r_('ITB'), pv(mon(P.fred('WPU081').pct_change(3) < 0)))

q = P.pick(P.cycles('QQQ', 'chain_1550')); pr = q.mid / q.strike
T = {'none': pd.Series(1., ix), 'QQQ put cheap': pv(pr < pr.rolling(52, min_periods=26).median()),
     'QQQ calm': pv((qv := P.px('QQQ').pct_change().rolling(20).std()) < qv.rolling(252).median())}
for k, v in T.items(): print(f"trigger {k}: on {v[ix >= '2020-04'].mean():.0%} of days")


def run(lbl, cols):
    global O, A, Ov, Av
    O, A = O0.copy(), A0.copy()
    for k, (r, a, t) in cols.items(): act = a * t; O[k] = act * (r - bill); A[k] = act
    Ov, Av = O.to_numpy(), A.to_numpy()
    w = best_of(obj, [np.r_[w0, np.zeros(len(cols))]]); e = pd.Series(ev(w), ix); row(lbl, e)
    print(f"    overlays: " + ", ".join(f"{c} {v:.0%}" for c, v in zip(O.columns, w) if v > .005) + f"; max use {(Av @ w).max():.0%}")
    row("    same, 5 bp per stack change", pd.Series(ev(w, 5e-4), ix))
    for c in cols:                                                   # contribution: drop this overlay, keep the rest
        v = w.copy(); v[list(O.columns).index(c)] = 0
        if w[list(O.columns).index(c)] > .005: row(f"    without {c}", pd.Series(ev(v), ix))

obj = lambda e: ocg(e) if osh(e) * 252 ** .5 >= 3.1 else -1e9
print(f"\nrow                                full CAGR / Sharpe / DD | IS | OOS | ex-2020 | ex best 10 days of the mix | CAGR by year {sorted(set(ix.year))}")
row("stack alone", S.G)
w0 = best_of(obj, [best_of(osh)]); row("MAIN (max CAGR, IS Sharpe >= 3.1)", pd.Series(ev(w0), ix))
print(f"    overlays: " + ", ".join(f"{c} {v:.0%}" for c, v in zip(O.columns, w0) if v > .005))
for tn, t in T.items():
    print(f"\n== trigger: {tn}")
    Lt = {k: (smh(t) + (1.,) if v is None else v + (t,)) for k, v in L.items()}
    for k, v in Lt.items(): print(f"  {k}: active {(v[1] * v[2] > 0).mean():.0%} of days")
    for k, v in Lt.items(): run(f"MAIN + {k}", {k: v})
    run("MAIN + all four", Lt)
