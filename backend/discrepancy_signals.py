"""Early detection of divergences: stock vs QQQ, stock vs SPY, QQQ vs SPY (user question 2026-12-22: META up for weeks
while QQQ fell). Four detectors, all known at the close d:
  1. cap-weight vs equal-weight gap: 20d log return QQQ - QQEW (SPY - RSP), z-score vs the past 252 sessions.
  2. correlation break: 20d corr(stock, bench) minus its 252-session median (index level: corr(QQQ, SPY), and the
     member average of each name's break).
  3. residual drift: 10-session sum of beta-adjusted residuals (beta = 252d, lagged one day) over 60d residual vol*sqrt(10).
  4. implied correlation: CBOE COR1M / COR3M low (expanding 20% quantile, prior session: settles after the close), alone and
     with breadth200 falling (5d change < 0), and CBOE DSPX high (2014+). Baselines: 4b trailing realized member dispersion
     high, DSPX high with realized not high (does DSPX add anything); 4c VXN/VIX high (for QQQ vs SPY).
  5. earnings calendar (Yahoo dates, reaction session = next one if after 12:00 ET): report in the next 10 sessions (per name),
     > 25% of members reporting, >= 3 of the PIT top-10 reporting. Yahoo dates are actual dates; scheduled ~4 weeks ahead.
Universe: point-in-time top-100 (swing_scanner.pit_top, DB candles, delisted names included); QQEW/RSP from Yahoo.
Targets over the next 10 sessions: residual (signed = does the divergence continue; |.| = does one open), the opposite-sign
event (stock and bench move opposite ways, |gap| > 5%), member dispersion of (stock - bench), QQQ - SPY spread.
Stats: on-minus-off by OLS with HAC (maxlags 10) errors; panel signals are averaged per date first. Pass = same sign and
|t| > 2 in both halves (2017..2021 | 2022+) and BH q < 0.10. Episode test: a divergence episode starts when the 20-session
residual z first crosses 3 (no episode in the prior 20 sessions); lead = sessions from the first alarm in the prior 20 to
the start, plus how much residual was still ahead after the alarm. Caveat: the 10d residual sits inside the 20d one, so its
pre-flag share is near-circular; precision and the signed "continues" rows are the honest measures. Live readout from Yahoo.
  cd backend && deck-stack exec backend -- env PYTHONPATH=/app python discrepancy_signals.py"""
import os
import numpy as np
import pandas as pd
import yfinance as yf
from statistics import NormalDist
from swing_scanner import pit_top

top = pit_top(100)                                  # sets up Django
from core.models import Candle
names = sorted(set().union(*top.values()))
C = pd.DataFrame(list(Candle.objects.filter(ticker__in=names + ["QQQ", "SPY"], interval="1d", date__gte="2014-01-01")
                      .values_list("ticker", "date", "close")), columns=["t", "d", "c"])
C["d"] = pd.to_datetime(C.d)
px = C.pivot(index="d", columns="t", values="c").astype(float).sort_index()
idx = px.pop("QQQ"), px.pop("SPY")
lr = np.log(px).diff()
members = pd.DataFrame(False, px.index, px.columns)
for y, s in top.items():
    members.loc[members.index.year == y, [t for t in s if t in members.columns]] = True
members &= px.notna() & px.shift(252).notna()
H, Z = 10, lambda s, n=252: (s - s.rolling(n).mean()) / s.rolling(n).std()
fwd = lambda r: r[::-1].rolling(H).sum()[::-1].shift(-1)    # sum of the next H log returns

y = yf.download(["QQEW", "RSP"], start="2014-01-01", auto_adjust=True, progress=False)["Close"]
y.index = y.index.tz_localize(None)
y = y.reindex(px.index)
cb = {s: pd.read_csv(f"https://cdn.cboe.com/api/global/us_indices/daily_prices/{s}_History.csv") for s in ("COR1M", "COR3M", "DSPX", "VXN", "VIX")}
cb = pd.DataFrame({s: d.set_index(pd.to_datetime(d.DATE)).iloc[:, -1] for s, d in cb.items()}).reindex(px.index).ffill().shift(1)
sma200 = px.rolling(200).mean()
breadth200 = 100 * ((px > sma200) & members).sum(1) / (members & sma200.notna()).sum(1)
rdisp = (lr.rolling(H).sum().where(members)).std(axis=1)      # trailing realized dispersion (bench offset cancels)

