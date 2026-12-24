"""Market diary: why the market moved each week / month / quarter, at three levels, and a strategy's P&L joined to it.
Market: QQQ/SPY/IWM, bonds (IEF), dollar (UUP), oil (USO), gold (GLD), VIX level + change, credit spread (BAA10Y),
  Fed funds, scheduled FOMC / CPI / payrolls, Big-21 earnings, N-PORT contribution of each big holding to QQQ, and
  wrap headlines from the week's biggest QQQ day.
Sector: SPDR sector ETFs + SMH, week return minus SPY (leaders / laggards).
Stock: Polygon grouped daily, common stocks, top 1000 by dollar volume, price >= $5. Each week a cross-sectional OLS of
  the week's return on z-scored traits known at the prior week's close (52w beta to SPY, 52w beta to IEF, 12-1
  momentum, 26w vol, dollar volume, last week's return): slope = what the trait earned that week (% per 1 sd), i.e.
  which kind of stock the crowd bought or dumped. Breadth = % of the universe up, % above its 10-week average.
Mood: optimism / pessimism flips in days, so every row shows level AND weekly change (VIX, credit, breadth, the
  high-beta slope); the index page shows how fast the high-beta slope flips sign.
Descriptive, not a signal: headlines are written after the move; there is no consensus data, so an event is on the
  calendar, not a surprise. CPI dates hardcoded through 2025 (event_straddles.py).
  deck-stack exec backend -- python -m engine.diary            build + wheel attribution
  deck-stack exec backend -- python -m engine.diary <equity.csv> attribution of any saved equity curve
Writes engine/reports/diary/: index.html (quarters, trait asymmetry, mood flips, wheel attribution), <year>.html,
weeks.csv. engine.run reports append attribute() for every variant."""
import os
import functools, re, sys
from concurrent.futures import ThreadPoolExecutor
from html import escape
from pathlib import Path
import numpy as np
import pandas as pd
from engine import data, themes
from engine.experiments.fed_speak import month_news
from engine.experiments.wheel_earn_weight import BIG, weights

START, FIRST = "2019-01-01", "2020-01-01"   # bars / traits warm up a year before the first diary week
OUT = Path(__file__).parent / "reports" / "diary"
SECTORS = ("XLK", "XLC", "XLY", "XLF", "XLV", "XLI", "XLE", "XLB", "XLU", "XLRE", "XLP", "SMH")
MACRO = dict(bonds="IEF", dollar="UUP", oil="USO", gold="GLD")
_ev = (Path(__file__).parent / "experiments" / "event_straddles.py").read_text()
FOMC, CPI = (pd.to_datetime(re.search(k + r' = """(.*?)"""', _ev, re.S).group(1).split()) for k in ("FOMC", "CPI"))
_d12 = pd.date_range("2019-01-01", "2027-12-01", freq="MS") + pd.Timedelta(days=11)
NFP = pd.DatetimeIndex(_d12 + pd.to_timedelta((5 - _d12.day_of_week) % 7 + 20, unit="D"))   # wheel_nfp's BLS rule
NAMES = dict(AAPL="Apple", MSFT="Microsoft", NVDA="Nvidia", AMZN="Amazon", META="Meta|Facebook", GOOGL="Alphabet|Google",
             TSLA="Tesla", AVGO="Broadcom", COST="Costco", NFLX="Netflix", AMD="AMD", PEP="Pepsi", ADBE="Adobe",
             CSCO="Cisco", TMUS="T-Mobile", INTC="Intel", QCOM="Qualcomm", TXN="Texas Instruments", AMGN="Amgen",
             INTU="Intuit", ISRG="Intuitive Surgical", PLTR="Palantir")
