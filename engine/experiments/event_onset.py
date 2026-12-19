"""User 2026-12-19: the theme sheet trades the confirmation of an event, not its build-up (20 sessions before a credit / yen /
vol / dollar event the S&P is already 5-8% down). Can a half-size trigger, known at its close, catch the build-up?
Per family: early (half threshold) vs full trigger, S&P odds from the trigger close at 3/10/40 sessions (every early trigger,
also the ones that never became full events), share that turned full within 20 sessions, and a standalone
"cash for h sessions after an early trigger, else long S&P" vs buy-and-hold (cash 0).
  deck-stack exec backend -- env PYTHONPATH=.pylib python -W ignore -m engine.experiments.event_onset"""
import numpy as np
import pandas as pd
import yfinance as yf
from engine import data
from engine.regimes import frame
from engine.themes import H, first, prices, probs

df, ev, p = frame()
yc = lambda t, start: data._cached(f"gpr/{t.strip('^=').replace('-', '_').replace('.', '_')}", lambda: yf.download(
    t, start=start, auto_adjust=True, progress=False)[["Close"]].droplevel(1, axis=1))["Close"].dropna()  # same cache as themes
vix, dxy, jpy = yc("^VIX", "1990-01-01"), yc("DX-Y.NYB", "1985-01-01"), yc("JPY=X", "1996-01-01")
tnx = data._cached("gpr/tnx", lambda: None)["Close"].dropna()
hy = data._cached("gpr/hyg_ief", lambda: None)
hy = (hy.HYG / hy.IEF).dropna()
oil = prices()["oil"].dropna()
vj = vix.reindex(jpy.index, method="ffill")
FAM = {"credit HYG/IEF 20d": (hy.pct_change(20) <= -.05, hy.pct_change(20) <= -.025),
       "yen USDJPY 10d + VIX": ((jpy.pct_change(10) <= -.04) & (vj >= 25), (jpy.pct_change(10) <= -.02) & (vj >= 20)),
       "VIX 1d jump": (vix.pct_change() >= .5, vix.pct_change() >= .25),
       "dollar DXY 20d": (dxy.pct_change(20) >= .04, dxy.pct_change(20) >= .02),
       "yield 10y 20d": (tnx.diff(20) >= .5, tnx.diff(20) >= .25),
       "oil 20d": (oil.pct_change(20) >= .25, oil.pct_change(20) >= .125),
       "GPR news z": (df.gpr_z > 2.5, df.gpr_z > 1.5)}
COLS = ["n", "indep n", "P up %", "median end %", "P dip 5% %", "-5% first %"]
ret = p.pct_change().fillna(0)
sr = lambda s: s.mean() / s.std() * 252 ** .5
pd.set_option("display.width", 250)
base = probs(p.to_frame("S&P 500")).set_index("h")[COLS].round(1)
print("## S&P base (all days)\n", base.to_string())
for lab, (full, early) in FAM.items():
    fd, ed = first(full.shift(1)), first(early.shift(1))  # event day = session after the trigger close
    t = pd.concat({"early": probs(p.to_frame("S&P 500"), ed).set_index("h")[COLS],
                   "full": probs(p.to_frame("S&P 500"), fd).set_index("h")[COLS]}).round(1)
    hit = np.mean([((fd > d) & (fd <= d + pd.Timedelta(days=30))).any() for d in ed]) * 100
    lead = [(fd[fd >= d][0] - d).days for d in ed if ((fd >= d) & (fd <= d + pd.Timedelta(days=30))).any()]
    st = []
    for h in (10, 40):
        pos = p.index.searchsorted(ed) - 1
        off = pd.Series(0.0, p.index)
        for i in pos[pos >= 0]:
            off.iloc[i + 1:i + 1 + h] = 1
        s = ret * (1 - off)
        st.append(f"cash {h}d after early: Sharpe {sr(s['1995':]):.2f} (2009+ {sr(s['2009':]):.2f}), time in cash {off['1995':].mean() * 100:.0f}%")
    print(f"\n## {lab}: early triggers turned full within 30 days {hit:.0f}% (median lead {np.median(lead) if lead else np.nan:.0f} days); "
          f"B&H Sharpe {sr(ret['1995':]):.2f} (2009+ {sr(ret['2009':]):.2f})\n  " + "\n  ".join(st) + "\n", t.to_string())

