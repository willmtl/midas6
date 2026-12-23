"""Geopolitical themes on top of the market diary: war, Russia/Ukraine, Israel/Iran, China/Taiwan.
Source: Caldara-Iacoviello Geopolitical Risk index (matteoiacoviello.com/gpr.htm), share of newspaper articles about
war / terror / military threats. Daily GPRD 1985+ with GPRD_ACT (acts: war started, attack happened) and GPRD_THREAT
(threats, build-ups), the authors' labelled events; monthly country indices GPRC_<ISO3>.
Prices: yfinance ^GSPC, ^IXIC 1985+, oil CL=F and gold GC=F 2000+ (price only, no dividends).
1. Spike study: log GPR z-score vs the trailing 250 days > 2.5, first in 30 days. Entry at the close of the first
   session after the GPR day (the index counts that day's articles). Forward 1/5/20/60 sessions minus the average
   forward return of all days, t on the events; eras 1985-2008 / 2009+.
2. Level: GPRD 30-day mean in its trailing 5-year top decile vs the rest, forward 20 / 60 sessions.
3. Countries: monthly GPRC spike (log z vs the trailing 60 months > 2, first in 6 months); return of the month after it is published (m+2).
4. Tariffs: Caldara et al. daily Trade Policy Uncertainty (TPUD, newspaper articles on tariffs / trade policy, 2015+),
   same spike study. 5. Inflation fear: 20-session change in log(TIP / IEF) (TIPS vs nominal Treasuries ~ breakeven;
   FRED T5YIE blocked from here, 2004+) z > 2 vs the trailing
   250 days, split by whether CPI YoY (as known, 1-month release lag) is above its level 3 months earlier.
6. Fed balance sheet: QE start / expansion, taper, QT start, QT end / slowdown announcement days (FOMC statements, hand list below).
7. weekly(): GPR per diary week (mean, z, act/threat, labelled event) for engine.diary.
Descriptive: GPR counts articles, so a spike is a news-flow measure, not a forecast of escalation.
  deck-stack exec backend -- python -m engine.themes"""
import os
import itertools
import io
import re
import urllib.request
import zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from engine import data

URL = "https://www.matteoiacoviello.com/gpr_files/"
COUNTRIES = dict(RUS="Russia", UKR="Ukraine", ISR="Israel", IRN="Iran", SAU="Saudi Arabia", CHN="China", TWN="Taiwan", KOR="Korea")
ASSETS = {"^GSPC": "S&P 500", "^IXIC": "Nasdaq", "CL=F": "oil", "GC=F": "gold"}
H = (3, 10, 40)  # short term (days), 1-2 weeks, 1-2 months (sessions)
QE = {"2008-11-25": "QE1 MBS", "2009-03-18": "QE1 expansion", "2010-11-03": "QE2", "2012-09-13": "QE3",
      "2012-12-12": "QE3 Treasuries", "2019-10-11": "bill purchases", "2020-03-15": "QE4", "2020-03-23": "QE unlimited"}
TAPER = {"2013-05-22": "taper hint (tantrum)", "2013-12-18": "taper start", "2014-10-29": "QE3 ends",
         "2021-11-03": "taper", "2021-12-15": "taper doubled"}
QT = {"2017-06-14": "QT plan", "2017-09-20": "QT start", "2022-05-04": "QT2"}
QT_END = {"2019-03-20": "QT end plan", "2024-05-01": "QT slowdown", "2025-10-29": "QT end"}
# elections: first session after the result is known (US: Wednesday after election day)
US_PRES = {"1988-11-09": "Bush", "1992-11-04": "Clinton", "1996-11-06": "Clinton 2", "2000-11-08": "Bush (contested)",
           "2004-11-03": "Bush 2", "2008-11-05": "Obama", "2012-11-07": "Obama 2", "2016-11-09": "Trump", "2020-11-04": "Biden",
           "2024-11-06": "Trump 2"}
US_MID = {d: "midterm" for d in ("1986-11-05", "1990-11-07", "1994-11-09", "1998-11-04", "2002-11-06", "2006-11-08",
                                 "2010-11-03", "2014-11-05", "2018-11-07", "2022-11-09", "2026-11-04")}
