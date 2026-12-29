"""Published main-model numbers on the rebuilt copy, shares sleeve booked a session late (repo) and on the right dates. usage: headline.py <midas6> <in.pkl> <btc.csv>
The copy has no bull call sleeve (4% weight, 8% in the margin version) and uses the logged stack."""
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "model.py")).read().split('if __name__')[0])
one = np.ones(n); w = lambda a, b, c, d, e: dict(shares=a, bb=b, bg=c, bs=d, bc=e)
def margin(cap, wt):                                     # goal_margin.py mode b: stack stays full beside the overlays, gross <= cap, 1.5% a year on what is borrowed
    O, N, _ = leg(ALL); cols = [(wt["shares"], O, N), (wt["bb"], bb, (bb != 0) * 1.)] + [(wt[k], *b) for k, b in zip(("bg", "bs", "bc"), btc)]
    u = sum(a * N_ for a, _, N_ in cols) * GM; kk = np.minimum(1, cap / np.maximum(u, 1e-9)); s = np.clip(cap - kk * u, 0, 1)
    return kk * GM * sum(a * O_ for a, O_, _ in cols) + s * stackG(ALL) - np.abs(np.diff(s, prepend=s[0])) * 2e-4 - np.maximum(kk * u + s - 1, 0) * .015 / 252
R = [("Main strategy (VIX gate)", "69.8 2.85 -12.9 | 79.4 3.02 | 58.2 2.61", lambda: model(ALL, ALL)[0]),
     ("Same weights idea without the VIX gate", "67.9 2.83 -12.5 | 77.8 3.02 | 55.9 2.57", lambda: model(ALL, ALL, w=w(.72, .22, .18, .20, .44), gate=one)[0]),
     ("Mix sweep pick, IS Sharpe >= 3.1", "64.7 2.89 -11.9 | 73.0 3.10 | 54.7 2.60", lambda: model(ALL, ALL, w=w(.72, .22, .12, .18, .40), gate=one)[0]),
     ("Margin version, gross <= 1.25", "89.0 2.99 -15.8 | 104.6 3.10 | 70.7 2.85 (near-zero bills)", lambda: margin(1.25, w(1.06, .32, .24, .24, .48))),
     ("Main strategy with no shares sleeve", "not published", lambda: model(ALL, ALL, w=w(0, .24, .20, .20, .44))[0])]
for lab, ref, f in R:
    print("\n%s   published: %s" % (lab, ref))
    for LATE, t in ((1, "  copy, dates as the repo"), (0, "  copy, right dates")): show(t, f())
print("\nWhy the late dates looked better: correlation of the shares sleeve with the stack, by day")
G = stackG(ALL)
for LATE, t in ((1, "late"), (0, "right")):
    O = leg(ALL)[0]; print("  %-6s %.2f   shares sleeve's average on the stack's 50 worst days: %+.2f%%" % (t, np.corrcoef(O, G)[0, 1], O[np.argsort(G)[:50]].mean() * 100))
