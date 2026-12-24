"""The stack's stock-signal techniques re-run on small caps, 2026-12-24: RSI(2) dip-buy (live rule: RSI(2) < 10 above SMA200,
exit close > SMA5), 3 down days hold 5 (close > SMA200), 5-bar z-score < -1 (exit z >= 0), deep pullback (15-day low close,
worst 1-day return of 10, above SMA200, exit close > yesterday's high). Universe = the flagship's point-in-time panel
(.data/panels.pkl from survivorship_smallcap_study EXPORT_PANELS: month-end USD market cap, delisted names included):
a name is live in month m+1 when its month-end-m cap < $2B; entries also need 20-day dollar volume >= $5M (flagship MIN_DVOL).
Split biotech/pharma (flagship sector pool XLV / XBI / ARKG / IDNA / GNOM / PSIL) vs the rest. Basket = rsi2_stocks.py sizing
(1/15 of capital per name, scaled when more than 15 hold). All signals trade at the signal-day close (shortcut: the z-score
original trades the next open). Costs 25 bp a side (50 bp round trip), stress 50 bp a side; ETFs (IWM, XBI) 1x, 2 bp a side.
Tails per no-average-verdicts: median trade, top 5% of trades' share of P&L, Sharpe without the best 10 days. Then the
stack ("A+3D take 4x, wait") + k x the stream's excess-of-bills return, all / IS 2020-23 / OOS 2024+.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/smallcap_signals.py"""
import pickle, sys
import numpy as np
import pandas as pd
import yfinance as yf
from engine import data
from engine.experiments.auditor_scan import prices

BIO = {'XLV', 'XBI', 'ARKG', 'IDNA', 'GNOM', 'PSIL'}
P = pickle.load(open('/app/.data/panels.pkl', 'rb'))   # our own EXPORT_PANELS output
sec = {**P['surv_sector'], **P['delisted_sector']}
mc = P['mktcap_usd']
names = [t for t in mc.columns if (mc[t] < 2e9).any()]
B = {}
for t in names:
    try:
        b = prices(t, 2015)
    except Exception:
        continue
    if len(b) > 250:
        B[t] = b
print('loaded', len(B), 'of', len(names))
c = pd.DataFrame({t: b.adj_close for t, b in B.items()}).sort_index()['2015-06-01':].astype(float)
hi = pd.DataFrame({t: b.adj_high for t, b in B.items()}).reindex(c.index).astype(float)
dv = pd.DataFrame({t: (b.close * b.volume).rolling(20).mean() for t, b in B.items()}).reindex(c.index).astype(float)
small = (mc[list(B)] < 2e9)
small.index = small.index + pd.offsets.MonthBegin(1)           # month-end-m cap decides month m+1
live = small.reindex(c.index, method='ffill', limit=100).fillna(False).astype(bool) & (dv >= 5e6)
r = c.pct_change(fill_method=None)
# >100% days: Polygon has x100 prints and reused tickers (SONN, RPHM, Q names), but FDA/buyout/squeeze days are real.
# Fake = gives back over half its log move the next day (or undoes the day before), < 1,000 shares, or a split within 3 days.
V = pd.DataFrame({t: b.volume for t, b in B.items()}).reindex(c.index).astype(float)
lr = np.log1p(r)
big = r > 1
rev_next, rev_prev = big & (lr.shift(-1) < -.5 * lr), big & (lr.shift() < -.5 * lr)
spl = pd.DataFrame(False, c.index, c.columns)
for t in big.columns[big.any()]:
    for d in pd.to_datetime(data.splits(t).execution_date):
        spl.loc[d - pd.Timedelta(days=3):d + pd.Timedelta(days=3), t] = True
fake = rev_next | rev_prev | (big & (V < 1000)) | (big & spl)
MASKNOTE = (f">100% days {int(big.sum().sum())}: fake {int(fake.sum().sum())} (reverse next day {int(rev_next.sum().sum())}, undo "
            f"day before {int(rev_prev.sum().sum())}, < 1,000 shares {int((big & (V < 1000)).sum().sum())}, split +-3d "
            f"{int((big & spl).sum().sum())}), kept {int((big & ~fake).sum().sum())}")
r = r.mask(fake | rev_next.shift().fillna(False) | rev_prev.shift(-1).fillna(False))   # the fake day and its reversal
if 'drop100' in sys.argv:   # variant: no >100% day at all
    r = r.mask(big)
    MASKNOTE += '; DROP100: every >100% day removed too'


def rsi2(x):
    d = x.diff()
    return 100 - 100 / (1 + d.clip(lower=0).ewm(alpha=.5).mean() / (-d).clip(lower=0).ewm(alpha=.5).mean())


def signals(c, hi):
    """name -> (entry, exit, max hold) frames, decided at the close."""
    s200 = c > c.rolling(200).mean()
    z = (c - c.rolling(5).mean()) / c.rolling(5).std()
    r1 = c.pct_change(fill_method=None)
    return {
        'RSI(2) dip-buy': (s200 & (rsi2(c) < 10), c > c.rolling(5).mean(), None),
        '3 down days hold 5': (s200 & ((c.diff() < 0).rolling(3).sum() == 3), c * False, 5),
        '5-bar z-score < -1': (z < -1, z >= 0, None),
        'deep pullback': (s200 & (c == c.rolling(15).min()) & (r1 == r1.rolling(10).min()), c > hi.shift(1), None),
    }


