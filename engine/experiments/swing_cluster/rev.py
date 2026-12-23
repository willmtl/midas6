"""Cross-sectional short-term reversal, hedged: each day buy the N worst 5-day losers among ~410 index names at the next open,
hold H days (H overlapping tranches), short SPY equal notional, idle/collateral cash at T-bills. Cost bps per side on stock + hedge."""
import pandas as pd, numpy as np
D = pd.read_pickle("opt.pkl"); days, tb = D["days"], pd.Series(D["tb"], index=D["days"])
px1 = pd.read_pickle("clus_px.pkl")
SP = [t for t in open("spx_list.txt").read().split() if t in px1.columns.get_level_values(0)]
O = pd.DataFrame({t: px1[t].Open for t in SP}).reindex(days); C = pd.DataFrame({t: px1[t].Close for t in SP}).reindex(days)
spyO, spyC = px1["SPY"].Open.reindex(days), px1["SPY"].Close.reindex(days)
r5 = C / C.shift(5) - 1
dv = (C * pd.DataFrame({t: px1[t].Volume for t in SP}).reindex(days)).rolling(20).mean()
def run(N=20, H=5, look=r5, cost=10, hedge=1.0, gross=1.0, filt=None):
    # daily return of one tranche entered at open of t+1 using signal at close t, held to close t+H: approximate tranche daily P&L with close-to-close after entry day
    sig = look.where(dv > 5e6)
    if filt is not None: sig = sig.where(filt)
    rank = sig.rank(axis=1, method="first")
    pick = (rank <= N) & sig.notna()
    w = pick.div(pick.sum(1).replace(0, np.nan), axis=0).fillna(0).shift(1)          # chosen at t close, held from t+1 open
    # stock returns: entry day open->close, later days close->close
    rc = C.pct_change(fill_method=None); ro = C / O - 1
    port = 0
    for lag in range(H):
        wl = w.shift(lag).fillna(0)
        rr = ro if lag == 0 else rc
        port = port + (wl * rr.fillna(0)).sum(1) / H
    spy_r = (spyC / spyO - 1) * 0  # hedge applied on all held weight at close-to-close (approx)
    held = sum(w.shift(l).fillna(0).sum(1) for l in range(H)) / H
    hed = hedge * held * spyC.pct_change().fillna(0)
    turnover = (w.sum(1) / H) * 2 * (1 + hedge)          # each tranche bought and sold once, hedge too
    r = gross * (port - hed - turnover * cost / 1e4) + tb    # T-bill on all cash (long funded by cash, short proceeds as collateral)
    return r[r.index >= "2008-03-01"]
def st(r, a=None, b=None):
    r = r[a:b] if a or b else r; x = r - tb.reindex(r.index); e = (1 + r).cumprod()
    return f"cagr {100*(e.iloc[-1]**(252/len(e))-1):6.2f} sharpe {r.mean()/r.std()*np.sqrt(252):5.2f} xs {x.mean()/x.std()*np.sqrt(252):5.2f} dd {100*(e/e.cummax()-1).min():6.1f}"
if __name__ == "__main__":
    for N, H, cost in ((20, 5, 0), (20, 5, 10), (10, 5, 10), (40, 5, 10), (20, 3, 10), (20, 10, 10)):
        r = run(N, H, cost=cost)
        print(f"N{N} H{H} cost{cost:2d}bp  all {st(r)} | 2008-14 xs {st(r, None, '2014-12-31').split('xs')[1][:6]} 2015-20 {st(r, '2015-01-01', '2020-12-31').split('xs')[1][:6]} 2021+ {st(r, '2021-01-01').split('xs')[1][:6]}", flush=True)
