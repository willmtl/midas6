"""Is crash + RSI(14) tradable, and which gates help? Signal: RSI(14) first < 30 while the stock is <= -40% off its 252d
high. Per trade: features known at the signal close, 42d best high / targets before a -20% low / 42d return.
Gates kept only if they help in both 1999-2012 and 2013-2026. Then a portfolio: 10 slots of 10%, hold 42d, signals
taken in date order while a slot is free, idle cash 0%; vs buying SPY. Same 68 survivors (flatters crash buys), no costs.
Run: deck-stack exec backend -- python dd_trade.py
"""
import numpy as np
import pandas as pd
import yfinance as yf

from exits import cols, exits

ST = ("AAPL MSFT NVDA GOOGL META V MA CSCO ORCL INTC IBM ADBE CRM AMD QCOM TXN AVGO AMZN TSLA HD MCD NKE SBUX LOW TGT F GM "
      "NFLX DIS CMCSA BRK-B JPM GS MS BAC C WFC AXP UNH JNJ MRK ABBV PFE LLY BMY AMGN GILD TMO ABT MDT CVS XOM CVX PG KO "
      "PEP COST WMT BA CAT GE MMM HON LMT RTX UPS T VZ").split()
H, SLOTS = 42, 10
px = yf.download(ST + ["QQQ", "SPY", "^VIX"], start="1996-01-01", auto_adjust=True, progress=False, group_by="ticker")
cal = px["SPY"].Close.dropna().index
q = px["QQQ"].Close.reindex(cal)
qdd, q200 = (q / q.rolling(252, min_periods=1).max() - 1).values, (q > q.rolling(200).mean()).values
vx = px["^VIX"].Close.reindex(cal)
vix, vix_fade = vx.values, (vx / vx.rolling(10).max()).values  # < 1: VIX already off its 10d peak
CL = pd.DataFrame({t: px[t].Close.reindex(cal) for t in ST})
breadth = (CL > CL.rolling(50).mean()).sum(1).values / CL.notna().sum(1).clip(lower=1).values * 100  # % of the 68 above 50d


def rsi14(C):
    dc = C.diff()
    return (100 - 100 / (1 + dc.clip(lower=0).ewm(alpha=1 / 14).mean() / (-dc.clip(upper=0)).ewm(alpha=1 / 14).mean())).values