def earn_days(t):
    """Yahoo earnings dates -> reaction session (after 12:00 ET = next session)."""
    try:
        e = yf.Ticker(t).get_earnings_dates(limit=60)
    except Exception:
        return []
    if e is None:
        return []
    i = e.index.tz_convert("America/New_York")
    return [d.tz_localize(None).normalize() + pd.Timedelta(days=int(d.hour >= 12)) for d in i]
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(8) as ex:
    ed = dict(zip(names, ex.map(earn_days, names)))
E = pd.DataFrame(False, px.index, px.columns)
for t, ds in ed.items():
    pos = [p for p in px.index.searchsorted(ds) if p < len(px.index)]
    if t in E.columns and pos:
        E.iloc[pos, E.columns.get_loc(t)] = True
earn_next = E[::-1].rolling(H).max()[::-1].shift(-1).fillna(0).astype(bool)   # scheduled report in d+1..d+10
top10 = pit_top(10)
mega = pd.DataFrame(False, px.index, px.columns)
for yr, s10 in top10.items():
    mega.loc[mega.index.year == yr, [t for t in s10 if t in mega.columns]] = True
mega_next = (earn_next & mega).sum(axis=1)
earn_cov = (E.where(members).resample("YE").sum() > 0).sum(axis=1) / members.resample("YE").max().sum(axis=1)

def resid(r, rb):
    """Lagged 252d beta, daily residual, 10d drift z, 20d z, forward H residual, 20d corr break."""
    rb2 = pd.DataFrame({c: rb for c in r.columns}) if isinstance(r, pd.DataFrame) else rb
    m = lambda a: a.rolling(252).mean()
    beta = ((m(r * rb2) - m(r) * m(rb2)) / (m(rb2 * rb2) - m(rb2) ** 2)).shift(1)
    e = r - beta * rb2
    sd = e.rolling(60).std()
    c20 = r.rolling(20).corr(rb2)
    return dict(rz=e.rolling(10).sum() / (sd * np.sqrt(10)), rz20=e.rolling(20).sum() / (sd * np.sqrt(20)),
                fe=fwd(r) - beta * fwd(rb2), cbrk=c20 - c20.rolling(252).median(),
                fr=fwd(r), fb=fwd(rb2))

def ols_hac(y, X):
    """OLS coefficients and Newey-West t-stats, lag H (overlapping 10-session targets)."""
    X = np.column_stack([np.ones(len(y))] + ([X] if X is not None else []))
    XtXi = np.linalg.inv(X.T @ X)
    b = XtXi @ X.T @ y
    g = X * (y - X @ b)[:, None]
    S = g.T @ g
    for l in range(1, H + 1):
        G = g[l:].T @ g[:-l]
        S += (1 - l / (H + 1)) * (G + G.T)
    return b, b / np.sqrt(np.diag(XtXi @ S @ XtXi))

def hac_t(yv, on):
    d = pd.DataFrame({"y": yv, "on": on.astype(float)}).dropna()
    if d.on.sum() < 5 or (1 - d.on).sum() < 5:
        return np.nan, np.nan, int(d.on.sum())
    b, t = ols_hac(d.y.values, d.on.values)
    return b[1], t[1], int(d.on.sum())

H1, H2, ALL = slice("2017-01-01", "2021-12-31"), slice("2022-01-01", None), slice("2017-01-01", None)
rows, tails, alarms = [], {}, {}

def test(name, target, on, y_series):
    r = [name, target]
    for h in (H1, H2, ALL):
        r += list(hac_t(y_series[h], on[h]))
    rows.append(r)
    tails[(name, target)] = (y_series[ALL][on[ALL].fillna(False)], y_series[ALL][~on[ALL].fillna(False)])

# ---- pair 3: QQQ vs SPY (index level) ----
rq, rs = np.log(idx[0]).diff(), np.log(idx[1]).diff()
QS = resid(rq, rs)
spread_f = fwd(rq) - fwd(rs)
qs_tg = {"QQQ-SPY next10 resid (signed, up=+)": QS["fe"], "|QQQ-SPY next10 resid|": QS["fe"].abs(),
         "QQQ-SPY next10 opposite sign >2%": ((np.sign(fwd(rq)) != np.sign(fwd(rs))) & (spread_f.abs() > 2 / 100)).astype(float).where(spread_f.notna())}
