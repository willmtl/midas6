# Shanghai gold leads, London/NY flat -> GLD calls? SGE Shanghai Gold Benchmark PM price (14:15 Beijing = 01:15/02:15 ET,
# CNY/g, en.sge.com.cn/graph/DayilyJzj, cached engine/.cache/sge/) in USD/oz at the prior day's FRED DEXCHUS. Shanghai's
# overnight move: log SGE_PM(t) - log GLD close(t-1) less its rolling 60-day median (the onshore premium drifts). "London flat" =
# GLD's open gap (t-1 close to t open, after London AM) small. Does GLD follow from the open (open->close t, close t->t+5)?
# Underlying first; IS 2016-23 / OOS 2024+. Output: engine/reports/sge_gold_lead.txt
import json, numpy as np, pandas as pd
import engine.data as D
j = json.load(open('engine/.cache/sge/benchmark_2016_2026.json'))
sge = pd.Series({pd.Timestamp(t, unit='ms', tz='Asia/Shanghai').tz_localize(None).normalize(): v for t, v in j['wp']}).sort_index()
fx = pd.read_csv('engine/.cache/fred/DEXCHUS.csv', index_col=0, parse_dates=True).iloc[:, 0].pipe(pd.to_numeric, errors='coerce').ffill()
g = D.bars('GLD', '2016-01-01')
X = pd.DataFrame({'o': g.open, 'c': g.close})
X['pc'] = X.c.shift(); X['sge'] = sge.reindex(X.index)
X['fx'] = fx.shift().reindex(X.index, method='ffill')
X = X.dropna()
X['raw'] = np.log(X.sge * 31.1035 / X.fx) - np.log(X.pc)
X['lead'] = X.raw - X.raw.rolling(60).median().shift()
X['gap'] = np.log(X.o / X.pc); X['oc'] = np.log(X.c / X.o); X['c5'] = np.log(g.close.shift(-5).reindex(X.index) / X.c)
X = X.dropna()
sd = X.lead.rolling(250, min_periods=60).std().shift()
X['z'] = X.lead / sd; X = X.dropna()
out = [f'days {len(X)} {X.index[0].date()}..{X.index[-1].date()} | corr(lead, gap) {X.lead.corr(X.gap):.2f} corr(lead, oc) {X.lead.corr(X.oc):+.3f} corr(lead, c5) {X.lead.corr(X.c5):+.3f}']
for name, h in (('IS 2016-23', X[:'2023']), ('OOS 2024+', X['2024':])):
    out.append(f'\n{name}: n {len(h)} | share of lead already in the open: slope gap~lead {np.polyfit(h.lead, h.gap, 1)[0]:.2f}')
    for zc in (1, 1.5, 2):
        for flat in (None, 0.25):
            m = (h.z > zc) if flat is None else (h.z > zc) & (h.gap.abs() < flat * h.lead.abs())
            for side, mm in (('up', m), ('down', ((h.z < -zc) if flat is None else (h.z < -zc) & (h.gap.abs() < flat * h.lead.abs())))):
                s = h[mm]
                if len(s) < 3: out.append(f'  z>{zc} {side:4s} flat={flat}: n {len(s)}'); continue
                oc, c5 = s.oc * 1e4, s.c5 * 1e4
                top = oc.abs().nlargest(max(1, len(s) // 10)).index
                out.append(f'  |z|>{zc} {side:4s} London-flat={"gap<" + str(flat) + "xlead" if flat else "any":12s} n {len(s):4d} | open->close median {oc.median():+6.1f}bp mean {oc.mean():+6.1f} '
                           f't {oc.mean() / oc.std() * np.sqrt(len(s)):+.1f} win {(oc > 0).mean():.0%} ex-top10% mean {oc.drop(top).mean():+6.1f} | close->+5d median {c5.median():+6.1f} mean {c5.mean():+6.1f}')
oc = X.oc * 1e4
out.append(f'\nall days open->close mean {oc.mean():+.1f}bp median {oc.median():+.1f}; close->+5d mean {X.c5.mean() * 1e4:+.1f}')
print('\n'.join(out)); open('engine/reports/sge_gold_lead.txt', 'w').write('\n'.join(out) + '\n')
