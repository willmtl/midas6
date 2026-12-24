"""ey_explore.py section 4 (stability, tails) for the in-sample-best measure, FCF yield, next to earnings yield; plus placebo for FCF."""
src = open("ey_explore.py").read()
head, tail = src.split('print("\\n== 1.')[0], src.split('print("\\n== 4.')[1]
exec(compile(head, "ey_explore.py", "exec"))
for MEAS in ("FCF yield", "earnings yield"):
    print(f"\n== 4. stability of p4 + .5 {MEAS} (L/S, 10 bp, GC .5% + HTB 5% illiquid third)")
    t = tail.split("\n", 1)[1].replace("book(gc=.5, htb=5)", "book(measure=MEAS, gc=.5, htb=5)")
    t = t.replace('_, z = row("", x, scale=SC)', 'z = x.reindex(w.index).fillna(0); z = z * .1 / (z[I].std() * 252 ** .5)')
    t = t.replace("{y: (round(sr(p4[str(y)]), 2), round(sr(b[str(y)]), 2))", "{y: (float(round(sr(p4[str(y)]), 2)), float(round(sr(b[str(y)]), 2)))")
    exec(compile(t, "section4", "exec"))
    print("factor alone by year:", {y: float(round(sr(z[str(y)]), 2)) for y in range(2020, 2027)})
# placebo: shuffle FCF-yield ranks inside each snapshot, 100x, p4 + .5 OOS Sharpe (both splits)
rs = np.random.default_rng(1)
real = {}
x, _ = book(measure="FCF yield", gc=.5)
z = x.reindex(w.index).fillna(0); z = z * .1 / (z[I].std() * 252 ** .5)
real = [sr((p4 + .5 * z)[o]) for o in (slice("2023", None), slice("2024", None))]
sims = []
orig = [s[1]["FCF yield"].copy() for s in SNAP[0]]
for _ in range(100):
    for j, (d, sig, dv) in enumerate(SNAP[0]):
        v = orig[j].dropna()
        sig["FCF yield"] = pd.Series(rs.permutation(v.to_numpy()), index=v.index).reindex(sig.index)
    xx, _ = book(measure="FCF yield", gc=.5)
    zz = xx.reindex(w.index).fillna(0); zz = zz * .1 / (zz[I].std() * 252 ** .5)
    sims.append([sr((p4 + .5 * zz)[o]) for o in (slice("2023", None), slice("2024", None))])
sims = np.array(sims)
for i, nm in enumerate(("2023+", "2024+")):
    print(f"placebo FCF yield p4 + .5 OOS {nm}: real {real[i]:.2f}, shuffled median {np.median(sims[:, i]):.2f} 95th {np.percentile(sims[:, i], 95):.2f} p {(sims[:, i] >= real[i]).mean():.2f}")
