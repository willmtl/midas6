#!/usr/bin/env python3
"""COVERED CALLS + BOTTOM BUYING on today's top-20 US megacaps (survivor list: they all recovered).
A  call timing  (BS off rv63, 2016-now): sell a +B% call every cycle only when the gate is open —
   always | rally15/30 (up >= G off the 6m low) | recovered (a >=10% dip in the last 6m is back
   to its pre-dip high). Compounded covered vs hold, per name.
B  expiry length: same, cycles of 5/10/21/32 trading days.
C  bottom buying: drawdown from the 252d high first crosses 30/40% -> lump vs thirds (0/+21/+42d)
   vs wait-for-turn (first day up over 21d) vs put entry (monthly 5%-OTM CSPs until assigned).
D  real prices: same covered cycles priced off cached Polygon OPRA closes (2022-10..2025-12,
   monthly anchors, 7/30/45 DTE) + real/BS premium ratio + an ivrich gate (ATM IV > rv21).
Run:  deck-stack exec celery-worker -- python -u /app/cc_top20_study.py
"""
import os, sys, json
sys.path.insert(0, "/app")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import numpy as np, pandas as pd, requests
from math import log, sqrt, exp, erf
from core.models import Candle

TOP20 = ["AAPL", "MSFT", "NVDA", "GOOGL", "AMZN", "META", "AVGO", "TSLA", "BRK-B", "JPM",
         "LLY", "V", "WMT", "XOM", "UNH", "MA", "ORCL", "COST", "NFLX", "HD"]
OPRA_DIR = os.environ.get("OPRA_DIR", "/app/.data/studies/wheel_opra")
RAW_DIR = os.environ.get("RAW_DIR", "/app/.data/studies/raw_close")
FRIC = 0.05                     # haircut on every premium sold (bid/ask)
BUFS = (0.05, 0.10, 0.15, 0.20)
GATES = ("always", "rally15", "rally30", "recovered")
N = lambda x: 0.5 * (1 + erf(x / sqrt(2)))


def bs_call(S, K, T, v, r=0.04):
    if T <= 0 or v <= 0:
        return max(S - K, 0.0)
    d1 = (log(S / K) + (r + v * v / 2) * T) / (v * sqrt(T))
    return S * N(d1) - K * exp(-r * T) * N(d1 - v * sqrt(T))


def bs_put(S, K, T, v, r=0.04):
    return bs_call(S, K, T, v, r) - S + K * exp(-r * T)


def implied_vol(price, S, K, T):
    lo, hi = 0.01, 5.0
    if not (bs_call(S, K, T, lo) < price < bs_call(S, K, T, hi)):
        return None
    for _ in range(50):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if bs_call(S, K, T, m) < price else (lo, m)
    return (lo + hi) / 2


def gate_open(c, i, gate):
    if gate == "always":
        return True
    if i < 252:
        return False
    if gate.startswith("rally"):
        return c[i] / c[i - 126:i + 1].min() - 1 >= int(gate[5:]) / 100
    j = i - 126 + int(np.argmin(c[i - 126:i + 1]))          # recovered: the 6m low's pre-dip high is back
    pre = c[max(0, j - 126):j + 1].max()
    return j < i and 1 - c[j] / pre >= 0.10 and c[i] >= pre


def rv(c, n):
    lr = np.diff(np.log(c), prepend=np.nan)
    return pd.Series(lr).rolling(n).std().to_numpy() * sqrt(252)


def raw_close(tk):
    """Unadjusted Polygon daily closes 2022-09..2026-01 (cached): Candle closes are split-adjusted, option strikes are not."""
    fp = os.path.join(RAW_DIR, f"{tk}.json")
    if not os.path.exists(fp):
        r = requests.get(f"https://api.polygon.io/v2/aggs/ticker/{tk.replace('-', '.')}/range/1/day/2022-09-01/2026-01-31",
                         params=dict(adjusted="false", limit=50000, apiKey=os.environ["POLYGON_API_KEY"]), timeout=60).json()
        os.makedirs(RAW_DIR, exist_ok=True)
        _tmp = str(fp) + ".tmp"
        json.dump({str(pd.Timestamp(b["t"], unit="ms").date()): b["c"]   # UTC date: recent bars carry t=02:00 UTC
                   for b in r.get("results", [])}, open(_tmp, "w"))
        os.replace(_tmp, fp)
    d = json.load(open(fp))
    return pd.Series(d.values(), index=pd.to_datetime(list(d.keys())), dtype=float)