# B) hand-dated surprise onsets: first session the news could trade (weekend / overnight news = next session).
# "pre" = close before (pure influence, not tradable), "post" = day-0 close (first tradable entry after the news).
SURPRISE = {"1941-12-08": "Pearl Harbor", "1950-06-26": "Korea invaded", "1955-09-26": "Eisenhower heart attack",
            "1962-10-23": "Cuban missile crisis speech", "1963-11-22": "Kennedy shot", "1990-08-02": "Iraq invades Kuwait",
            "1991-01-17": "Gulf War air war", "1991-08-19": "Soviet coup", "1994-02-04": "Fed surprise hike",
            "1994-12-20": "peso devaluation", "1997-07-02": "baht float", "1998-08-17": "Russia default",
            "2001-09-17": "9/11 (reopen)", "2004-03-11": "Madrid bombing", "2005-07-07": "London bombing",
            "2008-09-15": "Lehman", "2011-03-11": "Tohoku quake", "2011-08-08": "US downgrade", "2014-03-03": "Crimea",
            "2015-08-11": "yuan devaluation", "2020-01-03": "Soleimani", "2020-02-24": "Italy COVID outbreak",
            "2022-02-24": "Russia invades Ukraine", "2023-03-09": "SVB", "2023-10-09": "Hamas attack",
            "2025-01-27": "DeepSeek", "2025-04-03": "Liberation Day tariffs", "2025-06-13": "Israel strikes Iran",
            "2025-06-23": "US strikes Iran"}
g = data._cached("gpr/gspc_1928", lambda: None)["Close"].dropna()
g = g.squeeze() if isinstance(g, pd.DataFrame) else g
gi = g.index.searchsorted(pd.DatetimeIndex(list(SURPRISE)))
rows = {}
for d, i in zip(SURPRISE, gi):
    r = {"day0 %": (g.iloc[i] / g.iloc[i - 1] - 1) * 100, "pre20 %": (g.iloc[i - 1] / g.iloc[i - 21] - 1) * 100}
    r |= {f"post{h} %": (g.iloc[i + h] / g.iloc[i] - 1) * 100 if i + h < len(g) else np.nan for h in (3, 10, 40)}
    rows[f"{d} {SURPRISE[d]}"] = r
t = pd.DataFrame(rows).T
mu = {h: g.pct_change(h).mean() * 100 for h in (3, 10, 20, 40)}
print("\n## B) surprise onsets, S&P since 1928, n", len(t), "\n", t.round(1).to_string())
for c, h in (("pre20 %", 20), ("post3 %", 3), ("post10 %", 10), ("post40 %", 40)):
    x = t[c].dropna() - mu[h]
    print(f"{c}: mean excess {x.mean():+.2f} (t {x.mean() / x.std() * len(x) ** .5:+.1f}), P up {(t[c].dropna() > 0).mean() * 100:.0f}% "
          f"vs all days {(g.pct_change(h) > 0).mean() * 100:.0f}%, 1985+ excess {x['1985':].mean() if False else x[[k[:4] >= '1985' for k in x.index]].mean():+.2f}")
d0 = t["day0 %"]
for lab, m in (("day0 down 1%+", d0 <= -1), ("day0 not down 1%", d0 > -1)):
    print(f"{lab} n {m.sum()}: post10 {t.loc[m, 'post10 %'].mean():+.1f} post40 {t.loc[m, 'post40 %'].mean():+.1f}")
pre = pd.DatetimeIndex([g.index[i] for i in gi])
post = pd.DatetimeIndex([g.index[i + 1] for i in gi if i + 1 < len(g)])
print("\n", pd.concat({"pre (close before)": probs(g.to_frame("S&P 500"), pre).set_index("h")[COLS],
                       "post (day-0 close)": probs(g.to_frame("S&P 500"), post).set_index("h")[COLS],
                       "base 1928+": probs(g.to_frame("S&P 500")).set_index("h")[COLS]}).round(1).to_string())