MKT = r"stock|wall street|nasdaq|s&p|\bdow\b|market|treasur|yield|\bfed\b|powell|inflation|\bcpi\b|jobs|payroll|tariff|recession|rally|sell-?off|plunge|surge|tumble|slide|soar|rout"
JUNK = r"analyst|upside|should you|\?|buy now|top \d|\d+ (?:stocks|reasons|things)|dividend|\betf\b|price target|earnings preview"
BAD_PUB = ("Zacks Investment Research", "The Motley Fool", "GlobeNewswire Inc.")
TRAITS = dict(beta="high beta", rates="bond-like (IEF beta)", mom="momentum", vol="high vol", size="large", rev="last week's winners")


def fred_csv(s):
    return pd.read_csv(data.ROOT / f"fred/{s}.csv", index_col=0, parse_dates=True, na_values=".").iloc[:, 0].dropna()


def closes(tks):
    return pd.DataFrame({t: data.bars(t, START)["adj_close"] for t in tks})


# ---- stock level ----

def common():
    """Common-stock tickers, active + delisted (keeps ETFs, funds and warrants out of the cross-section)."""
    return set(data._cached("diary_cs", lambda: pd.DataFrame({"T": [
        x["ticker"] for a in ("true", "false")
        for x in data._polygon("/v3/reference/tickers", market="stocks", type="CS", active=a, limit=1000)]}))["T"])


def _day(d):
    g = data._polygon(f"/v2/aggs/grouped/locale/us/market/stocks/{d:%Y-%m-%d}", adjusted="true")
    return pd.DataFrame([(d, r["T"], r["c"], r["c"] * r["v"]) for r in g if r.get("c", 0) >= 1], columns=["d", "T", "c", "dv"])


def weekly_panel(days):
    """Week-end close and week dollar volume per common stock, cached per month (the current month keyed by its last
    day). shortcut: each month is split-adjusted as of its fetch; a split after that fetch shows as one fake weekly
    move, which the winsorized OLS mutes; delete .cache/diary_grouped to refetch."""
    cs, out = common(), []
    for m, dd in pd.Series(days, days).groupby(days.to_period("M")):
        def build(dd=dd):
            with ThreadPoolExecutor(8) as ex:
                x = pd.concat(ex.map(_day, dd))
            x = x[x["T"].isin(cs)].sort_values("d")
            x["w"] = x["d"].dt.to_period("W-FRI").dt.end_time.dt.normalize()
            return x.groupby(["w", "T"]).agg(c=("c", "last"), dv=("dv", "sum")).reset_index()
        out.append(data._cached(f"diary_grouped/{m}" + ("" if m < days[-1].to_period("M") else f"_{dd.iloc[-1]:%d}"), build))
    p = pd.concat(out).groupby(["w", "T"]).agg(c=("c", "last"), dv=("dv", "sum"))   # weeks that straddle two months
    return p["c"].unstack(), p["dv"].unstack()


def stock_layer(spy, ief, days):
    """Per week: trait slopes (% per 1 sd), breadth, top / bottom 5 names of the universe."""
    C, DV = weekly_panel(days)
    R = C.pct_change(fill_method=None)
    spy, ief = spy.reindex(R.index), ief.reindex(R.index)
    T = dict(beta=R.rolling(52, min_periods=26).cov(spy).div(spy.rolling(52, min_periods=26).var(), axis=0),
             rates=R.rolling(52, min_periods=26).cov(ief).div(ief.rolling(52, min_periods=26).var(), axis=0),
             mom=C.shift(4) / C.shift(52) - 1, vol=R.rolling(26, min_periods=13).std(),
             size=np.log(DV.rolling(4).mean().where(lambda v: v > 0)), rev=R)
    T = {k: v.shift() for k, v in T.items()}                                    # known at the prior week's close
    above = C > C.rolling(10).mean()
    rows = {}
    for w in R.index[R.index >= FIRST]:
        u = T["size"].loc[w][C.shift().loc[w] >= 5].nlargest(1000).index
        X = pd.DataFrame({k: v.loc[w, u] for k, v in T.items()}).assign(y=R.loc[w, u]).dropna()
        if len(X) < 200:
            continue
        y = X.pop("y")
        top = y.sort_values()                                                   # raw returns for the name lists
        y = y.clip(*y.quantile([.01, .99]))
        Z = ((X - X.mean()) / X.std()).clip(-3, 3)
        b = np.linalg.lstsq(np.c_[np.ones(len(Z)), Z], y.values, rcond=None)[0]
        rows[w] = dict(zip(T, b[1:] * 100), up=(y > 0).mean() * 100, above10=above.loc[w, u].mean() * 100,
                       gainers=", ".join(f"{k} {v:+.0%}" for k, v in top[::-1][:5].items()),
                       losers=", ".join(f"{k} {v:+.0%}" for k, v in top[:5].items()))
    return pd.DataFrame(rows).T


