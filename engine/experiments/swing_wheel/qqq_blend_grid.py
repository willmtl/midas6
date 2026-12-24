# Tune the stack / low-delta QQQ wheel blend (qqq_wheel_variants.py, "pd 0.1 dte 30" at 20%): put delta, DTE, weight.
# Its claim is drawdown, so each blend is compared with the stack de-levered by the same weight into T-bills (same CAGR cut, no wheel).
# 15:50 chains; picked on 2020-23, 2024+ untouched. Variant equity cached in engine/.cache/qqq_blend_<pd>_<dte>.csv.
import os
import engine.data as D
def chain_eod(tk, year, max_dte=60):
    df = D.chain_at(tk, year, '15:50', max(max_dte, 60))
    return df[(df.expiration - df.date).dt.days <= max_dte].assign(close=lambda x: (x.bid + x.ask) / 2)
D.chain_eod = chain_eod
src = open('engine/experiments/swing_wheel/etf_wheels.py').read()
exec(src[:src.index("for tk in")])
bt = Backtest(dataclasses.replace(Config(), universe=("QQQ",)), "2020-03-02"); calls = WH.rules(bt, "QQQ")["down+intra"]
import yfinance as yf
bil = yf.download('BIL', start='2019-01-01', progress=False, auto_adjust=True)['Close'].squeeze().pct_change().reindex(sr.index).fillna(0)
def stats(r):
    c = (1 + r).cumprod(); return (c.iloc[-1] ** (252 / len(r)) - 1) * 100, r.mean() / r.std() * 252 ** .5, (c / c.cummax() - 1).min() * 100
def tails(r):
    m = (1 + r).resample('ME').prod() - 1
    return r.nsmallest(5).sum() * 100, m.min() * 100, m.nsmallest(3).sum() * 100
rows = []
for pd_ in (0.05, 0.10, 0.15):
    for dte in (21, 30, 45):
        f = f'engine/.cache/qqq_blend_{pd_}_{dte}.csv'
        if not os.path.exists(f):
            e = WH.wheel(bt, "QQQ", calls=calls, roll=True, pd_=pd_, dte=dte, exp_same=True, cd=0.5, cap=CAP, marks=True)[0]
            e.to_csv(f)
        r = pd.read_csv(f, index_col=0, parse_dates=True).iloc[:, 0].pct_change().reindex(sr.index).fillna(0)
        for w in (0.1, 0.2, 0.3, 0.4):
            x = (1 - w) * sr + w * r; cash = (1 - w) * sr + w * bil
            for part, sl in (('all', slice(None)), ('IS', slice(None, '2023')), ('OOS', slice('2024', None))):
                a, c = stats(x[sl]), stats(cash[sl]); t, tc = tails(x[sl]), tails(cash[sl])
                rows.append(dict(pd=pd_, dte=dte, w=w, part=part, cagr=a[0], sh=a[1], dd=a[2], w5=t[0], wm=t[1], w3m=t[2],
                                 cash_cagr=c[0], cash_sh=c[1], cash_dd=c[2], cash_w5=tc[0], cash_wm=tc[1], cash_w3m=tc[2], corr=sr[sl].corr(r[sl])))
        print(pd_, dte, "done", flush=True)
df = pd.DataFrame(rows).round(3); df.to_csv('engine/reports/qqq_blend_grid.csv', index=False)
print(f"stack alone {st(S)}  tails all {tails(sr)}")
print(df.to_string())