gapQ = Z(np.log(idx[0]).diff(20) - np.log(y.QQEW).diff(20))
gapS = Z(np.log(idx[1]).diff(20) - np.log(y.RSP).diff(20))
lowq = lambda s: s < s.expanding(250).quantile(0.2)
idx_sig = {"1 QQQ-QQEW gap z>2": gapQ > 2, "1 QQQ-QQEW gap z<-2": gapQ < -2, "1 SPY-RSP gap z>2": gapS > 2,
           "1 SPY-RSP gap z<-2": gapS < -2, "2 corr(QQQ,SPY) break<-0.1": QS["cbrk"] < -0.1,
           "3 QQQ/SPY resid z>2": QS["rz"] > 2, "3 QQQ/SPY resid z<-2": QS["rz"] < -2,
           "4 COR1M low": lowq(cb.COR1M), "4 COR3M low": lowq(cb.COR3M),
           "4 COR3M low & breadth200 falling": lowq(cb.COR3M) & (breadth200.diff(5) < 0),
           "4 DSPX high": cb.DSPX > cb.DSPX.expanding(250).quantile(0.8),
           "4b realized dispersion high": rdisp > rdisp.expanding(250).quantile(0.8),
           "4 DSPX high & realized not high": (cb.DSPX > cb.DSPX.expanding(250).quantile(0.8)) & (rdisp <= rdisp.expanding(250).quantile(0.8)),
           "5 members reporting next10 high": earn_next.where(members).mean(axis=1) > 0.25,
           "4c VXN/VIX high": (cb.VXN / cb.VIX) > (cb.VXN / cb.VIX).expanding(250).quantile(0.8),
           "5 top-10 megacaps reporting next10 >= 3": mega_next >= 3}
for k, s in idx_sig.items():
    for tn, tv in qs_tg.items():
        if k.startswith("3") and "signed" in tn:   # direction: align so + = divergence continues
            test(k, "QQQ-SPY next10 resid continues", s, tv * (1 if ">" in k else -1))
        elif not k.startswith("3") or "signed" not in tn:
            test(k, tn, s, tv)
alarms["QQQ vs SPY"] = (QS, {"3 resid z>2": QS["rz"].abs() > 2, "2 corr break<-0.1": QS["cbrk"] < -0.1})

# ---- pairs 1-2: stock vs QQQ / SPY (panel, plus index-level dispersion targets) ----
for bn, rb in (("QQQ", rq), ("SPY", rs)):
    P = {k: v.where(members) for k, v in resid(lr, rb).items()}
    disp = (P["fr"] - P["fb"]).std(axis=1)                    # member dispersion vs bench, next 10
    opp = ((np.sign(P["fr"]) != np.sign(P["fb"])) & ((P["fr"] - P["fb"]).abs() > 0.05)).where(P["fr"].notna())
    for k in [s for s in idx_sig if not s.startswith("3")] + ["2 member avg corr break<-0.1"]:
        s = (P["cbrk"].mean(axis=1) < -0.1) if k.startswith("2 member") else idx_sig[k]
        test(k, f"next10 dispersion vs {bn}", s, disp * 100)
        test(k, f"share opposite-sign vs {bn}", s, opp.astype(float).mean(axis=1).where(disp.notna()))
    # panel: per-date mean of on-names minus off-names
    pan = {"3 resid z>2 (stock up vs bench)": (P["rz"] > 2, 1), "3 resid z<-2 (stock down vs bench)": (P["rz"] < -2, -1),
           "2 corr break<-0.3": (P["cbrk"] < -0.3, 0), "5 earnings in next 10": (earn_next, 0)}
    for k, (on, sgn) in pan.items():
        on = on & members
        tg = {f"next10 resid continues vs {bn}": P["fe"] * (sgn if sgn else np.sign(P["rz"])),
              f"|next10 resid| vs {bn}": P["fe"].abs(), f"opposite-sign event vs {bn}": opp.astype(float)}
        for tn, tv in tg.items():
            tv = tv.where(members)
            diff = tv.where(on).mean(axis=1) - tv.where(~on).mean(axis=1)
            test(k, tn, diff.notna(), diff.fillna(0) * (100 if "resid" in tn else 1))
            rows[-1][2:] = [x for h in (H1, H2, ALL) for x in (lambda d: (d.mean(), ols_hac(d.values, None)[1][0], len(d)))(diff[h].dropna() * (100 if "resid" in tn else 1))]
            tails[(k, tn)] = ((tv.where(on).stack() * (100 if "resid" in tn else 1))[ALL], (tv.where(~on).stack() * (100 if "resid" in tn else 1))[ALL])
    alarms[f"stock vs {bn}"] = (P, {"3 resid |z|>2": P["rz"].abs() > 2, "2 corr break<-0.3": P["cbrk"] < -0.3, "5 earnings next10": earn_next})

