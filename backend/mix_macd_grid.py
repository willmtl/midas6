"""Grid around mix_macd's RSI -> MACD green -> 4% day rule. Pick on 2013-19 only, check on 2020+ (both must beat the playbook).
Metrics: CAGR / DD / Sortino (daily, annualised). Mix N=5, idle cash in the momentum book."""
import itertools, sys
import numpy as np
from mix_macd import macd_trades, trades, sim, cal, mb

def met(r):
    g = (1 + r).cumprod()
    return 100 * (g.iloc[-1] ** (252 / len(r)) - 1), 100 * (g / g.cummax() - 1).min(), r.mean() / np.sqrt((r.clip(upper=0) ** 2).mean()) * 252 ** .5

def row(T):
    e = sim(T, 5, .002, cal, mb, True)[3].pct_change().fillna(0)
    return [len(T) / 13.9, *met(e), *met(e[:"2019"]), *met(e["2020":])]

fmt = lambda x: f"{x[0]:3.0f}/yr  {x[1]:5.1f} {x[2]:4.0f} so {x[3]:.2f} | {x[4]:5.1f} {x[5]:4.0f} so {x[6]:.2f} | {x[7]:5.1f} {x[8]:4.0f} so {x[9]:.2f}"
B = row(trades(21))
print(f"{'':58} 2013+ CAGR DD Sortino | 2013-19 | 2020+\n{'playbook (base)':58} {fmt(B)}")
if __name__ == "__main__":
    G = dict(L=(30, 35, 40), w=(6, 8, 10), k=(6, 8), day=(.03, .04, .05), drop=(-.15, -.2, -.25, -.3), ddw=(126, 252), fs=((12, 26, 9), (8, 21, 5)))
    out = []
    for v in itertools.product(*G.values()):
        p = dict(zip(G, v))
        out.append((p, row(macd_trades(**p))))
        print(len(out), end=" ", file=sys.stderr, flush=True)
    lab = lambda p: f"RSI<{p['L']} macd<={p['w']} 4%<={p['k']} day {p['day']:.0%} drop {p['drop']:.0%}/{p['ddw']} {p['fs'][0]}/{p['fs'][1]}"
    beat = [(p, x) for p, x in out if x[4] > B[4] and x[5] >= B[5]]   # chosen on 2013-19 only
    print(f"\n{len(beat)} of {len(out)} beat the playbook's 2013-19 CAGR without a deeper DD; of those, 2020+ also better: {sum(x[7] > B[7] for _, x in beat)}")
    print("top 15 by 2013-19 Sortino (selection), then look at 2020+:")
    for p, x in sorted(beat, key=lambda q: -q[1][6])[:15]:
        print(f"{lab(p):58} {fmt(x)}")
    print("parameter averages, 2013-19 Sortino / 2020+ Sortino:")
    for k, vs in G.items():
        print(f"  {k:5}", "  ".join(f"{v!s}: {np.mean([x[6] for p, x in out if p[k] == v]):.2f}/{np.mean([x[9] for p, x in out if p[k] == v]):.2f}" for v in vs))
    print("\nbeat the playbook in both periods (CAGR up, DD not deeper in 2013-19):")
    for p, x in sorted([(p, x) for p, x in beat if x[7] > B[7]], key=lambda q: -q[1][1]):
        print(f"{lab(p):58} {fmt(x)}")