def hold(ent, ex, maxh, ok):
    """Position matrix (1 = held over the next session) and trades (entry day, ticker, sessions held)."""
    E, X, O = ent.values, ex.values, ok.values
    H = np.zeros(E.shape)
    tr = []
    for j in range(E.shape[1]):
        i, n = 0, E.shape[0]
        while i < n - 1:
            if E[i, j] and O[i, j]:
                k = i + 1
                while k < n - 1 and not X[k, j] and (maxh is None or k - i < maxh):
                    k += 1
                H[i:k, j] = 1
                tr.append((ent.index[i], ent.columns[j], k - i))
                i = k
            else:
                i += 1
    return pd.DataFrame(H, ent.index, ent.columns), tr


def book(H, r, cost, slots=15):
    W = H.div(np.maximum(H.sum(1), slots), axis=0)
    return (W.shift(1) * r.fillna(0)).sum(1) - cost * W.diff().abs().sum(1), W


E = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait']
stk = E.pct_change().dropna()
f = yf.download('BIL', start='2015-01-01', progress=False, auto_adjust=True)['Close'].squeeze().pct_change()
sh = lambda x: x.mean() / x.std() * 252 ** .5 if x.std() > 0 else 0.0
per = lambda x: f"all {sh(x):5.2f} | 16-19 {sh(x['2016':'2019']):5.2f} | IS {sh(x['2020':'2023']):5.2f} | OOS {sh(x['2024':]):5.2f}"


def report(nm, p, W, tr_r):
    p = p['2016':]
    eq = (1 + p).cumprod(); cg = eq.iloc[-1] ** (252 / len(p)) - 1
    tr_r = np.sort(np.array(tr_r))[::-1]
    top = tr_r[:max(1, len(tr_r) // 20)].sum() / tr_r.sum() if len(tr_r) and tr_r.sum() else np.nan
    ex_top = p.drop(p.nlargest(10).index)
    ix = stk.index.intersection(p.index); fr = f.reindex(ix).fillna(0)
    e = p[ix] - fr * W.sum(1).shift(1).reindex(ix).fillna(0); s = stk[ix] - fr
    add = '  '.join(f"+{k}x {sh(s + k * e):4.2f}/{sh((s + k * e)['2020':'2023']):4.2f}/{sh((s + k * e)['2024':]):4.2f}" for k in (.25, .5, 1))
    return [f"{nm}: Sh {per(p)} | CAGR {cg * 100:6.2f}% DD {(eq / eq.cummax() - 1).min() * 100:6.1f}% "
            f"invested {W.sum(1)['2016':].mean() * 100:3.0f}% corr stack {p[ix].corr(stk[ix]):+.2f}",
            f"   trades {len(tr_r)} median {np.median(tr_r) * 100 if len(tr_r) else 0:+.2f}% top5% share {top:5.2f} | Sh w/o best 10 days {sh(ex_top):5.2f}"
            f" | stack ex-bills {sh(s):4.2f}/{sh(s['2020':'2023']):4.2f}/{sh(s['2024':]):4.2f} -> {add}"]


out = [__doc__.split('\n')[0], MASKNOTE, f"universe {len(B)} names, live per day median {live.sum(1)['2016':].median():.0f}"
       f" (bio {live[[t for t in B if sec.get(t) in BIO]].sum(1)['2016':].median():.0f})"]
SIG = signals(c, hi)
groups = {'all small': list(B), 'biotech/pharma small': [t for t in B if sec.get(t) in BIO],
          'non-bio small': [t for t in B if sec.get(t) not in BIO]}
cs = np.log1p(r.fillna(0)).cumsum()
for sn, (ent, ex, mh) in SIG.items():
    out.append(f"\n== {sn}")
    H, tr = hold(ent, ex.fillna(False), mh, live)
    tret = {(d, t): np.expm1(cs[t].iloc[cs.index.get_loc(d) + k] - cs.at[d, t]) for d, t, k in tr}
    for g, cols in groups.items():
        tr_g = [v - .005 for (d, t), v in tret.items() if t in cols]
        p, W = book(H[cols], r[cols], .0025)
        out += report(f"{g} 25bp", p, W, tr_g)
        out.append(f"   {g} at 50bp a side: Sh {per(book(H[cols], r[cols], .005)[0]['2016':])}")
    for tk in ('IWM', 'XBI'):
        b = data.bars(tk, '2015-01-01')
        cc, hh = b.adj_close.to_frame(tk), (b.adj_high).to_frame(tk)
        e1, x1, m1 = signals(cc, hh)[sn]
        H1, t1 = hold(e1, x1.fillna(False), m1, cc.notna())
        r1 = cc.pct_change(fill_method=None)
        p1 = (H1.shift(1) * r1.fillna(0)).sum(1) - .0002 * H1.diff().abs().sum(1)
        tr1 = [cc[tk].iloc[cc.index.get_loc(d) + k] / cc.at[d, tk] - 1 - .0004 for d, _, k in t1]
        out += report(f"{tk} 1x 2bp", p1, H1, tr1)
print('\n'.join(out))
open(f"engine/reports/smallcap_signals{'_drop100' if 'drop100' in sys.argv else ''}.txt", 'w').write('\n'.join(out) + '\n')
