import pathlib
src = open("sharpe3_straddle_fetch.py").read().split("with ThreadPoolExecutor")[0]
import sys; sys.argv += ["earn", "disp"]
exec(src)
e = pd.read_parquet("engine/.cache/backend/alt/earnings.parquet").code.str[:-3].unique()
keep_e = set(DV.reindex(e).nlargest(40).index)
keep_d = {"SPY", *DV.reindex(e).nlargest(20).index[:10]}
n = 0
for kind, t, a, b, exp in ev:
    f = OUT / f"{kind}_{t}_{a:%Y%m%d}.parquet"
    if not f.exists() and t not in (keep_e if kind == "earn" else keep_d):
        f.write_bytes(b"STOP"); n += 1
print("placeholders", n, "kept disp", sorted(keep_d))
