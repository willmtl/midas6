"""Idea 32 (engine/reports/new_ideas_2026-12-26b.md), 2026-12-26: GLD calls instead of GLD shares, against the rerun main
strategy (bh.py baseline). Funded from equity (no margin): e = (1 - b) x main + b x sleeve (both excess over bills, rebalanced
to b daily, a shortcut).
  shares   b = 10% GLD shares (the earlier GLD sleeve, goal_round8.md), and 5%
  calls    b = 1% / 1.5% of equity in a GLD call: first session of each month buy the call nearest 0.30 delta (Black-Scholes on
           the 16:15 mid), longest expiry 45-60 DTE (GLD chain_eod on disk stops at 60 DTE, so no 90-DTE calls), ask in, bid out at
           the next month's first session (about 30 DTE left), buy the next. chain_eod 16:15 quotes (no GLD chain_1550 on disk).
  gate     one gate: calls only while GLD > its 200-day average (prior close). Daily mark at the mid.
  Deviation: idea asked 90 DTE; only 60 DTE on disk, would need a ThetaData fetch."""
exec(open('engine/experiments/ideas100c/bh.py').read())
base_rows()
gp = P.px('GLD'); gp.index = pd.to_datetime(gp.index); gr = gp.pct_change().reindex(ix).fillna(0)
ch = P.load('GLD', 'chain_eod'); ch = ch[ch.right == 'C'].copy()
ch['date'] = pd.to_datetime(ch.date).dt.normalize(); ch['expiration'] = pd.to_datetime(ch.expiration).dt.normalize()
ch = ch.drop_duplicates(['date', 'expiration', 'strike'], keep='last')
ch['mid'] = (ch.bid + ch.ask) / 2
Q = ch.set_index(['date', 'expiration', 'strike'])[['bid', 'ask', 'mid']].sort_index()
days = pd.DatetimeIndex(sorted(set(ch.date) & set(ix)))
first = pd.Series(days, days).groupby(days.to_period('M')).first()
picks = []
for d in first:
    g = ch[(ch.date == d) & (ch.bid > 0)].copy(); g['dte'] = (g.expiration - d).dt.days; g = g[(g.dte >= 45) & (g.dte <= 60)]; g = g[g.dte == g.dte.max()]
    if not len(g):
        continue
    g = g[g.dte == g.dte.iloc[(g.dte - 90).abs().argmin()]].copy(); S = gp.asof(d); T = g.dte.values / 365
    r = float(P.TB.asof(d) * 252) if len(P.TB[:d]) else 0.
    lo, hi = np.full(len(g), 1e-3), np.full(len(g), 3.)
    bsc = lambda K, v: P.bsp(S, K, T, v, r)[0] + S - K * np.exp(-r * T)
    for _ in range(40):
        m = (lo + hi) / 2; fz = bsc(g.strike.values, m) - g.mid.values; hi = np.where(fz > 0, m, hi); lo = np.where(fz > 0, lo, m)
    g['iv'] = (lo + hi) / 2; g['delta'] = P.bsp(S, g.strike.values, T, g.iv.values, r)[1] + 1
    g = g[(g.iv > .03) & (g.iv < 2.5) & (g.strike > .9 * S)]
    if len(g):
        x = g.loc[(g.delta - .30).abs().idxmin()]; picks.append((d, x.expiration, x.strike, x.ask, x.bid, x.delta, x.dte, x.ask / S, S))
PK = pd.DataFrame(picks, columns=['d', 'exp', 'K', 'ask', 'bid', 'delta', 'dte', 'cost', 'S'])
print(f"\nGLD 0.30-delta ~90 DTE calls: {len(PK)} months {PK.d.min():%Y-%m}..{PK.d.max():%Y-%m}; median delta {PK.delta.median():.2f}, "
      f"DTE {PK.dte.median():.0f}, premium {PK.cost.median() * 100:.1f}% of spot, spread {((PK.ask - PK.bid) / PK.ask).median() * 100:.1f}% of the ask")
g200 = pv(gp > gp.rolling(200).mean()); ge = pd.Series(0., ix)
rc = pd.Series(0., ix); held = pd.Series(0., ix); legs = []
for i, x in PK.iterrows():
    end = PK.d.iloc[i + 1] if i + 1 < len(PK) else ix[-1]
    span = ix[(ix > x.d) & (ix <= end)]
    v = [x.ask]
    for d in span:
        q = Q.loc[(d, x.exp, x.K)] if (d, x.exp, x.K) in Q.index else None
        if d == end or d >= x.exp:
            px_ = (q.bid if q is not None and q.bid > 0 else max(gp.asof(d) - x.K, 0)) if d < x.exp else max(gp.asof(d) - x.K, 0)
        else:
            px_ = q.mid if q is not None and q.mid > 0 else v[-1]
        v.append(px_)
        if d >= x.exp:
            break
    vv = pd.Series(v[1:], span[:len(v) - 1]); r_ = vv / pd.Series(v[:-1], vv.index).values - 1
    rc[r_.index] = r_.values; held[r_.index] = 1; ge[r_.index] = float(g200.asof(x.d) if x.d >= ix[0] else 0); legs.append((x.d, v[-1] / x.ask - 1, gp.asof(vv.index[-1]) / x.S - 1))
L = pd.DataFrame(legs, columns=['d', 'ret', 'gld'])
for nm, m in (('IS', L.d < '2024'), ('OOS', L.d >= '2024')):
    z = L[m]; print(f"  monthly call legs {nm}: n {len(z)}, median {z.ret.median() * 100:+.1f}%, hit {(z.ret > 0).mean():.0%}, "
                    f"best {z.ret.max() * 100:+.0f}%, worst {z.ret.min() * 100:+.0f}%; GLD month median {z.gld.median() * 100:+.1f}%")

print(HDR)
for nm, s in (('GLD shares 10%', (.10, gr - bill)), ('GLD shares 5%', (.05, gr - bill)), ('GLD calls 1%', (.01, (rc - bill) * held)),
              ('GLD calls 1.5%', (.015, (rc - bill) * held)), ('GLD calls 1.5% while GLD > 200d', (.015, (rc - bill) * held * ge))):
    b, z = s; e = (1 - b) * EB + b * z
    row(nm, e); judge('rerun main', e, EB)