# ---- market level ----

@functools.cache
def _news(m):
    n = month_news(m)
    if n.empty:   # Polygon news has gaps (early 2020)
        return pd.DataFrame(columns=["ts", "title", "pub"])
    return n.assign(ts=pd.to_datetime(n["t"], utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None))


def headlines(d, prev, names, n=4):
    """Wrap headlines published after the prior close up to the day's close, market words + big-holding names first."""
    a, b = prev + pd.Timedelta(hours=16), d + pd.Timedelta(hours=16)
    x = pd.concat([_news(str(p)) for p in sorted({a.to_period("M"), b.to_period("M")})])
    x = x[(x.ts > a) & (x.ts <= b) & ~x["pub"].isin(BAD_PUB)].drop_duplicates("title")
    t = x["title"]
    score = t.str.count(MKT, flags=re.I) + 2 * t.str.contains(names, case=False) - 9 * t.str.contains(JUNK, case=False)
    return list(t[score > 1].loc[score[score > 1].sort_values(ascending=False).index][:n])


def regime(x):
    """Labels per week (also used for attribution)."""
    f = fred_csv("FEDFUNDS")                                       # monthly average dated the 1st: known once the month is over
    f.index = f.index + pd.offsets.MonthBegin(1)
    ff = f.reindex(x.index, method="ffill")
    d3 = ff - f.shift(3).reindex(x.index, method="ffill")
    return pd.DataFrame({
        "fed": np.select([d3 > .1, d3 < -.1], ["hiking", "cutting"], "hold"),
        "yields": np.select([x.bonds13 < -.02, x.bonds13 > .02], ["yields up", "yields down"], "flat"),
        "breadth": np.select([x.rsp13 < -.02, x.rsp13 > .02], ["narrow (mega caps lead)", "broad"], "even"),
        "vix_regime": pd.cut(x.vix, [0, 15, 20, 30, 99], labels=["<15", "15-20", "20-30", "30+"]).astype(str),
        "trend": np.where(x.qqq_ma40, "QQQ above 40w MA", "QQQ below 40w MA"),
        "season": np.where(x.reports >= 4, "Big-21 earnings week", "no big earnings"),
        "geopolitics": np.select([x.gpr_z > 2, x.gpr_z > 1], ["war-news spike", "war-news high"], "normal")}, x.index)


