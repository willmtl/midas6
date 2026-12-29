#!/usr/bin/env python3
"""Rows for amendment votes and confirmations named in law_stock_map.py, same columns as all_votes_and_decisions.csv.
Keys: H113.1.281 = House, 113th Congress, session 1, roll 281. S113.134 / N117.157 = Senate, Voteview roll number within the Congress (N = nomination).
Usage: build_amend_nominations.py voteview_rollcalls.csv amend.csv senate_xml_dir out.csv
Senate times and results come from the roll-call XML on senate.gov, House ones from GovInfo BILLSTATUS (amend.csv)."""
import sys, re, os, urllib.request, xml.etree.ElementTree as ET
from pathlib import Path; from concurrent.futures import ThreadPoolExecutor
import pandas as pd
sys.path.insert(0, str(Path(__file__).parent)); from law_stock_map import rows
keys = sorted({r[0] for r in rows if re.match(r"[HSN]\d+\.", r[0])}); out = []
A = pd.read_csv(sys.argv[2]).drop_duplicates(["chamber", "congress", "sess", "roll"]).set_index(["chamber", "congress", "sess", "roll"])
V = pd.read_csv(sys.argv[1], low_memory=False); V = V[(V.congress >= 113) & (V.chamber == "Senate")].set_index(["congress", "rollnumber"])
def xml(k):
    c, r = map(int, k[1:].split(".")); v = V.loc[(c, r)]; s, n = int(v.session), int(v.clerk_rollnumber); f = f"{sys.argv[3]}/{c}_{s}_{n}.xml"
    if not os.path.exists(f):
        u = f"https://www.senate.gov/legislative/LIS/roll_call_votes/vote{c}{s}/vote_{c}_{s}_{n:05d}.xml"
        for _ in range(4):
            try: d = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=20).read(); open(f, "wb").write(d); break
            except Exception as e: err = e
        else: return k, v, None
    return k, v, ET.parse(f).getroot()
with ThreadPoolExecutor(8) as p: X = list(p.map(xml, [k for k in keys if k[0] in "SN"]))
for k, v, x in X:
    if x is None: print("no XML", k); continue
    g = lambda t: re.sub(r"\s+", " ", x.findtext(".//" + t) or "").strip()
    res, q = g("vote_result"), g("vote_question_text") or g("question"); ok = int(not re.search(r"reject|not |fail|defeat", res, re.I))
    if re.search(r"motion to table", q, re.I): ok = 1 - ok                # tabling kills the measure
    ts = pd.Timestamp(re.sub(r"\s+", " ", g("vote_date")).replace(",  ", ", ")); assert abs((ts.normalize() - pd.Timestamp(v.date)).days) <= 1, k
    out.append(dict(bill=k, title=(g("vote_title") or q)[:200], area="", law=0, kind="nomination" if k[0] == "N" else "amendment", ok=ok, chamber="Senate", ts=ts, timed=1, yea=v.yea_count, nay=v.nay_count, roll=int(v.clerk_rollnumber), text=(q + " | " + res)[:160]))
for k in keys:
    if k[0] != "H": continue
    c, s, r = map(int, k[1:].split(".")); a = A.loc[("House", c, s, r)]; ts = pd.Timestamp(a.ts).tz_convert("America/New_York").tz_localize(None)
    m = re.search(r"(\d+)\s*-\s*(\d+)", a.text if isinstance(a.text, str) else ""); t = str(a.text)
    out.append(dict(bill=k, title=f"{a.bill}: {str(a.desc)[:190]}", area="", law=0, kind="amendment", ok=int(not re.search(r"failed|rejected|not agreed", t, re.I)), chamber="House", ts=ts, timed=1, yea=int(m[1]) if m else None, nay=int(m[2]) if m else None, roll=r, text=t[:160]))
D = pd.DataFrame(out); D["date"] = D.ts.dt.strftime("%Y-%m-%d"); D.to_csv(sys.argv[4], index=False); print(len(D), "of", len(keys)); print(D.groupby(["kind", "chamber", "ok"]).size())
