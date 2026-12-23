"""Dealer GEX as a gate on every other technique with a daily stream (user: "test it on everything else", 2026-12-23).
GEX = gex_regime.gex_series (QQQ / SPY / IWM, EOD chains x that morning's OI), taken from the PRIOR session (known before
the day's return; the 15:50 same-day value carries a small volume look-ahead, RESEARCH_LOG 12199).
Streams: stack_mix_mr_btc.py's (stack c3 fill .5, 4%-day swing sleeve, shell shorts, MR K5 ETF, BTC 20d) + flagship,
hedged K20 cluster book (cluster_sleeve.csv), the 60+ real-price wheels (wheel_diversify_equity*.csv: equal-weight basket,
mega-cap wheels, IWM wheel), mega contrarian d20 (mega_news/contrarian_book.csv), gap-up book (gap_up_book.py: SPY hold 3,
QQQ hold 5), QQQ long ATM straddles (long_straddle_search.trade: 7 DTE held 1 / 5 days, 30 DTE held 5, at quotes 15:50).
Per stream: daily return by GEX regime (all / IS 2020-23 / OOS 2024+): n, mean, q01 q50 q99, share of the stream's top / bottom
1% days; then on the full mix (stack_new_streams.py's: .7 core + .3 shells + .1 flagship + .1 BTC - margin, sleeve 12%/3%),
the stream switched off when GEX < 0 / when GEX >= 0 (outside streams added at 0.1, margin-charged).
shortcut: an off day is cash at 0 (no T-bill) and the gate is daily (a held position is not closed, its days are dropped):
an upper bound for a gated entry rule.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/stack_gex_all.py"""
import dataclasses, glob
DOC = __doc__
src = open('engine/experiments/swing_wheel/stack_mix_mr_btc.py').read()
exec(src[:src.index('print(f"MR K5')])
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.gex_regime import gex_series
bq = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ', 'IWM')), '2020-03-02')
GX = {tk: gex_series(bq, tk).reindex(sess).ffill().shift(1) for tk in ('QQQ', 'SPY', 'IWM')}

dn = (q / q.rolling(200).mean() < 1).reindex(sess, method='ffill').shift(1).fillna(False).values.astype(bool); S5 = np.where(dn, .03, .12) * 5
FL = pd.read_csv('engine/.cache/flagship_daily.csv', index_col=0, parse_dates=True).iloc[:, 0].reindex(sess).fillna(0)
sr = G['A+3D c3 a1.0 m1 vix>13 fill 0.50'].pct_change().fillna(0).reindex(sess).fillna(0)
W = pd.concat([pd.read_csv(f, index_col=0, parse_dates=True) for f in sorted(glob.glob('engine/reports/wheel_diversify_equity*.csv'))], axis=1)
W = W.loc[:, ~W.columns.duplicated()].pct_change().reindex(sess).fillna(0)
MEGA = [c for c in W if c.split()[0] in 'AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO NFLX AMD'.split()]
ns_g = {}; sg = open('engine/experiments/gap_up_book.py').read(); exec(sg[:sg.index('for tk in TICKS:')], ns_g)
def gap(tk, h, on=None):
    d = ns_g['frame'](tk); sig = (d.gap > 0) & (d.clv < .2) & d.vixup
    if on is not None:
        sig &= on.reindex(d.index).fillna(False).astype(bool)
    return ns_g['book'](d, sig, h)[0].reindex(sess).fillna(0)
X = {'stack c3 fill .5 (core)': (sr, 'QQQ'), '4%-day swing sleeve (per slot)': (Rs, 'QQQ'), 'shell shorts': (SH, 'SPY'),
     'MR K5 ETF': (MR, 'SPY'), 'BTC 20d trend': (BTC, 'QQQ'), 'flagship small caps': (FL, 'IWM'),
     'cluster book hedged K20': (pd.read_csv('engine/reports/cluster_sleeve.csv', index_col=0, parse_dates=True).x_hedged_K20.reindex(sess).fillna(0), 'SPY'),
     f'real wheel basket ({W.shape[1]} names, eq wt)': (W.mean(1), 'SPY'), f'mega-cap wheels ({len(MEGA)})': (W[MEGA].mean(1), 'QQQ'),
     'IWM wheel (down)': (W['IWM down'], 'IWM'),
     'mega contrarian d20': (pd.read_csv('engine/reports/mega_news/contrarian_book.csv', index_col=0, parse_dates=True).d20_ret.reindex(sess).fillna(0), 'QQQ'),
     'gap-up SPY hold 3': (gap('SPY', 3), 'SPY'), 'gap-up QQQ hold 5': (gap('QQQ', 5), 'QQQ')}