VOTES = {"2015-07-06": "Greek bailout referendum no", "2016-06-24": "Brexit leave", "2017-04-24": "France round 1 Macron/Le Pen",
         "2018-03-05": "Italy populists win", "2019-12-13": "UK Johnson majority", "2024-07-01": "France snap round 1"}


def _dta(f):
    r = urllib.request.urlopen(urllib.request.Request(URL + f, headers={"User-Agent": "Mozilla/5.0"}), timeout=120).read()
    return pd.read_stata(io.BytesIO(r))


def _yf(tickers, **kw):
    """yf.download of settled sessions only: during (or right after) a session its row is a live price, and the gpr/
    caches built from it are never refetched, so that partial close would stay in them for good."""
    import yfinance as yf
    x = yf.download(tickers, **kw)
    return x[x.index.date < pd.Timestamp.now("America/New_York").date()]


def gpr_daily():
    g = data._cached("gpr/daily", lambda: _dta("data_gpr_daily_recent.dta"))
    return g.set_index(pd.to_datetime(g["date"]))[["GPRD", "GPRD_ACT", "GPRD_THREAT", "GPRD_MA30", "event"]]


def tpu_daily():
    """TPU_DAILY sheet of tpu_web_latest.xlsx (inline strings / numbers only, so no openpyxl needed)."""
    def build():
        z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(urllib.request.Request(
            "https://www.matteoiacoviello.com/tpu_files/tpu_web_latest.xlsx", headers={"User-Agent": "Mozilla/5.0"}), timeout=120).read()))
        rows = [re.findall(r'<c r="([A-Z]+)\d+"[^>]*>(?:<v>([^<]*)</v>|<is><t>([^<]*)</t></is>)', r)
                for r in re.findall(r"<row[^>]*>(.*?)</row>", z.read("xl/worksheets/sheet5.xml").decode(), re.S)]
        head = {c: t for c, _, t in rows[0]}
        df = pd.DataFrame([{c: float(v) for c, v, _ in r if v} for r in rows[1:]]).rename(columns=head)
        return df.assign(DATE=pd.to_datetime(df.DATE, unit="D", origin="1899-12-30"))
    return data._cached("gpr/tpu_daily", build).set_index("DATE")["TPUD_index"]


def cpi_rising():
    """CPI YoY above its level 3 months earlier, as known (month m printed ~mid m+1, so usable from m+2)."""
    c = data.fred("CPIAUCSL").resample("MS").last()
    yoy = c.pct_change(12)
    up = (yoy > yoy.shift(3)).shift(2)
    return up.dropna().astype(bool)


def gpr_country():
    g = data._cached("gpr/monthly", lambda: _dta("data_gpr_export.dta"))
    g = g.set_index(pd.to_datetime(g["month"]))
    return g[[c for c in (f"GPRC_{k}" for k in COUNTRIES) if c in g]].rename(columns=lambda c: COUNTRIES[c[5:]])


def prices():
    px = data._cached("gpr/prices", lambda: _yf(list(ASSETS), start="1985-01-01", auto_adjust=True,
                                                        progress=False)["Close"].rename(columns=ASSETS))
    return px.dropna(how="all")


def spikes(s, win=250, z=2.5, gap=30, log=True):
    """Days with (log) z > z vs the trailing win days, first in gap calendar days."""
    l = np.log(s.clip(lower=1)) if log else s
    zz = (l - l.rolling(win).mean().shift()) / l.rolling(win).std().shift()
    out, last = [], None
    for d in zz.index[zz > z]:
        if last is None or (d - last).days > gap:
            out.append(d)
        last = d   # a run of high days counts once, from its first day
    return pd.DatetimeIndex(out)


def fwd(px, days):
    """Forward h-session return from the close of the first session after each day, minus all days' average."""
    ix = px.index
    rows = []
    for h in H:
        f = px.shift(-h) / px - 1
        pos = ix.searchsorted(days, "right")
        e = f.iloc[pos[pos < len(ix)]]
        rows += [dict(h=h, asset=a, n=int(e[a].notna().sum()), excess=(e[a] - f[a].mean()).mean() * 100,
                      t=(e[a] - f[a].mean()).mean() / e[a].std() * e[a].notna().sum() ** .5, hit=(e[a] > 0).mean() * 100)
                 for a in px]
    return pd.DataFrame(rows)