R = pd.DataFrame(rows, columns=["signal", "target", "h1", "t1", "n1", "h2", "t2", "n2", "all", "t", "n"]).dropna(subset=["t"])
R["p"] = [2 * (1 - NormalDist().cdf(abs(x))) for x in R.t]
R = R.sort_values("p")
R["bh"] = (R.p * len(R) / np.arange(1, len(R) + 1))[::-1].cummin()[::-1].clip(upper=1)
R["pass"] = (R.t1.abs() > 2) & (R.t2.abs() > 2) & (np.sign(R.t1) == np.sign(R.t2)) & (R.bh < 0.10)
out = [f"tests {len(R)}, pass {int(R['pass'].sum())}; effect = on minus off (resid / dispersion in % points, events as share)",
       "Panel rows: n = dates with at least one name on; residual targets in % (log x100).",
       R.round(3).to_string(index=False)]

# tails, not means (HARD RULE): quantiles on vs off, and the on mean without its top 5% values
out.append("\nTails for passing signals: q10 / q50 / q90 on | off, mean on, mean on without its top 5%")
for _, r in R[R["pass"]].iterrows():
    a, b = tails[(r.signal, r.target)]
    a, b = a.dropna(), b.dropna()
    out.append(f"{r.signal:38s} {r.target:38s} on {a.quantile(.1):7.2f} {a.median():7.2f} {a.quantile(.9):7.2f} | off "
               f"{b.quantile(.1):7.2f} {b.median():7.2f} {b.quantile(.9):7.2f}  mean {a.mean():6.2f}  trim {a[a < a.quantile(.95)].mean():6.2f}")

# episode lead test: does an alarm fire before a big divergence, and how much is still ahead after it?
out.append("\nEpisodes: 20-session residual |z| first crosses 3 (none in the prior 20). Lead = sessions from the first alarm in the"
           "\nprior 20 sessions; ahead = signed residual (episode direction) from the alarm close to the episode start, % median;"
           "\nprecision = share of alarms followed by an episode within 20 sessions, same direction.")
for pair, (P, al) in alarms.items():
    z20, rz = (P["rz20"], P["rz"]) if isinstance(P["rz20"], pd.DataFrame) else (P["rz20"].to_frame("x"), P["rz"].to_frame("x"))
    z20, rz = z20[ALL], rz[ALL]
    ep = (z20.abs() > 3) & ~(z20.abs() > 3).shift(1).rolling(20, min_periods=1).max().fillna(0).astype(bool)
    for an, a in al.items():
        a = (a.to_frame("x") if isinstance(a, pd.Series) else a)[ALL].reindex(columns=z20.columns).fillna(False).astype(bool)
        leads, ahead = [], []
        for c in z20.columns:
            for d in ep.index[ep[c].values]:
                i = z20.index.get_loc(d)
                w = a[c].iloc[max(0, i - 20):i]
                if w.any():
                    j = int(np.argmax(w.values)) + max(0, i - 20)
                    leads.append(i - j)
                    sgn = np.sign(z20[c].iloc[i])
                    fe = P["fe"] if isinstance(P["fe"], pd.Series) else P["fe"][c]
                    # residual between alarm and start ~ sum of next-10 residual windows: use 10d windows from j stepped
                    ahead.append(sgn * fe[ALL].iloc[j] * 100 if i - j <= 10 else np.nan)
        n_ep = int(ep.values.sum())
        fires = a.values & ~a.shift(1, fill_value=False).values
        hit = 0
        for k, c in enumerate(z20.columns):
            for i in np.flatnonzero(fires[:, k]):
                fut = z20[c].iloc[i + 1:i + 21]
                hit += bool((ep[c].iloc[i + 1:i + 21] & (np.sign(fut) == np.sign(rz[c].iloc[i] if "resid" in an else fut))).any())
        nf = int(fires.sum())
        ah = pd.Series(ahead).dropna()
        out.append(f"{pair:14s} {an:20s} episodes {n_ep:5d}  pre-flagged {len(leads) / max(n_ep, 1):5.1%}  median lead "
                   f"{np.median(leads) if leads else np.nan:4.1f}  residual ahead (next10 from alarm, lead<=10) median {ah.median():5.2f} "
                   f"q25 {ah.quantile(.25):5.2f}  alarms {nf}  precision {hit / max(nf, 1):5.1%}")

