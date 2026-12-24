"""Diagnostic: universe size and EY coverage per month-end snapshot (empty months in ey_explore.py)."""
src = open("ey_explore.py").read()
exec(compile(src.split("CE, RE = C, R")[0], "ey_explore.py", "exec"))
for d, sig, dv in SNAP[0]:
    print(d.date(), len(sig), sig["earnings yield"].notna().sum(), C.loc[d].notna().sum(), C.loc[d].gt(5).sum())
