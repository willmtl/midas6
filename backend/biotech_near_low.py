#!/usr/bin/env python3
"""NEAR-LOW LEAD ON BIOTECH STOCKS (user: "what if we apply this but only to biotech"). Lead from near_atl_timing.py
(sector ETFs): close within 10% of the running all-time low (>= 3y history) + 1y vol >= cut + green DD (engine
indicators.independent().isortino > 0). Here on single biotech stocks: XBI's N-PORT holdings 2019-26 (nport_rosters.json)
+ delisted names whose EODHD industry is Biotechnology (delisted_industry.json). Daily EODHD from 2003; fill t+1 close,
63-session re-entry gap; a name that dies within 12m exits at its last close (no survivorship drop). Excess vs SPY and
vs IBB (biotech beta). Placebo: each name's green-DD series circularly shifted at random.
Shortcut: biotechs that died before 2019 and are missing from delisted_industry.json are not in the universe.
Run: deck-stack exec backend -- sh -c 'DATA_IN=/app/_in python -u biotech_near_low.py'"""
import os, json
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
from api.tasks import _eodhd_get, _eodhd_sym
from core.models import DelistedCompany
from engine import indicators as ind
from engine.config import Config

DATA_IN, BAND, MIN_HIST, COOL, H = os.environ.get("DATA_IN", "/app/.data"), 0.10, 756, 63, 252
live = {t for q in json.load(open(f"{DATA_IN}/nport_rosters.json"))["XBI"].values() for t in q}
dead_bio = {t for t, v in json.load(open(f"{DATA_IN}/delisted_industry.json")).items() if v and "biotech" in str(v.get("ind")).lower()}
sym = dict(DelistedCompany.objects.filter(ticker__in=live | dead_bio).exclude(eodhd_symbol="").values_list("ticker", "eodhd_symbol"))


def daily(t, s=None):
    b = _eodhd_get(f"eod/{s or sym.get(t) or _eodhd_sym(t)}", **{"from": "2003-01-01"})
    b = b if isinstance(b, list) else []
    c = pd.Series({pd.Timestamp(x["date"]): x["adjusted_close"] for x in b if x.get("adjusted_close")}, dtype=float)
    return t, c[c > 0]


with ThreadPoolExecutor(3) as ex:                          # 8 threads hit EODHD 429s
    px = {t: c for t, c in ex.map(daily, sorted(live | dead_bio)) if len(c) > MIN_HIST + 20}
bad = sorted(t for t, c in px.items() if (c.pct_change() > 4).any())   # a 5x one-day jump = unadjusted reverse split
print("dropped, bad data (a day > +400%):", len(bad), bad[:15])
px = {t: c for t, c in px.items() if t not in bad}
spy, ibb, cfg = daily("SPY", "SPY.US")[1], daily("IBB", "IBB.US")[1], Config().stock
print(f"names: XBI rosters {len(live)}, delisted biotech {len(dead_bio)}, with >= 3y daily history {len(px)} "
      f"(of them delisted {len(set(px) & dead_bio)})\n")

S = {}
for t, c in px.items():
    sp = spy.reindex(c.index).ffill()
    alive = c.index[-1] >= spy.index[-1] - pd.Timedelta(days=10)   # still trading at the data end
    S[t] = dict(c=c.values, idx=c.index, alive=alive, spy=sp.values, ibb=ibb.reindex(c.index).ffill().values,
                near=((c <= (1 + BAND) * c.cummin()) & (np.arange(len(c)) >= MIN_HIST)).values,
                green=(ind.independent(c, sp, cfg).isortino > 0).values,
                vol=(c.pct_change().rolling(252).std() * 252 ** 0.5).values)


def trades(mask_fn, green_of=lambda s: s["green"]):
    out = []
    for t, s in S.items():
        m, c, n, i = mask_fn(s, green_of(s)), s["c"], len(s["c"]), 0
        while i < n - 1:
            if m[i]:
                e = i + 1
                if s["alive"] and e + H > n - 1:                 # live name, 12m hold not complete by the data end: no trade
                    break
                k = min(e + H, n - 1)                       # dies within 12m -> exits at its last close
                out.append(dict(name=t, date=s["idx"][i], r=c[k] / c[e] - 1, x=c[k] / c[e] - s["spy"][k] / s["spy"][e],
                                xb=c[k] / c[e] - s["ibb"][k] / s["ibb"][e], died=k < e + H))
                i += COOL
            else:
                i += 1
    return pd.DataFrame(out)


