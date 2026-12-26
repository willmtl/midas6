"""Ideas 366-374 (engine/reports/new_ideas_2026-12-27.md), 2026-12-27: stack option legs inside the main strategy.
Stack rows from n366_374_stack.py (engine/.cache/studies/n100d_stack_base*.csv) swapped into the main (bh.py swap: GLOG + CC x
(row return - logged stack return)), ext(refit=False), judged vs the harness baseline and vs the rerun stack's own 4x row.
372 (assigned QQQ shares count toward the shares-leg budget) via sh.py build(cap=callable): 15 slots while the wheel holds shares.
  deck-stack exec backend -- timeout 3000 env PYTHONPATH=/app python -W ignore engine/experiments/ideas100d/n366_374.py"""
exec(open('engine/experiments/ideas100d/sh.py').read())
import json
G_keep = G0
SD = 'engine/.cache/studies/'


def colret(csv, col):
    return pd.read_csv(SD + csv, index_col=0, parse_dates=True)[col].pct_change().dropna().reindex(ix).fillna(0)


def run_col(lbl, csv, col):
    global G0
    G0 = GLOG + CC_ * (colret(csv, col) - SR0); setG(G0)
    with contextlib.redirect_stdout(io.StringIO()):
        e, _ = ext(lbl, {}, [], refit=False)
    G0 = G_keep; setG(G0)
    return e


r_alone = colret('n100d_stack_base.csv', K_)
r_old = colret('n0102_stack_base.csv', K_)
print(f"rerun 4x row vs logged n0102 row: max abs daily diff {(r_alone - r_old).abs().max():.2e}")
ER = run_col('rerun base', 'n100d_stack_base.csv', K_); SR = stats(ER)
print(f"  rerun base main: {100 * SR['c']:.1f} / {SR['s']:.2f} / {100 * SR['dd']:.1f} | vs harness base {fmt(SR)}")
wk = lambda x: x.groupby(x.index.to_period('W-FRI')).sum()


def judge_col(lbl, csv, col):
    e = run_col(lbl, csv, col); a = stats(e); x = e - ER
    xw = wk(x); r = colret(csv, col)
    print(f"  {lbl:52s} {100 * a['c']:5.1f} / {a['s']:.2f} / {100 * a['dd']:5.1f} | vs base {fmt(a)} | {'PASS' if passes(a) else 'fail'}")
    print(f"  {'':52s} vs rerun base {fmt(a, SR)} | changed weeks {(xw.abs() > 1e-6).sum()}, diff sum {x.sum() * 100:+.1f}%, "
          f"w/o own 10 best days {x.drop(x.nlargest(10).index).sum() * 100:+.1f}%, worst week {xw.min() * 100:+.2f}%, "
          f"by year " + " ".join(f"{y % 100}:{v * 100:+.1f}" for y, v in x.groupby(x.index.year).sum().items())
          + f" | stack alone {cagr(r):.1%} {sh(r - bill):.2f} {mdd(r):.1%}")
    return e, a


cols = pd.read_csv(SD + 'n100d_stack_base.csv', index_col=0, nrows=2).columns
print('columns:', list(cols))
INF = json.load(open(SD + 'n100d_stack_inj_info.json'))
print('inj info:', {k: v for k, v in INF.items() if k != '368_events'})
print(f"\nstack alone: rerun 4x {cagr(r_alone):.1%} {sh(r_alone - bill):.2f} {mdd(r_alone):.1%}")
for c in cols:
    if c.startswith('A+3D') and c != K_:
        judge_col(c.replace('A+3D ', ''), 'n100d_stack_base.csv', c)
for c_ in (10, 14):
    try:
        judge_col(f'374 covered call ~{c_} DTE', f'n100d_stack_base_cdte{c_}.csv', K_)
        D = json.load(open(f'{SD}n100d_diag_base_cdte{c_}.json'))
        lg = [l for l in D.get('wlog', []) if l[1] == 'sold C']
        print(f"    calls sold {len(lg)}; diag " + str({k: v for k, v in D.items() if k not in ('wlog', 'spx', 'rolls')}))
    except FileNotFoundError as z:
        print('  374 missing', z)
D0g = json.load(open(f'{SD}n100d_diag_base.json'))
print('  live calls sold (7 DTE):', sum(1 for l in D0g.get('wlog', []) if l[1] == 'sold C'))

print("\n=== 372: 15 shares-leg slots while the live wheel holds assigned QQQ (prior day), 20 otherwise ===")
hd = pd.read_csv(SD + 'n100d_wheel_base.csv', index_col=0, parse_dates=True)['held'].fillna(0) > 0
hp = hd.shift(1).fillna(False)
print(f"  held days {int(hd.sum())} of {len(hd)}")
for lbl, cf in (("372 cap 15 while shares held", lambda d: 15 if bool(hp.asof(pd.Timestamp(d))) else 20),
                ("372b cap 17 while shares held", lambda d: 17 if bool(hp.asof(pd.Timestamp(d))) else 20),
                ("372c cap 12 while shares held", lambda d: 12 if bool(hp.asof(pd.Timestamp(d))) else 20)):
    O_, A_, kp, TTv = build(PB, cap=cf)
    print(f"  {lbl}: trades taken {kp.sum()} vs {K_b.sum()} base (dropped {K_b.sum() - kp.sum()})")
    e, a = sh_eval(lbl, O_, A_, ref=EB0, rl='rebuilt base')
    m_ = ~((ix.year == 2020) | (ix.year == 2022)); x = e - EB0
    print(f"    diff by year " + " ".join(f"{y % 100}:{v * 100:+.1f}" for y, v in x.groupby(ix.year).sum().items())
          + f" | without 2020 and 2022 {x[m_].sum() * 100:+.1f}%")
