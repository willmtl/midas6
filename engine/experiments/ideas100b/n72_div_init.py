"""New idea 72 (engine/reports/new_ideas_2026-12-26.md), 2026-12-26: dividend initiations (first-ever regular dividend),
drift 1-60 sessions, vs matched non-initiators.
Events: tickers in engine/.cache/dividends (1,438 names, Polygon/EODHD) whose first ex-dividend date is 2012+ and whose cached
bars start at least 3 years earlier (so the dividend history would show an older payment). Declaration dates are not on
file, so the entry is the close of the ex-dividend date (known by then for sure; the announcement return before it is
not counted). Cash amount must be regular-looking (a second payment within 120 days), which drops one-off specials.
Names whose bars show an earlier dividend (adj_close / close factor jumps in the 3 years before, or too few bars there) are
dropped: that removes ticker changes, spin-offs, REIT/foreign listings with truncated dividend files.
Control: 10 names from the same dividends universe with bars on the date that did not start paying within +-2 years of
it, nearest in trailing 60-day return (momentum match), same horizons; abnormal = initiator - control median."""
import sys, glob, re; sys.path.insert(0, 'engine/experiments/ideas100'); import puts as P
exec(open('engine/experiments/ideas100b/evh.py').read())
fs = {}
for f in glob.glob('engine/.cache/dividends/*.parquet'):
    m = re.search(r'/([^/_]+(?:_[A-Z]+)?)(?:_(\d+))?\.parquet$', f)
    if m: fs.setdefault(m.group(1), []).append(f)
first, second, mins = {}, {}, []
for tk, ff in fs.items():
    d = pd.read_parquet(max(ff, key=len) if any(len(x) != len(ff[0]) for x in ff) else sorted(ff)[-1])
    if len(d) == 0: continue
    x = pd.to_datetime(d.ex_dividend_date).sort_values().reset_index(drop=True); mins.append(x.iloc[0])
    first[tk] = x.iloc[0]; second[tk] = x.iloc[1] if len(x) > 1 else pd.NaT
print(f"tickers with dividends: {len(first)} of {len(fs)}; earliest ex-date by year: "
      + " ".join(f"{k}:{v}" for k, v in pd.Series(mins).dt.year.value_counts().sort_index().items() if k <= 2014 or k >= 2012))
EV, DROP = [], []
# hand check of the list: these paid dividends before under another ticker / entity, or are REITs with truncated files
KNOWN_PAYERS = {'WELL', 'KIM', 'PSA', 'PEAK', 'SHEL', 'AON', 'LIN', 'CRH', 'BAM', 'MDLZ', 'WBA', 'BKR', 'BX', 'KKR', 'MRVL'}
for tk, d0 in first.items():
    if d0 < pd.Timestamp('2012-01-01') or pd.isna(second[tk]) or (second[tk] - d0).days > 120: continue
    s = pxc(tk)
    if s is None or len(s) < 300 or s.index[0] > d0 - pd.Timedelta(days=3 * 365): continue
    a, c = P.px(tk), P.px(tk, 'close')                              # adj/close factor jumps = earlier dividends in the bars
    if a is None or c is None: continue
    fct = (a / c).dropna(); fct.index = pd.to_datetime(fct.index)
    j = fct.pct_change().abs()[(fct.index > d0 - pd.Timedelta(days=3 * 365)) & (fct.index < d0 - pd.Timedelta(days=5))]
    if len(j) < 400 or (j > 5e-4).sum() > 0: DROP.append(tk); continue
    if tk in KNOWN_PAYERS: DROP.append(tk + '*'); continue
    EV.append((tk, d0))
print(f"dropped (adj/close factor shows dividends, or no bars, in the 3 years before): {len(DROP)}: {' '.join(DROP)}")
print(f"initiation events (first ex-date 2012+, bars 3y before, 2nd payment within 120d): {len(EV)}")
print("  by year: " + " ".join(f"{k}:{v}" for k, v in pd.Series([d.year for _, d in EV]).value_counts().sort_index().items()))
# control pool: names in the universe with bars; non-initiators near the date
pool = [t for t in fs if t not in dict(EV)]
PX = {t: pxc(t) for t in pool}
PX = {t: s for t, s in PX.items() if s is not None and len(s) > 300}
W = pd.DataFrame({t: s for t, s in PX.items()}).sort_index()
W = W[W.index >= '2011-01-01']
mom = W / W.shift(60) - 1
HS = (1, 5, 20, 60)
rows = []
for tk, d0 in EV:
    o = evret(tk, d0, hs=HS, bm='SPY', lag=1)
    if o is None: continue
    t0 = o['t0']
    if t0 not in W.index: continue
    i = W.index.get_loc(t0); s = pxc(tk); m0 = s.loc[:t0].iloc[-1] / s.loc[:t0].iloc[-61] - 1 if len(s.loc[:t0]) > 61 else np.nan
    cand = mom.loc[t0].dropna()
    cand = cand[[c for c in cand.index if not (pd.Timestamp(first.get(c, pd.Timestamp('1900'))) > t0 - pd.Timedelta(days=730)
                                                 and pd.Timestamp(first.get(c, pd.Timestamp('1900'))) < t0 + pd.Timedelta(days=730))]]
    if np.isnan(m0) or len(cand) < 10: continue
    ctl = (cand - m0).abs().nsmallest(10).index
    for h in HS:
        if i + h < len(W):
            c = (W[ctl].iloc[i + h] / W[ctl].iloc[i] - 1).median(); o[f'a{h}'] = o[f'r{h}'] - c
    o['mom60'] = m0; rows.append(o)
E = pd.DataFrame(rows)
print(f"events with control: {len(E)}")
evtable("initiators: raw return from the ex-date close", E, ['r20', 'r60'])
evtable("initiators minus SPY", E, ['x5', 'x20', 'x60'])
evtable("initiators minus 10 momentum-matched non-initiators (median)", E, ['a1', 'a5', 'a20', 'a60'])
big = E[E.tk.map(lambda t: pxc(t).iloc[-1] > 0)]
print('events: ' + ' '.join(f'{a}:{b:%Y-%m}' for a, b in zip(E.tk, E.d)))
