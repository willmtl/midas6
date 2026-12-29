"""Crash-bounce scanner: the playbook of docs/swing_research.md on the latest daily closes (yfinance).

drop = close vs its 252-day high close. Buy at the next open; target +20%, no stop (gaps blow through it; it cost money in every rule), sell after 21 sessions. See swing_exits.py.
Size: up to ~10 positions of ~10% each, idle cash in SPY only while SPY closes above its 200d average, else cash
(swing_portfolio.py, swing_pit.py; GRID=1 ALL25=1). Ranking: RSI first < 25 first, then < 30, then < 35.
RSI first < 25 is back in: under the cash switch at 10 positions it earns 18.4% / -33% on the point-in-time list (2017+) vs
17.0% / -29% skipping it at 7, and 11.8% / -30% vs 11.2% / -33% on ST since 1999. It carries the worst single trades (-62%).
  -20% to -40%: 2nd dip below RSI 35 (lower close, RSI not lower), then RSI back above 35 on a close-to-close day of 4%+ and 1.5x the stock's 60d daily std
  (the 1.5x floor: 19.4% vs 18.4% PIT, 11.8% / -26% vs -30% ST at 10 positions; pure k x std wins PIT only)
  -40% to -50%: same at RSI 30
  -50% or more: RSI first below 25
  SPY/QQQ -30% or more: 2nd dip below RSI 30
WATCH = a 2nd-dip divergence in the last 10 sessions, still waiting for the 4%+ day (check near 15:50).
BUY lines show the signal day's volume vs its prior 50-day average; 4%-day signals under 1.3x are marked LOW VOL here and
skipped by the live sleeve since 2026-12-29: on ST 1999+ the 4% day with volume >= 1.3x earned +5.5% / +5.6% per trade (1999-2020 / 2021+) vs +2.8% / +1.7% under
1.3x (engine/RESEARCH_LOG.md 2026-12-22, daysize / predloss; top-100 check 2026-12-29).
Stocks firing also get their own 30d ATM IV vs its peak 5-45 sessions earlier (ThetaData EOD chains, through yesterday; needs
THETADATA_API_KEY): not lower = the better half (2nd dip < 30 + 4% day 2020+: 73/41% +10/+20 vs 58/24% when lower).
Universe: ST + this year's point-in-time top 100 (pit_top; needs the DB, else ST only).
Usage: python swing_scanner.py [days back to list, default 5]
"""
import os, sys
import numpy as np, pandas as pd, yfinance as yf

ST = ("AAPL MSFT NVDA GOOGL META V MA CSCO ORCL INTC IBM ADBE CRM AMD QCOM TXN AVGO AMZN TSLA HD MCD NKE SBUX LOW TGT F GM "
      "NFLX DIS CMCSA BRK-B JPM GS MS BAC C WFC AXP UNH JNJ MRK ABBV PFE LLY BMY AMGN GILD TMO ABT MDT CVS XOM CVX PG KO "
      "PEP COST WMT BA CAT GE MMM HON LMT RTX UPS T VZ").split()

up = lambda x, L: (x > L) & (np.r_[np.nan, x[:-1]] <= L)
within = lambda x, k: pd.Series(x).rolling(k, min_periods=1).max().values > 0