rows, R = [], {}
for t in ST:
    d = px[t].reindex(cal)
    C = d.Close
    o, h, l, c, v = d.Open.values, d.High.values, d.Low.values, C.values, d.Volume.values
    rs = rsi14(C)
    R[t] = (o, h, l, c, rs, C.rolling(20).mean().values)
    hi = C.rolling(252, min_periods=1).max()
    dd = c / hi.values - 1
    dc = C.diff()
    tr = pd.concat([d.High - d.Low, (d.High - C.shift()).abs(), (d.Low - C.shift()).abs()], axis=1).max(1)
    pdm = (d.High.diff()).where((d.High.diff() > -d.Low.diff()) & (d.High.diff() > 0), 0)
    mdm = (-d.Low.diff()).where((-d.Low.diff() > d.High.diff()) & (-d.Low.diff() > 0), 0)
    atr = tr.ewm(alpha=1 / 14).mean()
    pdi, mdi = 100 * pdm.ewm(alpha=1 / 14).mean() / atr, 100 * mdm.ewm(alpha=1 / 14).mean() / atr
    adx = (100 * (pdi - mdi).abs() / (pdi + mdi)).ewm(alpha=1 / 14).mean().values
    mh = (C.ewm(span=12).mean() - C.ewm(span=26).mean()) - (C.ewm(span=12).mean() - C.ewm(span=26).mean()).ewm(span=9).mean()
    mh = mh.values
    ret = C.pct_change()
    sor = (ret.rolling(63).mean() / np.sqrt((ret.clip(upper=0) ** 2).rolling(63).mean()) * 252 ** .5).values
    bb = ((C - C.rolling(20).mean()) / C.rolling(20).std()).values
    tp = (d.High + d.Low + C) / 3
    cci = ((tp - tp.rolling(20).mean()) / (.015 * tp.rolling(20).apply(lambda x: np.abs(x - x.mean()).mean(), raw=True))).values
    obv = (np.sign(dc) * d.Volume).cumsum().values
    hc, ho = (o + h + l + c) / 4, np.full(len(c), np.nan)
    j0 = np.flatnonzero(~np.isnan(c))[0]
    ho[j0] = (o[j0] + c[j0]) / 2
    for j in range(j0 + 1, len(c)):
        ho[j] = (ho[j - 1] + hc[j - 1]) / 2 if not np.isnan(hc[j - 1]) else ho[j - 1]
    gap = o / np.r_[np.nan, c[:-1]] - 1
    earn = np.zeros(len(c), bool)
    ed = pd.read_pickle(f"dd_cache/.data/earn_{t}.pkl")
    if ed is not None:  # reaction day, as in big_moves.py
        p = [cal.searchsorted(ts.tz_localize(None).normalize(), "right" if ts.hour >= 12 else "left") for ts in ed[ed["Reported EPS"].notna()].index]
        earn[[k for k in p if 0 < k < len(c)]] = True
    s = (rs < 30) & ~np.r_[False, rs[:-1] < 30] & (dd <= -.4)
    for i in np.flatnonzero(s):
        if not (504 <= i < len(c) - H - 1 and cal[i].year >= 1999) or np.isnan(o[i + 1]):
            continue
        rows.append(dict(t=t, i=i, date=cal[i], own=qdd[i] > -.15, qqq_up=q200[i],
                         # how fast it fell: days since the 252d high; how hot it was before: 252d return at that high
                         days_from_high=i - (i - 252 + int(np.argmax(c[i - 252:i + 1]))),
                         prior_run=hi.values[i] / c[i - 252] - 1, deep=dd[i],
                         vol_spike=v[i] / np.nanmean(v[i - 50:i]), vol63=np.nanstd(np.diff(np.log(c[i - 63:i + 1]))) * 252 ** .5,
                         up_close=c[i] > o[i], above_3y_low=c[i] / np.nanmin(c[i - 504:i + 1]) - 1,
                         vix=vix[i], vix_fade=vix_fade[i], breadth=breadth[i], adx=adx[i], macd_turn=mh[i] > mh[i - 1],
                         sortino63=sor[i], ibs=(c[i] - l[i]) / (h[i] - l[i]) if h[i] > l[i] else .5, bb=bb[i], cci=cci[i],
                         obv_accum=(obv[i] - obv[i - 20] > 0) & (c[i] < c[i - 20]), ha_green=hc[i] > ho[i],
                         # bullish divergence: close under the 10-40d-ago low, RSI(14) above its low then
                         rsi_div=(c[i] < np.nanmin(c[i - 40:i - 9])) & (rs[i] > np.nanmin(rs[i - 40:i - 9])),
                         earn_crash=bool((earn & (gap <= -.1))[i - 252:i + 1].any()),
                         **dict(zip(cols(), exits(o, h, l, i, H))), r42=(c[i + H] / o[i + 1] - 1) * 100))
r = pd.DataFrame(rows)
late = r.date.dt.year >= 2013
print(f"signals {len(r)}, stocks {r.t.nunique()}, per year {len(r) / 27:.1f}; busiest months:",
      r.date.dt.to_period("M").value_counts().head(5).to_dict())
stat = lambda x: f"{len(x):>4} {x['+20%'].mean():>4.0f} {x['+40%'].mean():>4.0f} {x.r42.mean():>6.1f} {(x.r42 <= -20).mean() * 100:>4.0f}"
print(f"\n{'gate':<38}{'all: n +20% +40% r42 <=-20%':>32}{'99-12':>30}{'13-26':>30}")
gates = {"none": r.index == r.index, "own crash": r.own, "market crash": ~r.own, "QQQ above 200d": r.qqq_up,
         "QQQ below 200d": ~r.qqq_up}
