# Price the live stack's two QQQ downside books together ('A+3D take 4x, wait'): H = monthly 2%/8% OTM put spread
# (1x notional, re-bought after +3%, take 4x) and D = 3x weekly double calendar (short 7d / long ~30d at 0.15 delta; its
# long 30d puts are the other protection held). The live stack has no dcal3_protect put or guard. Every open leg on every
# session is repriced at an instant -3/-5/-10% gap at its own implied vol from the 15:50-close mid (same vol: no vol-up,
# so put gains are a floor), wheel short put, A spread and held shares included, as % of wheel equity.
# Redesign: on H buy days where D already gains at a -5% gap (protection duplicated), buy a different H width at the
# same premium (contracts x old debit / new debit): 2%/5% (narrow) or 2%/12% (wide). Holes = sessions/gaps where the
# redesigned book loses more than the current one. Stack returns: ttt_stack_legs tot + (H' - H) / equity.
# Needs stack_orders_dump.py run first (stack_ns.pkl). Output: engine/reports/stack_hedge_pair.txt
import pickle, builtins
from engine.vol import implied_vol, bs_price
src = open('engine/experiments/swing_wheel/stack_orders_dump.py').read()
exec(src[:src.index('O = []')].replace("h = h.replace('LOG.append", "h = h.replace('for o in (lo, so)', 'for o in (lo, SO(d, so))').replace('pos = dict(k1=l.strike', 'n = NN(d, n, deb); pos = dict(k1=l.strike').replace('LOG.append", 1)
           .replace("pH2, HL = spread(fr=F3, k=4)", "SO = lambda d, so: so; NN = lambda d, n, deb: n; pH2, HL = spread(fr=F3, k=4)"))
Z = pickle.load(builtins.open('engine/.cache/studies/stack_ns.pkl', 'rb'))   # own cache from stack_orders_dump.py
Q = Z['Q']; GAPS = (-.03, -.05, -.10)

def gapval(rows):
    """rows: (key, d, right, K, X, q) -> DataFrame with gap P&L $ per gap (instant, same iv)."""
    R = pd.DataFrame(rows, columns=['key', 'd', 'right', 'K', 'X', 'q'])
    qq = np.array([Q[(d, r, K, X)] if (d, r, K, X) in Q else ((t.quote(d, r, K, X) or (np.nan, np.nan))[:2]) for d, r, K, X in R[['d', 'right', 'K', 'X']].itertuples(index=False)], float)
    R['mid'] = qq.mean(1); s = S.reindex(R.d).values; T = np.maximum((R.X - R.d).dt.days.values, 0.5) / 365
    iv = implied_vol(R.mid.values, s, R.K.values, T, R.right.values)
    iv = np.where(np.isfinite(iv), iv, 0.3)
    for g in GAPS:
        new = bs_price(s * (1 + g), R.K.values, T, iv, R.right.values)
        R[g] = R.q * 100 * (new - np.where(np.isfinite(R.mid), R.mid, bs_price(s, R.K.values, T, iv, R.right.values)))
    return R

rows = []
for sl, r, K, X, q, a, b in Z['legs']:
    for d in sess[(sess >= a) & (sess < b)]: rows.append((sl, d, r, K, pd.Timestamp(X), q))
B = gapval(rows)
B['key'] = np.where((B.key == 'D') & (B.right == 'P') & (B.q > 0), 'Dlongput', B.key)
hd = held.reindex(sess).fillna(False).astype(bool)
SH = pd.DataFrame({g: (g * e).where(hd, 0.0).reindex(sess) for g in GAPS})
P = {g: B.pivot_table(index='d', columns='key', values=g, aggfunc='sum').reindex(sess).fillna(0) for g in GAPS}
for g in GAPS:
    P[g]['D'] = P[g].get('D', 0) + P[g].get('Dlongput', 0); P[g]['shares'] = SH[g]
    P[g]['book'] = P[g][['wheel', 'A', 'D', 'H', 'shares']].sum(1); P[g] = P[g].div(e.reindex(sess), axis=0) * 100
