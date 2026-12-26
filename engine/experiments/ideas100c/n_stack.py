"""Ideas 67 and 3 (engine/reports/new_ideas_2026-12-26b.md), 2026-12-26: the stack variants from stack_var.py (VAR=d12, roll)
swapped into the main strategy (bh.py: rerun live stack baseline, same swap as ideas100b/n01_02_stack.py).
  67  0.12-delta put (instead of 0.20) on wheel sales after a close with VIX / VIX3M > 1.05, on top of the lead
      "overlays x0.5 while VIX / VIX3M > 1.05" (goal_round6.py; prior close, known the day before)
  3   expiring put in the money by < 1% at 15:50: roll to the same strike ~7 DTE for a net credit instead of assignment
  d12_th1.00  robustness: same 0.12-delta rule with the gate at VIX / VIX3M > 1.00"""
exec(open('engine/experiments/ideas100c/bh.py').read())
base_rows()
def fr(sid):
    v = pd.read_parquet(sorted(_g.glob(f'engine/.cache/fred/{sid}_*.parquet'))[-1])
    return v.set_index(pd.to_datetime(v['date']))['value'] if 'date' in v else v.iloc[:, 0]
ratio = (fr('VIXCLS') / fr('VXVCLS')).dropna()
gt = pv(ratio > 1.05); mult = 1 - .5 * gt
print(f"\nVIX/VIX3M > 1.05 (prior close) on {gt[ix >= '2020-04'].mean():.1%} of sessions ({gt[IS].mean():.1%} IS, {gt[~IS].mean():.1%} OOS)")
print("\nstack alone (K = " + K_ + "): full CAGR / Sharpe | IS | OOS | Sharpe without its top 10 days")
for nm in ('base', 'd12', 'd12_th1.00', 'roll'):
    r = stack_ret('n0102_stack_base.csv' if nm == 'base' else f'n100c_stack_{nm}.csv').reindex(ix).fillna(0); xx = r + 0
    t = r.drop(r.nlargest(10).index)
    print(f"  {nm:5s} {cagr(xx):6.1%} {sh(r - bill):.2f} | {cagr(xx[IS]):6.1%} {sh((r - bill)[IS]):.2f} | {cagr(xx[~IS]):6.1%} {sh((r - bill)[~IS]):.2f} | {sh(t - bill.drop(r.nlargest(10).index)):.2f}")
ovl = {k: O0[k] * mult for k in O0.columns}; ova = {k: A0[k] * mult for k in A0.columns}
eL, _ = ext("lead: overlays x0.5 while VIX/VIX3M > 1.05 (rerun stack)", {}, [], Omod=ovl, Amod=ova, refit=False)
G_base = G0
for nm in ('d12', 'd12_th1.00', 'roll'):
    G0 = swap_stack(f'n100c_stack_{nm}.csv'); setG(G0)
    print(f"\n== stack variant {nm}")
    e1, _ = ext(f"{nm} stack, main weights", {}, [], refit=False)
    if nm.startswith('d12'):
        e2, _ = ext(f"67 {nm} stack + overlays x0.5 lead", {}, [], Omod=ovl, Amod=ova, refit=False)
        judge('lead alone (rerun stack)', e2, eL)
    G0 = G_base; setG(G0)
import json
for nm in ('d12', 'd12_th1.00', 'roll'):
    D = json.load(open(f'engine/.cache/studies/n100c_diag_{nm}.json'))
    print(nm, {k: (v if k != 'rolls' else len(v)) for k, v in D.items()})
    if nm == 'roll':
        R = pd.DataFrame(D['rolls'], columns=['d', 'K', 'S', 'ask', 'bid', 'n', 'exp']); R = R[R.n > 0]
        R['credit'] = (R.bid - R.ask) * 100 * R.n
        print(R.to_string())