for f in ["days_from_high", "prior_run", "deep", "vol_spike", "vol63", "above_3y_low", "vix", "vix_fade", "breadth", "adx",
          "sortino63", "ibs", "bb", "cci"]:
    m = r[f][~late].median()   # split point from 1999-2012 only, so the 13-26 column is out of sample
    gates |= {f"{f} > median {m:.2f}": r[f] > m, f"{f} <= median": r[f] <= m}
for f in ["up_close", "macd_turn", "obv_accum", "ha_green", "rsi_div", "earn_crash"]:
    gates |= {f: r[f].astype(bool), f"not {f}": ~r[f].astype(bool)}
for g, m in gates.items():
    print(f"{g:<38}{stat(r[m]):>32}{stat(r[m & ~late]):>30}{stat(r[m & late]):>30}")


def ride(t, i, rule, sl=-.2, M=63):
    """buy open i+1; exit at the stop (gap fills at the open), when rule gives an exit price, or the close of day M"""
    o, h, l, c, rs, m20 = R[t]
    e = peak = o[i + 1]
    for j in range(i + 1, min(i + M + 1, len(c))):
        if l[j] <= e * (1 + sl):
            return min(e * (1 + sl), o[j]), j
        x = rule(j, j - i, e, peak, o, h, c, rs, m20)
        if x is not None:
            return x, j
        peak = max(peak, c[j])
    return c[j], j


RULES = {"hold 42d, no stop": (lambda j, d, e, p, o, h, c, rs, m: c[j] if d >= 42 else None, -9),
         "hold 42d": (lambda j, d, e, p, o, h, c, rs, m: c[j] if d >= 42 else None, -.2),
         "target +30%": (lambda j, d, e, p, o, h, c, rs, m: max(o[j], e * 1.3) if h[j] >= e * 1.3 else None, -.2),
         "RSI(14) > 70": (lambda j, d, e, p, o, h, c, rs, m: c[j] if rs[j] > 70 else None, -.2),
         "close < 20d MA once up 15%": (lambda j, d, e, p, o, h, c, rs, m: c[j] if p >= e * 1.15 and c[j] < m[j] else None, -.2),
         "trail 10% off top close, once up 15%": (lambda j, d, e, p, o, h, c, rs, m: c[j] if p >= e * 1.15 and c[j] <= p * .9 else None, -.2),
         "trail 15% off top close": (lambda j, d, e, p, o, h, c, rs, m: c[j] if c[j] <= p * .85 else None, -.2),
         "trail 20% off top close": (lambda j, d, e, p, o, h, c, rs, m: c[j] if c[j] <= p * .8 else None, -9)}


def portfolio(x, idle_spy=False, rule=RULES["hold 42d, no stop"]):
    ret, inv = np.zeros(len(cal)), np.zeros(len(cal))
    busy = []
    taken = 0
    for _, e in x.sort_values("date").iterrows():
        busy = [b for b in busy if b > e.i]
        if len(busy) >= SLOTS:
            continue
        px_out, j = ride(e.t, e.i, *rule)
        busy.append(j)
        taken += 1
        o, c = R[e.t][0], R[e.t][3]
        k = np.arange(e.i + 1, j + 1)
        ret[k] += np.r_[c[k[0]] / o[k[0]] - 1, c[k[1:]] / c[k[:-1]] - 1] / SLOTS
        ret[j] += (px_out - c[j]) / (c[j - 1] if j > k[0] else o[k[0]]) / SLOTS
        inv[k] += 1 / SLOTS
    p = pd.Series(np.nan_to_num(ret), cal).loc["1999":]
    if idle_spy:
        p += (1 - inv[-len(p):]) * sp.values
    eq = (1 + p).cumprod()
    yr = (1 + p).groupby(p.index.year).prod() - 1
    return taken, inv[-len(p):].mean() * 100, (eq.iloc[-1] ** (252 / len(p)) - 1) * 100, (eq / eq.cummax().clip(lower=1) - 1).min() * 100, yr