# C) user: a full event needs follow-on events after the first one. For each full event: where the selloff started (S&P
# 40-session high before it), which early signals fired from there on, in order (the first = the event before the event).
# Then the cascade: does the number of families with an early onset in the last 20 sessions predict escalation?
idx = p["1997":].index  # yen from 1996, credit from 2007
on = {lab: first(e.shift(1)) for lab, (_, e) in FAM.items()}
fu = pd.DatetimeIndex(sorted({d for f, _ in FAM.values() for d in first(f.shift(1)) if d >= idx[0]}))
fu = fu[np.r_[True, np.diff(fu.values) > np.timedelta64(30, "D")]]
rows = []
for d in fu:
    i = p.index.searchsorted(d)
    pk = p.iloc[i - 41:i].idxmax()
    chain = sorted((o, lab) for lab, ds in on.items() for o in ds if pk - pd.Timedelta(days=7) <= o <= d)
    rows.append({"event": d.date(), "full": ",".join(l.split()[0] for l, (f, _) in FAM.items() if d in first(f.shift(1))),
                 "peak": pk.date(), "S&P peak->entry %": (p.iloc[i - 1] / p[pk] - 1) * 100,
                 "first early": chain[0][1].split()[0] if chain else "-",
                 "first lead sessions": i - p.index.searchsorted(chain[0][0]) if chain else np.nan,
                 "chain": " > ".join(f"{l.split()[0]}" for _, l in chain)})
c = pd.DataFrame(rows).set_index("event")
print("\n## C) full events 1997+ (deduped 30d): selloff start and early-signal chain\n", c.round(1).to_string())
print("first early signal counts:", c["first early"].value_counts().to_dict(), "| median lead", c["first lead sessions"].median(),
      "sessions | median chain length", c.chain.str.count(">").add(1).where(c.chain != "").median())
hit = pd.DataFrame({lab: pd.Series(1, ds).reindex(p.index, fill_value=0) for lab, ds in on.items()})
cnt = (hit.rolling(20).max().sum(axis=1)).loc[idx]  # families with an onset in the last 20 sessions
new = hit.loc[idx].sum(axis=1) > 0
for k in (1, 2, 3):
    ds = idx[new & (cnt == k if k < 3 else cnt >= 3)]
    esc = np.mean([((fu > d) & (fu <= d + pd.Timedelta(days=30))).any() for d in ds]) * 100
    print(f"\n## onset day with {k}{'+' if k == 3 else ''} families in 20 sessions: n {len(ds)}, full event within 30 days {esc:.0f}%\n",
          probs(p.to_frame("S&P 500"), ds).set_index("h")[COLS].round(1).to_string())
for k in (2, 3):
    s = ret.loc[idx] * (cnt < k).shift(1, fill_value=False)
    print(f"cash while {k}+ families in 20 sessions: Sharpe {sr(s):.2f} (2009+ {sr(s['2009':]):.2f}) vs B&H {sr(ret.loc[idx]):.2f} "
          f"({sr(ret['2009':]):.2f}), in cash {(cnt >= k).mean() * 100:.0f}%")

# D) risk map, not timing (user 2026-12-19): after an onset with k+ families active, rest a buy 5% under that close for
# 40 sessions (filled at the first close at/under it, fill price = that close). Same order placed on every day = control.
def dip_fills(px, days, depth=.05, wait=40):
    v, out = px.values, []
    for i in px.index.searchsorted(days) - 1:  # the trigger close
        j = next((j for j in range(i + 1, min(i + 1 + wait, len(v))) if v[j] <= (1 - depth) * v[i]), None)
        out.append((px.index[i], j is not None, *[v[j + h] / v[j] - 1 if j is not None and j + h < len(v) else np.nan for h in H]))
    return pd.DataFrame(out, columns=["day", "fill", *[f"r{h}" for h in H]]).set_index("day")
