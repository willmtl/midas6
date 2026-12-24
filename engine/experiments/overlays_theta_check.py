"""Live overlay picks (engine/live/overlays_live.py) on real ThetaData QQQ chains at 10:00, the last 10 sessions to 2026-12-18:
S 2%/8% OTM put spread in the ~30-DTE expiry (1x equity), D 0.15-delta double calendar 7d/30d (3% of equity), shared legs.
Equity 300k CAD in USD at the last DEXCAUS. Strikes come from the fetched expiries together, as IBKR's ch.strikes.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/overlays_theta_check.py"""
import datetime as dt
import os
import time

import pandas as pd
from engine.theta_rest import ThetaClient  # through the shared Theta Terminal: a direct login kicks its session

from engine import data

EQ = 300_000 / data.fred("DEXCAUS").iloc[-1]
TC = None


def call(fn, **k):
    global TC
    for i in range(8):                                                  # another login drops the session: log in again
        try:
            TC = TC or ThetaClient(api_key=os.environ["THETADATA_API_KEY"])
            return fn(TC, **k)
        except Exception as x:
            print(str(x)[:100]); TC = None; time.sleep(5 * (i + 1))
    raise RuntimeError("ThetaData kept failing")


def chain(exp, day):
    g = call(lambda c, **k: c.option_history_greeks_first_order(**k), symbol="QQQ", expiration=exp, date=day, interval="1m",
             strike="*", right="both", start_time="10:00:00", end_time="10:00:00").to_pandas()
    g["right"] = g.right.str[0].str.upper()
    return g.set_index(["right", "strike"])


mid = lambda t: (t.bid + t.ask) / 2
ex = sorted(dt.date.fromisoformat(e) for e in call(lambda c, **k: c.option_list_expirations(**k), symbol="QQQ")["expiration"].to_list())
rows = []
for d in pd.bdate_range("2026-12-07", "2026-12-18").date:
    fut = [e for e in ex if e > d]
    e7, e30 = min(fut, key=lambda e: abs((e - d).days - 7)), min(fut, key=lambda e: abs((e - d).days - 30))
    sh, lo = chain(e7, d), chain(e30, d)
    if sh.empty or lo.empty:
        rows.append({"day": d, "note": "no quotes"}); continue
    spot = lo.underlying_price.median()
    ks = sorted(set(sh.index.get_level_values(1)) | set(lo.index.get_level_values(1)))     # IBKR's merged ch.strikes
    own = lambda c, rt, k: min(c.loc[rt][c.loc[rt].bid > 0].index, key=lambda s: abs(s - k))   # fixed near(): listed strike
    k1, k2 = own(lo, "P", 0.98 * spot), own(lo, "P", 0.92 * spot)
    old = min(ks, key=lambda k: abs(k - 0.98 * spot)) in lo.loc["P"].index and min(ks, key=lambda k: abs(k - 0.92 * spot)) in lo.loc["P"].index
    a, b = lo.loc[("P", k1)], lo.loc[("P", k2)]
    r = {"day": d, "spot": spot, "e7": e7, "e30": e30, "s_k": f"{k1:g}/{k2:g}", "s_mid": mid(a) - mid(b), "s_ba": a.ask - b.bid,
         "s_4x": 4 * (mid(a) - mid(b)), "s_width": k1 - k2, "s_n": max(1, round(EQ / (100 * spot)))}
    pick = {}
    for rt, (l, h) in (("P", (0.70, 1.0)), ("C", (0.97, 1.20))):
        c = sh.loc[rt]
        c = c[(c.index >= l * spot) & (c.index <= h * spot) & (c.bid > 0) & (c.ask - c.bid <= 0.10 * mid(c) + 0.05)
              & ((c.delta.abs() - 0.15).abs() <= 0.1)]
        pick[rt] = None if c.empty else (c.delta.abs() - 0.15).abs().idxmin()
    if all(v is not None for v in pick.values()):
        old_d = all((rt, v) in lo.index for rt, v in pick.items())
        kk = {rt: own(lo, rt, v) for rt, v in pick.items()}                   # short moved to the long's listed strike
        lg = [(sh.loc[(rt, v)], -1) for rt, v in kk.items()] + [(lo.loc[(rt, v)], 1) for rt, v in kk.items()]
        deb = 100 * sum(s * mid(t) for t, s in lg)
        r.update(d_k=f"{kk['P']:g}P/{kk['C']:g}C", d_delta=f"{abs(sh.loc[('P', kk['P'])].delta):.2f}/{sh.loc[('C', kk['C'])].delta:.2f}",
                 d_mid=deb, d_ba=100 * sum(t.ask if s > 0 else -t.bid for t, s in lg),
                 d_n=int(0.03 * EQ // deb) if deb > 0 else 0, shared=kk["P"] == k1)
    else:
        old_d, r["note"] = False, "D: no 0.15-delta put and call"
    r["old_live"] = "ok" if old and old_d else "S skipped" if old_d else "D skipped" if old else "S+D skipped"
    rows.append(r)
t = pd.DataFrame(rows).set_index("day")
out = [f"Live overlay picks on ThetaData QQQ chains at 10:00, equity 300k CAD = {EQ:,.0f} USD.", t.round(2).to_string(),
       "s_mid / s_ba = S debit per share at mid / paying the spread; s_4x = take-profit value; s_n = spreads (1x equity).",
       "d_mid / d_ba = D debit per calendar ($); d_n = calendars at 3% of equity; shared = D put strike = S long strike.",
       "old_live = what the live code did before the near() fix (strike picked from all expiries' strikes)."]
_tmp = str("engine/reports/overlays_theta_check.txt") + ".tmp"
open(_tmp, "w").write("\n".join(out) + "\n")
os.replace(_tmp, "engine/reports/overlays_theta_check.txt")
print("\n".join(out))