def dip(px, days):
    """Worst close within h sessions vs the close before the event day (so the news-day drop counts) and vs the
    20-session high before it (selling that started before the news), events vs all days."""
    rows = []
    for a, (lab, hi), h in itertools.product(px, ((("worst dip", False), ("dip from 20d high", True))), H):
        p = px[a].dropna()
        pos = p.index.searchsorted(days, "left") - 1
        f = p.rolling(h).min().shift(-h) / (p.rolling(20).max() if hi else p) - 1
        e = f.iloc[pos[pos >= 0]]
        rows.append(dict(h=h, asset=a, era=lab, cell=f"{e.mean() * 100:+.1f} vs {f.mean() * 100:+.1f}, "
                         f"<=-5% {(e.dropna() < -.05).mean() * 100:.0f}% vs {(f.dropna() < -.05).mean() * 100:.0f}%"))
    return pd.DataFrame(rows)


def probs(px, days=None):
    """Odds per asset and h from the close before the event day: ends up, dips 2/5/10% at some close, 5%+ under the
    20-session high before it; triple barrier: +k% or -k% hit first at a close within h (neither = the rest);
    indep n = events more than h sessions apart (overlapping windows count once); days=None = every day (the base rate)."""
    rows = []
    for a, h in itertools.product(px, H):
        p = px[a].dropna()   # px is the union of trading calendars; a holiday NaN would drop the event
        lo = p.rolling(h).min().shift(-h)
        e = pd.DataFrame(dict(lo=lo / p - 1, end=p.shift(-h) / p - 1, hi=lo / p.rolling(20).max() - 1))
        w = np.lib.stride_tricks.sliding_window_view(p.values, h + 1)
        rel = w[:, 1:] / w[:, :1] - 1
        for k in (2, 5, 10):
            up, dn = rel >= k / 100, rel <= -k / 100
            first_hit = np.sign(np.where(dn.any(1), dn.argmax(1), h) - np.where(up.any(1), up.argmax(1), h))
            e[f"b{k}"] = pd.Series(first_hit, p.index[:len(w)])  # +1 target first, -1 stop first, 0 neither
        if days is not None:
            pos = p.index.searchsorted(days, "left") - 1
            e = e.iloc[pos[pos >= 0]]
        e = e.dropna()
        indep, last = 0, -h - 1
        for i in p.index.get_indexer(e.index):
            if i - last > h:
                indep, last = indep + 1, i
        rows.append({"asset": a, "h": h, "n": len(e), "indep n": indep, "P up %": (e.end > 0).mean() * 100,
                     "median end %": e.end.median() * 100, "median worst %": e.lo.median() * 100,
                     **{f"P dip {k}% %": (e.lo <= -k / 100).mean() * 100 for k in (2, 5, 10)},
                     "P 5% under 20d high %": (e.hi <= -.05).mean() * 100,
                     **{f"{s}{k}% first %": (e[f"b{k}"] == v).mean() * 100 for k in (2, 5, 10) for s, v in (("+", 1), ("-", -1))}})
    return pd.DataFrame(rows)


def curve(p, ev, hs=range(1, 61)):
    """Sanity check on the 3/10/40 we quote: excess P(up) and P(dip 5%+) vs all days at every h 1..60, and where it peaks."""
    up = {h: (p.shift(-h) > p).where(p.shift(-h).notna()) for h in hs}
    dip = {h: (p.rolling(h).min().shift(-h) / p - 1 <= -.05).where(p.shift(-h).notna()) for h in hs}
    rows = {}
    for k, d in ev.items():
        if d is None:
            continue
        pos = p.index.searchsorted(pd.DatetimeIndex(d), "left") - 1
        pos = pos[pos >= 0]
        c = pd.DataFrame({h: ((up[h].iloc[pos].mean() - up[h].mean()) * 100, (dip[h].iloc[pos].mean() - dip[h].mean()) * 100)
                          for h in hs}, index=["up", "dip"]).T
        rows[k] = {**{f"{m} at {'/'.join(map(str, H))}": "/".join(f"{c.loc[h, m]:+.0f}" for h in H) for m in ("up", "dip")},
                   **{f"{m} peak (h)": f"{c[m][c[m].abs().idxmax()]:+.0f} ({c[m].abs().idxmax()})" for m in ("up", "dip")}}
    return pd.DataFrame(rows).T