def weeks():
    days = data.bars("SPY", START).index
    px = closes(("QQQ", "SPY", "IWM", "RSP") + tuple(MACRO.values()) + SECTORS)
    wk = px.resample("W-FRI").last()
    r = wk.pct_change()
    bc = closes(BIG).reindex(days)
    contrib = (weights(days, BIG, "nport").shift() * bc.pct_change()).resample("W-FRI").sum() * 100   # pts of QQQ
    E = {k: pd.to_datetime(data.earnings(k).report_date) for k in BIG}
    vix, baa = (fred_csv(s).resample("W-FRI").last().reindex(wk.index, method="ffill") for s in ("VIXCLS", "BAA10Y"))
    qd = px["QQQ"].pct_change()
    st = stock_layer(r["SPY"], r["IEF"], days)
    rows = []
    for w in wk.index[wk.index >= FIRST]:
        if w not in st.index:
            continue
        inw = lambda ix: [d for d in ix if w - pd.Timedelta(days=6) <= d <= w]
        dq = qd[w - pd.Timedelta(days=6):w].dropna()
        big = dq.abs().idxmax()
        prev = qd.index[qd.index.get_loc(big) - 1]
        c = contrib.loc[w].sort_values(key=abs, ascending=False)[:3]
        sec = (r.loc[w, list(SECTORS)] - r.loc[w, "SPY"]).sort_values()
        tr = st.loc[w, list(TRAITS)].astype(float).sort_values(key=abs, ascending=False)[:2]
        rep = [k for k in BIG if inw(E[k])]
        ev = [f"{k} {d:%a}" for k, ix in (("FOMC", FOMC), ("CPI", CPI), ("payrolls", NFP)) for d in inw(ix)]
        rows.append(dict(
            week=w, qqq=r.loc[w, "QQQ"] * 100, spy=r.loc[w, "SPY"] * 100, iwm=r.loc[w, "IWM"] * 100,
            **{k: r.loc[w, t] * 100 for k, t in MACRO.items()},
            vix=vix[w], dvix=vix[w] - vix.shift()[w], dcredit=(baa[w] - baa.shift()[w]) * 100,
            events=", ".join(ev), reports=len(rep), reporting=" ".join(rep),
            drivers=", ".join(f"{k} {v:+.2f}pt" for k, v in c.items() if abs(v) >= .05),
            leaders=", ".join(f"{k} {v * 100:+.1f}" for k, v in sec[::-1][:2].items()),
            laggards=", ".join(f"{k} {v * 100:+.1f}" for k, v in sec[:2].items()),
            traits=", ".join(f"{TRAITS[k]} {v:+.1f}%" for k, v in tr.items()),
            **st.loc[w, list(TRAITS) + ["up", "above10", "gainers", "losers"]].to_dict(),
            big_day=f"{big:%a %b %d} QQQ {dq[big]:+.1%}",
            headlines="\n".join(headlines(big, prev, "|".join(NAMES[k] for k in c.index) or "$^")),
            bonds13=wk["IEF"].pct_change(13)[w], rsp13=(wk["RSP"].pct_change(13) - wk["SPY"].pct_change(13))[w],
            qqq_ma40=wk["QQQ"][w] > wk["QQQ"].rolling(40).mean()[w]))
    x = pd.DataFrame(rows).set_index("week")
    x[["beta", "up"]] = x[["beta", "up"]].astype(float)
    x["dbeta"], x["dup"] = x["beta"].diff(), x["up"].diff()
    x = x.join(themes.weekly(x.index))
    return x.join(regime(x))


def context(x):
    """One line per week: the three levels and the mood shift."""
    return (f"QQQ {x.qqq:+.1f}% (SPY {x.spy:+.1f}, IWM {x.iwm:+.1f}) | drivers {x.drivers or '-'} | "
            f"{x.events or 'no macro release'}{' | earnings ' + x.reporting if x.reporting else ''} | "
            f"VIX {x.vix:.0f} ({x.dvix:+.1f}), credit {x.dcredit:+.0f}bp, bonds {x.bonds:+.1f}%, dollar {x.dollar:+.1f}%, "
            f"oil {x.oil:+.1f}% | war news (GPR) z {x.gpr_z:+.1f}{' ' + x.gpr_event if x.gpr_event else ''} | sectors {x.leaders} / {x.laggards} | stocks: {x.traits}, {x.up:.0f}% up")


# ---- roll-ups ----

