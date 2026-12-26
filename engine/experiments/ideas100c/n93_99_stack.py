"""Ideas 93 and 99 (engine/reports/new_ideas_2026-12-26b.md), 2026-12-26: QQQ wheel variants swapped into the main strategy.
  93 T-bill vs put yield: if the prior-day 3-month T-bill yield >= TBK x the annualised bid yield of the 0.20-delta 7-day put
     (bid / strike x 365 / dte), sell the 0.15 delta instead (stack_var.py VAR=tbill, TBK=0.5).
  99 open-interest wall: covered call at the strike with the largest prior-day call OI among same-expiry 0.10-0.30 delta strikes if
     that OI >= 2x the median (stack_var.py VAR=oiwall).
Same swap as n57_badwk.py: stack csv -> swap_stack -> ext(refit=False) -> judge vs the rerun baseline."""
import os, json
exec(open('engine/experiments/ideas100c/bh.py').read())
base_rows()
G_base = G0
r0 = stack_ret('n100c_stack_base.csv').reindex(ix).fillna(0)
print(f"  base stack alone: {cagr(r0):6.1%} {sh(r0 - bill):.2f} {mdd(r0):6.1%} | IS {cagr(r0[IS]):6.1%} | OOS {cagr(r0[~IS]):6.1%}")
RUN = os.environ.get("RUN")
for nm, lbl in (('tbill', '93 T-bill >= 0.5x put yield -> 0.15 delta'), ('tbill_k25', '93 T-bill >= 0.25x put yield -> 0.15 delta'), ('oiwall', '99 covered call at the OI wall (0.10-0.30 delta)'), ('oiwall_near', '99 OI wall within call delta +-0.15'), ('oiwall_near10', '99 OI wall within call delta +-0.10'), ('oiwall_near_k3', '99 OI wall +-0.15, OI >= 3x median'), ('oiwall_near_k15', '99 OI wall +-0.15, OI >= 1.5x median')):
    if RUN and nm not in RUN.split(","): continue
    D = json.load(open(f'engine/.cache/studies/n100c_diag_{nm}.json'))
    print(f"\n== {lbl}: diag " + str({k: (v if not isinstance(v, list) else len(v)) for k, v in D.items() if k not in ('wlog', 'spx', 'rolls')}))
    if nm.startswith('tbill') and D.get('tb'):
        tb = pd.DataFrame(D['tb']); print(tb.describe().to_string()[:1200])
    if nm.startswith('oiwall') and D.get('walls'):
        wl = pd.DataFrame(D['walls']); print(wl.head(10).to_string()); print('  walls by year', pd.to_datetime(wl.iloc[:, 0]).dt.year.value_counts().sort_index().to_dict())
    r = stack_ret(f'n100c_stack_{nm}.csv').reindex(ix).fillna(0)
    print(f"  stack alone: {cagr(r):6.1%} {sh(r - bill):.2f} {mdd(r):6.1%} | IS {cagr(r[IS]):6.1%} | OOS {cagr(r[~IS]):6.1%}")
    G0 = swap_stack(f'n100c_stack_{nm}.csv'); setG(G0)
    e, _ = ext(lbl, {}, [], refit=False)
    x = e - EB
    print(f"    diff vs baseline: non-zero days {(x.abs() > 1e-7).sum()}, IS sum {x[IS].sum() * 100:+.2f}%, OOS sum {x[~IS].sum() * 100:+.2f}%, "
          f"without its 10 best diff days {x.drop(x.nlargest(10).index).sum() * 100:+.2f}%")
    G0 = G_base; setG(G0)
