"""Crash-put lead on the synthetic 1999+ QQQ wheel (wheel_synth_crash.py, calls on down days): every 21st session buy a
30-day put `otm` below spot on `ratio` x equity of notional, sell `frac` once its value reaches k x cost, close the rest
21 sessions later. Black-Scholes at VXN x h, h calibrated so the 2020-03..2026 hold costs what the real 2% OTM 30-day
x0.5 overlay cost on real chains (31.28 -> 29.44 CAGR, wheel_ten.py hedge OTM=1). Shows dot-com and GFC."""
from engine.experiments.wheel_synth_crash import S, iv, r, sim, st, cagr
from engine.experiments.wheel_synth_hedge import put


def hedged(m, h, otm, ratio, start, end=None, k=None, frac=0.5):
    e = sim(m, True, start, end)
    s, v, rr = S[e.index], iv[e.index] * h, r[e.index]
    ret, K, i0, prev, cost, n = e.pct_change().fillna(0), None, 0, 0.0, 0.0, 1.0
    for i in range(len(s)):
        if K is not None:
            p = put(s.iloc[i], K, v.iloc[i], rr.iloc[i], (30 - (s.index[i] - s.index[i0]).days) / 365)
            ret.iloc[i] += ratio * n * (p - prev) / s.iloc[i0]; prev = p
            if k and n == 1.0 and p >= k * cost:
                n = 1 - frac
        if i % 21 == 0:
            K, i0, n = s.iloc[i] * (1 - otm), i, 1.0
            prev = cost = put(s.iloc[i], K, v.iloc[i], rr.iloc[i], 30 / 365)
    return (1 + ret).cumprod()


M = 1.422
target = cagr(sim(M, True, '2020-03-02')) - (0.3128 - 0.2944)
lo, hi = 0.5, 3.0
for _ in range(20):
    h = (lo + hi) / 2; lo, hi = (h, hi) if cagr(hedged(M, h, 0.02, 0.5, '2020-03-02')) > target else (lo, h)
print(f"hedge vol factor h = {h:.3f} (cagr / sharpe / max dd)")
for lab, a, b in (('1999-03..2026', '1999-03-10', None), ('dot-com 2000-03..2002-12', '2000-03-01', '2002-12-31'),
                  ('GFC 2007-10..2009-06', '2007-10-01', '2009-06-30'), ('2020-03..2026', '2020-03-02', None)):
    print(f"  {lab:26s} none {st(sim(M, True, a, b))}", end='')
    for otm in (0.01, 0.02):
        print(f" | {otm:.0%} hold {st(hedged(M, h, otm, 0.5, a, b))} | {otm:.0%} 50% at 3x "
              f"{st(hedged(M, h, otm, 0.5, a, b, k=3))}", end='')
    print()
