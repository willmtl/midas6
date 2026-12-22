# Long calls / call spreads instead of shares on the 4% day pullback10 swing trades (same entry day, same +20% / 21d exit day).
# Bought at the d_in close ask (short leg at the bid), marked at mid, sold at the d_out close bid (short leg bought at the ask),
# intrinsic when a quote is missing. Only trades with cached chains; the stock baseline uses the same trades.
# shortcut: option entry at the d_in close vs the stock's d_in open; exit at the close of the stock's exit day.
src = open('engine/experiments/swing_wheel/swing_calls.py').read()
exec(src[:src.index('rows = []')])
def px(q, e, k, side, S):
    r = q[(q.expiration == e) & (q.strike == k)] if q is not None else q
    if r is None or not len(r) or r.ask.iloc[0] <= 0: return max(0, S - k)
    return max({'bid': r.bid.iloc[0], 'ask': r.ask.iloc[0], 'mid': (r.bid.iloc[0] + r.ask.iloc[0]) / 2}[side], max(0, S - k))
def option_path(x, m_long, m_short, lo, hi):
    i0 = sess.get_loc(x.d_in); n = len(x.path.split()); idx = sess[i0:i0 + n]
    if any(chain(x.t, y) is None for y in {d.year for d in idx}): return None
    S = D.bars(x.t, f'{idx[0]:%Y-%m-%d}').close.reindex(idx).values; q = quotes(x.t, idx[0])
    if q is None: return None
    q = q[((q.expiration - idx[0]).dt.days >= lo) & ((q.expiration - idx[0]).dt.days <= hi)]
    if not len(q): return None
    e = q.expiration.min(); ks = np.sort(q[q.expiration == e].strike.unique())
    kl = ks[np.abs(ks - S[0] * m_long).argmin()]; ksh = ks[np.abs(ks - S[0] * m_short).argmin()] if m_short else None
    val = lambda k, d, s_l, s_s: px(quotes(x.t, d), e, kl, s_l, S[k]) - (px(quotes(x.t, d), e, ksh, s_s, S[k]) if ksh else 0)
    cost = val(0, idx[0], 'ask', 'bid')
    if cost <= 0.01 * S[0]: return None
    out = [val(k, d, 'mid', 'mid') if k < n - 1 else val(k, d, 'bid', 'ask') for k, d in enumerate(idx)]
    out = np.array(out) / cost
    # shortcut: spread marks hit 0 on missing quotes and jump back; spreads use a straight line from cost to the exit value
    return np.maximum(np.linspace(1, out[-1], n) if m_short else out, 1e-4)
VAR = {'long call 10% ITM 30-50d': (.90, None, 30, 50), 'long call ATM 30-50d': (1.0, None, 30, 50),
       'call spread ATM / +20% 30-50d': (1.0, 1.20, 30, 50), 'call spread 5% ITM / +15% 30-50d': (.95, 1.15, 30, 50)}
res = {lbl: {i: option_path(G.loc[i], *v) for i in cov} for lbl, v in VAR.items()}
ok = [i for i in cov if all(res[l][i] is not None for l in VAR)]
print(f"trades with every option leg priced: {len(ok)}", {l: sum(v is not None for v in r.values()) for l, r in res.items()})
tails({i: base[i][-1] - 1 for i in ok}, 'shares')
for lbl in VAR: tails({i: res[lbl][i][-1] - 1 for i in ok}, lbl)
def sl(paths, w, S=5):
    g = G.loc[ok].copy()
    for i in ok: v = paths[i]; g.at[i, 'path'] = ' '.join(f'{a:.5f}' for a in v); g.at[i, 'r'] = v[-1] - 1
    R, N = sleeve(g, S); return st(CAP * (1 + (1 - w * N) * sr + w * R).cumprod())
print(f"\n{'stack (A+3D take 4x, wait)':52s} {st(CAP * (1 + sr).cumprod())}")
for w in (.3, .5): print(f"{f'+ shares w{w:.0%} S5 (same trades)':52s} {sl(base, w)}")
for lbl in VAR:
    for w in (.05, .1, .15, .2): print(f"{f'+ {lbl} w{w:.0%} S5':52s} {sl(res[lbl], w)}")
