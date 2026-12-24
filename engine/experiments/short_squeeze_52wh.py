"""Short squeeze at new 52-week highs (video 9LdnwbS5ALA, Russell 2000 10y: stocks at a new 52-week high after a month
without one move ~1.36 sd in 21 days at SI >= 20% vs ~1 sd otherwise; the video itself calls it no edge). Whole-market
Polygon grouped days 2017+ (hindenburg.py filters: ^[A-Z]{1,5}$, volume >= 100k, close >= $3, void 252 sessions after a
+-60% day). Event: high above the prior 252-session high, none in the prior 21 sessions. Short interest: FINRA days to
cover (cached Polygon dump; no float data, so DTC stands in for SI % of float), each settlement used 8 sessions later.
Forward 21-session close-to-close return minus the equal-weight mean of all eligible stocks; events with a +-60% day in
the window are dropped (shortcut: unadjusted splits look the same as real squeezes; counted per bin). Baseline: all
eligible stock-days in the same DTC bin. Tails: median, P(> +20%), mean without the top 1%. Halves 2018-21 / 2022+."""
import glob
import numpy as np
import pandas as pd

fs = sorted(glob.glob('engine/.cache/grouped/*.parquet'))
C, H = {}, {}
for f in fs:
    g = pd.read_parquet(f)
    g = g[g.ticker.str.fullmatch(r'[A-Z]{1,5}') & (g.volume >= 1e5)]
    if len(g) < 2000:
        continue
    g = g.drop_duplicates('ticker').set_index('ticker')
    d = pd.Timestamp(f[-18:-8])
    C[d], H[d] = g.close, g.high
C, H = (pd.DataFrame(x).T.sort_index().astype('float32') for x in (C, H))
r = C / C.shift() - 1
big = r.abs() > 0.6
void = big.astype('float32').rolling(252, min_periods=1).max() > 0
hh = H.shift().rolling(252, min_periods=240).max()
ok = (C >= 3) & ~void & hh.notna()
newh = (H > hh) & ok
ev = newh & (newh.shift().astype('float32').rolling(21, min_periods=21).max() == 0)
F = 21
fwd = C.shift(-F) / C - 1
mkt = fwd.where(ok).mean(1)
xs = fwd.sub(mkt, axis=0)
bad = big.astype('float32')[::-1].rolling(F, min_periods=1).max()[::-1].shift(-1) > 0   # a +-60% day in t+1..t+21

si = pd.read_json('engine/.cache/short_interest_polygon.jsonl', lines=True)
si = si[(si.avg_daily_volume > 0) & (si.short_interest > 0)]
dtc = si.pivot_table(index='settlement_date', columns='ticker', values='days_to_cover', aggfunc='last')
dtc.index = pd.to_datetime(dtc.index)
idx = C.index
p = idx.searchsorted(dtc.index) + 8
dtc = dtc[p < len(idx)]
dtc.index = idx[p[p < len(idx)]]
dtc = dtc[~dtc.index.duplicated(keep='last')].reindex(idx).ffill(limit=15).reindex(columns=C.columns)

BINS = [0, 1, 2, 4, 7, np.inf]
LAB = ['DTC 0-1', 'DTC 1-2', 'DTC 2-4', 'DTC 4-7', 'DTC 7+']
st = pd.DataFrame({'x': xs.stack(), 'dtc': dtc.stack(), 'ev': ev.stack(), 'bad': bad.reindex_like(C).stack(), 'ok': ok.stack()})
st = st[st.ok & st.x.notna() & st.dtc.notna()]
st['bin'] = pd.cut(st.dtc, BINS, labels=LAB, right=False)
st['yr'] = st.index.get_level_values(0).year


def row(x):
    x = x.sort_values()
    k = max(1, len(x) // 100)
    return (f"n {len(x):7d} mean {x.mean()*100:+6.2f}% median {x.median()*100:+6.2f}% P>+20% {(x > .2).mean()*100:5.1f}% "
            f"mean-top1% {x.iloc[:-k].mean()*100:+6.2f}%")


out = [__doc__.split('\n')[0], f"{st.ev.sum()} events, {len(st)} stock-days, {st.index.get_level_values(0).min():%Y-%m}.."
       f"{st.index.get_level_values(0).max():%Y-%m}; 21-session excess return vs the equal-weight market"]
for nm, sel in (('all', st.yr > 0), ('2018-21', st.yr <= 2021), ('2022+', st.yr >= 2022)):
    s = st[sel]
    out.append(nm)
    for b in LAB:
        e = s[s.ev & (s.bin == b)]
        out.append(f"  {b:8s} new high  {row(e[~e.bad].x)}  dropped(+-60%) {e.bad.sum()}")
        out.append(f"  {b:8s} all days  {row(s[(s.bin == b) & ~s.bad].x)}")
txt = '\n'.join(out)
print(txt)
open('engine/reports/short_squeeze_52wh.txt', 'w').write(txt + '\n')
