# stack alone: size by prior-day VIX level (calm markets earn least); idle cash BIL, leverage borrowed at BIL
import numpy as np, pandas as pd
from stack_guard import r, X, bil, row

# r[t] is earned close t-1 -> close t, so w[t] is set at the t-1 MOC; VIX's t-1 close prints ~16:15
# (after the MOC) -> the last value known at decision time is the t-2 close
v = X["^VIX"].shift(2)


def size(w, cost=.002):
    w = w.fillna(1.0)
    return w * r - (w - 1) * bil - w.diff().abs().fillna(0) * cost


if __name__ == "__main__":
    print("stack return by prior VIX bucket, Sharpe per period [to 2023 | 2024+]:")
    for lo, hi in ((0, 14), (14, 16), (16, 18), (18, 20), (20, 25), (25, 30), (30, 99)):
        m = (v >= lo) & (v < hi)
        a, b = r[m][:"2023"], r[m]["2024":]
        print(f"  VIX {lo}-{hi}: days {len(a)}|{len(b)}  mean bp {a.mean() * 1e4:+.0f}|{b.mean() * 1e4:+.0f}  Sharpe {a.mean() / a.std() * 252 ** .5:.2f}|{b.mean() / b.std() * 252 ** .5:.2f}")
    print("[all 2020-03+ | to 2023 | 2024+ | 2021+] CAGR% DD% Sharpe")
    row("stack", r)
    for lo in (14, 15, 16, 17):
        for wl in (.5, .25, 0):
            row(f"VIX<{lo} -> {wl}", size(pd.Series(np.where(v < lo, wl, 1.0), r.index)))
    for lo in (15, 16):
        for wl in (.5, 0):
            for hi, wh in ((30, 1.5), (35, 1.5), (99, 1.5), (99, 2.0)):
                w = pd.Series(np.where(v < lo, wl, np.where(v < hi, wh, 1.0)), r.index)
                row(f"VIX<{lo}->{wl}, {lo}-{hi}->{wh}", size(w))
    # continuous: w = VIX / median VIX, clipped
    for cap in (1.5, 2.0):
        row(f"w = VIX/20 clip 0-{cap}", size((v / 20).clip(0, cap)))
