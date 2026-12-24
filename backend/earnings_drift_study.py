#!/usr/bin/env python3
"""PRE-EARNINGS DRIFT, full universe (user: "do all 3" after cc_earnings_study found +1.23pp vs SPY on the top 20).
Every US report in EODHD's earnings calendar 2010+ (delisted names included: the calendar is as-of, prices are every
Candle ticker): buy at close t-21, sell at close t-1 (t = first session on/after the report date), minus SPY.
Control = the 20 sessions before that (t-41 -> t-21), same names: drift must beat the name's own normal excess.
Combo: the name sits in a sector the P/E bottom scan flagged (bottom at the last month-end before entry, or in the
6 months before) -- rosters from sector_pe_bottom_scan (its members json + csv).
Filters: close >= $5 and 20d median dollar volume >= $1M at entry; returns capped to [-90%, +200%] (bad prints).
t-stats on monthly means (events cluster in earnings season).
Run:  deck-stack exec celery-worker -- env DATA_DIR=/app/.scan python -u /app/earnings_drift_study.py
"""
import os, sys, json, time
sys.path.insert(0, "/app")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import numpy as np, pandas as pd
from api.tasks import _eodhd_get
from core.models import Candle

DATA = os.environ.get("DATA_DIR", "/app/.data")
LEAD = 20


def calendar():
    """{month: [(tk, report)]} cached per month; a failed month (429) is retried, never cached empty."""
    fp = f"{DATA}/earnings_calendar.json"
    cal = json.load(open(fp)) if os.path.exists(fp) else {}
    for m in pd.date_range("2010-01-01", "2026-11-30", freq="MS"):
        k = str(m.date())[:7]
        for i in range(6):
            if k in cal:
                break
            d = _eodhd_get("calendar/earnings", **{"from": str(m.date()), "to": str((m + pd.offsets.MonthEnd()).date())})
            if d is None:                                # _eodhd_get swallows 429 into None: back off
                time.sleep(10 * (i + 1))
                continue
            cal[k] = sorted({(e["code"][:-3], e["report_date"]) for e in d.get("earnings", [])
                             if e["code"].endswith(".US") and e.get("actual") is not None})
            if m + pd.offsets.MonthEnd() < pd.Timestamp.now(tz="America/New_York").tz_localize(None).normalize():
                _tmp = str(fp) + ".tmp"
                json.dump(cal, open(_tmp, "w"))            # never cache an unfinished month (later prints would be lost)
                os.replace(_tmp, fp)
            print(k, len(cal[k]), flush=True)
        if k not in cal:
            sys.exit(f"calendar {k} still failing")
    return pd.DataFrame([e for v in cal.values() for e in v], columns=["tk", "report"])


def tstat(s, months):
    m = s.groupby(months).mean()
    return f"{100*s.mean():+6.2f}%  med {100*s.median():+5.2f}  win {100*(s>0).mean():3.0f}%  t={m.mean()/(m.std()/np.sqrt(len(m))):5.1f}  n={len(s)}"


