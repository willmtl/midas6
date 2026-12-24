# DCA / martingale on BTC: position as a share of a fixed BTC budget (idle part earns 0). Prior-close signals, 10 bp per change.
exec(open('test_e.py').read().split("PER = {")[0])
cr = (gls < gls.rolling(90).mean()).reindex(idx); crowd = cr.where(idx >= pd.Timestamp('2022-03-01'), True).fillna(False).astype(bool)
SAVED = (ADOPT & crowd).astype(float); near = pd.Series(np.where(P < 1.2 * P.rolling(155).mean(), 1.5, 1), idx)
dd = P / P.cummax() - 1
def ep_add(sig, steps, units):   # within each on-episode, add units when price falls to entry*(1+step); size = units held / max units
    w = np.zeros(len(idx)); on = False; e = 0; k = 0; s = sig.values; p = P.values
    for t in range(len(idx)):
        if s[t] and not on: on, e, k = True, p[t], 1
        if not s[t]: on = False; k = 0
        if on:
            while k < len(steps) and p[t] <= e * (1 + steps[k]): k += 1
            w[t] = sum(units[:k]) / sum(units)
    return pd.Series(w, idx)
def nupl_dca(stop):              # buy 1/52 of the budget each week while NUPL < 0, hold, sell all when NUPL > stop
    w = np.zeros(len(idx)); cur = 0.0; nu = NUPL.reindex(idx).values
    for t in range(len(idx)):
        if nu[t] > stop: cur = 0.0
        elif nu[t] < 0 and idx[t].dayofweek == 0: cur = min(1.0, cur + 1 / 52)
        w[t] = cur
    return pd.Series(w, idx)
W = {
 'buy and hold 100%': pd.Series(1.0, idx),
 'drawdown ladder 25% / 50% at -30% / 100% at -60%': pd.Series(np.select([dd <= -.6, dd <= -.3], [1, .5], .25), idx),
 'drawdown ramp 25% + 1.25 x drawdown': (.25 + 1.25 * -dd).clip(upper=1),
 'weekly DCA while NUPL < 0, sell at NUPL > 0.5': nupl_dca(.5),
 'weekly DCA while NUPL < 0, sell at NUPL > 0.6': nupl_dca(.6),
 'saved sleeve (40% base, 60% near cost)': SAVED * near * .4,
 'saved sleeve + martingale 1/2/4 at 0/-5/-10% (max 100%)': ep_add(SAVED.astype(bool), [0, -.05, -.10], [1, 2, 4]) * 1.0,
 'saved sleeve + DCA 3 equal at 0/-5/-10% (max 100%)': ep_add(SAVED.astype(bool), [0, -.05, -.10], [1, 1, 1]),
 'saved sleeve full budget (100%)': SAVED,
}
def met(w, a, b):
    pos = w.shift(1).fillna(0); x = (pos * r - pos.diff().abs().fillna(0) * .001)[a:b]
    e = (1 + x).cumprod(); yrs = len(x) / 365
    return 100 * (e.iloc[-1] ** (1 / yrs) - 1), x.mean() / x.std() * np.sqrt(365), 100 * (e / e.cummax() - 1).min(), 100 * pos[a:b].mean()
print(f"{'':58s}{'2014-19':>22s}{'2020-23':>22s}{'2024+':>22s}  avg used")
for n, w in W.items():
    print(f"{n:58s}" + ''.join('{:6.0f}%/{:5.2f}/{:5.0f}%   '.format(*met(w, a, b)[:3]) for a, b in (('2014-09', '2019'), ('2020', '2023'), ('2024', '2026'))) + f"{met(w, '2014-09', '2026')[3]:5.0f}%")
print("cells: CAGR on the BTC budget / Sharpe / max DD")
