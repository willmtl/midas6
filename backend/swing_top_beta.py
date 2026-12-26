#!/usr/bin/env python3
"""4% SWING ON TOP-BETA STOCKS (user: "also test the 4% swing on top-beta stocks", 2026-12-26).
Playbook swing trades with a '+ 4% day' rule (swing_dump.py output, entry k0). Each trade's stock gets its trailing 252-session
beta vs SPY at the month-end before entry, ranked inside its GICS sector roster (sector_pe_bottom_members.json: today's rosters
+ delisted, so the rank pool has mild survivorship). Compare top-beta trades with the rest; also raw beta terciles.
Run: deck-stack exec backend -- sh -c 'python -u swing_top_beta.py _in/swing_trades.csv _in/sector_pe_bottom_members.json'"""
import os, sys, json
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import pandas as pd
from core.models import Candle

SECT = ["Communication Services", "Consumer Discretionary", "Consumer Staples", "Energy", "Financials", "Healthcare",
        "Industrials", "Technology", "Materials", "Real Estate", "Utilities"]
t = pd.read_csv(sys.argv[1], parse_dates=["d_in"])
t = t[(t.entry == "k0") & t.rule.str.contains("4% day")]
mem = {s: set(v) for s, v in json.load(open(sys.argv[2])).items() if s in SECT}
t["sec"] = t.t.map(lambda n: ([s for s in mem if n in mem[s]] + [None])[0] if sum(n in v for v in mem.values()) == 1 else None)
t = t.dropna(subset=["sec"])
names = sorted(set().union(*mem.values()) | {"SPY"})
c = pd.DataFrame(list(Candle.objects.filter(ticker__in=names, interval="1d", date__gte="2015-06-01").values_list("ticker", "date", "close")),
                 columns=["t", "d", "c"])
px = c.assign(d=pd.to_datetime(c.d), c=c.c.astype(float)).pivot_table(index="d", columns="t", values="c").pct_change(fill_method=None)
beta = px.rolling(252, min_periods=200).cov(px.SPY).div(px.SPY.rolling(252).var(), axis=0).resample("ME").last()
m = t.d_in.dt.to_period("M").dt.to_timestamp("M") - pd.offsets.MonthEnd(1)
t["beta"] = [beta.at[mm, n] if n in beta else float("nan") for mm, n in zip(m, t.t)]
t["pct"] = [beta.loc[mm, [x for x in mem[s] if x in beta]].rank(pct=True).get(n, float("nan")) for mm, s, n in zip(m, t.sec, t.t)]
t["top1"] = [beta.loc[mm, [x for x in mem[s] if x in beta]].idxmax() == n for mm, s, n in zip(m, t.sec, t.t)]
print(f"4% day trades with sector + beta: {t.beta.notna().sum()} ({t.d_in.min().date()}..{t.d_in.max().date()})")
t = t.dropna(subset=["beta", "pct"])


def row(g, lab):
    r = g.r * 100
    return dict(group=lab, n=len(r), mean=r.mean(), median=r.median(), hit=(r > 0).mean() * 100, big_win=(r >= 19.9).mean() * 100,
                bad=(r <= -15).mean() * 100, mean_no_top5=r.drop(r.nlargest(5).index).mean() if len(r) > 5 else float("nan"),
                mean_17_23=r[g.d_in < "2024"].mean(), mean_24=r[g.d_in >= "2024"].mean(), beta=g.beta.median())


q = t.beta.quantile([1 / 3, 2 / 3]).values
rows = [row(t, "all"), row(t[t.top1], "top-beta stock of its sector"),
        row(t[t.pct >= .9], "top 10% beta in sector"), row(t[t.pct < .9], "rest (below top 10%)"),
        row(t[t.pct >= .75], "top 25% beta in sector"), row(t[t.pct < .5], "bottom half beta in sector"),
        row(t[t.beta >= q[1]], "raw beta top third"), row(t[t.beta < q[0]], "raw beta bottom third")]
pd.set_option("display.width", 220)
print(pd.DataFrame(rows).round(2).to_string(index=False))
# ❌ 2026-12-26 no edge (engine/reports/top_beta_sector.md): top 10% beta in sector mean 5.3% vs 7.8% rest, 2.8% without top 5, bad
# tail 5.7% vs 1.3%; halves flip (2017-23 3.9% vs 8.9%, 2024+ 9.9% vs 3.0%, n 35). Top-beta stock of its sector: 4 trades. Raw terciles 6.8% vs 7.8%.
