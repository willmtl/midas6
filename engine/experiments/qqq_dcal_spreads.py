import datetime as dt, pandas as pd, numpy as np, os
from engine.theta_rest import ThetaClient  # through the shared Theta Terminal: a direct login kicks its session
fp = 'engine/.cache/qqq_dcal_spreads.parquet'
if not os.path.exists(fp):
    c = ThetaClient(api_key=os.environ['K'])
    _tmp = str(fp) + ".tmp"
    c.option_history_eod(symbol='QQQ', expiration='*', max_dte=45, start_date=dt.date(2026, 12, 14),
                         end_date=dt.date(2026, 12, 18)).to_pandas().to_parquet(_tmp)
    os.replace(_tmp, fp)
d = pd.read_parquet(fp)
d['day'] = pd.to_datetime(pd.to_datetime(d.created).dt.date); d['exp'] = pd.to_datetime(pd.to_datetime(d.expiration).dt.date)
d['dte'] = (d.exp - d.day).dt.days; d['r'] = d.right.str.upper().str[0]
d = d[(d.bid > 0) & (d.ask > 0)].copy(); d['mid'] = (d.bid + d.ask) / 2; d['sp'] = d.ask - d.bid
for day, g in d.groupby('day'):
    e0 = g.dte.min(); n = g[g.dte == e0]
    k = (n[n.r == 'C'].set_index('strike').mid - n[n.r == 'P'].set_index('strike').mid).dropna()
    i = np.argmin(np.abs(k.values)); S = k.index[i] + k.iloc[i]
    es = np.sort(g.dte.unique()); e7 = es[np.argmin(abs(es - 7))]; e30 = es[np.argmin(abs(es - 30))]
    out, deb, hs = [], 0, 0
    for r, m in (('P', 0.974), ('C', 1.026)):
        a = g[(g.r == r) & (g.dte == e7)].set_index('strike'); b = g[(g.r == r) & (g.dte == e30)].set_index('strike')
        ks = a.index.intersection(b.index); K = ks[np.argmin(abs(ks - S * m))]
        sh, lo = a.loc[K], b.loc[K]
        deb += lo.mid - sh.mid; hs += (sh.sp + lo.sp) / 2
        out.append(f'{r} {K:g}: 7d {sh.bid:.2f}/{sh.ask:.2f} 30d {lo.bid:.2f}/{lo.ask:.2f}')
    print(day.date(), f'spot {S:.1f} ({e7}d/{e30}d)', ' | '.join(out),
          f'| debit {deb:.2f}, half-spreads 4 legs {hs:.3f} = {hs / deb:.1%} of debit, open+close {2 * hs / deb:.1%}')