def rollup(x, freq):
    def one(g):
        c = lambda col: ((1 + g[col] / 100).prod() - 1) * 100
        dr = g["drivers"].str.extractall(r"(\w+) ([+-][\d.]+)pt").astype({1: float}).groupby(0)[1].sum()
        tr = g[list(TRAITS)].astype(float).sum().sort_values(key=abs, ascending=False)[:2]
        bw = g["qqq"].abs().idxmax()
        return pd.Series(dict(
            QQQ=c("qqq"), SPY=c("spy"), IWM=c("iwm"), bonds=c("bonds"), oil=c("oil"),
            VIX=f"{g.vix.iloc[0] - g.dvix.iloc[0]:.0f} to {g.vix.iloc[-1]:.0f}", Fed=g.fed.iloc[-1],
            yields=g.yields.iloc[-1], breadth=g.breadth.iloc[-1],
            drivers=", ".join(f"{k} {v:+.1f}pt" for k, v in dr.sort_values(key=abs, ascending=False)[:3].items()),
            traits=", ".join(f"{TRAITS[k]} {v:+.1f}%" for k, v in tr.items()),
            big_week=f"{bw:%b %d} QQQ {g.qqq[bw]:+.1f}%: " + (g.headlines[bw].split("\n")[0] or g.big_day[bw])))
    return x.groupby(x.index.to_period(freq)).apply(one)


def asymmetry(x):
    """Which traits amplify falls vs rallies: mean trait slope by SPY week, with t."""
    b = pd.cut(x.spy, [-99, -2, 2, 99], labels=["SPY down >2%", "SPY within 2%", "SPY up >2%"])
    f = x[list(TRAITS)].astype(float)
    m = f.groupby(b, observed=True).agg(lambda s: f"{s.mean():+.2f} (t {s.mean() / s.std() * len(s) ** .5:+.1f}, n {len(s)})")
    return m.T.rename(index=TRAITS)


def flips(x):
    """How fast stock-level mood turns: high-beta slope sign runs and week-to-week autocorrelation, per year."""
    s = np.sign(x["beta"].astype(float))
    run = s.groupby((s != s.shift()).cumsum()).transform("size")
    return pd.DataFrame({"median run (weeks)": run.groupby(x.index.year).median(),
                         "flips": (s != s.shift()).groupby(x.index.year).sum(),
                         "autocorr": x["beta"].astype(float).groupby(x.index.year).apply(lambda v: v.autocorr())}).round(2)


# ---- attribution ----

def attribute(equity, x=None):
    """Markdown: a strategy's weekly P&L by regime, and its 5 best / worst weeks with their context."""
    x = load() if x is None else x
    r = equity.resample("W-FRI").last().pct_change().reindex(x.index).dropna() * 100
    x = x.loc[r.index]
    lr = np.log1p(r / 100)
    out = []
    for col in ("fed", "yields", "breadth", "vix_regime", "trend", "season", "geopolitics"):
        g = pd.DataFrame({"weeks": r.groupby(x[col]).size(), "mean %/wk": r.groupby(x[col]).mean(),
                          "QQQ %/wk": x.qqq.groupby(x[col]).mean(), "hit %": (r > 0).groupby(x[col]).mean() * 100,
                          "share of P&L %": lr.groupby(x[col]).sum() / lr.sum() * 100})
        out.append(f"### by {col}\n```\n{g.round(2).to_string()}\n```")
    for name, idx in (("best", r.nlargest(5).index), ("worst", r.nsmallest(5).index)):
        out.append(f"### 5 {name} weeks\n" + "\n".join(f"- {w:%Y-%m-%d} {r[w]:+.1f}%: {context(x.loc[w])}" for w in idx))
    return "\n\n".join(out)


# ---- output ----

def load():
    fp = OUT / "weeks.csv"
    if not fp.exists():
        return weeks()
    x = pd.read_csv(fp, index_col=0, parse_dates=True)
    o = x.select_dtypes(include=["object", "string"]).columns   # pandas 3 reads text as str dtype
    x[o] = x[o].fillna("")
    return x


CSS = ("<style>body{font:14px system-ui;margin:20px;max-width:1400px}table{border-collapse:collapse;font-size:12px}"
       "td,th{border:1px solid #ccc;padding:3px 6px;vertical-align:top}summary{cursor:pointer;margin:3px 0}"
       ".n{color:#b00}.p{color:#070}pre{white-space:pre-wrap}</style>")


