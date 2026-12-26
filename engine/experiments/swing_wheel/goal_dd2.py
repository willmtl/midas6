"""Drawdown goal, round 2, guarded against overfitting (user asked "are we overfitting now"). Rules written down before running, one
setting each, chosen for a reason, no grid, no weight refit (main weights W1, no margin):
  1. buyback day trades capped at 12% of equity per name (concentration limit; round 1)
  2. BTC legs vol-targeted: position x min(1, 60% / BTC 30d realized vol at the prior close) (60% ~ BTC's long-run vol)
  3. BTC sleeves gated + ungated together capped at 20% of equity (each x0.5 while both hold: they are the same bet)
  4. all three
Judged on full / IS / OOS CAGR and drawdown, the average of the 5 worst drawdowns, and the change in each of the 6 worst main episodes.
Usage: python -W ignore engine/experiments/swing_wheel/goal_dd2.py > engine/reports/goal_dd2.txt"""
src = open('engine/experiments/swing_wheel/goal_dd.py').read()
exec(src[:src.index('print("\\n== part 3')])
E = pd.read_csv('engine/reports/buyback_authsize_rows.csv', parse_dates=['filed'])
E = E[(E.sz >= .05) & (E.mcap >= 1e9)].dropna(subset=['oc'])
E['td'] = ix[np.minimum(ix.searchsorted(E.filed) + 1, len(ix) - 1)]
nb = E.groupby('td').size().reindex(ix).fillna(0).to_numpy()
px = pd.read_parquet('engine/.cache/onchain_btc/bn_klines.parquet').close
bvol = (np.log(px).diff().rolling(30).std() * 365 ** .5).shift(1).reindex(ix, method='ffill').to_numpy()
both = (Av[:, 6] > 0) & (Av[:, 7] > 0)
print(f"\n== round 2: BTC 30d vol > 60% on {(bvol > .6).mean():.0%} of days (missing {np.isnan(bvol).mean():.0%}); both BTC sleeves on {both.mean():.0%}")
r1 = np.where(nb > 0, np.minimum(1, nb * .12 / W1[1]), 1)
r2 = np.where(np.isnan(bvol), 1, np.minimum(1, .6 / np.maximum(bvol, 1e-9)))
r3 = np.where(both, .5, 1)
EP = dds(e1)


def run(lbl, bbm=1, btcm=1, slm=1):
    M = GM * np.ones((1, 9)); M[:, 1] *= bbm; M[:, 6:9] *= np.asarray(btcm)[:, None] if np.ndim(btcm) else btcm
    M[:, 6] *= slm; M[:, 7] *= slm
    x = parts(W1, Gv, M).sum(1) - np.abs(np.diff(np.clip(1 - (Av * W1[None, :] * M).sum(1), 0, 1), prepend=0)) * 2e-4
    row(lbl, x)
    c = np.cumprod(1 + x + bv)
    print("   episodes (main depth -> this): " + ", ".join(f"{ix[p + 1]:%Y-%m} {d:.1%}->{c[t] / c[:p + 2].max() - 1:.1%}" for p, t, r, d in EP))
    return x


print(f"{'candidate':44s}| full CAGR Sharpe DD | IS CAGR DD | OOS CAGR DD | top-5 DD avg | goal")
row("main model", e1)
run("1 buyback cap 12% per name", bbm=r1)
run("2 BTC legs vol target 60%", btcm=r2)
run("3 BTC sleeves together <= 20%", slm=r3)
x4 = run("4 all three", bbm=r1, btcm=r2, slm=r3)
print("\nyear by year, CAGR main vs all three:")
for y in sorted(set(ix.year)):
    m = ix.year == y; f = lambda e: np.prod(1 + e[m] + bv[m]) - 1
    print(f"  {y}: {f(e1):6.1%} {f(x4):6.1%}")
