#!/usr/bin/env python3
"""bills.json (parsed GovInfo BILLSTATUS, 113th-119th Congress) -> one row per bill, chamber, decisive floor action.
Usage: build_events.py bills.json out.csv"""
import json, re, sys
import pandas as pd
# bills used as vehicles for a different law: ignore anything before the text became the law named in the map
START = {"HR748-116":"2020-03-20","HR815-118":"2024-02-01","HR6833-117":"2022-01-01","HR34-114":"2016-11-01","HR2029-114":"2015-12-01",
 "HR2146-114":"2015-06-01","HR302-115":"2018-09-01","S3021-115":"2018-09-10","S2938-117":"2022-06-01","HR5334-119":"2026-07-15","HR266-116":"2020-04-15",
 "HR5009-118":"2024-12-01","S1605-117":"2021-12-01","HR7776-117":"2022-12-01","S764-114":"2016-06-01","HR4346-117":"2022-07-01","HR22-114":"2015-06-01",
 "S1790-116":"2019-06-01","S756-115":"2018-12-01","HR3684-117":"2021-06-01","S870-118":"2024-05-01","HR1319-117":"2021-02-01","S1071-119":"2025-12-01"}
PASS = re.compile(r"(?<!rule )(passed (house|senate)|^on passage|suspend the rules and pass|suspend the rules and (agree|concur)|agree(d)? to the senate amendment|concur(red)? in the (senate|house) amendment|conference report (agreed|rejected)|agree to the conference report|agreed to conference report|failed of passage|passage.*(failed|rejected)|resolving differences)", re.I)
def classify(t):
    tl = t.lower()
    if "instruct conferees" in tl or "request" in tl and "conference" in tl: return None
    if "objections of the president" in tl: return "override", int(not re.search(r"fail|sustain|did not", tl))
    if "veto" in tl:
        if "vetoed by president" in tl: return "veto", 0
        if "objections of the president" in tl or "override" in tl: return "override", int(not re.search(r"fail|sustain|not (having )?(achiev|receiv)|did not", tl))
        return None
    if tl.startswith(("rule ", "motion by senator")) or re.search(r"motion to (recommit|commit|table|reconsider|refer|instruct|waive|adjourn)|amendment sa|previous question", tl) and "passed" not in tl: return None
    if "cloture" in tl:
        if re.search(r"presented|withdrawn|ripened", tl): return None
        bad = bool(re.search(r"not invoked|rejected|failed", tl))
        if not bad and not re.search(r"invoked|agreed", tl): return None
        if re.search(r"substitute amendment|on (the )?amendment", tl) and not bad: return None
        return "cloture", int(not bad)
    if "motion to proceed" in tl and "agreed to in senate" in tl and "yea-nay" in tl: return "proceed", 1
    if "motion to proceed" in tl and "rejected" in tl: return "proceed", 0
    if "motion to discharge" in tl: return ("discharge", int("rejected" not in tl)) if "yea-nay" in tl else None
    if PASS.search(t):
        bad = bool(re.search(r"\bfailed\b|not agreed|rejected|failed of passage", tl))
        return ("concur" if re.search(r"concur|senate amendment|house amendment|conference|resolving", tl) else "passage"), int(not bad)
    if "failed" in tl and "passage" in tl: return "passage", 0
    if "ordered to be reported" in tl: return "committee", 1
    if "became public law" in tl: return "law", 1
    return None
RANK = {"passage":0,"concur":0,"override":0,"veto":0,"cloture":1,"discharge":2,"proceed":3,"law":4,"committee":5}
rows = []
for b in json.load(open(sys.argv[1])):
    k = f"{b['type']}{b['n']}-{b['c']}"
    for a in b["acts"]:
        c = classify(a["t"])
        if not c or a["d"] < START.get(k, "0"): continue
        ts, timed = None, 1
        if a["rv"]: ts = pd.Timestamp(a["rv"][0]["date"]).tz_convert("America/New_York").tz_localize(None)
        elif a["tm"]: ts = pd.Timestamp(a["d"] + " " + a["tm"])
        else: ts, timed = pd.Timestamp(a["d"] + " 12:00"), 0
        ch = a["rv"][0]["chamber"] if a["rv"] else ("House" if a["c"].startswith("H") or "House" in a["t"][:60] else "Senate" if "Senate" in a["t"] else "")
        m = re.search(r"(\d{1,3})\s*-\s*(\d{1,3})", a["t"]); y, n = (int(m[1]), int(m[2])) if m else (None, None)
        rows.append(dict(bill=k, title=b["title"], area=b["area"], law=int(bool(b["laws"])), kind=c[0], ok=c[1], chamber=ch, ts=ts, timed=timed,
                         yea=y, nay=n, roll=a["rv"][0]["rollNumber"] if a["rv"] else "", text=a["t"][:160]))
# decisive amendment vote that ended the 2017 ACA repeal (roll 179, 1:24 am)
rows.append(dict(bill="HR1628-115", title="American Health Care Act of 2017", area="Health", law=0, kind="passage", ok=0, chamber="Senate", ts=pd.Timestamp("2017-07-28 01:24"),
                 timed=1, yea=49, nay=51, roll="179", text="McConnell amendment 667 ('skinny repeal') rejected 49-51"))
D = pd.DataFrame(rows); D["rank"] = D.kind.map(RANK); D["date"] = D.ts.dt.strftime("%Y-%m-%d")
D = D.sort_values(["bill","date","rank","timed","ts"], ascending=[1,1,1,0,1]).drop_duplicates(["bill","date","chamber","kind"])
F = D[D.kind.isin(["committee","law"])]; G = D[~D.kind.isin(["committee","law"])].drop_duplicates(["bill","date","chamber"])
D = pd.concat([F,G]).sort_values("ts").drop(columns="rank"); D.to_csv(sys.argv[2], index=False)
print(len(D)); print(pd.crosstab(D.kind, D.ok)); print("rollcall events", (D.roll!="").sum(), "bills", D.bill.nunique())
