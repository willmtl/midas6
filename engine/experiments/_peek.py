import sys; sys.path.insert(0, 'engine/experiments/ideas25')
from _h import *
s = surface(); px, adj = close()
for d in (pd.Timestamp('2026-10-09'), pd.Timestamp('2024-05-10')):
    g = s[s.date == d]; es, el = nearest_exp(g, 7), nearest_exp(g, 30); gx = s[s.date == es]
    print(d, es, el, 'S', g.S.iloc[0], 'close', px[d], 'close exp', px[es], 'S exp', gx.S.iloc[0])
    for rt, dl in (('P', -.15), ('C', .15)):
        q = pick(g, rt, es, delta=dl); ql = quote(g, rt, el, q.strike); qx = quote(gx, rt, el, q.strike)
        print(rt, q.strike, 'short', q.bid, q.ask, q.delta.round(3), q.iv.round(3), '| long', ql.bid, ql.ask, ql.iv.round(3), '| long at exit', qx.bid, qx.ask, 'settle', settle(px, rt, q.strike, es))
