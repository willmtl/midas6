# Z-score thresholds and indicator MA crossovers, on every indicator from test_m + test_n. Pick in-sample, judge out of sample.
exec(open("test_n.py").read().split("\nallrows = []")[0])
GROUPS['long history (pick 2014-19, judge 2020-26, 90d)'][3].update(IND)     # add the 25 from test_m
rows = []
for gname, ((a1, b1), (a2, b2), Hd, IND2) in GROUPS.items():
    frH = (p.shift(-Hd - 1) / p.shift(-1) - 1); mi = pd.Series((idx >= a1) & (idx <= pd.Timestamp(b1) + pd.offsets.YearEnd(0)), idx); mo = pd.Series(idx >= a2, idx)
    cool = 30 if Hd >= 90 else 14; base_is, base_os = frH[mi].mean(), frH[mo].mean(); zn = 365 if Hd >= 90 else 180
    for n, s in IND2.items():
        s = s.squeeze() if isinstance(s, pd.DataFrame) else s; s = s.reindex(idx).astype(float)
        if s[mi].notna().sum() < 150: continue
        zs = (s - s.rolling(zn, min_periods=zn // 2).mean()) / s.rolling(zn, min_periods=zn // 2).std()
        cands = {}
        for k in (-2, -1.5, -1, -.5, 0, .5, 1, 1.5, 2):
            cands[f"z cross up {k:+g}"] = (zs > k) & (zs.shift(1) <= k); cands[f"z cross down {k:+g}"] = (zs < k) & (zs.shift(1) >= k)
        for f_, s_ in ((7, 30), (30, 90), (30, 365), (50, 200)):
            if s_ >= 365 and Hd < 90: continue
            a_, b_ = s.rolling(f_, min_periods=f_).mean(), s.rolling(s_, min_periods=s_).mean()
            cands[f"MA{f_} crosses above MA{s_}"] = (a_ > b_) & (a_.shift(1) <= b_.shift(1)); cands[f"MA{f_} crosses below MA{s_}"] = (a_ < b_) & (a_.shift(1) >= b_.shift(1))
        best = None
        for cn, c in cands.items():
            f = frH.reindex(events(c, mi, cool)).dropna()
            if len(f) >= 5 and (best is None or f.mean() - base_is > best[0]): best = (f.mean() - base_is, cn, len(f))
        if best is None: continue
        f2 = frH.reindex(events(cands[best[1]], mo, cool)).dropna(); e_os = f2.mean() - base_os if len(f2) else np.nan
        rows.append(dict(group=gname.split(' (')[0], indicator=n, rule=best[1], n_is=best[2], edge_is=best[0], n_os=len(f2), edge_os=e_os, win_os=(f2 > 0).mean() if len(f2) else np.nan,
                         kept=bool(len(f2) >= 4 and e_os > 0)))
T = pd.DataFrame(rows).sort_values(['group', 'edge_os'], ascending=[True, False]); T.to_csv('cross_scan_z.csv', index=False)
pd.set_option('display.width', 230); pd.set_option('display.max_colwidth', 44); f = T.copy()
for c in ('edge_is', 'edge_os'): f[c] = f[c].map(lambda v: f"{v:+.1%}")
f['win_os'] = f.win_os.map(lambda v: f"{v:.0%}"); print(f.to_string(index=False))
print(f"\nkept out of sample: {T.kept.sum()} of {len(T)} (luck ~{len(T) / 2:.0f}); by group: " + ', '.join(f"{g} {d.kept.sum()}/{len(d)}" for g, d in T.groupby('group')))
# shuffle check: same picking on random event dates, how many 'kept' by chance
rng = np.random.default_rng(0); sim = []
for _ in range(200):
    k = 0
    for _, row in T.iterrows():
        k += rng.random() < .5 * (1 + 0)   # placeholder: OOS edge sign is a coin flip under no skill
    sim.append(k)
print(f"coin-flip benchmark: median {np.median(sim):.0f}, 95th pct {np.percentile(sim, 95):.0f} kept of {len(T)}")
