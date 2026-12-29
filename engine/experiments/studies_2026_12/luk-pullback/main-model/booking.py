"""Does the repo's own mat() book a trade's daily returns a session late? Runs the repo's function text on one made-up trade. usage: booking.py <midas6>"""
import sys, numpy as np, pandas as pd
src = open(sys.argv[1] + "/engine/experiments/swing_wheel/combo58_shares_luck.py").read(); sess = ix = pd.bdate_range("2024-01-01", "2024-01-31"); exec(src[src.index("def mat(TT)"):src.index("R = {k: mat")])
T = pd.DataFrame(dict(d_in=[pd.Timestamp("2024-01-08")], d_out=[pd.Timestamp("2024-01-10")], path=["1.05000 1.05000 1.10000"]))   # +5% on the entry day (8th), flat, +4.8% on the 10th
_, M = mat(T); print("trade held 8, 9, 10 January; true moves: +5 on the 8th, 0 on the 9th, +5 on the 10th"); print("the repo books:", {d.strftime("%d %b"): round(v * 10 * 100, 1) for d, v in zip(ix, M[0]) if v})
src2 = open(sys.argv[1] + "/engine/experiments/ideas100d/sh.py").read(); exec(src2[src2.index("def mat2(TT)"):src2.index("def capk")]); print("ideas100d harness books:", {d.strftime("%d %b"): round(v * 1000, 1) for d, v in zip(ix, mat2(T)[0]) if v})
