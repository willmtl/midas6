"""Round 4: does the brake hold outside the QQQ sample it was found on?
brake ON = VIX>15 and VIX>1.1x its 20d avg, unless VIX>20 and already 12% below its 10d high ("peaking").
Real prices: Cboe ^PUT (S&P put-write index, 1996+) and QYLD (Nasdaq covered-call ETF, 2013+, total return).
Modelled: index put ladders. Tail = average of the worst 5% of rolling 20-day returns.
p = share of 1000 random-date versions of the same rule doing at least as well.
Usage: python vix_brake_oos.py DATA_DIR"""
import sys, numpy as np, pandas as pd, pathlib
from concurrent.futures import ProcessPoolExecutor
src = (pathlib.Path(__file__).parent / "vix_put_timing.py").read_text().split("pd.set_option")[0]
g = {"__name__": "x"}; exec(compile(src.replace("OUT = sys.argv[1], sys.argv[2]", "OUT = sys.argv[1], ''"), "timing", "exec"), g)
load, ladder = g["load"], g["ladder"]
END = "2026-12-28"
V = load("VIX"); V = V[V.index < END]
def feats(ix):
    m, h = V.rolling(20).mean(), V.rolling(10).max()
    go = ~((V > 1.1 * m) & (V > 15)) | ((V > 20) & (V < .88 * h))
    # stricter restart: once paused, resume only when VIX is back below its 20d average
    st, r = 1., []
    for a, b_, c in zip(go, V < m, m.notna()):
        st = (0. if not a else (1. if b_ or st == 1 else 0.)) if c else np.nan; r.append(1. if np.isnan(st) else st); st = r[-1]
    f = pd.DataFrame({"go": go.astype(float), "strict": r}); f[m.isna()] = np.nan
    return f.reindex(ix).ffill(limit=3)
def met(x, rf):
    t = x + rf; l = np.cumsum(np.log1p(t), -1); d = 100 * (np.exp(l - np.maximum.accumulate(l, -1)) - 1).min(-1)
    r20 = l[..., 20:] - l[..., :-20]; k = int(.05 * r20.shape[-1]); tail = 100 * np.sort(r20, -1)[..., :k].mean(-1)
    return x.mean(-1) / x.std(-1) * 252**.5, d, tail, 100 * (np.exp(l[..., -1] * 252 / t.shape[-1]) - 1)
