"""Idea 53 (engine/reports/new_ideas_2026-12-26b.md), 2026-12-26: one 12%-of-equity cap per name across the buyback and shares
legs, vs the buyback-only 12% cap lead (swing_wheel/goal_dd2.py), on the rerun main strategy (bh.py baseline, main weights).
Per name exposure: buyback = w_buyback / (names that day) (buyback_authsize_rows.csv, sz >= 5%, mcap >= $1B, next session, as
goal_dd2.py); shares = w_shares / 20 per open pullback10 trade of that ticker (d_in <= day < d_out). The buyback slice of a
name is cut so its total <= 12%; the cut slice goes to the stack (activity cut with it). Kill: costs > 1 CAGR."""
exec(open('engine/experiments/ideas100c/bh.py').read())
base_rows()
cols = list(O0.columns); wsh, wbb = w0[cols.index('shares')], w0[cols.index('buyback')]
E = pd.read_csv('engine/reports/buyback_authsize_rows.csv', parse_dates=['filed'])
E = E[(E.sz >= .05) & (E.mcap >= 1e9)].dropna(subset=['oc'])
E['td'] = ix[np.minimum(ix.searchsorted(E.filed) + 1, len(ix) - 1)]
nb = E.groupby('td').size().reindex(ix).fillna(0)
TS = V['pullback10']; TS = TS[TS.d_in >= ix[0]]
op = {}
for _, t in TS.iterrows():
    for d in ix[(ix >= t.d_in) & (ix < t.d_out)]: op[(d, t.t)] = op.get((d, t.t), 0) + 1
print(f"\nweights: shares {wsh:.0%} ({wsh / 20:.1%} per open trade), buyback {wbb:.0%}; buyback days {int((nb > 0).sum())}, "
      f"names per day median {nb[nb > 0].median():.0f}, max {nb.max():.0f}; per-name buyback slice > 12% on {int(((nb > 0) & (wbb / nb.replace(0, np.nan) > .12)).sum())} days")
r1 = pd.Series(np.where(nb > 0, np.minimum(1, nb * .12 / wbb), 1), ix)
r2 = r1.copy(); ov = []
for d, g in E.groupby('td'):
    n = len(g); m = []
    for tk in g.ticker:
        s = wsh / 20 * op.get((d, tk), 0)
        if s: ov.append((d, tk, s))
        m.append(min(1, max(0, .12 - s) / (wbb / n)))
    r2[d] = np.mean(m)
print(f"  buyback name also open in the shares leg on the same day: {len(ov)} cases" + (": " + ", ".join(f"{d:%Y-%m-%d} {t}" for d, t, _ in ov[:10]) if ov else ""))
nos = (r1 != r2).sum(); print(f"  days where the combined cap differs from the buyback-only cap: {int(nos)}")
print(f"  buyback slice kept: buyback-only cap {r1[nb > 0].mean():.0%} on average of buyback days, combined {r2[nb > 0].mean():.0%}")
k = 'buyback'
for lbl, r in (("53 buyback-only cap 12% per name (lead)", r1), ("53 combined cap 12% per name, buyback + shares", r2)):
    ext(lbl, {}, [], Omod={k: O0[k] * r}, Amod={k: A0[k] * r}, refit=False)
