# List 11 #1: sell one fewer QQQ wheel put when protection is expensive, vs keep the put and buy a hedge sized to the
# same modeled loss at an instant -5% gap. Live stack 'A+3D take 4x, wait' (stack_orders_dump.py build, cached chains).
# Expensive = the wheel put's own 15:50 mid IV at sale >= the 67th pct of all earlier wheel sales (past only, >= 20).
# trim: that contract is not sold; forgone = its realized result (bid at sale, ask at the buyback or intrinsic at
#   expiry; assignment path after expiry is ignored: shortcut, the shares/call leg of that contract is not replayed).
# hedge: keep the put, buy the H shape (long ~2% OTM / short ~8% OTM put, same expiry as the wheel put) at the ask/bid,
#   x contracts so its -5% gap gain = the one put's -5% gap loss (fractional contracts; whole count reported); sold
#   with the wheel put (bid/ask) or intrinsic at expiry. Gaps at the 15:50 implied vol, no vol-up (as stack_hedge_pair).
# P&L dated on the close day, / wheel equity the day before, added to ttt_stack_legs tot for CAGR / Sharpe / maxDD.
# Output: engine/reports/stack_put_trim.txt
import pickle, builtins
from engine.vol import implied_vol, bs_price
src = open('engine/experiments/swing_wheel/stack_orders_dump.py').read()
exec(src[:src.index('O = []')])
Z = pickle.load(builtins.open('engine/.cache/studies/stack_ns.pkl', 'rb'))   # own cache from stack_orders_dump.py
Q = Z['Q']
q = lambda d, r, K, X: Q.get((d, r, K, X)) or t.quote(d, r, K, X)
def gap(s, K, T, mid, g):
    iv = implied_vol(mid, s, K, T, 'P'); iv = iv if np.isfinite(iv) else 0.3
    return float(bs_price(s * (1 + g), K, T, iv, 'P') - mid)
Sx = lambda d: float(S.asof(d))
rows, ivs = [], []
for f, k, prem, x, c, n in sorted(WP, key=lambda w: w[0]):
    f, x, c = pd.Timestamp(f), pd.Timestamp(x), pd.Timestamp(c)
    z = q(f, 'P', k, x); s = float(S.get(f, np.nan)); T = max((x - f).days, .5) / 365
    if not z or not np.isfinite(s): continue
    mid = sum(z) / 2; iv = float(implied_vol(mid, s, k, T, 'P'))
    rk = (np.array(ivs) < iv).mean() if len(ivs) >= 20 else np.nan; ivs.append(iv)
    end = min(c, x)
    zc = q(c, 'P', k, x) if c < x else None
    put = z[0] - (zc[1] if zc else max(k - Sx(x), 0))   # realized result of one short put, per share
    ch = t.chain.get(f); ch = None if ch is None else ch[(ch.right == 'P') & (ch.expiration == x) & (ch.bid > 0)]
    if ch is None or len(ch) < 3: continue
    kl = ch.strike.iloc[(ch.strike - s * .98).abs().argmin()]; ks = ch.strike.iloc[(ch.strike - s * .92).abs().argmin()]
    if ks >= kl: continue
    al, bs_ = q(f, 'P', kl, x), q(f, 'P', ks, x)
    if not al or not bs_: continue
    deb = al[1] - bs_[0]
    if c < x:
        el, es = q(c, 'P', kl, x), q(c, 'P', ks, x)
        val = (el[0] - es[1]) if el and es else max(kl - Sx(c), 0) - max(ks - Sx(c), 0)
    else: val = max(kl - Sx(x), 0) - max(ks - Sx(x), 0)
    r = dict(f=f, end=end, n=n / 100, iv=iv, rk=rk, put=put * 100, hdeb=deb * 100, hpl=(val - deb) * 100)
    for gg in (-.05, -.10):
        r[f'L{gg}'] = gap(s, k, T, mid, gg) * 100   # one short put's loss is -this
        r[f'H{gg}'] = (gap(s, kl, T, sum(al) / 2, gg) - gap(s, ks, T, sum(bs_) / 2, gg)) * 100
    rows.append(r)
R = pd.DataFrame(rows); R['nh'] = R['L-0.05'] / R['H-0.05']; R['oos'] = R.f >= '2024'
R['trim'] = -R.put; R['hedge'] = R.nh * R.hpl   # change vs current stack, $
R['exp'] = R.rk >= 2 / 3
legs = pd.read_parquet('engine/.cache/studies/ttt_stack_legs.parquet'); tot = legs['tot'].reindex(sess).fillna(0)
e0 = e.shift(1).bfill().reindex(sess)
def st(r):
    f = lambda r: "%.2f / %.2f / %.2f" % (((1 + r).prod() ** (252 / len(r)) - 1) * 100, r.mean() / r.std() * 252 ** .5, ((1 + r).cumprod() / (1 + r).cumprod().cummax() - 1).min() * 100)
    return f"{f(r)} | {f(r[:'2023'])} | {f(r['2024':])}"
out = [f'wheel put sales {len(R)} (contracts median {R.n.median():.1f}); expensive (iv rank >= 2/3) {int(R.exp.sum())} '
       f'(IS {int((R.exp & ~R.oos).sum())}, OOS {int((R.exp & R.oos).sum())}); hedge contracts per trimmed put median {R.nh.median():.2f} '
       f'(whole: {(R.nh.round().clip(lower=1)).median():.0f}), hedge debit median ${R.hdeb.median():.0f}/spread',
       f"\n{'':22s} CAGR / Sharpe / maxDD  full | IS 2020-23 | OOS 2024+\n{'current':22s} {st(tot)}"]
for nm, sel in (('expensive', R.exp), ('every sale', R.rk.notna())):
    g = R[sel]
    for c in ('trim', 'hedge'):
        d = g.groupby('end')[c].sum().reindex(sess).fillna(0) / e0
        out.append(f"{nm + ' ' + c:22s} {st(tot + d)}")
    for c in ('trim', 'hedge'):
        v = g[c]; top = v.abs().nlargest(max(1, len(v) // 20)).index
        out.append(f"  {c:5s} $ sum {v.sum():+9.0f} IS {v[~g.oos].sum():+9.0f} OOS {v[g.oos].sum():+9.0f} | median {v.median():+6.0f} "
                   f"worst {v.min():+7.0f} best {v.max():+7.0f} | top5% |x| carry {v[top].sum():+8.0f}, rest {v.drop(top).sum():+8.0f}")
    for gg in (-.05, -.10):
        tr, hd = -g[f'L{gg}'], g.nh * g[f'H{gg}']   # gap loss removed by trimming vs gap gain of the hedge, $
        out.append(f"  gap {gg:+.0%}: trim removes ${tr.median():.0f} median (worst-case {tr.max():.0f}); hedge adds ${hd.median():.0f} "
                   f"median; hedge/trim median {(hd / tr).median():.2f}, p10 {(hd / tr).quantile(.1):.2f}")
print('\n'.join(out)); builtins.open('engine/reports/stack_put_trim.txt', 'w').write('\n'.join(out) + '\n')
R.to_csv('engine/reports/stack_put_trim_rows.csv', index=False)
