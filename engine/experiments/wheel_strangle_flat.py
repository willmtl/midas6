"""Strangle while flat (RESEARCH_LOG TODO 2026-12-21 #4): live QQQ wheel (put 0.20 / 7 days / +roll / earnings skip, 0.50
calls on 'down+intra' days, 15:50 NBBO); every put sold while flat also sells a call of the same expiry at ~0.20 / 0.15 /
0.10 delta (at the bid, held to expiry). 'calm' = only when QQQ's 20-day realized vol (to the prior close) is below its
1-year median (choppy/calm regimes). Needs a margin account (naked call). Full metric set, IS 2020-23 vs OOS 2024+, slide,
month tails vs the control and the call legs' P&L per trade / per year (2023, 2025 rallies).
  deck-stack exec backend -- env PYTHONPATH=/app QUOTE=15:50 THETADATA_API_KEY=... python -u -W ignore engine/experiments/wheel_strangle_flat.py
shortcut: see _wheel_ideas.overlay (call settled at intrinsic in cash, no margin, a +roll resale adds no second call)."""
from engine.experiments._wheel_ideas import setup, run, overlay, near, rows, tails, pnl_lines, write

bt, sess, base, calls = setup()
t = bt.t['QQQ']
rv = t.ind.adj.pct_change().rolling(20).std()
calm = (rv < rv.rolling(252).median()).shift(1).reindex(sess).fillna(False)     # known at the prior close

e0, log, att = run(bt, sess, base, calls)
out = ["QQQ wheel + short call on each flat put sale (same expiry); control = live wheel"] + rows('control', e0)
print("\n".join(out), flush=True)
tl, pl = [], []
for dl in (0.20, 0.15, 0.10):
    for gate in ('all', 'calm'):
        def add(f, k, b, x, n, dl=dl, gate=gate):
            if gate == 'calm' and not calm[f]:
                return []
            c = near(bt, t.surface(f, 'C', bt.rate[f]), x, dl)
            return [(c, -n)] if c is not None else []
        name = f"+call {dl:.2f} {gate}"
        e, pnl = overlay(bt, sess, e0, log, att, add)
        out += rows(name, e); tl += tails(name, e, e0); pl += pnl_lines(name, pnl)
        print("\n".join(out[-4:] + tl[-1:] + pl[-1:]), flush=True)
out += ["month gap vs control (pp):"] + tl + ["call legs P&L per package ($):"] + pl
write('wheel_strangle_flat', out)