def rsi(C, n=14):
    d = C.diff()
    return (100 - 100 / (1 + d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean() / (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean())).values


def div2(c, rs, L, a=5, b=30):
    """2nd dip below L: an earlier dip a-b sessions ago, lower close now, RSI not lower"""
    s = lambda x: pd.Series(np.where(rs <= L, x, np.nan)).shift(a).rolling(b - a, min_periods=1)
    return (rs <= L) & (c < s(c).min().values) & (rs >= s(rs).min().values)


def atm_iv(g, close):
    """30d ATM call IV per session from an EOD chain: nearest 30 DTE (20-45), then nearest ATM"""
    from engine import vol
    g = g[(g.right == "C") & (g.bid > 0)].assign(S=lambda x: x.date.map(close), dte=lambda x: (x.expiration - x.date).dt.days).dropna(subset=["S"])
    g = g[g.dte.between(20, 45)]
    g = g.loc[(g.dte - 30).abs().add((g.strike / g.S - 1).abs() * 1e3).groupby(g.date).idxmin()]
    return pd.Series(vol.implied_vol((g.bid + g.ask).values / 2, g.S.values, g.strike.values, g.dte.values / 365, "C"), g.date.values).dropna()


def iv_check(t):
    from engine import data
    tk, f = t.replace("-", "."), pd.Timestamp.today().normalize()
    try:
        s = atm_iv(pd.concat([data.chain_eod(tk, y) for y in sorted({(f - pd.Timedelta(days=70)).year, f.year})]), data.bars(tk, f"{f.year - 1}-01-01").close)
        s = s[s.index > f - pd.Timedelta(days=70)]
        peak = s.iloc[-46:-5].max()
        return f"{t:<6} IV {s.iloc[-1]:.0%} on {s.index[-1]:%m-%d} vs peak {peak:.0%} 5-45 sessions before: " + ("lower (weaker)" if s.iloc[-1] < peak else "NOT lower (better)")
    except Exception as x:
        return f"{t:<6} IV n/a: {str(x)[:80]}"


def pit_top(n=100):
    """{year: top n US names by the prior year's average dollar volume, $5B+ revenue that year, ETFs out} (DB candles + financial reports)"""
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
    import django
    django.setup()
    from django.db import connection
    with connection.cursor() as cur:
        cur.execute("""select ticker, extract(year from date)::int, avg(close * volume) from core_candle where interval = '1d'
                       group by 1, 2 having count(*) > 150""")
        dv = pd.DataFrame(cur.fetchall(), columns=["t", "y", "dv"])
        # impossible avail_dates (< period_end+10d) moved to period_end+45d, as pit_fundamentals.repaired_avail_dates
        # shortcut: always the 45d quarterly floor (annual reporters get 120d there); use the Python repair if it matters
        cur.execute("""select ticker, extract(year from case when avail_date < period_end + 10 then period_end + 45 else avail_date end)::int,
                       sum(revenue) from core_financialreport where avail_date is not null
                       group by 1, 2 having sum(revenue) >= 5e9""")
        big = {(t, y) for t, y, _ in cur.fetchall()}
    etf = {"SPY", "QQQ", "IWM", "DIA", "TLT", "GLD", "EEM", "XLF", "HYG", "LQD", "EFA", "SLV", "USO", "VXX", "UVXY", "SQQQ", "TQQQ", "SOXL", "XLE", "GDX", "SMH",
           "XLK", "XLV", "XLI", "XLU", "XLP", "XLY", "XBI", "KRE", "IEF", "SH", "SPXL", "SPXS", "TNA", "TZA", "VOO", "IVV", "VTI", "FXI", "EWZ", "SDS", "SSO", "UPRO"}
    dup = {"GOOG", "FOX", "NWS", "BRK-A"}                    # second share class: same company, would double the position
    dv = dv[~dv.t.isin(etf | dup) & np.array([(t, y) in big for t, y in zip(dv.t, dv.y)])]
    top = {y + 1: set(g.nlargest(n, "dv").t) for y, g in dv.groupby("y")}
    return top


def pit_universe(top, start="2016-01-01"):
    """(X, live) for pit_top's names: DB daily closes (split-adjusted; delisted names kept, which yfinance drops) with
    "-" tickers, and the year-by-year membership mask (years past the data skipped)"""
    from core.models import Candle
    c = pd.DataFrame(list(Candle.objects.filter(ticker__in={t for s in top.values() for t in s}, interval="1d", date__gte=start)
                          .values_list("ticker", "date", "close")), columns=["t", "d", "c"])
    X = c.pivot(index="d", columns="t", values="c").astype(float).rename(columns=lambda t: t.replace(".", "-"))
    X.index = pd.to_datetime(X.index)
    live = pd.DataFrame(False, X.index, X.columns)
    for y, s in top.items():
        if y <= X.index[-1].year:
            live.loc[str(y), [t.replace(".", "-") for t in s if t.replace(".", "-") in X]] = True
    return X, live & X.notna()


VOL_MIN = 1.3
VOL_SKIP_FROM = pd.Timestamp("2026-12-29")   # low-volume trades triggered before this day may already be held: keep listing their exits


def vol_ratio(V, d):
    """signal-day volume / mean of the 50 sessions before it (None if unknown)"""
    V = V.dropna(); d = pd.Timestamp(d)
    if d not in V.index:
        return None
    i = V.index.get_loc(d)
    base = V.iloc[max(0, i - 50):i]
    return float(V.iloc[i] / base.mean()) if len(base) >= 20 and base.mean() > 0 else None


def low_vol(k, vr):
    """4%-day BUY signal on volume under VOL_MIN (unknown volume is not low)"""
    return k.startswith("BUY") and "4% day" in k and vr is not None and vr < VOL_MIN


def skip_low_vol(k, V, d, trigger):
    """live sleeve: drop this signal of day d? trigger = the day of its pullback close, None while waiting"""
    return low_vol(k, vol_ratio(V, d)) and (trigger is None or trigger >= VOL_SKIP_FROM)


def vol_note(k, vr):
    """text for a scanner line: volume ratio, and LOW VOL on 4%-day BUY signals under VOL_MIN"""
    if vr is None:
        return "vol n/a"
    return f"vol {vr:.2f}x" + (f"  LOW VOL (<{VOL_MIN}x, weaker: the live sleeve skips it)" if low_vol(k, vr) else "")


def scan(t, C, back, day=.04, day30=None, L35=35, L30=30, a=5, b=30, w=10, volk=1.5):
    """day30, L35, L30, a/b (earlier dip a-b sessions back), w (4% day within w sessions): research knobs (swing_pit.py env); labels stay the playbook's"""
    c, rs = C.values, rsi(C)
    dd = c / C.rolling(252, min_periods=1).max().values - 1
    ret = c / np.r_[np.nan, c[:-1]] - 1
    vol = float(os.environ.get("VOLK", volk)) * pd.Series(ret).rolling(60).std().shift().values   # up-day must also beat volk x the 60d daily std
    day, day30 = np.fmax(day, vol), np.fmax(day30 or day, vol)
    if t in ("SPY", "QQQ"):
        e = pd.Series(np.where(rs <= 30, 1., np.nan)).shift(5).rolling(25, min_periods=1).count().values > 0   # earlier dip 5-30 sessions ago
        rules = {"BUY 2nd dip < 30": (dd <= -.3) & e & (rs < 30) & (np.r_[np.nan, rs[:-1]] >= 30)}
        watch = np.zeros(len(c), bool)
    else:
        d35, d30 = div2(c, rs, L35, a, b), div2(c, rs, L30, a, b)
        rules = {"BUY 2nd dip < 35 + 4% day": (dd <= -.2) & (dd > -.4) & within(d35, w) & up(rs, L35) & (ret >= day),
                 "BUY 2nd dip < 30 + 4% day": (dd <= -.4) & (dd > -.5) & within(d30, w) & up(rs, L30) & (ret >= day30),
                 "BUY RSI first < 25": (dd <= -.5) & (rs < 25) & (np.r_[np.nan, rs[:-1]] >= 25)}
        watch = (dd <= -.2) & np.where(dd > -.4, within(d35, 10) & (rs <= 35), within(d30, 10) & (rs <= 30))
    if os.environ.get("NEW"):   # research: an extra rule as a numpy expression on c/rs/dd/ret/C
        rules["BUY new"] = eval(os.environ["NEW"], dict(np=np, pd=pd, c=c, rs=rs, dd=dd, ret=ret, C=C))
    out = [(C.index[i].date(), t, k, dd[i], rs[i], ret[i]) for k, m in rules.items() for i in np.flatnonzero(m[-back:]) + len(c) - back]
    if watch[-1]:
        out.append((C.index[-1].date(), t, "WATCH 2nd dip, waiting for 4% day", dd[-1], rs[-1], ret[-1]))
    return out


if __name__ == "__main__":
    back = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    try:   # this year's point-in-time top 100 on top of ST (swing_pit.py: same rules, same edge)
        U = sorted(set(ST) | {t.replace(".", "-") for t in pit_top()[pd.Timestamp.today().year]})
    except Exception as x:
        print(f"PIT list n/a ({str(x)[:60]}), ST only")
        U = list(ST)
    px = yf.download(U + ["SPY", "QQQ"], period="2y", auto_adjust=True, progress=False, group_by="ticker")
    rows = [r for t in U + ["SPY", "QQQ"] if px[t].Close.count() > 30 for r in scan(t, px[t].Close.dropna(), back)]
    print(f"last close {px.index[-1].date()}")
    s = px["SPY"].Close.dropna()
    print(f"SPY {s.iloc[-1] / s.rolling(200).mean().iloc[-1] - 1:+.1%} vs its 200d: idle cash " + ("in SPY" if s.iloc[-1] > s.rolling(200).mean().iloc[-1] else "held as cash"))
    if not rows:
        print("nothing firing")
    for d, t, k, dd, r, x in sorted(rows):
        print(f"{d}  {t:<6} {k:<36} drop {dd:+.0%}  RSI {r:4.1f}  day {x:+.1%}  {vol_note(k, vol_ratio(px[t].Volume, d))}")
    if os.environ.get("THETADATA_API_KEY"):
        for t in sorted({r[1] for r in rows} - {"SPY", "QQQ"}):
            print(iv_check(t))