def write(x, attribution=""):
    OUT.mkdir(parents=True, exist_ok=True)
    _dst = OUT / "weeks.csv"
    _tmp = str(_dst) + ".tmp"
    x.to_csv(_tmp)
    os.replace(_tmp, _dst)
    years = sorted(set(x.index.year))
    nav = " ".join(f'<a href="{y}.html">{y}</a>' for y in years)
    q = rollup(x, "Q")
    idx = [f"<html><head><meta charset=utf-8><title>Market diary</title>{CSS}</head><body><h1>Market diary</h1>",
           f"<p>{nav}</p><pre>{escape(__doc__)}</pre><h2>Quarters</h2>", q.round(1).to_html(),
           "<h2>Which stocks amplify falls vs rallies</h2><p>Mean weekly trait slope (% per 1 sd of the trait).</p>",
           asymmetry(x).to_html(), "<h2>How fast stock-level mood flips (high-beta slope)</h2>", flips(x).to_html()]
    if attribution:
        idx += ["<h2>Live QQQ wheel: P&L joined to the diary</h2><pre>", escape(attribution), "</pre>"]
    _dst = OUT / "index.html"
    _tmp = _dst.with_name(_dst.name + ".tmp")
    (_tmp).write_text("".join(idx) + "</body></html>")
    os.replace(_tmp, _dst)
    m = rollup(x, "M")
    for y in years:
        h = [f"<html><head><meta charset=utf-8><title>Diary {y}</title>{CSS}</head><body><p><a href=index.html>index</a> {nav}</p><h1>{y}</h1>"]
        for p, row in m[m.index.year == y].iterrows():
            h.append(f"<h2>{p:%B} — QQQ {row.QQQ:+.1f}%, SPY {row.SPY:+.1f}%, IWM {row.IWM:+.1f}%</h2><p>"
                     f"Fed {row.Fed} · {row.yields} · breadth {row.breadth} · VIX {row.VIX} · drivers {escape(row.drivers)} · "
                     f"stocks: {escape(row.traits)}</p>")
            for w, v in x[x.index.to_period("M") == p].iterrows():
                cls = "p" if v.qqq >= 0 else "n"
                hl = "".join(f"<li>{escape(t)}</li>" for t in v.headlines.split("\n") if t)
                h.append(f"<details><summary><b class={cls}>{w:%b %d}</b> {escape(context(v))}</summary><ul>"
                         f"<li>biggest day {v.big_day}; headlines:<ul>{hl or '<li>none</li>'}</ul></li>"
                         f"<li>mood shift: high-beta slope {v.beta:+.1f}% ({v.dbeta:+.1f} vs prior week), "
                         f"{v.up:.0f}% of stocks up ({v.dup:+.0f}), {v.above10:.0f}% above 10w avg</li>"
                         f"<li>gainers {escape(v.gainers)}</li><li>losers {escape(v.losers)}</li>"
                         f"<li>regime: Fed {v.fed}, {v.yields}, breadth {v.breadth}, VIX {v.vix:.0f}, {v.trend}</li></ul></details>")
        _dst = OUT / f"{y}.html"
        _tmp = _dst.with_name(_dst.name + ".tmp")
        (_tmp).write_text("".join(h) + "</body></html>")
        os.replace(_tmp, _dst)
    print(OUT / "index.html")


def wheel_equity():
    """Live QQQ wheel (wheel_nfp's base configuration)."""
    import dataclasses
    from engine.backtest import Backtest
    from engine.config import Config
    from engine.experiments.wheel import wheel, rules, earnings_block
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    return wheel(bt, "QQQ", calls=rules(bt, "QQQ")["down+intra"], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5,
                 cap=208_627, puts=~earnings_block(bt.sessions))[0]


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(attribute(pd.read_csv(sys.argv[1], index_col=0, parse_dates=True).iloc[:, 0]))
    else:
        x = weeks()
        a = attribute(wheel_equity(), x)
        print(a)
        write(x, a)
