"""Cap on open shares-leg trades in the 58.1% mix (doc section 7: "a cap, say 20 open trades, would be prudent. It is untested").
New trade skipped while `cap` trades are open (d_in <= day < d_out, first-come by d_in); rest of the mix fixed (combo58_shares_size.py).
Grid: cap none / 10 / 15 / 20 / 30 x size 2 / 3 / 4% per trade; IS / OOS, ex-2020, drop best 20 trades, peak shares gross.
Usage: python -m engine.experiments.swing_wheel.combo58_shares_cap > engine/reports/combo58_shares_cap.txt"""
import numpy as np
import pandas as pd
src = open('engine/experiments/swing_wheel/combo58_shares_size.py').read()
exec(src[:src.index("nopen = ")])


def capped(cap):                                                    # mask of trades taken under the cap
    keep, open_ = np.zeros(len(TT), bool), []
    for i in TT.sort_values('d_in', kind='stable').index:
        open_ = [o for o in open_ if o > TT.d_in[i]]                # exits strictly after this entry still hold a slot
        if cap is None or len(open_) < cap:
            keep[i] = True; open_.append(TT.d_out[i])
    return keep


x20 = ix.year != 2020
print("cap | size | taken | full CAGR / Sharpe / DD | IS CAGR / Sharpe / DD | OOS CAGR / Sharpe / DD | ex-2020 CAGR / Sharpe | drop best 20 CAGR / Sharpe | peak gross")
for cap in (None, 10, 15, 20, 30):
    k = capped(cap); Mk = M[k]; Pk = pd.Series(Mk.sum(0), ix); n = (Mk != 0).sum(0).max()
    kb = np.flatnonzero(k); kb = np.setdiff1d(kb, TT.r.iloc[kb].nlargest(20).index); Pb = pd.Series(M[kb].sum(0), ix)
    for p in (.02, .03, .04):
        e = mixp(Pk, p); x = e + bill; b = mixp(Pb, p)
        print(f"{str(cap):4s} {p:3.0%} {k.sum():3d} | {cagr(x):6.1%} {sh(e):4.2f} {mdd(x):6.1%} | {cagr(x[IS]):6.1%} {sh(e[IS]):4.2f} {mdd(x[IS]):6.1%} | "
              f"{cagr(x[~IS]):6.1%} {sh(e[~IS]):4.2f} {mdd(x[~IS]):6.1%} | {cagr(x[x20]):6.1%} {sh(e[x20]):4.2f} | {cagr(b + bill):6.1%} {sh(b):4.2f} | {p * n:4.0%}")

L = mixp(P, .02) + bill
print("\nby year CAGR / max DD: live (no cap 2%) | cap 20 4% | cap 15 4%; worst day")
C = {c: mixp(pd.Series(M[capped(c)].sum(0), ix), .04) + bill for c in (20, 15)}
for y in sorted(set(ix.year)):
    m = ix.year == y
    print(f"  {y}: " + " | ".join(f"{cagr(s[m]):6.1%} {mdd(s[m]):6.1%}" for s in (L, C[20], C[15])))
print("  worst day " + " | ".join(f"{s.min():+.1%}" for s in (L, C[20], C[15])))