out.append("Earnings coverage (share of members with a Yahoo date that year): " + ", ".join(f"{d.year} {v:.0%}" for d, v in earn_cov[ALL].items()))
for pair in ("stock vs QQQ", "stock vs SPY"):
    z20 = alarms[pair][0]["rz20"][ALL]
    ep = (z20.abs() > 3) & ~(z20.abs() > 3).shift(1).rolling(20, min_periods=1).max().fillna(0).astype(bool)
    inwin = E[ALL].rolling(20, min_periods=1).max().astype(bool)              # earnings reaction in the 20 sessions ending at the start
    out.append(f"{pair}: episodes with an earnings reaction inside their 20-session window: {(ep & inwin).values.sum() / ep.values.sum():.0%} "
               f"(base rate of such a window: {inwin.where(members[ALL]).stack().mean():.0%})")

# now: latest close in the DB
last = px.index[-1]
out.append(f"\nNow ({last.date()}): QQQ-QQEW gap z {gapQ.iloc[-1]:.2f}, SPY-RSP gap z {gapS.iloc[-1]:.2f}, QQQ/SPY resid z {QS['rz'].iloc[-1]:.2f}, "
           f"corr(QQQ,SPY) break {QS['cbrk'].iloc[-1]:.2f}, COR3M {cb.COR3M.iloc[-1]:.1f} (pctile {cb.COR3M.rank(pct=True).iloc[-1]:.0%}), "
           f"breadth200 {breadth200.iloc[-1]:.0f} (5d {breadth200.diff(5).iloc[-1]:+.0f})")
for bn, (P, _) in [(k[9:], v) for k, v in alarms.items() if k.startswith("stock")]:
    rzl, cbl = P["rz"].iloc[-1].dropna(), P["cbrk"].iloc[-1].dropna()
    flag = rzl[rzl.abs() > 2].sort_values()
    out.append(f"vs {bn}: resid |z|>2: " + ", ".join(f"{t} {v:+.1f}" for t, v in flag.items()) +
               f"; corr break<-0.3: {', '.join(cbl[cbl < -0.3].index)}; META z {rzl.get('META', np.nan):+.2f} break {cbl.get('META', np.nan):+.2f}")
# now, live: Yahoo closes for the latest top-100 (the DB lags)
cur = sorted(top[max(top)])
L = yf.download(cur + ["QQQ", "SPY"], period="2y", auto_adjust=True, progress=False)["Close"]
L.index = L.index.tz_localize(None)
Lr = np.log(L).diff()
today = L.index[-1]
soon = {t: min([d for d in ed.get(t, []) if today < d <= today + pd.Timedelta(days=14)], default=None) for t in cur}
out.append(f"\nLive ({today.date()}, Yahoo): QQQ/SPY resid z {resid(Lr.QQQ, Lr.SPY)['rz'].iloc[-1]:+.2f}; "
           f"VXN/VIX {(cb.VXN / cb.VIX).iloc[-1]:.2f}; DSPX {cb.DSPX.iloc[-1]:.1f} (pctile {cb.DSPX.rank(pct=True).iloc[-1]:.0%}); "
           f"reporting within 14 days: {', '.join(f'{t} {d.date()}' for t, d in soon.items() if d) or 'none'}")
for bn in ("QQQ", "SPY"):
    P = resid(Lr[cur], Lr[bn])
    rzl, cbl = P["rz"].iloc[-1], P["cbrk"].iloc[-1]
    fl = rzl[(rzl.abs() > 2) | (cbl < -0.3)].sort_values()
    out.append(f"vs {bn}: resid |z|>2 or corr break<-0.3: " + ", ".join(f"{t} z{rzl[t]:+.1f} brk{cbl[t]:+.2f}" for t in fl.index)
               + f"; META z {rzl.get('META', np.nan):+.2f} brk {cbl.get('META', np.nan):+.2f} 20d z {P['rz20'].iloc[-1].get('META', np.nan):+.2f}")
print("\n".join(out))
_tmp = "/app/engine/reports/discrepancy_signals.md.tmp"
open(_tmp, "w").write(__doc__ + "\n```\n" + "\n".join(out) + "\n```\n")
os.replace(_tmp, "/app/engine/reports/discrepancy_signals.md")
