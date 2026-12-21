"""Volume profile at the playbook signal (PIT top 100, START=2017): 60-session volume-at-price from daily bars (each day's volume spread
evenly over its low-high range, 50 bins). Point of control (POC), 70% value area, and the volume node just above the close (overhead
supply). Quintile tails by period (bad <= -10% / big >= +20%). Also price x volume: down-volume share and OBV trend over 20 sessions."""
import numpy as np, pandas as pd
from price_action2 import play, BARS, cell

F = []
for e, x, rk, t, r, _ in play:
    b = BARS[t]; i = b.index.get_loc(e) - 1
    h, l, c, v = (b[k].values[i - 59:i + 1] for k in ("High", "Low", "Close", "Volume"))
    edges = np.linspace(l.min(), h.max(), 51); mid = (edges[1:] + edges[:-1]) / 2
    vp = sum(vv * ((mid >= ll) & (mid <= hh)) / max(1, ((mid >= ll) & (mid <= hh)).sum()) for hh, ll, vv in zip(h, l, v))
    poc = mid[vp.argmax()]
    o = np.argsort(vp)[::-1]; va = mid[o[:np.searchsorted(np.cumsum(vp[o]), .7 * vp.sum()) + 1]]
    k = np.searchsorted(mid, c[-1]); above = vp[k:k + 5].sum() / vp.sum()   # ~10% of the 60d range over the close
    cc, vv = b.Close.values[i - 20:i + 1], b.Volume.values[i - 19:i + 1]; dn = np.diff(cc) < 0
    obv = np.cumsum(np.sign(np.diff(cc)) * vv)
    F.append(dict(y=e.year, r=r, vs_poc=c[-1] / poc - 1, in_va=float(va.min() <= c[-1] <= va.max()), va_pos=(c[-1] - va.min()) / (va.max() - va.min() + 1e-9),
                  supply_above=above, down_vol=vv[dn].sum() / vv.sum(), obv20=obv[-1] / vv.sum()))
F = pd.DataFrame(F); F["per"] = pd.cut(F.y, [0, 2019, 2023, 9999], labels=["2017-19", "2020-23", "2024+"])
from price_action2 import B, per
from swing_portfolio import sim


if __name__ == "__main__":
    print(f"{len(F)} trades; cells: n bad/big median, 2017-19 | 2020-23 | 2024+")
    for f in ["vs_poc", "va_pos", "supply_above", "down_vol", "obv20"]:
        q = F.loc[F.y <= 2023, f].quantile([.2, .4, .6, .8]).values; G = F.assign(b=np.searchsorted(q, F[f].values))
        print(f"{f:13} edges {' '.join(f'{x:+.3g}' for x in q)}")
        for j in range(5):
            print(f"   q{j + 1}  " + " | ".join(cell(G[(G.b == j) & (G.per == p)]) for p in ("2017-19", "2020-23", "2024+")))
    for k, g in F.groupby("in_va"):
        print(f"inside value area={bool(k)}: " + " | ".join(cell(g[g.per == p]) for p in ("2017-19", "2020-23", "2024+")))

    EX = {"base": play, "priority: deepest below POC first": [(e, x, p, t, r, s) for (e, x, _, t, r, s), p in zip(play, F.vs_poc)],
          "only <= 16% below POC": [q for q, p in zip(play, F.vs_poc) if p <= -.162], **{f"only <= {100 * k:.0f}% below POC": [q for q, p in zip(play, F.vs_poc) if p <= -k] for k in (0, .03, .06, .0888, .12)}}
    for lab, tr in EX.items():
        for N, mb in B.items():
            eq = sim(tr, 10, .002, mb.index.to_series(), mb, True)[3].pct_change().fillna(0)
            print(f"{lab:36} {len(tr):4} PIT{N}: {per(eq)}")
