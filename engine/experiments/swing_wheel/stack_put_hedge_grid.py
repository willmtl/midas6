# Tune the stress put hedge (stack_put_hedge.py) on the stack + pullback sleeve: trigger, strike, expiry, hold, budget, rebound exit.
# Real 15:50 NBBO (chain_1550): buy at ask the session after the signal, mark mid, sell at bid. Picked on 2020-23, 2024+ untouched.
import glob, itertools
src = open('engine/experiments/swing_wheel/swing_sleeve.py').read()
exec(src[:src.index('print(')])
E = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait']
sr = E.pct_change().fillna(0).reindex(sess).fillna(0)
R, N = sleeve(T[T.entry == 'pullback10'], 5); b = (1 - .3 * N) * sr + .3 * R
b = b[b.index >= E.index[0]]
C = pd.concat(pd.read_parquet(f) for f in sorted(glob.glob('engine/.cache/chain_1550/QQQ/*.parquet')))
C = C[C.right == 'P'].set_index(['date', 'expiration', 'strike']).sort_index()
qs = D.bars('QQQ', '2016-01-01').close.reindex(sess)   # raw close: strikes are raw
qr = qs.pct_change().fillna(0)
days = sorted(set(C.index.get_level_values(0)))

def hedge(sig, k, dte, H, bud, rebound):
    """daily book return from the puts (one open at a time), per-trade P&L, days held, gap payoff per held day."""
    out, busy, trades, held, gap = pd.Series(0.0, sess), None, [], [], {}
    for d in sess[sig.reindex(sess).fillna(False).shift(1, fill_value=False).values]:
        if busy is not None and d <= busy: continue
        try: day = C.loc[d]
        except KeyError: continue
        ex = [e for e in day.index.get_level_values(0).unique() if dte <= (e - d).days <= dte + 7]
        if not ex: continue
        ch = day.loc[ex[0]]; ch = ch[ch.ask > 0]; s = ch.iloc[np.argsort(np.abs(ch.index.values - qs[d] * (1 - k)))[:1]]
        K, ask = s.index[0], s.ask.iloc[0]
        i = sess.get_loc(d); path = sess[i + 1:i + 1 + H]; prev, pnl, s0 = ask, 0.0, qs[sess[i - 1]]
        gap[d] = bud * max(K - .8 * qs[d], 0) / ask - bud   # -20% gap right after buying: put at intrinsic
        for j, t in enumerate(path):
            last = j == len(path) - 1 or (rebound and qs[t] >= s0) or t >= ex[0]
            try: x = C.loc[(t, ex[0], K)]; v = x.bid if last else (x.bid + x.ask) / 2
            except KeyError: v = max(K - qs[t], 0) if t >= ex[0] else prev
            out[t] += bud * (v - prev) / ask; pnl += bud * (v - prev) / ask; prev = v; held.append(t)
            gap[t] = bud * max(K - .8 * qs[t], 0) / ask - bud
            if last: break
        trades.append((d, pnl)); busy = held[-1] if held else d
    return out, pd.Series(dict(trades)), held, pd.Series(gap)

def stats(r):
    r = r.dropna(); c = (1 + r).cumprod()
    return ((c.iloc[-1]) ** (252 / len(r)) - 1) * 100, r.mean() / r.std() * 252 ** .5, (c / c.cummax() - 1).min() * 100
def row(r):
    return " | ".join("%.2f / %.2f / %.2f" % stats(x) for x in (r, r[:'2023'], r['2024':]))
def tail(r):
    m = (1 + r).resample('ME').prod() - 1
    return f"worst5 days {r.nsmallest(5).sum()*100:+.2f} worst month {m.min()*100:+.2f} worst3 months {m.nsmallest(3).sum()*100:+.2f}"

base = b
print(f"{'stack + sleeve':58s} {row(base)} | {tail(base)}")
trig = {'QQQ day<-1.5%': qr < -.015, 'QQQ day<-2%': qr < -.02, 'QQQ day<-2.5%': qr < -.025, 'QQQ day<-3%': qr < -.03}
res = []
for (tn, sg), k, dte, H, bud, rb in itertools.product(trig.items(), (.01, .03, .05), (7, 14, 30), (3, 5, 10), (.0025, .005), (False, True)):
    h, tr, held, gap = hedge(sg, k, dte, H, bud, rb); x = (base + h).reindex(base.index).fillna(0)
    a, i, o = stats(x), stats(x[:'2023']), stats(x['2024':])
    name = f"{tn} OTM {k:.0%} {dte}d hold {H} budget {bud:.2%} rebound {'yes' if rb else 'no'}"
    res.append(dict(name=name, trig=tn, k=k, dte=dte, H=H, bud=bud, rb=rb, cagr=a[0], sh=a[1], dd=a[2], is_cagr=i[0], is_sh=i[1], is_dd=i[2],
                    oos_cagr=o[0], oos_sh=o[1], oos_dd=o[2], n=len(tr), win=(tr > 0).mean(), sum=tr.sum(), sum_ex5=tr.sort_values().iloc[:-5].sum(),
                    sum_is=tr[:'2023'].sum(), sum_oos=tr['2024':].sum(), held=len(set(held)) / len(base),
                    gap_held=gap.median() if len(gap) else 0, w5=x.nsmallest(5).sum(), wm=((1 + x).resample('ME').prod() - 1).min()))
df = pd.DataFrame(res); df.to_csv('engine/reports/stack_put_hedge_grid.csv', index=False)
print(f"{len(df)} variants")
print("top 15 by in-sample Sharpe:"); print(df.sort_values('is_sh', ascending=False).head(15)[['name', 'is_sh', 'is_dd', 'oos_sh', 'oos_dd', 'sh', 'cagr', 'dd', 'n', 'sum', 'sum_ex5']].to_string())
print("plateau: mean in-sample Sharpe by each parameter"); [print(df.groupby(c).is_sh.median().round(3).to_dict()) for c in ('trig', 'k', 'dte', 'H', 'bud', 'rb')]