ERA = {"1997-2008": ("1997", "2008"), "2009-19": ("2009", "2019"), "2020+": ("2020", "2030")}
for name, px in (("S&P 500", p), ("Nasdaq", prices()["Nasdaq"].dropna())):
    sets = {"any day": idx[1:], **{f"{k}+ families": idx[new & (cnt >= k)] for k in (1, 2, 3)}}
    rows = {}
    for lab, ds in sets.items():
        f = dip_fills(px, ds)
        for era, (a, b) in {"all": ("1997", "2030"), **ERA}.items():
            g_ = f.loc[a:b]
            x = g_[g_.fill].dropna(subset=["r40"])
            rows[(lab, era)] = {"n": len(g_), "fill %": g_.fill.mean() * 100, **{
                f"{h}d P up / mean %": f"{(x[f'r{h}'] > 0).mean() * 100:.0f} / {x[f'r{h}'].mean() * 100:+.1f}" for h in H}}
    print(f"\n## D) {name}: buy limit 5% under the trigger close, 40 sessions; returns from the fill\n", pd.DataFrame(rows).T.round(1).to_string())

# E) user: during a cascade sell cash-secured puts, else full risk in shares. Puts = Cboe PUT index (monthly ATM S&P put,
# cash in T-bills), shares = SPY total return. Switch on the prior close's family count.
# shortcut: switching into PUT mid-month assumes taking over a running position at index level; no Nasdaq put-write index.
spy = data._cached("gpr/spy_tr", lambda: yf.download("SPY", start="1993-01-01", auto_adjust=True, progress=False)[
    ["Close"]].droplevel(1, axis=1))["Close"].dropna()
put = pd.read_csv(data.ROOT / "cboe" / "PUT.csv", index_col=0, parse_dates=True).iloc[:, 0]
r = pd.DataFrame({"spy": spy.pct_change(), "put": put.pct_change()}).reindex(idx).dropna()["2007":]  # PUT.csv daily from 2007
c_ = cnt.reindex(r.index).shift(1).fillna(0)
st = lambda s: {"CAGR %": ((1 + s).prod() ** (252 / len(s)) - 1) * 100, "Sharpe": sr(s), "max DD %": ((1 + s).cumprod() / (1 + s).cumprod().cummax() - 1).min() * 100}
books = {"SPY": r.spy, "PUT": r.put, "50/50 daily": (r.spy + r.put) / 2,
         **{f"PUT while {k}+ families, else SPY": r.put.where(c_ >= k, r.spy) for k in (1, 2, 3)},
         "cash while 3+ families": r.spy.where(c_ < 3, 0)}
