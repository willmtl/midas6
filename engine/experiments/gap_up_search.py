"""Search for an edge after SPY gap ups: single + 2-way conditions, chosen in-sample, judged out-of-sample.
Gap-up day t: open_t > close_{t-1}. Targets from the gap-day close: close t+1/t+3/t+5 (minus the all-days mean),
plus same-day open->close (fade or follow the gap intraday) and next-day overnight close_t -> open_{t+1}.
Selection: IS 1993-2009 (t on excess), OOS 2010+, plus cross-check on QQQ/IWM/DIA over their full history.
Run: deck-stack exec backend -- python -u engine/experiments/gap_up_search.py"""
import itertools
import numpy as np, pandas as pd
import yfinance as yf

TICKS = ['SPY', 'QQQ', 'IWM', 'DIA']
raw = yf.download(TICKS + ['^VIX'], start='1993-01-01', auto_adjust=True, progress=False)
vix = raw['Close']['^VIX']


def feats(tk):
    d = pd.DataFrame({k: raw[c][tk] for k, c in [('o', 'Open'), ('h', 'High'), ('l', 'Low'), ('c', 'Close'), ('v', 'Volume')]}).dropna()
    d['pc'] = d.c.shift()
    d['gap'] = d.o / d.pc - 1
    tr = pd.concat([d.h - d.l, (d.h - d.pc).abs(), (d.l - d.pc).abs()], axis=1).max(axis=1) / d.pc
    d['gap_atr'] = d.gap / tr.rolling(20).mean().shift()          # gap in units of prior ATR
    d['oc'] = d.c / d.o - 1                                         # gap-day intraday
    d['clv'] = (d.c - d.l) / (d.h - d.l).replace(0, np.nan)        # close location in day range
    d['r1p'] = d.pc / d.pc.shift() - 1                              # return of the day before the gap
    d['r5p'] = d.pc / d.c.shift(6) - 1                              # 5d return into the gap open
    d['sma200'] = d.pc > d.c.rolling(200).mean().shift()
    d['ath'] = 1 - d.pc / d.pc.cummax()
    d['vixl'] = vix.reindex(d.index).shift()
    d['vixchg'] = vix.reindex(d.index) / d.vixl - 1                 # VIX change on the gap day (known at close)
    d['relv'] = d.v / d.v.rolling(20).mean().shift()
    d['gstreak'] = (d.gap > 0).astype(int).groupby((d.gap <= 0).cumsum()).cumsum()
    d['dow'] = d.index.dayofweek
    up = d.c.diff().clip(lower=0); dn = (-d.c.diff()).clip(lower=0)
    d['rsi2p'] = (100 - 100 / (1 + up.ewm(alpha=.5).mean() / dn.ewm(alpha=.5).mean())).shift()
    for h in (1, 3, 5):
        d[f'f{h}'] = d.c.shift(-h) / d.c - 1
    d['on1'] = d.o.shift(-1) / d.c - 1
    return d.dropna(subset=['gap', 'f5'])


