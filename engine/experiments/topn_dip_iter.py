"""Dip pick iteration: staged entries (tranches) on 10% QQQ dips, 2018+, point-in-time top-N (topn_dip_pick).
Fixes the bounce lookahead: topn_dip_pick's bounce = 10% above the episode's final low (hindsight, "bo10h"); here
"bo<x>" = first close x above the running low since the QQQ peak (tradable). Tranches: "dd<x>" = first close x below
the QQQ high. Each tranche gets 1/K of capital, picks its names at its own close from that day's top N, holds to the
QQQ high; unfilled tranches stay cash. Placebo: random k names of the same top N per tranche. Halves 2018-21 / 2022+.
  deck-stack exec backend -- python -m engine.experiments.topn_dip_iter"""
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.mag7_dip_pick import episodes
from engine.experiments.topn_dip_pick import universe, prices, scores, stats, mdd, START

PLANS = {"dip": ["dd10"], "bo10 only": ["bo10"], "bo5 only": ["bo5"], "bo15 only": ["bo15"],
         "dip+bo10h (old)": ["dd10", "bo10h"], "dip+bo10": ["dd10", "bo10"], "dip+bo5": ["dd10", "bo5"],
         "dip+dd20": ["dd10", "dd20"], "dd10/15/20": ["dd10", "dd15", "dd20"], "dd10/dd20/bo10": ["dd10", "dd20", "bo10"]}
RULES = ((50, "beta", 3), (100, "beta", 3), (20, "beta", 3), (20, "fall", 5), (50, "vol", 3), (50, "qqq", 0))


def tranche_day(qqq, peak, dip, tr, end, spec):
    s = qqq[dip:end]; kind, x = spec[:2], int(spec[2:].rstrip("h")) / 100
    if kind == "dd":
        hit = s[s / qqq[peak] - 1 <= -x]
    elif spec.endswith("h"):
        hit = s[tr:][s[tr:] >= qqq[tr] * (1 + x)]
    else:
        hit = s[s >= qqq[peak:end].cummin()[s.index] * (1 + x)]
    return hit.index[0] if len(hit) else None


def main():
    qqq = data.bars("QQQ", "2016-12-01").adj_close; qr = qqq.pct_change(); idx = qqq.index
    eps = [e for e in episodes(qqq, 0.10) if e[1] >= START]
    specs = sorted({s for p in PLANS.values() for s in p})
    tdays = {(e[1], s): tranche_day(qqq, e[0], e[1], e[2], e[4], s) for e in eps for s in specs}
    unis = {d: universe(d) for d in set(tdays.values()) if d is not None}
    px = prices(sorted({t for u in unis.values() for t in u}), idx); ret = px.pct_change()
    full = qr.loc[START:].fillna(0); rng = np.random.default_rng(0)
    print(f"{len(eps)} episodes 2018+ | QQQ B&H {stats(full)}  (cells: CAGR Sharpe DD | Sharpe 2018-21 / 2022+)")
    pick = {}  # (episode dip, spec, n, rule, k) -> names
    for e in eps:
        for s in specs:
            d = tdays[e[1], s]
            if d is None:
                continue
            u = [t for t in unis[d][:100] if t in px]
            for n in (20, 50, 100):
                sc = scores(px[u[:n]], ret[u[:n]], qr, idx.get_loc(d), e[0])
                for _, rule, k in RULES:
                    if rule != "qqq":
                        pick[e[1], s, n, rule, k] = sc[rule].nlargest(k).index
                pick[e[1], s, n, "pool"] = sc.index

    def book(plan, n, rule, k, rand=None):
        r = pd.Series(0.0, full.index)
        for e in eps:
            for s in PLANS[plan]:
                d = tdays[e[1], s]
                if d is None:
                    continue
                seg = slice(idx.get_loc(d) + 1, min(idx.get_loc(e[4]) + 2, len(idx)))   # through the new-high session, as topn_dip_pick
                if rule == "qqq":
                    x = qr.iloc[seg]
                else:
                    v = rand.choice(pick[e[1], s, n, "pool"], k, replace=False) if rand is not None else pick[e[1], s, n, rule, k]
                    x = ret[v].iloc[seg].fillna(0).mean(axis=1)
                r = r.add(x / len(PLANS[plan]), fill_value=0)
        return r.reindex(full.index).fillna(0)

    sh = lambda r: r.mean() / r.std() * 252 ** .5 if r.std() else np.nan
    for n, rule, k in RULES:
        print(f"\n== {rule}{k or ''} top {n} ==")
        for plan in PLANS:
            r = book(plan, n, rule, k)
            print(f"  {plan:16} {stats(r)} | {sh(r[:'2021']):4.2f} / {sh(r['2022':]):4.2f}")
    for n, rule, k, plan in ((50, "beta", 3, "dip+bo10"), (50, "beta", 3, "dip"), (20, "fall", 5, "dip+bo10")):
        real = sh(book(plan, n, rule, k)); pl = np.array([sh(book(plan, n, rule, k, rng)) for _ in range(300)])
        print(f"placebo {rule}{k} top {n} {plan}: real {real:.2f} vs random {k} names median {np.median(pl):.2f}, p {(pl >= real).mean():.3f}")
    for e in eps:
        print(e[1].date(), " ".join(f"{s}:{tdays[e[1], s].date() if tdays[e[1], s] is not None else '-'}" for s in specs))


if __name__ == "__main__":
    main()
