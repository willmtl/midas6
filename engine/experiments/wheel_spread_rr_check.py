"""Bull put 0.20/0.05 x2 (ATM put IV > call IV) and risk reversal 0.20/0.20 x2 (EMA50 down, and every day) while the final
wheel holds shares with no call open, with wheel_gated_put_check.path: marked daily, ITM legs closed at ask/bid at expiry,
loss financed at T-bill + 1.5%, Reg T maintenance (25% shares + spread width or naked short put requirement)."""
from engine.experiments.wheel_gated_put_check import path, gate, HN, GATE, held, sess, edge, fs, IS, OOS

h = held.reindex(sess).fillna(False).astype(float)
for name, legs, m in (('bull put 0.20/0.05', (('P', 0.20, -1), ('P', 0.05, 1)), gate(0)),
                      ('risk reversal 0.20/0.20', (('P', 0.20, -1), ('C', 0.20, 1)), HN & GATE['EMA50 down']),
                      ('risk reversal 0.20/0.20 every held-no-call day', (('P', 0.20, -1), ('C', 0.20, 1)), HN)):
    g, rq = path(m, legs=legs)
    mt = 0.25 * h + rq
    print(f"{name} x2: {fs(g)} edge {edge(g, 'all'):+.2f} IS {edge(g[IS], 'is'):+.2f} OOS {edge(g[OOS], 'oos'):+.2f} | "
          f"maintenance max {mt.max():.2f}, days > 1: {(mt > 1).sum()}", flush=True)
print("delta sweep (bull put on ATM put IV > call IV, risk reversal on every held-no-call day), x2:")
for sd, ld in ((0.15, 0.05), (0.25, 0.05), (0.30, 0.05), (0.25, 0.10), (0.30, 0.10), (0.40, 0.10), (0.40, 0.20)):
    g, rq = path(gate(0), legs=(('P', sd, -1), ('P', ld, 1)))
    print(f"  bull put {sd:.2f}/{ld:.2f}: {fs(g)} edge {edge(g, 'all'):+.2f} IS {edge(g[IS], 'is'):+.2f} OOS {edge(g[OOS], 'oos'):+.2f} | maint max {(0.25 * h + rq).max():.2f}", flush=True)
for pdl, cdl in ((0.10, 0.10), (0.30, 0.30), (0.20, 0.50), (0.30, 0.20), (0.20, 0.30), (0.10, 0.30)):
    g, rq = path(HN, legs=(('P', pdl, -1), ('C', cdl, 1)))
    print(f"  risk reversal put {pdl:.2f} / call {cdl:.2f}: {fs(g)} edge {edge(g, 'all'):+.2f} IS {edge(g[IS], 'is'):+.2f} OOS {edge(g[OOS], 'oos'):+.2f} | maint max {(0.25 * h + rq).max():.2f}", flush=True)
print("expiry sweep (same gates), x2:")
for dte in (3, 14, 21, 30):
    for name, legs, m in (('put 0.20', (('P', 0.20, -1),), gate(0)), ('bull put 0.20/0.05', (('P', 0.20, -1), ('P', 0.05, 1)), gate(0)),
                          ('risk reversal 0.20/0.20', (('P', 0.20, -1), ('C', 0.20, 1)), HN)):
        g, rq = path(m, legs=legs, dte=dte)
        print(f"  {dte:2d}d {name}: {fs(g)} edge {edge(g, 'all'):+.2f} IS {edge(g[IS], 'is'):+.2f} OOS {edge(g[OOS], 'oos'):+.2f} | maint max {(0.25 * h + rq).max():.2f}", flush=True)
print("rolling (7d, same gates), x2:")
for roll in ('out', 'wheel', 'take50', 'stop3', 'stop5'):
    for name, legs, m in (('put 0.20', (('P', 0.20, -1),), gate(0)), ('bull put 0.20/0.05', (('P', 0.20, -1), ('P', 0.05, 1)), gate(0)),
                          ('risk reversal 0.20/0.20', (('P', 0.20, -1), ('C', 0.20, 1)), HN)):
        g, rq = path(m, legs=legs, roll=roll)
        print(f"  {roll:6s} {name}: {fs(g)} edge {edge(g, 'all'):+.2f} IS {edge(g[IS], 'is'):+.2f} OOS {edge(g[OOS], 'oos'):+.2f} | maint max {(0.25 * h + rq).max():.2f}", flush=True)
print("size (7d, same gates):")
for k in (1, 1.5, 3):
    for name, legs, m in (('bull put 0.20/0.05', (('P', 0.20, -1), ('P', 0.05, 1)), gate(0)), ('risk reversal 0.20/0.20', (('P', 0.20, -1), ('C', 0.20, 1)), HN)):
        g, rq = path(m, k=k, legs=legs)
        print(f"  x{k} {name}: {fs(g)} edge {edge(g, 'all'):+.2f} IS {edge(g[IS], 'is'):+.2f} OOS {edge(g[OOS], 'oos'):+.2f} | maint max {(0.25 * h + rq).max():.2f}", flush=True)
print("gate threshold x size (7d; ATM put - call IV > th vol pts):")
for th in (0, 0.25, 0.5, 0.75):
    for k in (2, 3):
        for name, legs in (('put 0.20', (('P', 0.20, -1),)), ('bull put 0.20/0.05', (('P', 0.20, -1), ('P', 0.05, 1)))):
            g, rq = path(gate(th / 100), k=k, legs=legs)
            print(f"  > {th:+.2f} x{k} {name}: {fs(g)} edge {edge(g, 'all'):+.2f} IS {edge(g[IS], 'is'):+.2f} OOS {edge(g[OOS], 'oos'):+.2f} | maint max {(0.25 * h + rq).max():.2f}", flush=True)
