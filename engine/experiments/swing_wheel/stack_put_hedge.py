# Direction 1 (Sharpe 4 without shorts): buy QQQ puts on stress signals to cut the stack's worst days (Sharpe 2.92 without its 10 worst).
# Real 15:50 NBBO (chain_1550 cache): buy at ask, mark at mid, sell at bid on day H or at expiry. Budget = premium as % of the book per trade.
import glob
src = open('engine/experiments/swing_wheel/swing_sleeve.py').read()
exec(src[:src.index('print(')])
E = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait']
sr = E.pct_change().fillna(0).reindex(sess).fillna(0)
R, N = sleeve(T[T.entry == 'pullback10'], 5); b = (1 - .3 * N) * sr + .3 * R
eq = lambda r: CAP * (1 + r).cumprod()
C = pd.concat(pd.read_parquet(f) for f in sorted(glob.glob('engine/.cache/chain_1550/QQQ/*.parquet')))
C = C[C.right == 'P'].set_index(['date', 'expiration', 'strike']).sort_index()
qs = D.bars('QQQ', '2016-01-01').close.reindex(sess); qr   # raw close: strikes are raw = qs.pct_change().fillna(0); vol5 = qr.rolling(5).std() * 252 ** .5
def hedge(sig, k, dte, H, bud):
    """daily return on the book from the put trades (one open at a time)."""
    out, busy = pd.Series(0.0, sess), None
    for d in sess[sig.reindex(sess).fillna(False).shift(1, fill_value=False).values]:   # signal uses d's close: buy next session
        if busy is not None and d <= busy: continue
        try: day = C.loc[d]
        except KeyError: continue
        ex = [e for e in day.index.get_level_values(0).unique() if dte <= (e - d).days <= dte + 7]
        if not ex: continue
        ch = day.loc[ex[0]]; ch = ch[ch.ask > 0]; s = ch.iloc[np.argsort(np.abs(ch.index.values - qs[d] * (1 - k)))[:1]]
        K, ask = s.index[0], s.ask.iloc[0]
        i = sess.get_loc(d); path = sess[i + 1:i + 1 + H]; v0, prev = ask, ask
        for j, t in enumerate(path):
            try: x = C.loc[(t, ex[0], K)]; v = x.bid if j == len(path) - 1 else (x.bid + x.ask) / 2
            except KeyError: v = max(K - qs[t], 0) if t >= ex[0] else prev
            out[t] += bud * (v - prev) / v0; prev = v
            if t >= ex[0]: break
        out[path[0] if len(path) else d] += 0; busy = path[-1] if len(path) else d
    return out
print(f"{'stack + sleeve':44s} {st(eq(b))}")
sigs = {'always (weekly roll)': pd.Series(True, sess), 'vol5>30%': vol5 > .30, 'QQQ day<-2%': qr < -.02, 'QQQ<20d MA': qs < qs.rolling(20).mean()}
for name, sg in sigs.items():
    for k in (.03, .06):
        for bud in (.0025, .005):
            h = hedge(sg, k, 7, 5, bud); x = b + h
            print(f"{name:20s} OTM {k:.0%} 7d hold 5 budget {bud:.2%} {st(eq(x))} | hedge alone sum {h.sum():+.3f}")