def mix(core=sr, rs=Rs, sh=SH, fl=FL, btc=BTC, extra=0):
    return .7 * ((1 - S5 * Ns) * core + S5 * rs) + .3 * sh + .1 * fl + .1 * btc - .2 * mr + extra
key = {'stack c3 fill .5 (core)': 'core', '4%-day swing sleeve (per slot)': 'rs', 'shell shorts': 'sh', 'flagship small caps': 'fl', 'BTC 20d trend': 'btc'}
M0 = mix()
out = [DOC.split('\n')[0], f"full mix: all {fmt(M0[P])}  IS {fmt(M0[IS])}  OOS {fmt(M0[OOS])}   (CAGR/Sharpe/DD)",
       f"GEX < 0 (prior session) on: " + ', '.join(f"{k} {(g[P] < 0).mean():.0%}" for k, g in GX.items()), '']
for nm, (r, tk) in X.items():
    g = GX[tk]; neg = (g < 0) & P; ok = g.notna() & P
    hi, lo = r >= r[ok & (r != 0)].quantile(.99), r <= r[ok & (r != 0)].quantile(.01)
    out.append(f"{nm} (gate: {tk} GEX), alone all {fmt(r[P])}  IS {fmt(r[IS])}  OOS {fmt(r[OOS])}")
    for per, pm in (('all', P), ('IS', IS), ('OOS', OOS)):
        for reg, rm in (('GEX<0', neg), ('GEX>=0', ok & ~neg)):
            y = r[pm & rm]; q_ = y.quantile([.01, .5, .99]).values * 100
            out.append(f"  {per:3s} {reg:6s} n {len(y):4d} mean {y.mean() * 100:+.3f}%  q01/q50/q99 {q_[0]:+.2f} {q_[1]:+.3f} {q_[2]:+.2f}  "
                       f"top1% {(hi & pm & rm).sum() / max((hi & pm & ok).sum(), 1):4.0%} bot1% {(lo & pm & rm).sum() / max((lo & pm & ok).sum(), 1):4.0%}"
                       f"  Sharpe in-regime {sh(y) if y.std() > 0 else 0:+.2f}")
    for lab, gate in (('off GEX<0', ~neg), ('off GEX>=0', neg)):
        rg = r.where(gate | ~ok, 0) if 'gap-up' not in nm else gap(tk, int(nm[-1]), gate)   # gap-up: gated at entry, trade kept to exit
        m = mix(**{key[nm]: rg}) if nm in key else mix(extra=.1 * rg - .1 * mr)
        b = M0 if nm in key else mix(extra=.1 * r - .1 * mr)
        out.append(f"  mix {'' if nm in key else '+.1 stream '}base {fmt(b[P])} IS {fmt(b[IS])} OOS {fmt(b[OOS])} | {lab:10s} all {fmt(m[P])} IS {fmt(m[IS])} OOS {fmt(m[OOS])}")
    out.append('')
open('engine/reports/stack_gex_all.txt', 'w').write('\n'.join(out) + '\n'); print('\n'.join(out), flush=True)

# QQQ long ATM straddles by QQQ GEX (same-day 15:50 entry -> prior-session GEX), per trade, at quotes
ns_s = {}; ss = open('engine/experiments/long_straddle_search.py').read(); exec(ss[:ss.index('V = yf.download')], ns_s)
days, trade = ns_s['days'], ns_s['trade']
gq = GX['QQQ'].reindex(days)
out = ['QQQ long ATM straddle, unhedged return on premium (bought at ask, sold at bid), by prior-session QQQ GEX']
for dte, h in ((7, 1), (7, 5), (30, 5)):
    tr = pd.Series({days[i]: v[0] for i in range(len(days)) if (v := trade(i, dte, h))})
    out.append(f"{dte} DTE held {h}: {len(tr)} trades")
    for per, pm in (('all', tr.index == tr.index), ('IS', tr.index.year <= 2023), ('OOS', tr.index.year >= 2024)):
        for reg, rm in (('GEX<0', gq.reindex(tr.index) < 0), ('GEX>=0', gq.reindex(tr.index) >= 0)):
            y = tr[pm & rm]; q_ = y.quantile([.05, .25, .5, .75, .95]).values * 100
            out.append(f"  {per:3s} {reg:6s} n {len(y):4d} mean {y.mean() * 100:+6.2f}%  q05..q95 {' '.join(f'{v:+6.1f}' for v in q_)}  "
                       f"mean w/o top 5% {y[y < y.quantile(.95)].mean() * 100:+6.2f}%")
open('engine/reports/stack_gex_all.txt', 'a').write('\n'.join(out) + '\n'); print('\n'.join(out))