def first(mask, gap=30):
    """First day of each run where mask holds, at least gap calendar days after the previous one."""
    out = []
    for d in mask[mask.fillna(False).astype(bool)].index:
        if not out or (d - out[-1]).days > gap:
            out.append(d)
    return pd.DatetimeIndex(out)


def layered(px, ev, outer):
    """Context inside context: S&P odds per inner event, split by the outer layer state at the close before it."""
    spx = px[["S&P 500"]].dropna()
    rows = []
    for k, d in ev.items():
        d = spx.index if d is None else pd.DatetimeIndex(d)
        pos = np.clip(spx.index.searchsorted(d, "left") - 1, 0, None)
        for lay, m in outer.items():
            on = m.reindex(spx.index).fillna(False).astype(bool).iloc[pos].values
            for state, sel in (("yes", on), ("no", ~on)):
                rows.append(probs(spx, d[sel] if k != "any day (base rate)" else spx.index[on == (state == "yes")])
                            .assign(event=k, layer=lay, state=state))
    return pd.concat(rows).set_index(["event", "layer", "state", "h"])[
        ["n", "indep n", "P up %", "median end %", "P dip 5% %", "P dip 10% %", "+5% first %", "-5% first %"]]


def table(px, days, eras=(("1985-2008", "1985", "2008"), ("2009+", "2009", "2100"))):
    out = []
    for lab, a, b in (("all", "1985", "2100"),) + eras:
        d = days[(days >= a) & (days <= b + "-12-31")]
        t = fwd(px, d)
        out.append(t.assign(era=lab))
    t = pd.concat(out)
    t["cell"] = t.apply(lambda r: f"{r.excess:+.2f} (t {r.t:+.1f}, n {r.n})" if r.n else "", axis=1)
    t = pd.concat([t, dip(px, days)])
    return t.pivot_table(index=["era", "h"], columns="asset", values="cell", aggfunc="first")[list(ASSETS.values())]


def level(px, g):
    """Forward 20 / 60 sessions when the 30-day GPR mean is in its trailing 5-year top decile."""
    m = g["GPRD_MA30"].dropna()
    hi = (m >= m.rolling(1260, min_periods=500).quantile(.9).shift()).shift(1, freq="D").reindex(px.index, method="ffill")
    rows = []
    for h in H:
        f = (px.shift(-h) / px - 1) * 100
        for a in px:
            x, y = f.loc[hi.fillna(False).astype(bool), a].dropna(), f.loc[~hi.fillna(True).astype(bool), a].dropna()
            rows.append(dict(h=h, asset=a, high=f"{x.mean():+.2f} (n days {len(x)})", rest=f"{y.mean():+.2f}",
                             diff_t_nonoverlap=f"{(x[::h].mean() - y[::h].mean()) / (x[::h].var() / len(x[::h]) + y[::h].var() / len(y[::h])) ** .5:+.1f}"))
    return pd.DataFrame(rows).set_index(["h", "asset"])


def countries(px, c):
    """Return of the month after the GPRC publication month (spike month m -> published early m+1 -> month m+2)."""
    mr = px[px.index < px.index[-1].to_period("M").to_timestamp()].resample("ME").last().pct_change().shift(-1) * 100   # drop the (possibly partial) last month   # month after the spike month, entry at month-end close
    mr.index = mr.index.to_period("M").to_timestamp()
    rows = []
    for k in c:
        d = spikes(c[k].dropna(), win=60, z=2, gap=180)
        d = d[d >= "1985-01-01"]
        e = mr.reindex(d + pd.DateOffset(months=1))   # GPRC for m is published early m+1: enter at the close of m+1
        rows.append(dict(country=k, spikes=" ".join(f"{x:%Y-%m}" for x in d),
                         **{a: f"{(e[a] - mr[a].mean()).mean():+.2f} (n {e[a].notna().sum()})" for a in px}))
    return pd.DataFrame(rows).set_index("country")