def option_spots(c, i, x, raw):
    """Raw (S0, ST) for option math, or None when missing or a split lands inside the cycle."""
    S0, ST = raw[i], raw[x]
    if not (S0 > 0 and ST > 0) or abs((ST / S0) / (c[x] / c[i]) - 1) > 0.2:
        return None
    return S0, ST


def part_ab(px):
    rows = []
    for D in (5, 10, 21, 32):
        for B in BUFS:
            for g in GATES:
                diffs, sold, called = [], 0, 0
                for tk, c in px.items():
                    v = rv(c, 63)
                    cov = hold = 1.0
                    idx = range(252, len(c) - D, D)
                    for i in idx:
                        S0, ST = c[i], c[i + D]
                        rc = rh = ST / S0
                        if gate_open(c, i, g):
                            K = S0 * (1 + B)
                            prem = bs_call(S0, K, D / 252, v[i]) * (1 - FRIC)
                            rc = (ST + prem - max(ST - K, 0)) / S0
                            sold += 1; called += ST > K
                        cov *= rc; hold *= rh
                    yrs = len(idx) * D / 252
                    diffs.append(100 * (cov ** (1 / yrs) - hold ** (1 / yrs)))
                rows.append(dict(D=D, B=B, gate=g, cagr_diff=round(float(np.mean(diffs)), 2),
                                 beat=int(sum(d > 0 for d in diffs)), sold=sold,
                                 called_pct=round(100 * called / max(sold, 1))))
    return pd.DataFrame(rows)


def part_c(px):
    rows = []
    for T in (0.30, 0.40):
        for tk, c in px.items():
            v, armed = rv(c, 63), True
            for i in range(252, len(c) - 252):
                dd = 1 - c[i] / c[i - 252:i + 1].max()
                if dd < 0.10:
                    armed = True
                if not (armed and dd >= T):
                    continue
                armed = False
                for H in (126, 252):
                    e = i + H
                    lump = c[e] / c[i] - 1
                    thirds = sum(c[e] / c[i + k] for k in (0, 21, 42)) / 3 - 1
                    k = next((k for k in range(i + 1, i + 127) if c[k] > c[k - 21]), i + 126)
                    turn = c[e] / c[k] - 1
                    cash, sh, j = 1.0, 0.0, i                        # put entry, per $1 of cash
                    while sh == 0 and j + 21 <= e:
                        K = c[j] * 0.95
                        cash += cash / K * bs_put(c[j], K, 21 / 252, v[j]) * (1 - FRIC)
                        if c[j + 21] < K:
                            sh, cash = cash / K, 0.0
                        j += 21
                    rows.append(dict(T=T, H=H, tk=tk, date=str(px.dates[tk][i].date()), lump=lump,
                                     thirds=thirds, turn=turn, put=sh * c[e] + cash - 1))
    return pd.DataFrame(rows)


