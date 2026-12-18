"""Geopolitical themes on top of the market diary: war, Russia/Ukraine, Israel/Iran, China/Taiwan.
Source: Caldara-Iacoviello Geopolitical Risk index (matteoiacoviello.com/gpr.htm), share of newspaper articles about
war / terror / military threats. Daily GPRD 1985+ with GPRD_ACT (acts: war started, attack happened) and GPRD_THREAT
(threats, build-ups), the authors' labelled events; monthly country indices GPRC_<ISO3>.
Prices: yfinance ^GSPC, ^IXIC 1985+, oil CL=F and gold GC=F 2000+ (price only, no dividends).
1. Spike study: log GPR z-score vs the trailing 250 days > 2.5, first in 30 days. Entry at the close of the first
   session after the GPR day (the index counts that day's articles). Forward 1/5/20/60 sessions minus the average
   forward return of all days, t on the events; eras 1985-2008 / 2009+.
2. Level: GPRD 30-day mean in its trailing 5-year top decile vs the rest, forward 20 / 60 sessions.
3. Countries: monthly GPRC spike (log z vs the trailing 60 months > 2, first in 6 months); next month's return.
4. weekly(): GPR per diary week (mean, z, act/threat, labelled event) for engine.diary.
Descriptive: GPR counts articles, so a spike is a news-flow measure, not a forecast of escalation.
  deck-stack exec backend -- python -m engine.themes"""
import io
import urllib.request
import numpy as np
import pandas as pd
from engine import data

URL = "https://www.matteoiacoviello.com/gpr_files/"
COUNTRIES = dict(RUS="Russia", UKR="Ukraine", ISR="Israel", IRN="Iran", SAU="Saudi Arabia", CHN="China", TWN="Taiwan", KOR="Korea")
ASSETS = {"^GSPC": "S&P 500", "^IXIC": "Nasdaq", "CL=F": "oil", "GC=F": "gold"}
H = (1, 5, 20, 60)


def _dta(f):
    r = urllib.request.urlopen(urllib.request.Request(URL + f, headers={"User-Agent": "Mozilla/5.0"}), timeout=120).read()
    return pd.read_stata(io.BytesIO(r))


def gpr_daily():
    g = data._cached("gpr/daily", lambda: _dta("data_gpr_daily_recent.dta"))
    return g.set_index(pd.to_datetime(g["date"]))[["GPRD", "GPRD_ACT", "GPRD_THREAT", "GPRD_MA30", "event"]]


def gpr_country():
    g = data._cached("gpr/monthly", lambda: _dta("data_gpr_export.dta"))
    g = g.set_index(pd.to_datetime(g["month"]))
    return g[[c for c in (f"GPRC_{k}" for k in COUNTRIES) if c in g]].rename(columns=lambda c: COUNTRIES[c[5:]])


def prices():
    import yfinance as yf
    px = data._cached("gpr/prices", lambda: yf.download(list(ASSETS), start="1985-01-01", auto_adjust=True,
                                                        progress=False)["Close"].rename(columns=ASSETS))
    return px.dropna(how="all")


def spikes(s, win=250, z=2.5, gap=30):
    """Days with log z > z vs the trailing win days, first in gap calendar days."""
    l = np.log(s.clip(lower=1))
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


def table(px, days, eras=(("1985-2008", "1985", "2008"), ("2009+", "2009", "2100"))):
    out = []
    for lab, a, b in (("all", "1985", "2100"),) + eras:
        d = days[(days >= a) & (days <= b + "-12-31")]
        t = fwd(px, d)
        out.append(t.assign(era=lab))
    t = pd.concat(out)
    t["cell"] = t.apply(lambda r: f"{r.excess:+.2f} (t {r.t:+.1f}, n {r.n})" if r.n else "", axis=1)
    return t.pivot_table(index=["era", "h"], columns="asset", values="cell", aggfunc="first")[list(ASSETS.values())]


def level(px, g):
    """Forward 20 / 60 sessions when the 30-day GPR mean is in its trailing 5-year top decile."""
    m = g["GPRD_MA30"].dropna()
    hi = (m >= m.rolling(1260, min_periods=500).quantile(.9).shift()).reindex(px.index, method="ffill")
    rows = []
    for h in (20, 60):
        f = (px.shift(-h) / px - 1) * 100
        for a in px:
            x, y = f.loc[hi.fillna(False).astype(bool), a].dropna(), f.loc[~hi.fillna(True).astype(bool), a].dropna()
            rows.append(dict(h=h, asset=a, high=f"{x.mean():+.2f} (n days {len(x)})", rest=f"{y.mean():+.2f}",
                             diff_t_nonoverlap=f"{(x[::h].mean() - y[::h].mean()) / (x[::h].var() / len(x[::h]) + y[::h].var() / len(y[::h])) ** .5:+.1f}"))
    return pd.DataFrame(rows).set_index(["h", "asset"])


def countries(px, c):
    """Next calendar month's return after a country's GPR spike month."""
    mr = px.resample("ME").last().pct_change().shift(-1) * 100   # month after the spike month, entry at month-end close
    mr.index = mr.index.to_period("M").to_timestamp()
    rows = []
    for k in c:
        d = spikes(c[k].dropna(), win=60, z=2, gap=180)
        d = d[d >= "1985-01-01"]
        e = mr.reindex(d)
        rows.append(dict(country=k, spikes=" ".join(f"{x:%Y-%m}" for x in d),
                         **{a: f"{(e[a] - mr[a].mean()).mean():+.2f} (n {e[a].notna().sum()})" for a in px}))
    return pd.DataFrame(rows).set_index("country")


def weekly(index):
    """GPR per diary week: mean, z vs the trailing year, act / threat share, labelled events."""
    g = gpr_daily()
    w = g[["GPRD", "GPRD_ACT", "GPRD_THREAT"]].resample("W-FRI").mean()
    l = np.log(w["GPRD"])
    ev = g["event"].astype(str).str.strip().replace("", np.nan).dropna().resample("W-FRI").agg("; ".join)
    return pd.DataFrame({"gpr": w["GPRD"], "gpr_z": (l - l.rolling(52).mean().shift()) / l.rolling(52).std().shift(),
                         "gpr_act": w["GPRD_ACT"] / (w["GPRD_ACT"] + w["GPRD_THREAT"]) * 100,
                         "gpr_event": ev}).reindex(index).fillna({"gpr_event": ""})


if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 80)
    g, px = gpr_daily(), prices()
    print(f"GPR daily {g.index[0].date()}..{g.index[-1].date()}; prices {px.index[0].date()}..{px.index[-1].date()}")
    for col, lab in (("GPRD", "all"), ("GPRD_ACT", "acts"), ("GPRD_THREAT", "threats")):
        d = spikes(g[col].dropna())
        print(f"\n## GPR {lab} spikes (n {len(d)}): excess % vs all days\n", table(px, d).to_string())
        print("largest:", ", ".join(f"{x:%Y-%m-%d}" for x in g.loc[d, col].nlargest(12).index))
    lab = g.index[g["event"].astype(str).str.strip() != ""]
    print("\n## labelled events:", "; ".join(f"{d:%Y-%m-%d} {g.event[d].strip()}" for d in lab))
    print(table(px, lab, eras=()).to_string())
    print("\n## GPR level: 30-day mean in its trailing 5-year top decile, forward %\n", level(px, g).to_string())
    print("\n## Country spike months: next month excess %\n", countries(px, gpr_country()).to_string())
