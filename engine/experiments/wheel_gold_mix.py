"""Final QQQ wheel mixed with GLD (gold, near-zero correlation to QQQ), rebalanced daily: w on the wheel + g on GLD,
anything over 1.0 borrowed at T-bill + 1.5%. Compared with the wheel's own leverage frontier (k x wheel, same borrow
cost) at equal max DD: edge = CAGR minus the frontier CAGR at that DD. GLD pays no dividend, so close-to-close is total
return. IS <= 2023 | OOS 2024+."""
src = open('engine/experiments/wheel_gates10.py').read()
exec(src[:src.index('C = {')])
rw = wheel(bt, 'QQQ', **base)[0].reindex(sess).pct_change().fillna(0)
rg = data.bars('GLD')['adj_close'].reindex(sess).ffill().pct_change().fillna(0)
cost = (data.fred('DTB3').reindex(sess).ffill() / 100 + 0.015) / 252
print(f"daily corr wheel/GLD {rw.corr(rg):+.3f}")
mix = lambda w, g: (1 + w * rw + g * rg - max(w + g - 1, 0) * cost).cumprod()
def frontier(sl):   # k x wheel over the same window as the mix it is compared with
    F = [stats(mix(k, 0)[sl]) for k in np.arange(0.5, 2.55, 0.05)]
    fdd, fc = np.array([-s['max_dd'] for s in F]), np.array([s['cagr'] for s in F])
    o = np.argsort(fdd)
    return fdd[o], fc[o]
FR = {'all': frontier(slice(None)), 'oos': frontier(OOS)}
edge = lambda e, per='all': (stats(e)['cagr'] - np.interp(-stats(e)['max_dd'], *FR[per])) * 100
print('[all | IS | OOS] cagr / sharpe / max dd, edge vs frontier at equal DD')
for w, g in ((1, 0), (0.9, 0.1), (0.8, 0.2), (0.7, 0.3), (1, 0.1), (1, 0.2), (1, 0.3), (1, 0.5), (1.1, 0.3), (1.2, 0.4)):
    e = mix(w, g)
    print(f"  wheel {w:.1f} + GLD {g:.1f}   {f(e)} edge {edge(e):+5.2f} | {f(e[IS])} | {f(e[OOS])} edge OOS {edge(e[OOS], 'oos'):+5.2f}", flush=True)