# conditions on the gap day; all use information known at the gap-day close
CONDS = {
    'gap>0.5%': lambda d: d.gap > .005, 'gap>1%': lambda d: d.gap > .01,
    'gapATR>0.5': lambda d: d.gap_atr > .5, 'gapATR>1': lambda d: d.gap_atr > 1,
    'filled': lambda d: d.c <= d.pc, 'extend': lambda d: d.c > d.o, 'oc<-0.5%': lambda d: d.oc < -.005,
    'clv<0.2': lambda d: d.clv < .2, 'clv>0.8': lambda d: d.clv > .8,
    'prevdown': lambda d: d.r1p < 0, 'prev<-1%': lambda d: d.r1p < -.01, 'r5p<-2%': lambda d: d.r5p < -.02,
    'r5p>2%': lambda d: d.r5p > .02,
    'above200': lambda d: d.sma200, 'below200': lambda d: ~d.sma200,
    'ath<1%': lambda d: d.ath < .01, 'ath7-15%': lambda d: d.ath.between(.07, .15), 'ath>15%': lambda d: d.ath > .15,
    'vix>25': lambda d: d.vixl > 25, 'vix<15': lambda d: d.vixl < 15, 'vixup': lambda d: d.vixchg > 0,
    'vixdn5%': lambda d: d.vixchg < -.05,
    'relv>1.3': lambda d: d.relv > 1.3, 'relv<0.8': lambda d: d.relv < .8,
    'streak>=3': lambda d: d.gstreak >= 3, 'firstgap': lambda d: d.gstreak == 1,
    'mon': lambda d: d.dow == 0, 'fri': lambda d: d.dow == 4,
    'rsi2<20': lambda d: d.rsi2p < 20, 'rsi2>80': lambda d: d.rsi2p > 80,
}
TGT = ['f1', 'f3', 'f5', 'oc', 'on1']
CLOSE_INFO = {'filled', 'extend', 'oc<-0.5%', 'clv<0.2', 'clv>0.8', 'vixup', 'vixdn5%', 'relv>1.3', 'relv<0.8'}  # not known at the open


def t(x): return x.mean() / x.std() * np.sqrt(len(x)) if len(x) > 5 and x.std() > 0 else np.nan


def apart(x, idx, h):   # f3/f5 windows of nearby signal days overlap: t only on signal days >= h sessions apart
    keep, last = [], -h
    for i, q in enumerate(idx.get_indexer(x.index)):
        if q - last >= h:
            keep.append(i); last = q
    return x.iloc[keep]


H = {'f1': 1, 'f3': 3, 'f5': 5, 'oc': 1, 'on1': 1}


def scan(d, base):
    g = d[d.gap > 0]
    m = {k: f(g).fillna(False).astype(bool) for k, f in CONDS.items()}
    rows = []
    for a, b in [(k, None) for k in m] + list(itertools.combinations(m, 2)):
        mask = m[a] & (m[b] if b else True)
        s = g[mask]
        if len(s) < 30: continue
        for y in TGT:
            if y == 'oc' and {a, b} & CLOSE_INFO: continue  # look-ahead for the intraday target
            e = s[y] - base[y]
            rows.append(dict(rule=a + ('&' + b if b else ''), y=y, n=len(s), ex=e.mean() * 100, t=t(apart(e, d.index, H[y]))))
    return pd.DataFrame(rows)


D = {k: feats(k) for k in TICKS}
spy = D['SPY']
IS, OOS = spy.loc[:'2009'], spy.loc['2010':]
bIS, bOOS = IS[TGT].mean(), OOS[TGT].mean()  # oc/on1 baselines = all days
si, so = scan(IS, bIS), scan(OOS, bOOS)
r = si.merge(so, on=['rule', 'y'], suffixes=('_is', '_oos'))
print(f'tests {len(r)}; IS |t|>3: {(r.t_is.abs() > 3).sum()}; same-sign OOS t>2 among them: '
      f'{((r.t_is.abs() > 3) & (np.sign(r.t_is) == np.sign(r.t_oos)) & (r.t_oos.abs() > 2)).sum()}')
# expected by chance: at |t|>3 about 0.27% of tests
top = r[r.t_is.abs() > 2.5].assign(keep=lambda x: np.sign(x.t_is) == np.sign(x.t_oos)).sort_values('t_is', key=abs, ascending=False)
pd.set_option('display.width', 220); pd.set_option('display.max_rows', 200)
print('\n=== IS |t|>2.5, with OOS (2010+) ===')
print(top.round(3).head(60).to_string(index=False))
surv = top[top.keep & (top.t_oos.abs() > 2)]
print('\n=== survivors on QQQ/IWM/DIA full history ===')
for tk in ['QQQ', 'IWM', 'DIA']:
    d = D[tk]; s = scan(d, d[TGT].mean()).set_index(['rule', 'y'])
    surv = surv.join(s[['n', 'ex', 't']].add_suffix('_' + tk), on=['rule', 'y'])
print(surv.round(3).to_string(index=False))
