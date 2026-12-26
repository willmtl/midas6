"""Idea 57 (engine/reports/new_ideas_2026-12-26b.md), 2026-12-26: lower put delta, not size, after a bad main-strategy week.
MODE=dump: writes engine/.cache/studies/n100c_mainret.csv (baseline main strategy daily return incl. bills, main weights w0,
rerun stack) for stack_var.py VAR=badwk.
Default: swaps the stack runs n100c_stack_badwk_m2/_m3/_m4.csv (put 0.12 delta when the last 5 sessions of the main strategy
returned < -2 / -3 / -4%, else 0.20) into the main strategy (bh.py, same swap as n_putleg.py) and judges vs the baseline.
Shortcut: the trigger uses the baseline main strategy's returns (not the variant's own), so the rule does not feed back."""
import os, json
exec(open('engine/experiments/ideas100c/bh.py').read())
if os.environ.get('MODE') == 'dump':
    e = pd.Series(ev(w0), ix) + bill
    e.rename('main').to_csv('engine/.cache/studies/n100c_mainret.csv')
    w5 = (1 + e).rolling(5).apply(np.prod, raw=True) - 1
    print('dumped; 5-session main return < -2/-3/-4% on', [(w5 < -x).sum() for x in (.02, .03, .04)], 'days')
    raise SystemExit
base_rows()
G_base = G0
for tg in ('m2', 'm3', 'm4'):
    nm = f'badwk_{tg}'
    if not os.path.exists(f'engine/.cache/studies/n100c_stack_{nm}.csv'):
        print('missing', nm); continue
    D = json.load(open(f'engine/.cache/studies/n100c_diag_{nm}.json'))
    print(f"\n== 57 bad week -{tg[1]}%: put sales by delta {D.get('deltas')}")
    r = stack_ret(f'n100c_stack_{nm}.csv').reindex(ix).fillna(0)
    print(f"  stack alone: {cagr(r):6.1%} {sh(r - bill):.2f} {mdd(r):6.1%} | IS {cagr(r[IS]):6.1%} | OOS {cagr(r[~IS]):6.1%}")
    G0 = swap_stack(f'n100c_stack_{nm}.csv'); setG(G0)
    e, _ = ext(f"57 bad week -{tg[1]}% -> 0.12 delta", {}, [], refit=False)
    x = e - EB
    print(f"    diff vs baseline: non-zero days {(x.abs() > 1e-7).sum()}, IS sum {x[IS].sum() * 100:+.2f}%, OOS sum {x[~IS].sum() * 100:+.2f}%, "
          f"without its 10 best diff days {x.drop(x.nlargest(10).index).sum() * 100:+.2f}%")
    G0 = G_base; setG(G0)
