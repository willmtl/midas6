# Chart data for the RSI(2) dip-buy on 15 ETFs (long_only_streams2.py mr(BRD, R), 1/15 each): held days per ETF, trades, equity.
# Trade return = held closes: entry close s to the close after the last held day (W at close t earns day t+1).
# Writes engine/reports/rsi2_dipbuy.html (self-contained, vanilla JS).
import json
src = open('engine/experiments/swing_wheel/long_only_streams2.py').read(); exec(src[:src.index('mr5 = mr(EQ5, R)')])
cap = {}
_run = run
def run(W, R_):
    cap['W'] = W; return _run(W, R_)
r = mr(BRD, R)[0]; W = (cap['W'] > 0).astype(int)[r.index[0]:]  # stream starts with the stack (2020-03)
tr_ = []
for a in BRD:
    on = W[a]; st_ = on.index[(on == 1) & (on.shift(fill_value=0) == 0)]; en = on.index[(on == 1) & (on.shift(-1, fill_value=0) == 0)]
    for s, e in zip(st_, en):
        tr_.append(dict(t=a, s=f"{s:%Y-%m-%d}", e=f"{e:%Y-%m-%d}", d=int(on[s:e].sum()), r=round(float((1 + R[a][s:].iloc[1:on[s:e].size + 1].fillna(0)).prod() - 1) * 100, 2)))
spy = (1 + R['SPY'].fillna(0)).cumprod(); eq = (1 + r.fillna(0)).cumprod()
D_ = dict(dates=[f"{d:%Y-%m-%d}" for d in W.index], tk=BRD, held={a: W[a].tolist() for a in BRD}, n=W.sum(1).tolist(),
          eq=eq.reindex(W.index).ffill().round(4).tolist(), spy=(spy.reindex(W.index) / spy.reindex(W.index).iloc[0]).round(4).tolist(), trades=tr_)
html = open('engine/experiments/swing_wheel/rsi2_chart.html.tpl').read().replace('__DATA__', json.dumps(D_))
open('engine/reports/rsi2_dipbuy.html', 'w').write(html)
print(len(tr_), 'trades', W.index[0], W.index[-1])
