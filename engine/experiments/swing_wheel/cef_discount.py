# Sharpe 4 search: closed-end fund discount reversion. Daily NAVs are on EODHD as X<ticker>X.US (free in our plan).
# ~80 liquid CEFs that trade today (survivorship: CEFs mostly merge rather than die; flagged in the report).
# z = (discount - its 252-day mean) / 252-day std, signal lagged a day (NAV posts after the close). Weekly: long the most
# discounted-vs-own-history quintile, short the richest quintile, equal weight; 20 bp/side, borrow 2%/yr on shorts.
# Returns from adjusted closes (distributions included). Also long-only (top quintile minus 0) as a variant.
import numpy as np, pandas as pd
import engine.data as D
s = open('engine/experiments/swing_wheel/no_short_combo.py').read(); exec(s[:s.index('m = mr(BRD, R)[0]')])
CEF = """PDI PTY PCN PFL PHK PCI PDO PFN RCS GOF UTF UTG BST BSTZ EOS EOI ETV ETY ETW EXG ETJ ETB BDJ BXMX QQQX NFJ USA GDV GAB GUT
RVT RQI RNP DNP JPC JQC NVG NEA NAD NZF NUV BTZ BIT HYT EVV EFR EFT BGB BGX FRA BHK HQH HQL THQ BME CII BGY BCX BOE KYN NML
CEM CRF CLM DSL DBL AWF EMD HIO NBB JFR VVR VTA OXLC ECC GLU GGN GLO GHY HIX MCI MHD MUI MQY BLE CHI CHY CSQ AOD AGD""".split()
def get(sym):
    def build():
        j = D._eodhd(f'eod/{sym}.US', **{'from': '2015-01-01'})
        return pd.DataFrame(j)[['date', 'close', 'adjusted_close']] if j else pd.DataFrame(columns=['date', 'close', 'adjusted_close'])
    return D._cached(f'cef/{sym}_20261222', build).assign(date=lambda x: pd.to_datetime(x.date)).set_index('date')
P, N, A = {}, {}, {}
for tk in CEF:
    try:
        p, n = get(tk), get(f'X{tk}X')
    except Exception as e:
        print(tk, 'skip', type(e).__name__); continue
    if len(p) > 500 and len(n) > 500:
        P[tk], N[tk], A[tk] = p.close, n.close, p.adjusted_close
P, N, A = (pd.DataFrame(x).sort_index() for x in (P, N, A))
P = P[~P.index.duplicated()]; N = N[~N.index.duplicated()].reindex(P.index).ffill(limit=3); A = A[~A.index.duplicated()]
print(f"{P.shape[1]} CEFs with NAVs, {P.index[0]:%Y-%m} to {P.index[-1]:%Y-%m}")
disc = P / N - 1
z = ((disc - disc.rolling(252, min_periods=126).mean()) / disc.rolling(252, min_periods=126).std()).shift(1)
ret = A.pct_change(fill_method=None).clip(-.3, .3).fillna(0)
f = rf.reindex(ret.index).ffill().fillna(0); r = E.pct_change().dropna()
sh = lambda x: x.mean() / x.std() * 252 ** .5
def book(wd):
    w = wd[wd.index.weekday == 4].reindex(wd.index).ffill().fillna(0)
    return (w.shift() * ret).sum(1) - .002 * w.diff().abs().sum(1) - .02 / 252 * w.clip(upper=0).abs().sum(1) - w.sum(1).shift().fillna(0) * f
q = z.rank(1, pct=True); lo, hi = (q <= .2).astype(float), (q >= .8).astype(float)
streams = {'L/S quintile': lo.div(lo.sum(1), axis=0).fillna(0) - hi.div(hi.sum(1), axis=0).fillna(0),
           'long cheap quintile, short SPY beta 0': lo.div(lo.sum(1), axis=0).fillna(0),
           'L/S z<-1 vs z>1': (z < -1).astype(float).div((z < -1).sum(1), axis=0).fillna(0) - (z > 1).astype(float).div((z > 1).sum(1), axis=0).fillna(0)}
for name, wd in streams.items():
    p = book(wd)['2016':]; p = p[p.ne(0).cummax()]
    ix = r.index.intersection(p.index); qx = p[ix]
    print(f"{name}: ex Sharpe all {sh(p):.2f}, 2016-19 {sh(p[:'2019']):.2f}, IS {sh(p['2020':'2023']):.2f}, OOS {sh(p['2024':]):.2f}; vol {p.std()*252**.5*100:.1f}%; CAGR ex {((1+p).prod()**(252/len(p))-1)*100:.1f}%; corr to stack {r[ix].corr(qx):.2f}")
    for k in (.5, 1, 2, 4):
        y = r[ix] + k * qx; e = y - f.reindex(ix).fillna(0); eq = (1 + y).cumprod()
        print(f"   stack + {k}x: ex Sharpe all {sh(e):.2f}, IS {sh(e[:'2023']):.2f}, OOS {sh(e['2024':]):.2f}; raw {sh(y):.2f}; CAGR {(eq.iloc[-1]**(252/len(y))-1)*100:.1f}%; maxDD {(eq/eq.cummax()-1).min()*100:.1f}%")
    m = p.resample('ME').apply(lambda x: (1 + x).prod() - 1); print(f"   best 3 months / total excess: {m.nlargest(3).sum()/m.sum()*100:.0f}%; 2020-03 month {m.get(pd.Timestamp('2020-03-31'), np.nan)*100:.1f}%")
