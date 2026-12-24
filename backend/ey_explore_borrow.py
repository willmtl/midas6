"""ey_explore.py rerun with real borrow: IBorrowDesk fee per short name and day (last snapshot before the day) instead of assumed GC/HTB.
Shorts without a fee row pay the fallback. Each measure's z is scaled once (assumed-fee book, 10% vol in-sample), so fees show as lost return.
Run: deck-stack exec backend -- python -u ey_explore_borrow.py"""
src = open("ey_explore.py").read()
exec(compile(src.split('print("\\n== 1.')[0], "ey_explore.py", "exec"))

B = pd.read_parquet("engine/.cache/iborrowdesk/usa.parquet", columns=["date", "ticker", "conid", "fee"], filters=[("date", ">=", pd.Timestamp("2019-12-01"))])
B = B.assign(t=B.ticker.astype(str))
B = B[B.t.isin(set(C.columns))].sort_values(["date", "t", "conid"]).drop_duplicates(["date", "t"], keep="last")
FEE = B.pivot(index="date", columns="t", values="fee")
FEE = FEE.reindex(FEE.index.union(C.index)).ffill(limit=5).reindex(C.index).shift(1)

CASES = (("assumed GC .5% + HTB 5% illiquid third", dict(gc=.5, htb=5)), ("real fee, missing 0.5%", dict(gc=.5, fee=FEE)),
         ("real fee, missing 5%", dict(gc=5, fee=FEE)), ("real fee x2, missing 5%", dict(gc=5, fee=FEE * 2)))
rows, st = [], []
for meas in ("FCF yield", "earnings yield"):
    x0, _ = book(measure=meas, gc=.5, htb=5)
    s = .1 / (x0.reindex(w.index).fillna(0)[I].std() * 252 ** .5)
    for lab, kw in CASES:
        x, _ = book(measure=meas, **kw)
        r, z = row(f"{meas}: {lab}", x, scale=s)
        rows.append(r)
        sb = w + .5 * z
        st.append(f"{meas}: {lab}: stack track OOS {st3(w['2023':])} -> {st3(sb['2023':])} | alt OOS {st3(w['2024':])} -> {st3(sb['2024':])}, ex10 {ex10(sb['2024':]):.2f}")
        if lab.startswith("real fee, missing 0.5"):
            d = (p4 + .5 * z - p4)["2020-03-03":].resample("ME").sum()
            for nm, m in (("all", d), ("alt IS", d[:'2023']), ("alt OOS", d['2024':])):
                srt = m.sort_values()
                st.append(f"  monthly gain (pp) {nm}: n {len(m)} sum {m.sum()*100:.1f} pos {(m > 0).mean():.2f} without top 5 {srt.iloc[:-5].sum()*100:.1f} "
                          f"without top 10% {srt.iloc[:-max(1, len(m)//10)].sum()*100:.1f} worst 5 {srt.iloc[:5].sum()*100:.1f}")
print(f"p4 alone: track OOS {sr(p4['2023':]):.2f} alt OOS {sr(p4['2024':]):.2f}; stack alone: track OOS {sr(w['2023':]):.2f} alt OOS {sr(w['2024':]):.2f}")
print(pd.DataFrame(rows).to_string(index=False))
print("\n".join(st))

# what the FCF yield short leg pays (per unit gross of the raw book)
for meas in ("FCF yield", "earnings yield"):
    xa, _ = book(measure=meas, gc=0.)
    xs = {lab: xa - book(measure=meas, **kw)[0] for lab, kw in CASES}
    pay = pd.DataFrame(xs)["2020-03-03":]
    print(f"\n{meas} borrow paid, %/yr of raw book, by year:")
    print((pay.groupby(pay.index.year).sum() * 100).round(2).to_string())
