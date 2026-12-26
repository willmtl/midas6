"""Idea 326 follow-up (2026-12-27): sigma 1.75 sd & 2.5% passed vs the rebuilt base but not vs the harness base; count the
trades it changes and test 'live 4% set plus 2.5-4% sigma days' (add only) and 'live set minus non-sigma days' (drop only).
  deck-stack exec backend -- timeout 1500 env PYTHONPATH=/app python -W ignore engine/experiments/ideas100d/n326x.py"""
exec(open('engine/experiments/ideas100d/sh.py').read())
p = F[F.entry == 'pb3'].reset_index(drop=True); pp = (p.d_in >= '2020-01-01').to_numpy()
for k in (1.5, 1.75, 2.0):
    sg = (p.ret >= np.maximum(.025, k * p.sd60)).to_numpy(); b = p.base.to_numpy()
    print(f"\n== sigma {k} sd: set {sg.sum()} ({(sg & pp).sum()} 2020+); added 2.5-4%/non-base {(sg & ~b & pp).sum()} 2020+, dropped live {(b & ~sg & pp).sum()} 2020+")
    print("  " + tstats(p.r[sg & ~b & pp], "added") + " | " + tstats(p.r[b & ~sg & pp], "dropped"))
    for y in range(2020, 2027):
        yy = (p.d_in.dt.year == y).to_numpy()
        print(f"   {y}: added {(sg & ~b & pp & yy).sum()} dropped {(b & ~sg & pp & yy).sum()}")
    for lbl, mk in ((f"326 sigma {k}", sg), (f"326 add-only sigma {k}", sg | b), (f"326 drop-only sigma {k}", sg & b)):
        O_, A_, _, _ = build(p[mk]); sh_eval(lbl, O_, A_, ref=EB0, rl='rebuilt base')
# control: drop same number of random live trades as drop-only 1.75
sg = (p.ret >= np.maximum(.025, 1.75 * p.sd60)).to_numpy(); b = p.base.to_numpy()
pb = p[b].reset_index(drop=True); ppb = (pb.d_in >= '2020-01-01').to_numpy()
rand_ctrl("drop random live, count of drop-only 1.75", pb, None, int((b & ~sg & pp).sum()), 'drop', pool=ppb)
