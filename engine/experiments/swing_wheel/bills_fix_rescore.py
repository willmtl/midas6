"""Re-score of the adopted main strategy after the bills fix (combo_longonly3.py: bill = DTB3, was BIL's raw close ~0%/yr; see
rates_effect.md). Sharpes are now on real excess over bills; CAGR adds the bill back. Rows: plain main mix (goal_regime W0, 5d
guard), the adopted 'overlays x0.5 after VIX/VIX3M > 1.05' at its fixed weights, and that gate refit with the same objective
(max IS CAGR s.t. IS Sharpe >= floor) at floor 3.1 (old, now binding harder) and 3.0. Bootstrap P(better CAGR and Sharpe) vs plain.
goal_round6.py itself (all candidates, refits + bootstrap) runs > 30 min, so only these rows.
Usage: python -W ignore -m engine.experiments.swing_wheel.bills_fix_rescore > engine/reports/bills_fix_rescore.txt"""
src = open('engine/experiments/swing_wheel/goal_round6.py').read()
exec(src[:src.index('for th in (.95')])
W1 = np.array([.86, .24, 0, .04, 0, 0, .20, .20, .44])
mult = np.where(ratio > 1.05, .5, 1.)[:, None]


def line(lbl, w, m=None):
    e = evp(w, Gv, m); s = st(e); c = np.cumprod(1 + e + bv); dd = (c / np.maximum.accumulate(c) - 1).min()
    pb = np.mean([(cg(e[i], bv[i]) > cg(e0[i], bv[i])) & (sha(e[i]) > sha(e0[i])) for i in BI])
    print(f"{lbl:44s}| {s[0]:6.1%} {s[1]:4.2f} {dd:6.1%} | IS {s[2]:6.1%} {s[3]:4.2f} | OOS {s[4]:6.1%} {s[5]:4.2f} | ex10 {s[6]:4.2f} | "
          f"boot vs plain {pb:4.0%} | " + " ".join(f"{v:.2f}" for v in w))


line("plain main mix (W0, 5d guard)", W0)
line("adopted: overlays x0.5 after ratio > 1.05", W1, mult)
for fl in (3.1, 3.0):
    objp = lambda e, fl=fl: ocg(e) if sha(e) >= fl else -1e9 + sha(e)
    line(f"  refit, IS Sharpe >= {fl}", fitw(Gv, mult, W1)[0], mult)
    line(f"  plain refit, IS Sharpe >= {fl}", fitw(Gv, None, W0)[0])
