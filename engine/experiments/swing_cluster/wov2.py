exec(open("wov.py").read().split("rows = []")[0])
IS = R[:"2023-12-31"]; sh_is = IS.mean()/IS.std()
x20 = O["x_hedged_K20"].reindex(R.index).fillna(0)
def line(name, r):
    a, i, o = st(r), st(r[:"2023-12-31"]), st(r["2024":])
    return f"{name:34s} all {a[0]:5.1f} / Sh {a[1]:.2f} / xs {a[2]:.2f} / dd {a[3]:6.1f} | IS Sh {i[1]:.2f} | OOS 2024+ Sh {o[1]:.2f} dd {o[3]:5.1f}"
for n in (5, 8, 12, 20):
    top = sh_is.nlargest(n).index; r = R[top].mean(1)
    print(f"--- top {n} wheels by IS Sharpe")
    print(line("basket alone", r))
    for k in (1.0, 1.5, 2.0, 3.0):
        print(line(f"+ {k}x cluster book (hedged K20)", r + k * x20))
