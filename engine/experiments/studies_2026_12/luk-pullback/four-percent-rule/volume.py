"""Second candidate filter (signal-day volume >= 1.3x the prior 50-day mean) alone and with 12-month strength, ranks 1-100 and 101-300.
usage: volume.py <panel.npz> <midas6 checkout> <px dir>"""
import sys, os, glob, numpy as np, pandas as pd
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "confirm.py")).read().split("for lo, hi in")[0]; exec(src)
V = pd.concat([pd.read_parquet(f, columns=["date", "ticker", "volume"]) for f in glob.glob(sys.argv[3] + "/*.parquet")]).drop_duplicates(["date", "ticker"]).pivot(index="date", columns="ticker", values="volume")
vr = V / V.rolling(50, min_periods=20).mean().shift()
A = {}
for lo, hi in ((0, 100), (100, 300)):
    L = build(lo, hi); A[lo] = L; L["vr"] = [vr.at[d, t] for d, t in zip(L.sig, L.t)]; s, v = (L.rs12 >= .5).values, (L.vr >= 1.3).values
    print(f"\nranks {lo+1}-{hi}: {len(L)} trades, corr(strength, volume ratio) {L.rs12.corr(L.vr):.2f}")
    for lab, m in (("volume >= 1.3x", v), ("strong 12m", s), ("both vs the rest", s & v)): print("  %-18s kept %3d  diff %.1f, 90%% %.1f to %.1f, P(<=0) %.0f%%" % (lab, m.sum(), *boot(L, m)))
    for lab, m in (("strong + volume", s & v), ("strong, low volume", s & ~v), ("weak + volume", ~s & v), ("weak, low volume", ~s & ~v)):
        print("  " + lab.ljust(20), " | ".join("%s n %3d mean %5.1f" % (q, (m & (L.p == q)).sum(), L.r[m & (L.p == q)].mean()) for q in PR), "| all mean %.1f median %.1f big loss %.0f%%" % (L.r[m].mean(), L.r[m].median(), (L.r[m] <= -10).mean() * 100))
