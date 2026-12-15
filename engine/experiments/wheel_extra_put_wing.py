"""Crash-proofing the held-no-call extra 7-day put (wheel_extra_put_real: a -10% gap at x2 costs 30% of equity and a
margin call). (1) a cheap far-OTM long put wing (0.02 / 0.05 delta) under the 0.10 / 0.20 short put, x2 / x3, so the
gap loss is capped at the width; (2) size scaled to volatility: k = base x clip(expanding median 20d realized vol / today's,
0.5, 1.5) (no look-ahead). Every held-no-call day, no IV gate. Edge vs the leverage frontier at equal DD, IS <= 2023 /
OOS 2024+, and the worst one-night loss and maintenance / equity after a -10% / -20% gap on any open day."""
import numpy as np
from engine.experiments.wheel_gated_put_check import path, HN, sess, S, E0, edge, fs, IS, OOS, LOG

row = lambda g: f"{fs(g)} edge {edge(g, 'all'):+.2f} IS {edge(g[IS], 'is'):+.2f} OOS {edge(g[OOS], 'oos'):+.2f}"
rv = S.pct_change().rolling(20).std()
scale = (rv.expanding(60).median() / rv).clip(0.5, 1.5).fillna(1.0)


def gaps():
    out = []
    for gap in (0.10, 0.20):
        wl, wr = 0, 0
        for d, x, ks, kl, size in LOG:
            for day in sess[(sess >= d) & (sess < x)]:
                s2, e = S[day] * (1 - gap), E0[day]
                lp = size * (max(ks - s2, 0) - max(ks - S[day], 0) - (max(kl - s2, 0) - max(kl - S[day], 0) if kl else 0))
                e2 = e * (1 - gap) - lp
                rq = 0.25 * e * (1 - gap) + size * ((ks - kl) if kl else max(ks - s2, 0) + max(0.2 * s2 - max(s2 - ks, 0), 0.1 * ks))
                wl, wr = max(wl, 1 - e2 / e), max(wr, rq / e2)
        out.append(f"gap -{gap:.0%}: loss {wl:.1%} maint {wr:.2f}")
    return ' | '.join(out)


for name, legs, k in (('put 0.10 x2', (('P', 0.10, -1),), 2), ('put 0.20 x2', (('P', 0.20, -1),), 2),
                      *[(f'bull put {a:.2f}/{b:.2f} x{kk}', (('P', a, -1), ('P', b, 1)), kk)
                        for a, b in ((0.10, 0.02), (0.20, 0.02), (0.20, 0.05)) for kk in (2, 3)],
                      ('put 0.10 vol-scaled x2', (('P', 0.10, -1),), lambda d: 2 * scale[d]),
                      ('put 0.20 vol-scaled x2', (('P', 0.20, -1),), lambda d: 2 * scale[d]),
                      ('bull put 0.20/0.02 vol-scaled x3', (('P', 0.20, -1), ('P', 0.02, 1)), lambda d: 3 * scale[d])):
    g, _ = path(HN, k=k, legs=legs, fee=0.65, slip=0.25)
    print(f"  {name:32s} {row(g)} | {gaps()}", flush=True)
