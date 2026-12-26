"""New idea 99 (engine/reports/new_ideas_2026-12-26.md), 2026-12-26: Strategic Petroleum Reserve releases -> buy XLE / USO
after a release ends. Data: EIA weekly SPR crude stocks WCSSTUS1 (kbbl), fetched 2026-12-26 from the EIA history page
(engine/.cache/eia/raw/WCSSTUS1.html, host curl) and parsed here into engine/.cache/eia/WCSSTUS1.parquet (same parser as
ideas100/fetch/eia_convert.py). Known on the Wednesday after the Friday week-ending date: lag 5 days.
Episode = a run of weekly SPR draws (change < -500 kbbl) at least 4 weeks long with total draw >= 10 Mbbl; release end =
the first week after the run without a draw. Forward 20 / 60 sessions after the release end becomes known (and, for
comparison, after the release start): XLE, USO, XOP and minus SPY; per episode and per half."""
import re, sys; sys.path.insert(0, 'engine/experiments/ideas100')
import puts as P
exec(open('engine/experiments/ideas100b/evh.py').read())
USE_EOD = True
html = open('engine/.cache/eia/raw/WCSSTUS1.html', encoding='latin-1').read()
rows, ym, md = [], None, None
for cls, v in re.findall(r"<td class='(B[356])'>([^<]*)", html):
    v = v.replace("&nbsp;", "").replace(",", "").strip()
    if cls == "B6":
        ym = pd.to_datetime(v, format="%Y-%b"); md = None
    elif cls == "B5":
        md = v or None
    elif cls == "B3" and md and v and ym is not None:
        mm, dd = map(int, md.split("/")); yr = ym.year + (1 if mm < ym.month else 0)
        rows.append(dict(date=pd.Timestamp(yr, mm, dd), value=float(v))); md = None
S = pd.DataFrame(rows).drop_duplicates('date').sort_values('date').reset_index(drop=True)
S.to_parquet('engine/.cache/eia/WCSSTUS1.parquet', index=False)
s = S.set_index('date').value
print(f"SPR weekly: {len(s)} weeks {s.index[0].date()} .. {s.index[-1].date()}, last {s.iloc[-1]:,.0f} kbbl")
ch = s.diff()
draw = ch < -500
grp = (draw != draw.shift()).cumsum()
eps = []
for g, w in ch[draw].groupby(grp[draw]):
    if len(w) >= 4 and w.sum() <= -10000:
        nxt = ch.index[ch.index.get_loc(w.index[-1]) + 1] if ch.index.get_loc(w.index[-1]) + 1 < len(ch) else None
        eps.append(dict(start=w.index[0], last=w.index[-1], end=nxt, weeks=len(w), mbbl=-w.sum() / 1000))
EP = pd.DataFrame(eps)
EP = EP[EP.start >= '2005-01-01'].reset_index(drop=True)
print(f"release episodes since 2005 (>= 4 draw weeks, >= 10 Mbbl): {len(EP)}")
TK = ('XLE', 'USO', 'XOP')
out = []
for _, e in EP.iterrows():
    o = dict(start=e.start.date(), end=e.end.date() if e.end is not None else None, weeks=e.weeks, mbbl=round(e.mbbl, 1))
    for when, d in (('S', e.start), ('E', e.end)):
        if d is None: continue
        for tk in TK:
            r = evret(tk, d + pd.Timedelta(days=5), hs=(20, 60), bm='SPY', lag=1) or {}
            o[f'{when}{tk}20'] = r.get('r20'); o[f'{when}{tk}x20'] = r.get('x20'); o[f'{when}{tk}60'] = r.get('r60')
    out.append(o)
O = pd.DataFrame(out)
pd.set_option('display.width', 250)
print(O[['start', 'end', 'weeks', 'mbbl'] + [c for c in O.columns if c.startswith('E')]].round(3).to_string(index=False))
O['d'] = pd.to_datetime(O.end)
spy = pxc('SPY'); cal = spy.index
for tk in TK:
    x = pxc(tk).reindex(cal); f20 = x.shift(-20) / x - 1; f60 = x.shift(-60) / x - 1
    for c, base in ((f'E{tk}20', f20), (f'E{tk}60', f60), (f'S{tk}20', f20)):
        for nm, a, b in (('<2020', '2000', '2020'), ('2020+', '2020', '2030')):
            m = (O.d >= a) & (O.d < b); bb = base[(base.index >= a) & (base.index < b)]
            print("  " + ann(f"{c:8s} {nm:6s}", O.loc[m, c].astype(float)) + f" | all-days med {bb.median():+6.2%} hit {(bb > 0).mean():.0%}")
