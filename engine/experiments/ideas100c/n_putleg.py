"""Ideas 2, 5, 7, 9, 13, 14, 16 (engine/reports/new_ideas_2026-12-26b.md), 2026-12-26: stack variants from stack_var.py
(VAR=ehalf, pull, wide, share, vixrb, stg, acal) swapped into the main strategy (bh.py, same swap as n_stack.py).
MODE=share: only writes engine/.cache/studies/n100c_stackshare.csv (stack share of the main strategy at the main weights,
1 - overlays' use, prior day) for VAR=share.
  2  ehalf  earnings window: 0.5x notional at 0.12 delta instead of no put
  5  pull   put delta 0.25 when >= 5% under the 20-day high, 0.15 within 1% of it, else 0.20
  7  wide   Friday put with bid-ask > 4% of mid moved to Monday 15:50 (same expiry)
  9  share  put delta 0.25 when the stack share < 40%, 0.15 when > 80%
  13 vixrb  monthly put spread re-bought on a VIX crush (>= 20% under its 10-day high) instead of after a +3% rally
  14 stg    put spread: half at 2x debit, rest at 4x or expiry
  16 acal   double calendar put side 0.15, call side 0.10 |delta|"""
import os, json
exec(open('engine/experiments/ideas100c/bh.py').read())
SHARE = pd.Series(np.clip(1 - A0.to_numpy() @ w0, 0, 1), ix).shift(1).fillna(1.)
if os.environ.get('MODE') == 'share':
    SHARE.rename('share').to_csv('engine/.cache/studies/n100c_stackshare.csv')
    print('stack share at w0 (prior day): median', round(SHARE.median(), 3), '< 40%:', round((SHARE < .4).mean(), 3), '> 80%:', round((SHARE > .8).mean(), 3))
    raise SystemExit
base_rows()
V = [('base', 'rerun check (no change)'), ('ehalf', '2 earnings half size 0.12'), ('pull', '5 delta by pullback'), ('wide', '7 wide Friday -> Monday'),
     ('share', '9 delta by stack share'), ('vixrb', '13 re-buy on VIX crush'), ('stg', '14 staged take profit'), ('acal', '16 asymmetric calendar'),
     ('wide_w10', '7 gate: only bid-ask > 10% of mid'), ('acal_c125', '16 gate: call side 0.125')]
V = [(n, l) for n, l in V if os.path.exists(f'engine/.cache/studies/n100c_stack_{n}.csv')]
print("\nstack alone (K = " + K_ + "): full CAGR / Sharpe / DD | IS | OOS | Sharpe without its top 10 days | worst 5 days")
for nm, _ in [('n0102', '')] + V:
    r = stack_ret('n0102_stack_base.csv' if nm == 'n0102' else f'n100c_stack_{nm}.csv').reindex(ix).fillna(0)
    t = r.drop(r.nlargest(10).index)
    print(f"  {nm:6s} {cagr(r):6.1%} {sh(r - bill):.2f} {mdd(r):6.1%} | {cagr(r[IS]):6.1%} {sh((r - bill)[IS]):.2f} | {cagr(r[~IS]):6.1%} "
          f"{sh((r - bill)[~IS]):.2f} | {sh(t - bill.drop(r.nlargest(10).index)):.2f} | " + " ".join(f"{x:+.1%}" for x in r.nsmallest(5)))
G_base = G0
ES = {}
for nm, lbl in V:
    G0 = swap_stack(f'n100c_stack_{nm}.csv'); setG(G0)
    print(f"\n== {lbl} ({nm})")
    ES[nm], _ = ext(f"{nm} stack, main weights", {}, [], refit=False)
    x = ES[nm] - EB
    print(f"    daily diff vs baseline: non-zero days {(x.abs() > 1e-7).sum()}, median non-zero {x[x.abs() > 1e-7].median() * 1e4:+.2f} bp, "
          f"IS sum {x[IS].sum() * 100:+.1f}%, OOS sum {x[~IS].sum() * 100:+.1f}%, without its 10 best diff days {x.drop(x.nlargest(10).index).sum() * 100:+.1f}%")
    G0 = G_base; setG(G0)
for nm, _ in V:
    D = json.load(open(f'engine/.cache/studies/n100c_diag_{nm}.json'))
    print(nm, {k: (v if not isinstance(v, list) else len(v)) for k, v in D.items()})
    if nm in ('wide', 'wide_w10') and D.get('wide'):
        W = pd.DataFrame(D['wide'], columns=['fri', 'K', 'bid', 'ask', 'mon', 'K2', 'bid2', 'exp2', 'S', 'S2'])
        print(f"  wide Fridays {len(W)}, moved {W.K2.notna().sum()}; median Friday spread {((W.ask - W.bid) / ((W.ask + W.bid) / 2)).median():.1%}; "
              f"median Mon/Fri spot {(W.S2 / W.S - 1).median():+.2%}")
    if nm in ('stg', 'base') and D.get('spx'):
        X = pd.DataFrame(D['spx'], columns=['d', 'kind', 'usd', 'eq'])
        print(f"  put spread take-profit events {nm}: " + X.groupby('kind').size().to_string().replace('\n', ', '))