# score = how many of the gates that helped in both halves are on (counting avoids picking one lucky combination)
r["score"] = ((r.breadth <= 25).astype(int) + (r.vix > 30) + (r.deep <= -.5) + (r.days_from_high <= 196) + (r.adx > 30)
              + ~r.earn_crash.astype(bool) + r.macd_turn.astype(bool))
print("\nscore (breadth <= 25%, VIX > 30, drawdown <= -50%, fell in <= 196d, ADX > 30, no earnings-gap crash, MACD turns up)")
for k in range(1, 7):
    m = r.score >= k
    print(f"{'score >= ' + str(k):<38}{stat(r[m]):>32}{stat(r[m & ~late]):>30}{stat(r[m & late]):>30}")
sp = px["SPY"].Close.reindex(cal).pct_change().loc["1999":].fillna(0)
spe = (1 + sp).cumprod()
print(f"\nSPY buy and hold: CAGR {(spe.iloc[-1] ** (252 / len(sp)) - 1) * 100:.1f}%, max DD {(spe / spe.cummax().clip(lower=1) - 1).min() * 100:.0f}%")
yrs = {}
for lab, m in [("all signals", gates["none"]), ("score >= 3", r.score >= 3), ("score >= 4", r.score >= 4), ("score >= 5", r.score >= 5)]:
    for idle in (False, True):
        n, inv, cagr, mdd, yr = portfolio(r[m], idle)
        yrs[lab + (", idle in SPY" if idle else "")] = yr * 100
        print(f"portfolio {lab:<12} idle {'SPY ' if idle else 'cash'} trades {n:>4}  invested {inv:3.0f}%  CAGR {cagr:5.1f}%  "
              f"max DD {mdd:4.0f}%  losing years {(yr < 0).sum()} of {len(yr)}")
print("\nbounce capture: exits within 63d (-20% stop unless noted); best63 = mean best high in 63d (hindsight)")
print(f"{'exit':<38}{'gate':<11}{'n':>5}{'mean%':>7}{'med%':>6}{'win%':>6}{'>=20%':>6}{'days':>6}{'best63':>7}{'capt%':>6}"
      f"{'99-12':>7}{'13-26':>7}{'CAGR':>6}{'maxDD':>6}")
for lab, rule in RULES.items():
    for gl, g in [("all", r), ("score>=4", r[r.score >= 4])]:
        g = g[g.i < len(cal) - 64]
        out = [ride(t, i, *rule) for t, i in zip(g.t, g.i)]
        x = np.array([p / R[t][0][i + 1] - 1 for (p, _), t, i in zip(out, g.t, g.i)]) * 100
        days = np.array([j - i for (_, j), i in zip(out, g.i)])
        b63 = np.array([np.nanmax(R[t][1][i + 1:i + 64]) / R[t][0][i + 1] - 1 for t, i in zip(g.t, g.i)]) * 100
        lt = (g.date.dt.year >= 2013).values
        _, _, cagr, mdd, _ = portfolio(g, False, rule)
        print(f"{lab:<38}{gl:<11}{len(x):>5}{x.mean():>7.1f}{np.median(x):>6.1f}{(x > 0).mean() * 100:>6.0f}{(x >= 20).mean() * 100:>6.0f}"
              f"{days.mean():>6.0f}{b63.mean():>7.1f}{x.mean() / b63.mean() * 100:>6.0f}{x[~lt].mean():>7.1f}{x[lt].mean():>7.1f}{cagr:>6.1f}{mdd:>6.0f}")
print("\nyearly % (10 slots x 10%)")
print(pd.DataFrame(yrs).round(0).T.to_string())
print("\nlatest signals (score, features)")
print(r[r.date >= cal[-60]][["t", "date", "deep", "breadth", "vix", "adx", "earn_crash", "macd_turn", "score"]].round(2).to_string(index=False))