rng = np.random.default_rng(0)
blk = [r.put.where(np.repeat(rng.random(len(r) // 20 + 1) < (c_ >= 3).mean(), 20)[:len(r)], r.spy) for _ in range(200)]
out = {}
for lab, s in books.items():
    for era, (a, b) in {"all": ("2007", "2030"), "2007-08": ("2007", "2008"), "2009-19": ("2009", "2019"), "2020+": ("2020", "2030")}.items():
        out[(lab, era)] = st(s[a:b])
print(f"\n## E) PUT in a cascade, SPY otherwise ({r.index[0].date()}..{r.index[-1].date()}); time in 3+ {(c_ >= 3).mean() * 100:.0f}%\n",
      pd.DataFrame(out).T.round(2).to_string())
print("placebo: random 20-session blocks in PUT, same share as 3+: Sharpe p",
      np.mean([sr(b) >= sr(books["PUT while 3+ families, else SPY"]) for b in blk]).round(3),
      "median", np.median([sr(b) for b in blk]).round(2))

# F) user sells weekly 0.20-delta puts: every 5 sessions sell a 7-day 0.20-delta cash-secured put on all cash (cash
# settled at the 5th close, no share holding), else hold shares that week. Black-Scholes at VIX (SPY) / VXN (QQQ; VIX x
# median ratio before 2001) x m, cash earns ^IRX. shortcut: no skew, no bid/ask beyond m; chains only cover 2020+.
from statistics import NormalDist
z = NormalDist().inv_cdf(.80)
Nc = np.vectorize(NormalDist().cdf)
irx = (yc("^IRX", "1990-01-01") / 100)
vxn = yc("^VXN", "2001-01-01")
qqq = data._cached("gpr/qqq_tr", lambda: yf.download("QQQ", start="1999-03-10", auto_adjust=True, progress=False)[
    ["Close"]].droplevel(1, axis=1))["Close"].dropna()
T = 7 / 365
for name, s, ivs in (("SPY", spy, vix), ("QQQ", qqq, vxn.reindex(qqq.index).fillna(vix.reindex(qqq.index) * (vxn / vix).median()).ffill())):
    s = s[s.index >= idx[0]]
    e = np.arange(0, len(s) - 5, 5)
    S0, S1, d = s.values[e], s.values[e + 5], s.index[e]
    rr = irx.reindex(s.index, method="ffill").fillna(.03).values[e]
    sh = pd.Series(S1 / S0 - 1, d)
    k_ = cnt.reindex(d, method="ffill").fillna(0)  # count known at the entry close
    for m in (1.0, .85):
        v = ivs.reindex(s.index, method="ffill").values[e] / 100 * m
        K = S0 * np.exp(-z * v * T ** .5 + (rr + v * v / 2) * T)
        d1 = (np.log(S0 / K) + (rr + v * v / 2) * T) / (v * T ** .5)
        prem = K * np.exp(-rr * T) * Nc(-(d1 - v * T ** .5)) - S0 * Nc(-d1)
        csp = pd.Series((prem - np.maximum(K - S1, 0)) / K + rr * 7 / 365, d)
        wst = lambda x: {"CAGR %": ((1 + x).prod() ** (52 / len(x)) - 1) * 100, "Sharpe": x.mean() / x.std() * 52 ** .5,
                         "max DD %": ((1 + x).cumprod() / (1 + x).cumprod().cummax() - 1).min() * 100}
        bk = {"shares": sh, "CSP always": csp, "50/50": (sh + csp) / 2,
              **{f"CSP while {k}+ families": csp.where(k_ >= k, sh) for k in (1, 2, 3)}}
        res = {(lab, era): wst(x[a:b]) for lab, x in bk.items()
               for era, (a, b) in {"all": ("1997", "2030"), **ERA}.items()}
        pl = [wst(csp.where(np.random.default_rng(j).random(len(csp)) < (k_ >= 2).mean(), sh))["Sharpe"] for j in range(300)]
        print(f"\n## F) {name} weekly 0.20-delta CSP, IV x{m} ({d[0].date()}..{d[-1].date()}), weeks in 2+ {(k_ >= 2).mean() * 100:.0f}%; "
              f"placebo random weeks (2+ share) Sharpe median {np.median(pl):.2f}, p {np.mean(np.array(pl) >= res[('CSP while 2+ families', 'all')]['Sharpe']):.2f}\n",
              pd.DataFrame(res).T.round(2).to_string())

# G) user: follow the chain into weekly 0.20-delta puts, move to shares at the VIX peak. Weekly state, known at the entry
# close: new cascade (2+ families, was < 2) -> puts; in puts, VIX 20d high >= V and VIX <= 80% of it -> shares; puts also
# end when no family is active. Shares until the next new cascade.
def csp_week(s, ivs, m):
    s = s[s.index >= idx[0]]
    e = np.arange(0, len(s) - 5, 5)
    S0, S1, d = s.values[e], s.values[e + 5], s.index[e]
    rr = irx.reindex(s.index, method="ffill").fillna(.03).values[e]
    v = ivs.reindex(s.index, method="ffill").values[e] / 100 * m
    K = S0 * np.exp(-z * v * T ** .5 + (rr + v * v / 2) * T)
    d1 = (np.log(S0 / K) + (rr + v * v / 2) * T) / (v * T ** .5)
    prem = K * np.exp(-rr * T) * Nc(-(d1 - v * T ** .5)) - S0 * Nc(-d1)
    return pd.Series(S1 / S0 - 1, d), pd.Series((prem - np.maximum(K - S1, 0)) / K + rr * 7 / 365, d)
wst = lambda x: {"CAGR %": ((1 + x).prod() ** (52 / len(x)) - 1) * 100, "Sharpe": x.mean() / x.std() * 52 ** .5,
                 "max DD %": ((1 + x).cumprod() / (1 + x).cumprod().cummax() - 1).min() * 100}
vq = vxn.reindex(qqq.index).fillna(vix.reindex(qqq.index) * (vxn / vix).median()).ffill()
for m in (1.0, .85):
    sh, csp = csp_week(qqq, vq, m)
    k_ = cnt.reindex(sh.index, method="ffill").fillna(0)
    vx = vix.reindex(sh.index, method="ffill")
    vmax = vix.rolling(20).max().reindex(sh.index, method="ffill")
    res, path = {}, {}
    for V in (25, 30):
        mode, st_ = "shares", []
        for t in sh.index:
            if mode == "shares" and k_[t] >= 2 and (not st_ or k_.shift(1)[t] < 2):
                mode = "puts"
            elif mode == "puts" and ((vmax[t] >= V and vx[t] <= .8 * vmax[t]) or k_[t] == 0):
                mode = "shares"
            st_.append(mode)
        st_ = pd.Series(st_, sh.index)
        x = csp.where(st_ == "puts", sh)
        path[V] = st_
        pl = [wst(csp.where(pd.Series(np.roll(st_.values, j), sh.index) == "puts", sh))["Sharpe"] for j in range(26, len(st_) - 26, 13)]
        for era, (a, b) in {"all": ("1997", "2030"), **ERA}.items():
            res[(f"puts->shares at VIX {V} peak", era)] = wst(x[a:b])
        res[(f"puts->shares at VIX {V} peak", "weeks in puts %")] = {"CAGR %": (st_ == "puts").mean() * 100}
        res[(f"puts->shares at VIX {V} peak", "placebo shifted p")] = {"Sharpe": np.mean(np.array(pl) >= wst(x)["Sharpe"])}
    for lab, x in (("shares", sh), ("puts always", csp)):
        for era, (a, b) in {"all": ("1997", "2030"), **ERA}.items():
            res[(lab, era)] = wst(x[a:b])
    print(f"\n## G) QQQ, IV x{m}\n", pd.DataFrame(res).T.round(2).to_string())
    if m == 1.0:
        p26 = pd.DataFrame({"mode V25": path[25], "families": k_, "VIX": vx.round(1), "VIX 20d high": vmax.round(1),
                            "QQQ wk %": (sh * 100).round(1), "puts wk %": (csp * 100).round(1)})["2026-08":]
        print("\n2026 path\n", p26.to_string())
        x = csp.where(path[25] == "puts", sh)["2026-08":]
        print(f"2026-08..now: rule {((1 + x).prod() - 1) * 100:.1f}%, shares {((1 + sh['2026-08':]).prod() - 1) * 100:.1f}%, "
              f"puts always {((1 + csp['2026-08':]).prod() - 1) * 100:.1f}%")

# H) same as G on real QQQ puts (EOD chains 2020+): each Friday sell the put closest to 0.20 delta (IV from its own mid)
# on the expiry 5-9 days out, at the bid; held to expiry, settled at the expiry close. Spot from raw closes.
raw = data.bars("QQQ", start="2019-12-01")["close"]
raw.index = pd.to_datetime(raw.index).tz_localize(None).normalize()
raw = raw[~raw.index.duplicated(keep="last")]
ch = pd.concat([pd.read_parquet(f) for f in data.Path("engine/.cache/chain_eod/QQQ").glob("20*.parquet")]).drop_duplicates(
    ["date", "expiration", "strike", "right"], keep="last")  # cached files only; a live fetch needs ThetaData
ch = ch[(ch.right == "P") & (ch.bid > 0)]
ch["date"], ch["expiration"] = ch.date.astype("datetime64[ns]"), ch.expiration.astype("datetime64[ns]")
fri = raw.groupby(raw.index.to_period("W")).tail(1).index
fri = fri[fri <= raw.index[-1] - pd.Timedelta(days=9)]
def bs_put(S, K, t, r, v):
    d1 = (np.log(S / K) + (r + v * v / 2) * t) / (v * t ** .5)
    return K * np.exp(-r * t) * Nc(-(d1 - v * t ** .5)) - S * Nc(-d1), -Nc(-d1)
rows = []
for d in fri:
    c = ch[ch.date == d]
    dte = (c.expiration - d).dt.days
    c = c[(dte >= 5) & (dte <= 9)]
    if c.empty or c.expiration.min() not in raw.index:
        continue
    c = c[c.expiration == c.expiration.min()]
    S, t = raw[d], (c.expiration.iloc[0] - d).days / 365
    r = irx.reindex([d], method="ffill").fillna(.03).iloc[0] if hasattr(irx, "reindex") else .03
    mid = ((c.bid + c.ask) / 2).values; K = c.strike.values
    lo, hi = np.full(len(K), .01), np.full(len(K), 3.)
    for _ in range(50):  # bisection for IV
        v = (lo + hi) / 2; above = bs_put(S, K, t, r, v)[0] > mid
        hi, lo = np.where(above, v, hi), np.where(above, lo, v)
    j = np.argmin(np.abs(np.abs(bs_put(S, K, t, r, (lo + hi) / 2)[1]) - .20))
    ST = raw[c.expiration.iloc[0]]
    rows.append({"date": d, "K": K[j], "iv": (lo[j] + hi[j]) / 2,
                 "puts": (c.bid.values[j] - max(K[j] - ST, 0)) / K[j] + r * t,
                 "shares": qqq.asof(c.expiration.iloc[0]) / qqq.asof(d) - 1})
w = pd.DataFrame(rows).set_index("date")
sh, csp = w.shares, w.puts
vxw = vq.reindex(w.index, method="ffill") / 100
print(f"\n## H) real QQQ puts, {len(w)} weeks {w.index[0]:%Y-%m-%d}..{w.index[-1]:%Y-%m-%d}; chain IV / VXN median {(w.iv / vxw).median():.2f}")
k_ = cnt.reindex(w.index, method="ffill").fillna(0)
vx = vix.reindex(w.index, method="ffill"); vmax = vix.rolling(20).max().reindex(w.index, method="ffill")
res = {}
for V in (25, 30):
    mode, st_ = "shares", []
    for i, t in enumerate(w.index):
        if mode == "shares" and k_[t] >= 2 and (i == 0 or k_.iloc[i - 1] < 2):
            mode = "puts"
        elif mode == "puts" and ((vmax[t] >= V and vx[t] <= .8 * vmax[t]) or k_[t] == 0):
            mode = "shares"
        st_.append(mode)
    st_ = pd.Series(st_, w.index); x = csp.where(st_ == "puts", sh)
    pl = [wst(csp.where(pd.Series(np.roll(st_.values, j), w.index) == "puts", sh))["Sharpe"] for j in range(8, len(st_) - 8, 4)]
    for era, (a, b) in {"2020+": ("2020", "2030"), "2020-22": ("2020", "2022"), "2023+": ("2023", "2030")}.items():
        res[(f"rule VIX {V}", era)] = wst(x[a:b])
    res[(f"rule VIX {V}", "weeks in puts %")] = {"CAGR %": (st_ == "puts").mean() * 100}
    res[(f"rule VIX {V}", "placebo shifted p")] = {"Sharpe": np.mean(np.array(pl) >= wst(x)["Sharpe"])}
    if V == 25:
        p25 = st_
for lab, x in (("shares", sh), ("puts always", csp), ("50/50", (sh + csp) / 2)):
    for era, (a, b) in {"2020+": ("2020", "2030"), "2020-22": ("2020", "2022"), "2023+": ("2023", "2030")}.items():
        res[(lab, era)] = wst(x[a:b])
print(pd.DataFrame(res).T.round(2).to_string())
x = csp.where(p25 == "puts", sh)["2026-08":]
print(f"2026-08..: rule V25 {((1 + x).prod() - 1) * 100:.1f}%, shares {((1 + sh['2026-08':]).prod() - 1) * 100:.1f}%, "
      f"puts always {((1 + csp['2026-08':]).prod() - 1) * 100:.1f}%")
print(pd.DataFrame({"mode": p25, "fam": k_, "VIX": vx.round(1), "K": w.K, "QQQ %": (sh * 100).round(1),
                    "put %": (csp * 100).round(2)})["2026-08":].to_string())
# puts on margin: L x notional, the extra (L-1) borrowed at the T-bill rate (live cap ~ cash + 1 put)
rfw = irx.reindex(w.index, method="ffill").fillna(.03) * 7 / 365
print("\nputs levered vs shares, 2020+\n", pd.DataFrame({f"puts x{L}": wst(L * csp - (L - 1) * rfw) for L in (1, 1.5, 2, 2.5, 3)}
      | {"shares": wst(sh)}).T.round(2).to_string())
