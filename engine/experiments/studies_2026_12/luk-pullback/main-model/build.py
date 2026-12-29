"""Rebuild the main model's daily inputs without the Windows cache. usage: build.py <midas6 checkout> <panel.npz> <px dir> <out.pkl>
real 4% trades = engine/reports/swing_borrow_split_rows.csv (written from the model's own swing_entry.csv); paths from Yahoo closes."""
import sys, os, glob, pickle, numpy as np, pandas as pd
MI, PAN, PX, OUT = sys.argv[1:5]; H = os.path.dirname(os.path.abspath(__file__))
Z = np.load(PAN, allow_pickle=True); D = pd.DatetimeIndex(Z["days"]); mem = pd.DataFrame(Z["mem"], D, Z["T"])
ex = pd.read_parquet(H + "/extra.parquet"); ex["date"] = pd.to_datetime(ex.date); ex["adjclose"] = ex.close
R = pd.concat([pd.read_parquet(f) for f in glob.glob(PX + "/*.parquet")]); R["date"] = pd.to_datetime(R.date)
R = pd.concat([R[~R.ticker.isin(ex.ticker)], ex]).drop_duplicates(["date", "ticker"]); R = R[(R.date >= "2016-01-01") & (R.date < "2026-12-28")]
W = {k: R.pivot(index="date", columns="ticker", values=k) for k in ("open", "high", "low", "close", "volume")}
C, V = W["close"], W["volume"]; days = C.index[C["SPY"].notna()]; W = {k: v.reindex(days) for k, v in W.items()}; C, V = W["close"], W["volume"]
vr = V / V.rolling(50, min_periods=20).mean().shift(); m12 = C.shift(21) / C.shift(252) - 1
# top 100 a year by the prior year's mean dollar volume: S&P 500 members plus the non-members the model really traded
S = pd.read_csv(MI + "/engine/reports/swing_borrow_split_rows.csv", parse_dates=["d_in", "d_out"]); S = S[S.rule.str.contains("4%")]
MAP = {"FI": "FISV_old", "FB": "FB_old", "BRK.B": "BRK-B"}; tk = lambda t: MAP.get(t, t)
dv = (C * V); extra = set(S.t.map(tk)) - set(mem.columns); TOP = {}
for y in range(2019, 2027):
    m = dv[dv.index.year == y - 1].mean(); mm = mem[mem.index.year == y].iloc[0]; ok = [t for t in m.index if (t in mm.index and mm[t]) or t in extra]
    TOP[y] = list(m[ok].drop(["GOOG", "FOX", "NWS"], errors="ignore").nlargest(100).index)
def pct(t, d):
    y = d.year; x = m12.loc[d, [a for a in TOP[y]]].dropna(); v = m12.at[d, t] if t in m12 else np.nan
    return np.nan if not np.isfinite(v) else ((x < v).sum() + .5 * (x == v).sum()) / len(x)
key = lambda g: g.t + g.rule + g["dd"].round(6).astype(str)
P = S[(S.entry == "pullback10")].copy(); K = S[S.entry == "k0"].copy(); K["sig"] = [days[days.searchsorted(d) - 1] for d in K.d_in]
P["sig"] = key(P).map(dict(zip(key(K), K.sig))); print("4% trades", len(P), "2020+", (P.d_in >= "2020").sum(), "no signal day found:", P.sig.isna().sum())
def feats(P):
    pa, st, vo, src = [], [], [], []
    for x in P.itertuples():
        t = tk(x.t); i, j = days.searchsorted(x.d_in), days.searchsorted(x.d_out); n = j - i + 1; p = None
        if t in C and np.isfinite(W["open"][t].iloc[i]) and C[t].iloc[i:j + 1].notna().all():
            p = (C[t].iloc[i:j + 1] / W["open"][t].iloc[i]).values
            if p[-1] < x.r - .06 or (x.r < .199 and abs(p[-1] - 1 - x.r) > .03): src.append("path mismatch %s %s %.3f vs %.3f" % (x.t, x.d_in.date(), p[-1] - 1, x.r)); p = None if abs(p[-1] - 1 - x.r) > .1 else p
        if p is None: p = np.exp(np.linspace(0, np.log1p(x.r), n + 1))[1:]; src.append("straight line " + x.t + " " + str(x.d_in.date()))
        pa.append(p); ok = pd.notna(x.sig) and t in C
        st.append(pct(t, x.sig) if ok else np.nan); vo.append(vr.at[x.sig, t] if ok else np.nan)
    P["p"], P["rs12"], P["vr"] = pa, st, vo; print("\n".join(src)); return P.reset_index(drop=True)
P = feats(P[P.d_in >= "2020"].copy()); P["t3"] = False
# 3%-day trades: backend/swing_dump3.py's rule on the rebuilt universe
src = open(MI + "/backend/swing_scanner.py").read(); ns = dict(np=np, pd=pd, os=os); a = src.index("up = lambda")
exec(src[a:src.index("def atm_iv")] + src[src.index("def scan("):src.index("if __name__")], ns); Q = C["QQQ"]; q20 = Q.rolling(20).mean(); rows = []
for t in sorted(set(sum(TOP.values(), []))):
    b = pd.DataFrame({k[0]: W[k][t] for k in W}).dropna(); b = b[b.index >= "2017-06-01"]
    if len(b) < 320: continue
    o, h, l, c, v = (b[k].values for k in "ohlcv")
    for d, _, k, dd, rr, ret in ns["scan"](t, b.c, len(b), day=.03):
        d = pd.Timestamp(d); s = b.index.get_loc(d)
        if "% day" not in k or ret >= .04 or d.year < 2020 or t not in TOP[d.year] or s < 252 or s + 32 > len(b): continue
        if not (v[s] >= 1.3 * v[s - 50:s].mean() and c[s] > h[s - 1] and Q[d] < q20[d]): continue
        i = next((j for j in range(s + 1, s + 11) if c[j] <= .97 * c[s]), None)
        if i is None or i + 22 >= len(b): continue
        e = o[i + 1]; hit = np.flatnonzero(h[i + 1:i + 22] >= 1.2 * e); n = hit[0] + 1 if hit.size else 21
        rows.append(dict(t=t, rule=k, dd=dd, sig=d, d_in=b.index[i + 1], d_out=b.index[i + n], r=max(.2, o[i + 1 + hit[0]] / e - 1) if hit.size else c[i + 21] / e - 1, p=c[i + 1:i + n + 1] / e, rs12=pct(t, d), vr=v[s] / v[s - 50:s].mean(), t3=True))
T3 = pd.DataFrame(rows); print("3%-day trades (model has 9):", len(T3)); print(T3[["t", "sig", "d_in", "r", "rs12", "vr"]].to_string())
fr = lambda s: (lambda x: pd.to_numeric(x.iloc[:, 1], errors="coerce").set_axis(pd.to_datetime(x.iloc[:, 0])).dropna())(pd.read_csv(f"{H}/{s}.csv"))
pickle.dump(dict(P=P, T3=T3, days=days, q=C["QQQ"], spy=C["SPY"], spyo=W["open"]["SPY"], btc=ex[ex.ticker == "BTC-USD"].set_index("date").close, bill=fr("DTB3"), vix=fr("VIXCLS"), vix3m=fr("VXVCLS")), open(OUT, "wb"))
print(P[["rs12", "vr"]].isna().sum().to_dict(), "strong", (P.rs12 >= .5).mean().round(2), "volume", (P.vr >= 1.3).mean().round(2))
