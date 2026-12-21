"""Rolling Beta Drift Monitor [Pineify] port (default inputs, daily, vs SPY) on the ST list, 2010+.
Do state entries (BETA UP / BETA DOWN / DECOUPLING) predict the next 21 days? Bought at the next close.
ST is a survivor list picked today, so absolute returns lean optimistic; the excess vs all days is the test."""
import numpy as np, pandas as pd, yfinance as yf
from swing_scanner import ST

REG, DRIFT, COV = 60, 80, 0.85
D_IN, D_OUT, CORR_MIN, R_IN, R_OUT = 2.0, 1.2, 0.35, 1.5, 0.7
H = 21


def zhist(x):
    """Pine prior-window stats: x[1] over DRIFT bars, na counted as missing (sum/count)."""
    p = x.shift()
    n = p.notna().astype(float).rolling(DRIFT).sum()
    ok = n >= np.ceil(DRIFT * COV)
    m = (p.fillna(0).rolling(DRIFT).sum() / n).where(ok)
    v = ((p.fillna(0) ** 2).rolling(DRIFT).sum() / n - m * m).clip(lower=0)
    return m, np.sqrt(v).where(ok)


def monitor(c, b):
    """c, b: asset and benchmark closes on the same index. Returns beta, correlation and state (0 warmup, 1-4)."""
    a, r = np.log(c / c.shift()), np.log(b / b.shift())
    ok = a.notna() & r.notna()
    a0, r0 = a.where(ok, 0), r.where(ok, 0)
    S = lambda x: x.rolling(REG).sum()
    n = S(ok.astype(float))
    ready = n >= np.ceil(REG * COV)
    ma, mb = S(a0) / n, S(r0) / n
    va, vb = (S(a0 * a0) / n - ma * ma).clip(lower=0), (S(r0 * r0) / n - mb * mb).clip(lower=0)
    cv = S(a0 * r0) / n - ma * mb
    reg = ready & (va > 1e-14) & (vb > 1e-14) & ok
    beta = (cv / vb).where(reg)
    corr = (cv / np.sqrt(va * vb)).clip(-1, 1).where(reg)
    res = (1e4 * np.sqrt((va - cv * cv / vb).clip(lower=0))).where(reg)
    bm, bs = zhist(beta)
    rm, rs = zhist(res)
    cm, _ = zhist(corr)
    bz = ((beta - bm) / bs).where(bs > 1e-6)
    rz = ((res - rm) / rs).where(rs > 1e-6)
    model = reg & bz.notna() & rz.notna() & cm.notna()
    flip = model & (corr.abs() >= CORR_MIN) & (cm.abs() >= CORR_MIN) & (np.sign(corr) != np.sign(cm))
    dec = model & (corr.abs() < CORR_MIN) & (rz >= R_IN)
    st, s = [], 0
    for M, z, q, f, d, k in zip(model, bz, rz, flip, dec, corr):
        drift = 2 if z >= D_IN else 3 if z <= -D_IN else 1
        if not M:
            s = 0
        elif s == 4:
            s = drift if abs(k) >= CORR_MIN * 1.15 and q < R_OUT and not f else 4
        elif f or d:
            s = 4
        elif s == 2:
            s = 2 if z >= D_OUT else 3 if z <= -D_IN else 1
        elif s == 3:
            s = 3 if z <= -D_OUT else 2 if z >= D_IN else 1
        else:
            s = drift
        st.append(s)
    return beta, corr, pd.Series(st, index=c.index)


if __name__ == "__main__":
    px = yf.download(ST + ["SPY"], start="2009-01-01", progress=False, auto_adjust=True).Close
    spy = px.SPY
    NAME = {1: "STABLE", 2: "BETA UP", 3: "BETA DOWN", 4: "DECOUPLING"}
    ev, base, hold = [], [], []
    for t in ST:
        c = px[t].dropna()
        if len(c) < 400:
            continue
        beta, corr, st = monitor(c, spy.reindex(c.index))
        f = c.shift(-1 - H) / c.shift(-1) - 1                 # bought at the next close, held H days
        fx = f - (spy.shift(-1 - H) / spy.shift(-1) - 1).reindex(c.index)
        nb = (beta.shift(-1 - H) - beta.shift(-1))             # beta change over the hold
        keep = (c.index.year >= 2010) & f.notna()
        base.append(pd.DataFrame({"r": f, "x": fx, "db": nb}).loc[keep & (st > 0).values])
        new = (st != st.shift()) & (st > 0)
        for d in c.index[new.values & keep]:
            ev.append((NAME[st[d]], t, d, f[d], fx[d], nb[d]))
        nxt = c.pct_change().shift(-1) - spy.pct_change().shift(-1).reindex(c.index)
        hold.append(pd.DataFrame({"s": st.map(NAME), "x": nxt}).loc[keep & (st > 0).values])
    E = pd.DataFrame(ev, columns=["state", "t", "d", "r", "x", "db"])
    B = pd.concat(base)
    agg = dict(n=("r", "size"), mean=("r", "mean"), win=("r", lambda s: (s > 0).mean()), excess=("x", "mean"),
               xwin=("x", lambda s: (s > 0).mean()), dbeta=("db", "mean"))
    T = E.groupby("state").agg(**agg)
    T.loc["all days"] = [len(B), B.r.mean(), (B.r > 0).mean(), B.x.mean(), (B.x > 0).mean(), B.db.mean()]
    print(f"state entries, ST list 2010+, next close + {H}d (excess = vs SPY, dbeta = beta change over the hold)")
    print(T.round(3).to_string())
    print("\nby year half (excess mean):")
    print(E.assign(p=np.where(E.d.dt.year < 2018, "2010-17", "2018+")).pivot_table("x", "state", "p", "mean").round(4).to_string())
    Hd = pd.concat(hold)
    print("\nwhile in state: next-day excess vs SPY, annualized")
    print((Hd.groupby("s").x.agg(["size", "mean"]).assign(ann=lambda d: d["mean"] * 252)).round(4).to_string())
    print("\nnow:", {t: NAME.get(int(s), "WARMUP") for t in ST[:10] for s in [monitor(px[t].dropna(), spy.reindex(px[t].dropna().index))[2].iloc[-1]]})
