#!/usr/bin/env python3
"""One row per vote with the stocks it could move. Usage: make_review_file.py events.csv amend.csv voteview.csv after_20_days.csv out.xlsx"""
import sys, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import pandas as pd
from law_stock_map import rows, ROW_START, FIRST
E, A, V, F = [pd.read_csv(p, low_memory=False) for p in sys.argv[1:5]]
M = {}
for k, s, tk, sec, n in rows: M.setdefault(k, []).append((s, tk, n))
def link(k, date, ok):
    up, dn, un, nm = [], [], [], []
    for s, tk, n in M.get(k, []):
        if str(date) < ROW_START.get((k, n), "0"): continue
        d = s * (1 if ok else -1); (up if d > 0 else dn if d < 0 else un).extend(tk); nm.append(n)
    return " ".join(dict.fromkeys(up)), " ".join(dict.fromkeys(dn)), " ".join(dict.fromkeys(un)), "; ".join(nm)
O = []
B = E[~E.kind.isin(["law", "committee", "amendment", "nomination"])]
KN = dict(passage="passage", concur="agree to other chamber's version", cloture="end debate (60 votes)", proceed="start debate", discharge="force to the floor", veto="veto", override="veto override")
rec = set(B[B.yea.notna()].bill)
for r in B.itertuples():
    note = "" if r.bill in M else "read, no listed company clearly affected" if r.bill in rec else "voice vote only, screened by title, not read one by one"
    O.append((r.date, r.chamber, KN[r.kind], r.bill, r.title, "passed" if r.ok else "failed", r.yea, r.nay, r.roll, r.bill, note))
have = {k for k in M}
for r in A.drop_duplicates(["chamber", "congress", "sess", "roll"]).itertuples():
    if r.chamber == "House": k = f"H{r.congress}.{r.sess}.{r.roll}"
    else:
        q = V[(V.congress == r.congress) & (V.chamber == "Senate") & (V.session == r.sess) & (V.clerk_rollnumber == r.roll)]; k = f"S{r.congress}.{int(q.rollnumber.iloc[0])}" if len(q) else ""
    t = str(r.text); m = re.search(r"(\d+)\s*-\s*(\d+)", t); e = E[E.bill == k]
    ok = bool(e.ok.iloc[0]) if len(e) else not re.search(r"failed|rejected|not agreed|not sustained", t, re.I)
    if len(e) or not k: y, n = (e.yea.iloc[0], e.nay.iloc[0]) if len(e) else (None, None)
    else: y, n = (int(m[1]), int(m[2])) if m else (None, None)
    pack = re.search(r"en bloc", str(r.desc), re.I)
    O.append((e.date.iloc[0] if len(e) else str(pd.Timestamp(r.ts).tz_convert("America/New_York").date()), r.chamber, "amendment", k, f"{r.bill}: {r.desc}", "passed" if ok else "failed", y, n, r.roll, k,
              "" if k in M else "package of many amendments, not mapped" if pack else "read, no listed company clearly affected"))
seen = {o[3] for o in O}
for k in M:                                                                       # Senate votes that are not amendments in BILLSTATUS
    if k[0] == "S" and "." in k and k not in seen:
        e = E[E.bill == k].iloc[0]; O.append((e.date, "Senate", "amendment or motion", k, e.title, "passed" if e.ok else "failed", e.yea, e.nay, e.roll, k, ""))
N = V[(V.congress >= 113) & (V.vote_question == "On the Nomination")]
for r in N.itertuples():
    k = f"N{r.congress}.{r.rollnumber}"
    O.append((r.date, "Senate", "confirmation", k, r.dtl_desc if isinstance(r.dtl_desc, str) else r.vote_desc, "passed" if r.yea_count > r.nay_count else "failed", r.yea_count, r.nay_count, r.clerk_rollnumber, k, "" if k in M else "read, no listed company clearly affected"))
C = ["date", "chamber", "vote", "id", "title", "result", "yes", "no", "roll", "k", "status"]
D = pd.DataFrame(O, columns=C); L = [link(k, d, r == "passed") for k, d, r in zip(D.k, D.date, D.result)]
D[["should_help", "should_hurt", "either_way", "why"]] = L; has = (D.should_help + D.should_hurt + D.either_way) != ""
D.loc[has, "status"] = "matched to stocks"; D.loc[~has & (D.status == ""), "status"] = "bill mapped, but its text was unrelated at this vote"
D = D.drop(columns="k").sort_values("date", ascending=False)[["date", "chamber", "vote", "id", "title", "result", "yes", "no", "roll", "should_help", "should_hurt", "either_way", "why", "status"]]
D["title"] = D.title.astype(str).str.replace(r"[\x00-\x1f]", " ", regex=True).str[:300]
F = F[["day", "law", "bill", "kind", "chamber", "ok", "stock", "implied", "raw_day", "abn_day", "z", "raw5", "raw20", "abn20", "with_vote20"]].copy()
F["implied"] = F.implied.map({1: "up", -1: "down", 0: "either"}); F["ok"] = F.ok.map({1: "passed", 0: "failed"})
F.columns = ["trading_day", "link", "id", "vote", "chamber", "result", "stock", "expected", "vote_day_pct", "vote_day_vs_market_sector", "size_in_std_devs", "5_day_pct", "20_day_pct", "20_day_vs_market_sector", "20_day_in_expected_direction"]
F = F.sort_values("trading_day", ascending=False).round(2)
with pd.ExcelWriter(sys.argv[5], engine="openpyxl") as w:
    for n, d in [("Votes with stocks", D[D.status == "matched to stocks"]), ("What each stock did", F), ("Every vote", D)]:
        d.to_excel(w, sheet_name=n, index=False); s = w.sheets[n]; s.freeze_panes = "A2"; s.auto_filter.ref = s.dimensions
        for i, c in enumerate(d.columns): s.column_dimensions[s.cell(1, i + 1).column_letter].width = {"title": 60, "why": 48, "link": 48, "should_help": 26, "should_hurt": 26, "status": 34}.get(c, 13)
print(D.status.value_counts()); print(D[D.vote != ""].groupby("vote").size()); print(len(D), len(F))