def part_d(px):
    rows = []
    for tk, c in px.items():
        fp = os.path.join(OPRA_DIR, f"{tk}.jsonl")
        if not os.path.exists(fp):
            continue
        dates = px.dates[tk]
        v21, v63 = rv(c, 21), rv(c, 63)
        raw = raw_close(tk).reindex(dates).to_numpy(float)
        recs = [json.loads(l) for l in open(fp) if l.strip()]
        for r in recs:
            if r["right"] != "call" or not r["band"]:
                continue
            i = int(dates.searchsorted(pd.Timestamp(r["entry_date"])))
            x = int(dates.searchsorted(pd.Timestamp(r["expiry"]), side="right")) - 1
            if i < 252 or x <= i or x >= len(c) or pd.Timestamp(r["expiry"]) > dates[-1]:   # unexpired at data end: no settle
                continue
            sp = option_spots(c, i, x, raw)
            if not sp:
                continue
            S0, ST = sp
            T = (pd.Timestamp(r["expiry"]) - pd.Timestamp(r["entry_date"])).days / 365
            quotes = {}
            for b in r["band"]:                      # same-day option close only: no post-entry info
                q = [p for d, p in b["series"] if d == str(dates[i].date())]
                if q:
                    quotes[b["strike"]] = q[0]
            if not quotes:
                continue
            atm = min(quotes, key=lambda k: abs(k - S0))
            iv = implied_vol(quotes[atm], S0, atm, T) if abs(atm / S0 - 1) < 0.03 else None
            for B in BUFS:
                K = min(quotes, key=lambda k: abs(k - S0 * (1 + B)))
                if abs(K / S0 - 1 - B) > 0.025:
                    continue
                prem = quotes[K]
                if prem > bs_call(S0, K, T, 3 * v63[i]):   # split-unadjusted strikes / stale prints
                    continue
                rh = c[x] / c[i] - 1                     # price return (split-adjusted closes); option legs on raw prices
                rc = rh + (prem * (1 - FRIC) - max(ST - K, 0)) / S0
                bs = bs_call(S0, K, T, v63[i])
                gates = [g for g in GATES if gate_open(c, i, g)]
                if iv and iv > v21[i]:
                    gates.append("ivrich")
                for g in gates:
                    rows.append(dict(tk=tk, d=r["entry_date"], K=K, S0=S0, ST=ST, prem=prem, dte=r["dte"], B=B, gate=g, excess=rc - rh,
                                     called=ST > K, prem_pct=prem / S0,
                                     ratio=prem / bs if bs > 0.01 else np.nan))
    return pd.DataFrame(rows)


class Px(dict):
    pass


def main():
    big = pd.DataFrame.from_records(list(Candle.objects.filter(ticker__in=TOP20, interval="1d")
                                         .values_list("ticker", "date", "close")), columns=["tk", "date", "Close"])
    big["date"] = pd.to_datetime(big["date"])
    cds = {tk: g.sort_values("date").set_index("date") for tk, g in big.groupby("tk")}
    px = Px({tk: df["Close"].to_numpy(float) for tk, df in cds.items()})
    px.dates = {tk: df.index for tk, df in cds.items()}
    print("names", len(px), "from", min(d[0] for d in px.dates.values()).date())

    ab = part_ab(px)
    print("\n== A/B covered vs hold, BS off rv63: mean CAGR diff (pp/yr), names beating hold /20 ==")
    print(ab.pivot_table(index=["D", "gate"], columns="B", values="cagr_diff").round(2).to_string())
    print(ab.pivot_table(index=["D", "gate"], columns="B", values="beat").to_string())
    print(ab.pivot_table(index=["D", "gate"], columns="B", values="called_pct").to_string())

    cc = part_c(px)
    print("\n== C bottom buying: events, mean / median / %>0 / worst (%) ==")
    for (T, H), g in cc.groupby(["T", "H"]):
        print(f"dd>={T:.0%} hold {H}d  events={len(g)}")
        for m in ("lump", "thirds", "turn", "put"):
            s = 100 * g[m]
            print(f"   {m:7s} mean {s.mean():6.1f}  med {s.median():6.1f}  win {100*(s>0).mean():4.0f}%  worst {s.min():6.1f}")
    print(cc[cc.H == 252].groupby("T")["tk"].apply(lambda s: ",".join(sorted(set(s)))).to_string())

    dd = part_d(px)
    print("\n== D real OPRA prices: mean excess per cycle (pp, covered - hold), n cycles ==")
    print(dd.pivot_table(index=["dte", "gate"], columns="B", values="excess", aggfunc="mean").mul(100).round(2).to_string())
    print(dd.pivot_table(index=["dte", "gate"], columns="B", values="excess", aggfunc="size").to_string())
    print("real/BS(rv63) premium ratio, median:")
    print(dd[dd.gate == "always"].pivot_table(index="dte", columns="B", values="ratio", aggfunc="median").round(2).to_string())
    print("premium % of spot, mean:")
    print(dd[dd.gate == "always"].pivot_table(index="dte", columns="B", values="prem_pct", aggfunc="mean").mul(100).round(2).to_string())


if __name__ == "__main__":
    main()
