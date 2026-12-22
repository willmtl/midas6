"""Item 35, earnings quality deterioration. Month-end sampling 2020+, live PIT top 500, latest report with avail_date <=
month-end (period_end + 45 days). Flag = trailing-4-quarter net income up year over year (same fiscal quarters) while TTM
operating cash flow is down year over year. Sub-flag: inventory growing faster than revenue YoY (receivables and payables
are not in core_financialreport, so the working-capital split is inventory only). Value book (proxy; the live value book's
sector-ETF engine is not runnable here) = top quintile of TTM earnings yield (TTM net income / close x shares). Compare the
book unchanged, with the flag as a veto, and with an accrual veto (top quintile of (TTM NI - TTM OCF) / total assets).
Primary 63-session excess vs EW, entry next close; monthly observations (63-session windows overlap)."""
import numpy as np, pandas as pd, ttt_common as C

P = C.panel()
F = C.fundamentals()
g = F.groupby("ticker")
ok4 = (F.period_end - g.period_end.shift(4)).dt.days.between(330, 400)
F["inv_vs_rev"] = ((F.inventory / g.inventory.shift(4) - 1) - F.rev_yoy).where(ok4 & (g.inventory.shift(4) > 0))
F["accr"] = (F.net_income_ttm - F.operating_cash_flow_ttm) / F.total_assets.where(F.total_assets > 0)
L = C.asof(F, P, ["net_income_ttm", "operating_cash_flow_ttm", "net_income_ttm_yoy", "operating_cash_flow_ttm_yoy", "inv_vs_rev",
                  "accr", "shares_outstanding"], C.month_ends(P))
cpos = P["close"].index.get_indexer(L.d); ccol = P["close"].columns.get_indexer(L.t)
import price_basis                                         # cf is split-adjusted to today: put as-filed shares on that basis
SPL = price_basis.load_splits()                            # (else a later splitter looks N x cheaper on earnings yield)
fsf = [float(price_basis._future_split_factor(SPL.get(t), pd.DatetimeIndex([a])).iloc[0]) for t, a in zip(L.t, L.avail_date)]
L["mcap"] = P["cf"].values[cpos, ccol] * L.shares_outstanding * np.array(fsf)
L["ey"] = L.net_income_ttm / L.mcap.where(L.mcap > 0)
L = L.dropna(subset=["net_income_ttm_yoy", "operating_cash_flow_ttm_yoy", "ey"])
L["flag"] = (L.net_income_ttm_yoy > 0) & (L.operating_cash_flow_ttm_yoy < 0)
L["flag_inv"] = L.flag & (L.inv_vs_rev > .10)
ev = C.forward(P, L, horizons=(21, 63)); ev = ev[ev.x63.notna()]
q = lambda col, p: ev.groupby("d")[col].transform(lambda s: s >= s.quantile(p))
ev["value"] = q("ey", .8); ev["accr_hi"] = q("accr", .8) & ev.accr.notna()
V = ev[ev.value]
book = {"value unchanged": V, "value, flag veto": V[~V.flag], "value, accrual veto": V[~V.accr_hi]}
rows = C.comp_rows(35, "universe flagged - unflagged", ev[ev.flag], ev[~ev.flag], ["x21", "x63"]) + \
    C.comp_rows(35, "value flagged - value unflagged", V[V.flag], V[~V.flag], ["x63"]) + \
    C.comp_rows(35, "value flag+inventory - unflagged", V[V.flag_inv], V[~V.flag], ["x63"]) + \
    C.comp_rows(35, "value: flag veto - unchanged", V[~V.flag], V, ["x63"]) + \
    C.comp_rows(35, "value: flag veto - accrual veto", V[~V.flag], V[~V.accr_hi], ["x63"]) + \
    C.comp_rows(35, "universe flagged - high accrual", ev[ev.flag], ev[ev.accr_hi], ["x63"])
for m0 in (1, 2, 3):                                       # non-overlapping 63-session check: one month in three
    e3 = ev[ev.d.dt.month % 3 == m0 % 3]
    rows += C.comp_rows(35, f"non-overlap (months = {m0} mod 3) universe flagged - unflagged", e3[e3.flag], e3[~e3.flag], ["x63"])
R = C.judge(rows)
vf = V[V.flag]
av = pd.DataFrame({lab: dict(vetoed=len(e), avoided_below_m20=(e.x63 < -20).sum(), missed_above_p20=(e.x63 > 20).sum(),
                             mean_x63=e.x63.mean(), median_x63=e.x63.median())
                   for lab, e in {"IS": vf[vf.d <= C.IS[1]], "OOS": vf[vf.d >= C.OOS[0]]}.items()}).T.round(2)
body = (f"Name-months {len(ev)}; flagged {ev.flag.mean()*100:.1f}%; value book {len(V)} name-months, flagged within it {V.flag.mean()*100:.1f}%.\n\n"
        "## Tests\n\n```\n" + R.round(3).to_string() + "\n```\n\n## Vetoed value names (63-session excess): avoided losses vs missed winners\n\n```\n" +
        av.to_string() + "\n```\n\n## Tails of 63-session excess\n\n```\n" + C.tails_table(book, "x63") +
        "\n```\n\n## Books (monthly, 63-session hold, about three overlapping tranches)\n\n" + C.book_table(P, book, 63) + "\n")
C.write("ttt_35_earnings_quality", __doc__, body)