def main():
    ev = calendar()
    spy = pd.Series(dict(Candle.objects.filter(ticker="SPY", interval="1d", date__gte="2009-06-01").values_list("date", "close"))).sort_index()
    sess = pd.to_datetime(spy.index)
    have = set(Candle.objects.filter(interval="1d").values_list("ticker", flat=True).distinct())
    ev = ev[ev.tk.isin(have) & (ev.report >= "2010-03-01")]
    ev["t"] = sess.searchsorted(pd.to_datetime(ev.report))
    ev = ev[(ev.t - 1 - 2 * LEAD >= 0) & (ev.t < len(sess))]
    print(f"events {len(ev)}  names {ev.tk.nunique()}  (candle tickers {len(have)})", flush=True)
    s = spy.to_numpy(float)
    rows, tks = [], sorted(ev.tk.unique())
    for n in range(0, len(tks), 300):
        batch = tks[n:n + 300]
        px = pd.DataFrame.from_records(list(Candle.objects.filter(ticker__in=batch, interval="1d", date__gte="2009-06-01")
                                            .values_list("ticker", "date", "close", "volume")), columns=["tk", "date", "c", "v"])
        px["date"] = pd.to_datetime(px.date)
        for tk, g in px.groupby("tk"):
            g = g.drop_duplicates("date").set_index("date").reindex(sess)
            c, dv = g.c.to_numpy(float), (g.c * g.v).rolling(20, min_periods=15).median().to_numpy(float)
            for t in ev.t[ev.tk == tk].to_numpy():
                e, t1, b = t - 1 - LEAD, t - 1, t - 1 - 2 * LEAD
                if not (c[e] >= 5 and dv[e] >= 1e6 and c[t1] > 0 and c[b] > 0):
                    continue
                rows.append((tk, sess[e], min(max(c[t1] / c[e] - 1, -0.9), 2) - (s[t1] / s[e] - 1),
                             min(max(c[e] / c[b] - 1, -0.9), 2) - (s[e] / s[b] - 1), dv[e]))
        print(n, len(rows), flush=True)
    df = pd.DataFrame(rows, columns=["tk", "entry", "drift", "ctrl", "dv"])
    df["month"], df["yr"] = df.entry.dt.to_period("M"), df.entry.dt.year

    members = json.load(open(f"{DATA}/sector_pe_bottom_members.json"))
    sec_of = {}
    for sec, tks_ in members.items():
        for tk in tks_:
            sec_of.setdefault(tk, []).append(sec)
    bt = pd.read_csv(f"{DATA}/sector_pe_bottom_scan.csv", usecols=["month", "sector", "bottom"], parse_dates=["month"])
    bot = bt.pivot_table(index="month", columns="sector", values="bottom", aggfunc="max").fillna(False).astype(bool).sort_index()
    bot6 = bot.rolling(6, min_periods=1).max().astype(bool)
    me = bot.index.searchsorted(df.entry) - 1                     # last month-end strictly before entry
    def flag(tab):
        return [i >= 0 and any(tab.iat[i, tab.columns.get_loc(sc)] for sc in sec_of.get(tk, []) if sc in tab.columns)
                for tk, i in zip(df.tk, me)]
    df["roster"] = [tk in sec_of for tk in df.tk]
    df["bot"], df["bot6"] = flag(bot), flag(bot6)

    print("\n== pre-earnings drift t-21 -> t-1 minus SPY (control = t-41 -> t-21, same names) ==")
    print(f"all          drift {tstat(df.drift, df.month)}")
    print(f"             ctrl  {tstat(df.ctrl, df.month)}")
    print(f"             diff  {tstat(df.drift - df.ctrl, df.month)}")
    df["size"] = df.groupby("yr").dv.transform(lambda x: pd.qcut(x.rank(method="first"), 3, labels=["small", "mid", "large"]))
    for sz, g in df.groupby("size", observed=True):
        print(f"{sz:12s} drift {tstat(g.drift, g.month)}   ctrl {100*g.ctrl.mean():+5.2f}")
    print("\nby year: drift / ctrl (mean %), n")
    print(df.groupby("yr").agg(drift=("drift", lambda x: round(100 * x.mean(), 2)), ctrl=("ctrl", lambda x: round(100 * x.mean(), 2)),
                               n=("drift", "size")).T.to_string())
    print("\n== combo: name in a P/E-bottom sector ==")
    for name, g in (("in a scan roster", df[df.roster]), ("roster, no bottom", df[df.roster & ~df.bot6]),
                    ("bottom now", df[df.bot]), ("bottom within 6m", df[df.bot6])):
        print(f"{name:18s} drift {tstat(g.drift, g.month)}   ctrl {100*g.ctrl.mean():+5.2f}")


if __name__ == "__main__":
    main()