def line(lab, d):
    # 12m holds started in adjacent months overlap: ~1 independent obs per 12 distinct entry months, not 1 per month
    m, o = max(1.0, d.date.dt.to_period("M").nunique() / 12), d.date < "2015"
    print(f"{lab:38s} n {len(d):4d} 12m {d.r.mean() * 100:+6.1f} median {d.r.median() * 100:+6.1f} | vs SPY {d.x.mean() * 100:+6.1f} "
          f"t {d.x.mean() / d.x.std() * np.sqrt(m):4.1f} | vs IBB {d.xb.mean() * 100:+6.1f} | 03-14 {d[o].x.mean() * 100:+6.1f} "
          f"(n {o.sum()}) 15-26 {d[~o].x.mean() * 100:+6.1f} | died {d.died.mean() * 100:3.0f}% | drop best 5 "
          f"{d.sort_values('x').x.iloc[:-5].mean() * 100:+6.1f} | -50% or worse {(d.r <= -0.5).mean() * 100:3.0f}%")


print("returns %, 12m hold; vs SPY / vs IBB = minus the index over the same days")
line("any day (baseline)", trades(lambda s, g: np.ones(len(s["c"]), bool) & (np.arange(len(s["c"])) >= MIN_HIST)))
line("near low", trades(lambda s, g: s["near"]))
line("near low + green DD", trades(lambda s, g: s["near"] & g))
for cut in (0.35, 0.50, 0.70, 1.00):
    line(f"near low + vol >= {cut:.0%}", trades(lambda s, g: s["near"] & (s["vol"] >= cut)))
    real = trades(lambda s, g: s["near"] & (s["vol"] >= cut) & g)
    line(f"near low + vol >= {cut:.0%} + green DD", real)
    rng = np.random.default_rng(0)
    null = [trades(lambda s, g: s["near"] & (s["vol"] >= cut) & g,
                   lambda s: np.roll(s["green"], rng.integers(252, len(s["green"]) - 252))).x.mean() for _ in range(50)]
    print(f"{'':38s} placebo (green DD shifted, 50x): mean vs SPY {np.mean(null) * 100:+.1f}, p {(np.array(null) >= real.x.mean()).mean():.2f}")

# POINT IN TIME: the run above lets a name that entered XBI in 2019+ trade in 2003-18 (it had survived), so the baseline
# beats SPY. Here an entry needs the name in XBI's latest N-PORT roster on or before the entry day (public 60 days after the
# quarter end, as sleeve_sector_value; rosters 2019-26 only).
ros = {pd.Timestamp(q) + pd.Timedelta(days=60): set(v) for q, v in json.load(open(f"{DATA_IN}/nport_rosters.json"))["XBI"].items()}
qs = sorted(ros)
for t, s_ in S.items():
    pos = np.searchsorted(np.array(qs, dtype="datetime64[ns]"), s_["idx"].values, side="right") - 1
    s_["pit"] = np.array([p >= 0 and t in ros[qs[p]] for p in pos])
print(f"\n== POINT IN TIME (in XBI's roster at entry, {qs[0].date()}..), same columns")
line("PIT any day (baseline)", trades(lambda s, g: s["pit"]))
line("PIT near low", trades(lambda s, g: s["pit"] & s["near"]))
line("PIT near low + green DD", trades(lambda s, g: s["pit"] & s["near"] & g))
line("PIT near low + vol >= 70% + green DD", trades(lambda s, g: s["pit"] & s["near"] & (s["vol"] >= 0.7) & g))
null = [trades(lambda s, g: s["pit"] & s["near"] & g, lambda s: np.roll(s["green"], rng.integers(252, len(s["green"]) - 252))).x.mean()
        for _ in range(50)]
real = trades(lambda s, g: s["pit"] & s["near"] & g)
print(f"{'':38s} placebo PIT near low + green DD (50x): mean vs SPY {np.mean(null) * 100:+.1f}, p {(np.array(null) >= real.x.mean()).mean():.2f}")
