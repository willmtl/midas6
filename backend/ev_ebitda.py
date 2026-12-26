"""EV/EBITDA in the Sharpe-3 factor book (2026-12-26: "try ev/ebitda in all our techniques"), report engine/reports/ev_ebitda.md.
Runs ey_explore.py with one more measure, EBITDA/EV = TTM (operating income + D&A) / (market cap + debt - cash), D&A from
ev_ebitda_fetch.py (matched to each report's period end within 10 days). Same loader, calendar fix, repaired report dates, costs.
Prints ey_explore sections 2 (legs and k plateau), 3 (measures, + report lag) and 4 (stability) for EBITDA/EV, with FCF yield
(current lead) and EBIT/EV side by side; section 1 (cost grid) is skipped (costs barely moved any measure there).
Also writes engine/.cache/ev_ebitda_pit.parquet (point-in-time inputs per report) for the main-mix check (ev_ebitda_mix.py).
Run: deck-stack exec backend -- timeout 3000 python ev_ebitda.py"""
import json, os
import pandas as pd

src = open("ey_explore.py").read()
DA_MERGE = '''fr["period_end"] = pd.to_datetime(fr["period_end"]).astype("datetime64[ns]")
_da = [pd.DataFrame([(t[:-5], k, v[0]) for k, v in json.load(open(f"engine/.cache/edgar/da/{t}")).items()], columns=["ticker", "period_end", "da"])
       for t in os.listdir("engine/.cache/edgar/da") if t.endswith(".json")]
_da = pd.concat(_da).astype({"ticker": fr.ticker.dtype}).assign(period_end=lambda x: pd.to_datetime(x.period_end).astype("datetime64[ns]")).sort_values("period_end")
fr = pd.merge_asof(fr.sort_values("period_end"), _da, on="period_end", by="ticker", tolerance=pd.Timedelta(days=10), direction="nearest")
'''
for a, b in ((('fr = fr.sort_values(["ticker", "period_end"])\n'), DA_MERGE + 'fr = fr.sort_values(["ticker", "period_end"])\n'),
             ('("free_cash_flow", "fcf4")):', '("free_cash_flow", "fcf4"), ("da", "da4")):'),
             ('fr = fr.sort_values(["avail_date", "period_end"])\n',
              'fr = fr.sort_values(["avail_date", "period_end"])\n'
              'fr[["ticker", "avail_date", "period_end", "oi4", "da4", "fcf4", "total_debt", "cash_and_equivalents", "shares_outstanding"]]'
              '.to_parquet("engine/.cache/ev_ebitda_pit.parquet")\n'),
             # after the composite, so "value composite" stays the same four measures as in ey_explore
             ('sig["value composite"] = sig.rank(pct=True).mean(1, skipna=False)\n',
              'sig["value composite"] = sig.rank(pct=True).mean(1, skipna=False)\n'
              '        sig["EBITDA/EV"] = ((f["oi4"] + f["da4"]) / ev).where(ev > 0).replace([np.inf, -np.inf], np.nan)\n'
              # control: D&A exists only for names in SEC's current ticker map (survivors), so FCF yield on the same names
              '        sig["FCF yield, D&A names"] = sig["FCF yield"].where(sig["EBITDA/EV"].notna())\n'),
             ('book(leg=leg, gc=.5)', 'book(measure="EBITDA/EV", leg=leg, gc=.5)'),
             ('("earnings yield", "FCF yield", "EBIT/EV", "book/price", "value composite")', '("FCF yield", "FCF yield, D&A names", "EBIT/EV", "EBITDA/EV")')):
    assert src.count(a) == 1, a
    src = src.replace(a, b)
head, rest = src.split('print("\\n== 1.')
s2 = rest[rest.index('print("\\n== 2.'):rest.index('print("\\n== 4.')]
s4 = rest[rest.index('print("\\n== 4.'):]
exec(compile(head + s2, "ey_explore.py", "exec"))
da_cov = fr.da4.notna() & fr.oi4.notna()
print(f"\nreports with TTM operating income: {fr.oi4.notna().sum()}, of them with TTM D&A too: {da_cov.sum()} ({da_cov.sum() / fr.oi4.notna().sum():.0%})")
for m in ("EBITDA/EV", "FCF yield", "FCF yield, D&A names"):
    print(f"\n######## stability: {m} (labels below say EY: they are {m})")
    exec(compile(s4.replace("book(gc=.5, htb=5)", f'book(measure="{m}", gc=.5, htb=5)'), "ey_explore.py", "exec"))
print("\ncorrelation of the measures' L/S books (10 bp, GC .5%):")
print(pd.DataFrame({m: book(measure=m, gc=.5)[0] for m in ("FCF yield", "FCF yield, D&A names", "EBIT/EV", "EBITDA/EV", "earnings yield")})["2020-03-03":].corr().round(2).to_string())
