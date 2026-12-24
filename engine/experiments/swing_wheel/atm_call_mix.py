"""Whole mix (stack + 4% pullback swing sleeve 30% + RSI(2), as sleeves_perfect.py) with the swing sleeve's share buys
replaced by 2 at-the-money ~45 DTE calls per 100 shares (~same delta, atm_call_swap.py). The calls tie up only their
premium; the rest of the slot stays in the stack (weight 1 - 0.3 * capital tied - RSI(2)). Same accepted trades as the
share sleeve (5 slots); a trade with no cached chain keeps its shares. Calls: ask in, bid out, marked at mid between
(a session with no quote keeps the last mark). Run:
deck-stack exec backend -- sh -c "PYTHONPATH=/app python engine/experiments/swing_wheel/atm_call_mix.py"
shortcut: daily-rebalanced weights as stack_mix_new.py; session calendar = the stack equity's (not a rerun wheel); call entry at the d_in quote (15:50 or EOD), shares at the open."""
import types, pandas as pd
import engine.backtest as B_, engine.experiments.wheel as WH_
# the share sleeve's source runs the live wheel only for its session calendar (and refetches chains): use the stack's
B_.Backtest = lambda *a, **k: types.SimpleNamespace(sessions=pd.Series([True]))
WH_.rules = lambda *a, **k: {'down+intra': None}; WH_.earnings_block = lambda s: s
WH_.wheel = lambda *a, **k: (pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait']['2020-03-02':],)
src = open('engine/experiments/swing_wheel/stack_rsi2_mix.py').read()
exec(src[:src.index('mix = {')])            # sr, R/N (share sleeve), T, sess, rr/n2 (RSI(2)), st, eq, COST
s2 = open('engine/experiments/swing_wheel/atm_call_swap.py').read()
exec(s2[s2.index('import os'):s2.index('def swing')])   # chain(), bars()

def quote(tk, d, e, k):
    c, _ = chain(tk, d)
    if c is None:
        return None
    y = c[(c.right == 'C') & (c.expiration == e) & (c.strike == k)]
    return y.iloc[0] if len(y) and y.bid.iloc[0] > 0 else None

def call_path(x, idx):   # value of 2 calls per 100 shares per session, / entry notional; None if no chain at entry
    c0, _ = chain(x.t, x.d_in)
    b = bars(x.t)
    if c0 is None or x.d_in not in b.index:
        return None
    S0 = b.close[x.d_in]; c0 = c0[(c0.right == 'C') & (c0.bid > 0) & (c0.ask > 0)]
    c0 = c0[(c0.expiration - x.d_in).dt.days.between(30, 60)]
    if c0.empty:
        return None
    e = c0.expiration.iloc[((c0.expiration - x.d_in).dt.days - 45).abs().argmin()]
    c0 = c0[c0.expiration == e]; k0 = c0.iloc[(c0.strike - S0).abs().argmin()]
    if quote(x.t, x.d_out, e, k0.strike) is None:
        return None
    v = []
    for d in idx:
        q = quote(x.t, d, e, k0.strike)
        v.append(np.nan if q is None else q.bid if d == x.d_out else (q.bid + q.ask) / 2)
    return 2 * np.r_[k0.ask, pd.Series(v).ffill().values] / S0

def sleeve_calls(g, S):
    Rc, Nc, busy, n = pd.Series(0.0, sess), pd.Series(0.0, sess), [], [0, 0]
    for _, x in g.iterrows():
        busy = [d for d in busy if d >= x.d_in]
        if len(busy) >= S: continue
        busy.append(x.d_out); p = np.array(x.path.split(), float); p[-1] = 1 + x.r
        i = sess.get_loc(x.d_in); idx = sess[i:i + len(p)]
        v = call_path(x, idx); n[v is None] += 1
        if v is None:   # no option chain: shares, as the share sleeve
            v = np.r_[1.0, p * (1 - COST)]; v[-1] *= 1 - COST
            Rc[idx] += (v[1:len(idx) + 1] / v[:len(idx)] - 1) / S; Nc[idx] += 1 / S
        else:           # call P&L on the slot's notional; capital tied = the calls' current value
            Rc[idx] += np.diff(v)[:len(idx)] / S; Nc[idx] += v[:len(idx)] / S
    print(f'swing trades taken: {n[0]} as calls, {n[1]} as shares (no chain)')
    return Rc, Nc

Rc, Nc = sleeve_calls(T[T.entry == 'pullback10'], 5)
mix = {'stack alone': sr,
       'mix, swing sleeve in shares': (1 - .3 * N - n2).clip(lower=0) * sr + .3 * R + rr,
       'mix, swing sleeve in calls': (1 - .3 * Nc - n2).clip(lower=0) * sr + .3 * Rc + rr}
print(f"{'':32s} full 2020-03..        | IS 2020-23            | OOS 2024+   (CAGR / Sharpe / max DD)")
for k, v in mix.items():
    print(f"{k:32s} {st(eq(v))}")
print(f"sleeve capital tied: shares {N[N > 0].mean():.0%}, calls {Nc[Nc > 0].mean():.0%} of the sleeve on invested days")
d = (mix['mix, swing sleeve in calls'] - mix['mix, swing sleeve in shares'])
m = d.groupby(sess.to_period('M')).sum().sort_values() * 100
for per, sl in (('IS', slice(None, '2023-12')), ('OOS', slice('2024-01', None))):
    x = m[m.index.to_timestamp().to_series().between(*(('2020', '2023-12-31') if per == 'IS' else ('2024', '2027'))).values].sort_values()
    print(f"calls minus shares, monthly {per}: sum {x.sum():+.1f}% ex top5 {x.iloc[:-5].sum():+.1f}% worst5 {x.iloc[:5].sum():+.1f}% months up {(x > 0).mean():.0%}")
