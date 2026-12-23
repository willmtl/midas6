# Sharpe 4 search: merger arb = long the target after an 8-K says it agreed to be acquired (EDGAR full-text via buyback_8k), held
# 5/21/63 sessions, entry next open. Spread capture should be low-vol and near-uncorrelated to the stack; deal breaks are the tail.
import contextlib, io
from engine.experiments import buyback_8k
s = open('engine/experiments/swing_wheel/no_short_combo.py').read(); exec(s[:s.index('m = mr(BRD, R)[0]')])
r = E.pct_change().dropna()
def st(x, f):
    out = []
    for a, b_ in ((None, None), (None, '2023'), ('2024', None)):
        y = x[a:b_]; ex = y - f[y.index]; eq = (1 + y).cumprod()
        out.append(f"{(eq.iloc[-1] ** (252 / len(y)) - 1) * 100:6.2f}/{y.mean() / y.std() * 252 ** .5:5.2f}/{(eq / eq.cummax() - 1).min() * 100:6.2f} ex {ex.mean() / ex.std() * 252 ** .5:5.2f}")
    return " | ".join(out)
# "per share in cash": EDGAR HTTP 500 past the first months (2026-12-23), not run. ATM-offering short (RESEARCH_LOG 2026-12-16 lead, side -1) pays a 20%/yr borrow fee on full exposure
for q, side in (('"definitive agreement to be acquired"', 1), ('"at-the-market offering"', -1)):
    with contextlib.redirect_stdout(io.StringIO()):
        b, spy, e = buyback_8k.main(side, q)
    print(q, "side", side, "events", len(e))
    for cell, x in b.items():
        x = x[~x.index.duplicated()] - (.20 / 252 if side < 0 else 0); ix = r.index.intersection(x.index); y, rr, f = x.reindex(ix).fillna(0), r[ix], rf.reindex(ix).fillna(0)
        print(f"  {str(cell):14s} alone {st(y, f)} corr {y.corr(rr):5.2f}")
        for w in (.2, .4):
            print(f"  {'   stack+%.1fx' % w:14s}       {st(rr + w * (y - f), f)}")
