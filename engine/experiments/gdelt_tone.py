"""GDELT 1.0 daily event files (data.gdeltproject.org/events, 2017+): per day, article-weighted AvgTone and article count
of events located in the US (ActionGeo_CountryCode "US") and of all events. A day's file closes after the US session,
so it trades the next session. Pre-registered, chosen on 2017-2020, checked 2021+:
  A. QQQ timing: hold QQQ (open-to-open) when the 20-day tone is above (or below) its trailing 250-day median, else cash.
  B. Tone shock: tone z-score vs the trailing 60 days < -2 or > +2 (article count z likewise): long QQQ for 21 sessions.
  C. Flagship leverage: 2x in months whose prior-month tone is above / below its trailing 12-month median, 6%/yr borrow,
     vs constant leverage at the same mean.
  deck-stack exec backend -- python -m engine.experiments.gdelt_tone"""
import concurrent.futures as cf, io, json, urllib.request, zipfile
import numpy as np
import pandas as pd
from engine import data
from engine.metrics import stats


def day(d):
    def build():
        try:
            z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(urllib.request.Request(
                f"http://data.gdeltproject.org/events/{d:%Y%m%d}.export.CSV.zip", headers={"User-Agent": "Mozilla/5.0"}), timeout=300).read()))
        except Exception:
            return pd.DataFrame(columns=["tone", "arts", "tone_us", "arts_us"])
        x = pd.read_csv(z.open(z.namelist()[0]), sep="\t", header=None, usecols=[33, 34, 51], dtype={51: str}, on_bad_lines="skip")
        u = x[x[51] == "US"]
        w = lambda y: (y[33] * y[34]).sum() / y[33].sum()
        return pd.DataFrame([dict(tone=w(x), arts=x[33].sum(), tone_us=w(u), arts_us=u[33].sum())])
    return data._cached(f"gdelt/day/{d:%Y%m%d}", build)


def sh(r):
    return r.mean() / r.std() * 252 ** .5


def main():
    days = pd.date_range("2016-09-01", pd.Timestamp.today() - pd.Timedelta(days=2))
    with cf.ThreadPoolExecutor(4) as ex:
        g = pd.concat([f.assign(d=d) for d, f in zip(days, ex.map(day, days)) if len(f)]).set_index("d")
    print(f"{len(g)} days of GDELT")
    q = data.bars("QQQ", "2016-09-01")
    q.index = pd.to_datetime(q.index).tz_localize(None).normalize()
    oo = (q.open.shift(-1) / q.open - 1).dropna()             # held from day t's open to t+1's open
    sess = oo.index
    # signal known after day d's file: first trades the session after d
    f = g.reindex(pd.date_range(g.index.min(), sess.max())).ffill()
    sig = f.shift(1).reindex(sess)                              # value of the calendar day before the session
    rows = []
    cut, oos = "2020-12-31", "2021-01-01"
    for col in ("tone", "tone_us", "arts", "arts_us"):
        s = sig[col]
        m20 = s.rolling(20).mean()
        above = m20 > m20.rolling(250).median()
        for nm, on in ((f"A {col} 20d above", above), (f"A {col} 20d below", ~above & m20.rolling(250).median().notna())):
            r = oo * on
            rows.append((nm, sh(r[:cut]), r[:cut].mean() * 252, sh(r[oos:]), r[oos:].mean() * 252, on[oos:].mean()))
        z = (s - s.rolling(60).mean()) / s.rolling(60).std()
        for nm, ev in ((f"B {col} z<-2", z < -2), (f"B {col} z>+2", z > 2)):
            on = ev.astype(float).rolling(21, min_periods=1).max().fillna(0).astype(bool)
            r = oo * on
            rows.append((nm, sh(r[:cut]), r[:cut].mean() * 252, sh(r[oos:]), r[oos:].mean() * 252, on[oos:].mean()))
    t = pd.DataFrame(rows, columns=["rule", "is_sh", "is_ret", "oos_sh", "oos_ret", "oos_in"]).sort_values("is_sh", ascending=False)
    pd.set_option("display.width", 200)
    print(t.to_string(index=False, float_format=lambda v: f"{v:+.2f}"))
    print(f"QQQ buy-hold open-to-open: IS Sharpe {sh(oo[:cut]):.2f} ret {oo[:cut].mean() * 252:+.2f}; OOS Sharpe {sh(oo[oos:]):.2f} ret {oo[oos:].mean() * 252:+.2f}")
    M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
    base = pd.Series({pd.Timestamp(m["date"]): m["basket_ret"] for m in M}).sort_index()
    fm = base.index.to_period("M")
    fd = pd.Series(base.index, index=fm)                        # formation date of each month
    for col in ("tone", "tone_us", "arts_us"):
        # month M's tone = files known by M's formation close (a day's file lands the next day), same lag every month
        # (was: calendar-month mean ffilled by its month-end label, so months formed before the 31st used M-1 and
        # month-end formations saw the formation day's own file)
        lag = g[col].shift(1, freq="D")
        p = lag.index.to_period("M")
        cut = fd.reindex(p).values
        ok = pd.isna(cut) | (lag.index.values <= cut)
        mo = lag[ok].groupby(p[ok]).mean()
        hi = pd.Series((mo > mo.rolling(12, min_periods=6).median().shift()).reindex(fm).fillna(False).astype(bool).values, base.index)
        for nm, l in (("above", hi), ("below", ~hi)):
            L = 1 + l.astype(float)
            for per, sl in (("2017-2020", slice("2017", "2020")), ("2021+", slice("2021", None))):
                b, lv = base[sl], L[sl]
                out = []
                for lab, x in (("timed", lv), ("const", lv * 0 + lv.mean())):
                    r = x * b - (x - 1) * .06 / 12
                    s = stats(pd.concat([pd.Series(1.0, [r.index[0] - pd.DateOffset(months=1)]), (1 + r).cumprod()]))   # keep month one
                    out.append(f"{lab} CAGR {s['cagr']:+.1%} Sh {r.mean() / r.std() * 12 ** .5:.2f} DD {s['max_dd']:+.1%}")
                print(f"C {col} 2x {nm:5} {per:9} lev {lv.mean():.2f} | " + " | ".join(out))


if __name__ == "__main__":
    main()
