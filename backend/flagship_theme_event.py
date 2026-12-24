#!/usr/bin/env python3
"""Three post-hoc risk ideas on the CURRENT flagship trace (flagship_history.json):
  blend_X     fixed X% flagship + (1-X)% SPY every month.
  theme_capN  at most N picks per theme (metals, energy, clean-tech, health); excess picks, in sector-rank
              (list) order, hold SPY in their slot. shortcut: no next-sector refill — that needs the engine.
  event_veto  pick with dilution / going-concern / restatement / auditor / fraud headline in the 30 days before
              the buy date (buy day itself excluded) holds SPY in its slot. shortcut: core_newsitem headlines only (sparse, 2018+).
Stdlib only: python3 -I flagship_theme_event.py <studies_dir> <news.json: [{ticker,d,title}]>
"""
import os
import json, sys, re, math, statistics as st
from datetime import date, timedelta
from pathlib import Path

STUDIES, NEWS = Path(sys.argv[1]), sys.argv[2]
THEMES = {
    "metals": {"Silver", "Gold", "Copper Miners", "Rare Earth & Critical Minerals", "Lithium & Battery", "Uranium",
               "Steel", "Platinum", "Metals & Mining", "Materials"},
    "energy": {"Oil", "Energy", "MLPs & Pipelines", "Natural Gas", "Oil Services"},
    "clean": {"Solar", "Hydrogen", "Clean Energy", "Wind"},
    "health": {"Biotech", "Genomics", "Psychedelics", "Cannabis", "Healthcare", "Medtech", "Pharma"},
}
THEME_OF = {s: t for t, ss in THEMES.items() for s in ss}
# the 'offering' regex of compute_news_category.py, plus balance-sheet / accounting red flags
BAD = re.compile(
    r"\b(public|secondary|registered direct|private) offering\b|\bprices? .*offering\b"
    r"|\bshelf (offering|registration)\b|\bconvertible (notes|senior notes|debt)\b|\bprivate placement\b"
    r"|\bat[- ]the[- ]market\b|\batm (offering|program)\b|\bdilut(e|ion|ive)\b|\bunderwritten\b"
    r"|\bcommon stock (offering|units)\b|\bproposed offering\b"
    r"|going concern|restat(e|es|ed|ement)|auditor|fraud|reserve (error|revision|write)|delisting notice"
    r"|chapter 11|bankrupt", re.I)


def perf(r):
    eq, pk, dd = 1.0, 1.0, 0.0
    for x in r:
        eq *= 1 + x; pk = max(pk, eq); dd = min(dd, eq / pk - 1)
    sd = st.pstdev(r)
    return dict(total=round((eq - 1) * 100, 1), cagr=round((eq ** (12 / len(r)) - 1) * 100, 1),
                sharpe=round(st.mean(r) / sd * math.sqrt(12), 2) if sd else 0.0, dd=round(dd * 100, 1),
                worst_month=round(min(r) * 100, 1))


def slot(P, spy, bad):                               # flagged pick keeps its weight but holds SPY
    w = sum(x["weight"] for x in P)
    return sum(x["weight"] * (spy if bad(x) else x["ret"]) for x in P) / w if w else 0.0


def main():
    M = [m for m in json.load(open(STUDIES / "flagship_history.json"))["months"] if m.get("basket_ret") is not None]
    news = {}
    for n in json.load(open(NEWS)):
        if BAD.search(n["title"] or ""):
            news.setdefault(n["ticker"], []).append((n["d"], n["title"]))
    S = {k: [] for k in ["baseline", "SPY", "blend_80", "blend_60", "blend_50", "theme_cap2", "theme_cap3",
                         "event_veto"]}
    vetoed, capped = [], []
    for m in M:
        P, s, b = [x for x in m["picks"] if x.get("ret") is not None], m["spy_ret"], m["basket_ret"]
        S["baseline"].append(b); S["SPY"].append(s)
        for k in (80, 60, 50):
            S[f"blend_{k}"].append(k / 100 * b + (1 - k / 100) * s)
        for cap in (2, 3):
            seen, over = {}, set()
            for x in P:                              # list order = sector rank; keep the first `cap` per theme
                t = THEME_OF.get(x["sector"], x["sector"])
                seen[t] = seen.get(t, 0) + 1
                if seen[t] > cap:
                    over.add(x["ticker"])
            S[f"theme_cap{cap}"].append(slot(P, s, lambda x: x["ticker"] in over))
            if cap == 2:
                capped += [(m["date"], x["ticker"], x["ret"]) for x in P if x["ticker"] in over]
        buy = date.fromisoformat(m["date"])
        while buy.weekday() >= 5:                    # label is a calendar month-end: the buy is the last weekday close
            buy -= timedelta(days=1)
        lo, buy = (buy - timedelta(days=30)).isoformat(), buy.isoformat()
        hit = {x["ticker"]: [t for d, t in news.get(x["ticker"], []) if lo <= d < buy] for x in P}   # date-only stamps: a buy-date headline may post after the close
        S["event_veto"].append(slot(P, s, lambda x: hit[x["ticker"]]))
        vetoed += [dict(date=m["date"], ticker=x["ticker"], ret=round(x["ret"] * 100, 1), spy=round(s * 100, 1),
                        headline=hit[x["ticker"]][0][:100]) for x in P if hit[x["ticker"]]]
    avg = lambda r: round(st.mean(r) * 100, 2) if r else None
    payload = dict(window=f"{M[0]['date']}..{M[-1]['ndate']}", months=len(M), results={k: perf(v) for k, v in S.items()},
                   theme_cap2_excess=dict(n=len(capped), avg_ret=avg([r for *_, r in capped])),
                   event_veto=dict(n=len(vetoed), avg_ret=avg([v["ret"] / 100 for v in vetoed]),
                                   avg_spy=avg([v["spy"] / 100 for v in vetoed]), picks=vetoed))
    _dst = STUDIES / "flagship_theme_event.json"
    _tmp = _dst.with_name(_dst.name + ".tmp")
    (_tmp).write_text(json.dumps(payload, indent=2))
    os.replace(_tmp, _dst)
    print(json.dumps({k: v for k, v in payload.items() if k != "event_veto"}, indent=1))
    print({k: v for k, v in payload["event_veto"].items() if k != "picks"})
    for v in vetoed:
        print(v)


if __name__ == "__main__":
    main()