def weekly(index):
    """GPR per diary week: mean, z vs the trailing year, act / threat share, labelled events."""
    g = gpr_daily()
    w = g[["GPRD", "GPRD_ACT", "GPRD_THREAT"]].resample("W-FRI").mean()
    l = np.log(w["GPRD"])
    ev = g["event"].fillna("").astype(str).str.strip().replace("", np.nan).dropna().resample("W-FRI").agg("; ".join)
    return pd.DataFrame({"gpr": w["GPRD"], "gpr_z": (l - l.rolling(52).mean().shift()) / l.rolling(52).std().shift(),
                         "gpr_act": w["GPRD_ACT"] / (w["GPRD_ACT"] + w["GPRD_THREAT"]) * 100,
                         "gpr_event": ev}).reindex(index).fillna({"gpr_event": ""})


def events(g, px):
    """Theme event days (inner layer), the outer-layer masks on S&P days, and the 10-year yield; shared with engine.regimes."""
    ev = {"any day (base rate)": None}
    for col, lab in (("GPRD", "all"), ("GPRD_ACT", "acts"), ("GPRD_THREAT", "threats")):
        ev[f"war news {lab}"] = spikes(g[col].dropna())
    ev["labelled war events"] = g.index[g["event"].fillna("").astype(str).str.strip() != ""]
    ev["tariff"] = spikes(tpu_daily().dropna(), z=2)
    tb = data._cached("gpr/tip_ief", lambda: _yf(["TIP", "IEF"], start="2003-12-01", auto_adjust=True, progress=False)["Close"])
    s = np.log(tb.TIP / tb.IEF).dropna().diff(20).dropna()
    d = spikes(s, z=2, log=False)
    pos = s.index.searchsorted(d, "right")   # a price trigger fires at a close: the next session is the event day (as trig below)
    d = s.index[pos[pos < len(s)]]
    rising = cpi_rising().reindex(d.to_period("M").to_timestamp()).fillna(False).values.astype(bool)
    ev["inflation fear, CPI rising"], ev["inflation fear, CPI not rising"] = d[rising], d[~rising]
    for lab, e in (("QE start / expansion", QE), ("taper", TAPER), ("QT start", QT), ("QT end / slowdown", QT_END)):
        ev[lab] = pd.DatetimeIndex(list(e))   # 2pm statements: measured from the close before, like every other event
    for lab, e in (("US presidential election", US_PRES), ("US midterm", US_MID), ("foreign vote shock", VOTES)):
        ev[lab] = pd.DatetimeIndex(list(e))
    tnx = data._cached("gpr/tnx", lambda: _yf("^TNX", start="1985-01-01", auto_adjust=True, progress=False)[
        ["Close"]].droplevel(1, axis=1))["Close"].dropna()
    oil, spx = px["oil"].dropna(), px["S&P 500"].dropna()
    yc = lambda t, start: data._cached(f"gpr/{t.strip('^=').replace('-', '_').replace('.', '_')}", lambda: _yf(
        t, start=start, auto_adjust=True, progress=False)[["Close"]].droplevel(1, axis=1))["Close"].dropna()
    vix, dxy, jpy = yc("^VIX", "1990-01-01"), yc("DX-Y.NYB", "1985-01-01"), yc("JPY=X", "1996-01-01")
    hy = data._cached("gpr/hyg_ief", lambda: _yf(["HYG", "IEF"], start="2007-04-01", auto_adjust=True, progress=False)["Close"])
    hy = (hy.HYG / hy.IEF).dropna()
    # price triggers fire at a close; shift(1) makes that close the entry (event day = next session), no look-ahead
    trig = {"oil relief (15% off 60d high)": oil <= .85 * oil.rolling(60).max(),
            "yield relief (10y -0.4 in 20d)": tnx.diff(20) <= -.4,
            "yield spike (10y +0.5 in 20d)": tnx.diff(20) >= .5,
            "oil spike (+25% in 20d)": oil.pct_change(20) >= .25,
            "dollar spike (DXY +4% in 20d)": dxy.pct_change(20) >= .04,
            "yen carry unwind (USDJPY -4% in 10d, VIX 25+)": (jpy.pct_change(10) <= -.04) & (vix.reindex(jpy.index, method="ffill") >= 25),
            "credit spike (HYG/IEF -5% in 20d)": hy.pct_change(20) <= -.05,
            "vol shock (VIX +50% in 1d)": vix.pct_change() >= .5}
    for lab, m in trig.items():
        ev[lab] = first(m.shift(1))
    outer = {"S&P under 200d": spx < spx.rolling(200).mean(), "10y +0.75 in 6m": tnx.diff(126) > .75}
    return ev, {k: v.reindex(spx.index, method="ffill") for k, v in outer.items()}, tnx