out = ['gap P&L as % of equity, every session 2020-03.. (median / 5th pct / worst; share of sessions > 0)']
for g in GAPS:
    for c in ('H', 'Dlongput', 'D', 'A', 'wheel', 'shares', 'book'):
        v = P[g][c]; out.append(f"  gap {g:+.0%} {c:9s} median {v.median():+6.2f} p5 {v.quantile(.05):+6.2f} worst {v.min():+6.2f} best {v.max():+6.2f} >0 {(v > 0).mean():4.0%}")
    hv = P[g]['H'] + P[g]['D']; out.append(f"  gap {g:+.0%} H+D      median {hv.median():+6.2f} p5 {hv.quantile(.05):+6.2f} worst {hv.min():+6.2f}; "
                                            f"D>0 on {(P[g]['D'] > 0).mean():.0%} of sessions; H=0 (no spread on) {(P[g]['H'] == 0).mean():.0%}")
HB = pd.DataFrame(HL, columns=['d', 'end', 'k1', 'k2', 'n', 'X', 'deb'])
DUP = set(HB.d[[P[-.05].D.get(d, 0) > 0 for d in HB.d]])
out.append(f"\nH buys {len(HB)}; duplicated (D gains at -5% on the buy day) {len(DUP)} "
           f"(IS {sum(d < pd.Timestamp('2024') for d in DUP)}, OOS {sum(d >= pd.Timestamp('2024') for d in DUP)})")
DEB = dict(zip(HB.d, HB.deb))
legs = pd.read_parquet('engine/.cache/studies/ttt_stack_legs.parquet')
e0 = e.shift(1).bfill().reindex(sess)
def st(r):
    f = lambda r: "%.2f / %.2f / %.2f" % (((1 + r).prod() ** (252 / len(r)) - 1) * 100, r.mean() / r.std() * 252 ** .5, ((1 + r).cumprod() / (1 + r).cumprod().cummax().clip(lower=1) - 1).min() * 100)
    return f"{f(r)} | {f(r[:'2023'])} | {f(r['2024':])}"
tot = legs['tot'].reindex(sess).fillna(0)
out.append(f"\n{'':18s} CAGR / Sharpe / maxDD  full | IS 2020-23 | OOS 2024+\n{'current':18s} {st(tot)}")
for so_alt, nm in ((0.05, 'narrow 2%/5%'), (0.12, 'wide 2%/12%')):
    SO = lambda d, so: so_alt if d in DUP else so
    NN = lambda d, n, deb: max(1, round(n * DEB[d] / deb)) if d in DUP and d in DEB and deb > 0 else n
    pH3, HL3 = spread(fr=F3, k=4)
    prem = lambda L: pd.Series({d: deb * 100 * n for d, end, k1, k2, n, X, deb in L}).groupby(lambda d: d.year).sum()
    r2 = tot + (pH3 - pH2).diff().fillna(0).reindex(sess).fillna(0) / e0
    rows3 = [('H', d, 'P', k, pd.Timestamp(X), s * n) for d0, end, k1, k2, n, X, deb in HL3 for k, s in ((k1, 1), (k2, -1))
             for d in sess[(sess >= d0) & (sess < min(end, X))]]
    H3 = gapval(rows3)
    out.append(f"{nm:18s} {st(r2)}")
    out.append(f"  premium/yr $ current {prem(HL).round(0).to_dict()}\n  premium/yr $ new     {prem(HL3).round(0).to_dict()}")
    for g in GAPS:
        h3 = (H3.groupby('d')[g].sum().reindex(sess).fillna(0) / e.reindex(sess) * 100)
        bk3 = P[g].book - P[g].H + h3; dd = bk3 - P[g].book
        out.append(f"  gap {g:+.0%} book median {bk3.median():+6.2f} (cur {P[g].book.median():+6.2f}) worst {bk3.min():+6.2f} (cur {P[g].book.min():+6.2f}) | "
                   f"worse than current on {(dd < -0.05).mean():.0%} of sessions, by up to {dd.min():+.2f}% (IS {dd[:'2023'].min():+.2f}, OOS {dd['2024':].min():+.2f}); better up to {dd.max():+.2f}")
    d2 = (r2 - tot); top = d2.abs().nlargest(len(d2) // 100)
    out.append(f"  daily diff sum {d2.sum() * 100:+.2f}pt IS {d2[:'2023'].sum() * 100:+.2f} OOS {d2['2024':].sum() * 100:+.2f}; top1% days carry {d2[top.index].sum() * 100:+.2f}, rest {d2.drop(top.index).sum() * 100:+.2f}")
print('\n'.join(out)); builtins.open('engine/reports/stack_hedge_pair.txt', 'w').write('\n'.join(out) + '\n')