def report(name, w, fn, rf, seed=0):
    rng = np.random.default_rng(seed); a, c, m = [met(z, rf) for z in (fn(w), fn(np.ones_like(w)), fn(np.full_like(w, w.mean())))]
    P = []
    for _ in range(10):
        W = np.stack([np.roll(w, o) for o in rng.integers(len(w)//50, len(w) - len(w)//50, 100)]); P.append(met(fn(W), rf))
    P = [np.concatenate([p[i] for p in P]) for i in range(4)]; pv = [(1 + (P[i] >= a[i]).sum()) / 1001 for i in range(3)]
    return dict(test=name, expo=w.mean(), cagr=a[3], always=c[3], matched=m[3], dd=a[1], always_dd=c[1], matched_dd=m[1],
                tail=a[2], matched_tail=m[2], sharpe=a[0], always_sh=c[0], p_dd=pv[1], p_tail=pv[2], p_sh=pv[0])
def model(name, px, iv, mult, lo, hi, rule="go"):
    q = load(px); d = pd.DataFrame({"q": q}); d["VXN"] = load(iv).reindex(d.index).ffill(limit=3) * mult; d["IRX"] = load("IRX").reindex(d.index).ffill()
    d["s"] = feats(d.index)[rule]; d = d.dropna(); d = d[(d.index >= lo) & (d.index < min(hi, END))]
    ent, M = ladder(d); return report(name, d.s.values[ent], lambda w: w @ M / 4, d.IRX.values / 25200)
def daily(name, src_, lo, hi, rule="go", cost=.001, monthly=False, trend=False):
    if src_ == "QQQladder":
        q = load("QQQ"); d = pd.DataFrame({"q": q}); d["VXN"] = load("VXN").reindex(d.index).ffill(limit=3); d["IRX"] = load("IRX").reindex(d.index).ffill()
        d = d.dropna(); d = d[d.index < END]; r = pd.Series(ladder(d)[1].sum(0) / 4, d.index); rf = d.IRX / 25200
    else:
        p = load(src_, src_ == "QYLD"); p = p[p.index < END]; rf = load("IRX").reindex(p.index).ffill() / 25200; r = p.pct_change() - rf
    w = feats(r.index)[rule]
    if trend: q = load("QQQ").reindex(r.index); w = w * (q > q.rolling(200).mean())
    z = pd.DataFrame({"r": r, "w": w, "rf": rf}).dropna(); z = z[(z.index >= lo) & (z.index < hi)]
    r, rf, w = z.r.values, z.rf.values, z.w.values
    if monthly:   # decide only at the monthly roll (3rd Friday, or the session before it)
        ix = z.index; cyc = pd.Series(ix.to_period("M"), ix); tf = {m: m.start_time + pd.offsets.WeekOfMonth(week=2, weekday=4) if m.start_time.weekday() != 4 else m.start_time + pd.Timedelta(days=14) for m in cyc.unique()}
        t3 = pd.DatetimeIndex([tf[m] for m in cyc]); roll = [ix[ix <= t][-1] for t in sorted(set(t3)) if (ix <= t).any() and t <= ix[-1]]
        pos = np.unique(ix.get_indexer(roll)); lab = np.searchsorted(pos, np.arange(len(ix)) - 1, side="right") - 1; keep = lab >= 0
        r, rf, lab = r[keep], rf[keep], lab[keep]; return report(name, w[pos], lambda u: u[..., lab] * r, rf)
    def fn(u):
        l = np.concatenate([u[..., :1], u[..., :-1]], -1); t = np.abs(np.diff(l, axis=-1, prepend=l[..., :1])); return l * r - cost * t
    return report(name, w, fn, rf)
J = [
 (daily, ("REAL ^PUT, decide at monthly roll, 1996-2026", "PUT", "1996", END), dict(monthly=True)),
 (daily, ("REAL ^PUT, monthly roll, 2010+", "PUT", "2010", END), dict(monthly=True)),
 (daily, ("REAL ^PUT, also close early, 1996-2026", "PUT", "1996", END), {}),
 (daily, ("REAL ^PUT, also close early, 2010+", "PUT", "2010", END), {}),
 (daily, ("REAL ^PUT, close early, strict restart", "PUT", "1996", END), dict(rule="strict")),
 (daily, ("REAL QYLD, also close early, 2013+", "QYLD", "2013", END), {}),
 (daily, ("REAL QYLD, monthly roll, 2013+", "QYLD", "2013", END), dict(monthly=True)),
 (model, ("model S&P 1990-2000 (unseen years)", "GSPC", "VIX", 1, "1990", "2001"), {}),
 (model, ("model Nasdaq-100 1990-2000 (unseen)", "NDX", "VIX", 1.35, "1990", "2001"), {}),
 (model, ("model S&P 2001-2026", "GSPC", "VIX", 1, "2001", END), {}),
 (model, ("model Dow 2006-2026", "DJI", "VXD", 1, "2006", END), {}),
 (model, ("model Russell 1990-2026", "RUT", "VIX", 1.25, "1990", END), {}),
 (model, ("model QQQ, strict restart", "QQQ", "VXN", 1, "2001", END, "strict"), {}),
 (daily, ("model QQQ, also close early", "QQQladder", "2001", END), {}),
 (daily, ("model QQQ, close early, 2010+", "QQQladder", "2010", END), {}),
 (daily, ("model QQQ, close early + QQQ>200d avg", "QQQladder", "2002", END), dict(trend=True)),
]
def go(j): return j[0](*j[1], **j[2])
if __name__ == "__main__":
    pd.set_option("display.width", 260, "display.max_columns", 30, "display.max_colwidth", 50)
    with ProcessPoolExecutor(3) as ex: R = pd.DataFrame(list(ex.map(go, J)))
    R.to_csv(pathlib.Path(sys.argv[1]).parent / "brake_oos.csv", index=False); print(R.round(3).to_string())