if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 80)
    g, px = gpr_daily(), prices()
    ev, outer, tnx = events(g, px)
    print(f"GPR daily {g.index[0].date()}..{g.index[-1].date()}; prices {px.index[0].date()}..{px.index[-1].date()}")
    for col, lab in (("GPRD", "all"), ("GPRD_ACT", "acts"), ("GPRD_THREAT", "threats")):
        d = ev[f"war news {lab}"]
        print(f"\n## GPR {lab} spikes (n {len(d)}): excess % vs all days\n", table(px, d).to_string())
        print("largest:", ", ".join(f"{x:%Y-%m-%d}" for x in g.loc[d, col].nlargest(12).index))
    lab = ev["labelled war events"]
    print("\n## labelled events:", "; ".join(f"{d:%Y-%m-%d} {g.event[d].strip()}" for d in lab))
    print(table(px, lab, eras=()).to_string())
    print("\n## GPR level: 30-day mean in its trailing 5-year top decile, forward %\n", level(px, g).to_string())
    t, d = tpu_daily(), ev["tariff"]
    print(f"\n## Tariff (TPU) spikes {t.index[0].date()}..{t.index[-1].date()} (n {len(d)}):", " ".join(f"{x:%Y-%m-%d}" for x in d))
    print(table(px, d, eras=(("2015-2019", "2015", "2019"), ("2020+", "2020", "2100"))).to_string())
    print("\n## Inflation fear: TIP/IEF 20d jump spikes (z > 2), split by CPI rising at the time")
    for lab in ("CPI rising", "CPI not rising"):
        dd = ev[f"inflation fear, {lab}"]
        print(f"### {lab}:", " ".join(f"{x:%Y-%m-%d}" for x in dd), "\n", table(px, dd, eras=()).to_string())
    m = cpi_rising().reindex(px.index, method="ffill").fillna(False).astype(bool)
    print("\n## CPI-rising regime (all days 1985+), forward % S&P / Nasdaq by h")
    for h in H:
        f = (px.shift(-h) / px - 1) * 100
        print(h, {a: f"rising {f.loc[m, a].mean():+.2f} vs {f.loc[~m, a].mean():+.2f}" for a in ("S&P 500", "Nasdaq")})
    for lab, e in (("QE start / expansion", QE), ("taper", TAPER), ("QT start", QT), ("QT end / slowdown", QT_END)):
        print(f"\n## {lab}: {', '.join(f'{k} {v}' for k, v in e.items())}\n", table(px, ev[lab], eras=()).to_string())
    print("\n## Country spike months: next month excess %\n", countries(px, gpr_country()).to_string())
    lt = layered(px, ev, outer)
    print("\n## Context inside context: S&P odds by outer layer\n", lt.round(1).to_string())
    pt = pd.concat([probs(px, d).assign(event=k) for k, d in ev.items()]).set_index(["asset", "event", "h"])
    print("\n## Probability table (% of events; dips at any close within h sessions of the close before the event)\n",
          pt.loc["S&P 500"].round(1).to_string())
    cv = curve(px["S&P 500"].dropna(), ev)
    print("\n## Curve check, S&P: excess pts vs all days at 3/10/40 and the peak over h 1..60\n", cv.to_string())
    out = Path(__file__).parent / "reports" / "themes_probs.html"
    _tmp = out.with_name(out.name + ".tmp")
    _tmp.write_text("<h2>Theme events: odds over 3 / 10 / 40 sessions</h2><p>From the close before the event day; dips = "
                   "worst close within h sessions; base rate = every day.</p>"
                   + "".join(f"<h3>{a}</h3>" + pt.loc[a].round(1).to_html() for a in px)
                   + "<h2>Context inside context: S&P by outer layer at the event</h2>" + lt.round(1).to_html()
                   + "<h2>Check: excess vs all days at h 1..60 (pts), quoted 3/10/40 vs the peak</h2>" + cv.to_html())
    os.replace(_tmp, out)
    print("wrote", out)
