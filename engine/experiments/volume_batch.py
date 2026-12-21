"""Volume techniques from papers and trading books, not yet tested here.
A. Market breadth from Polygon grouped daily (US common-looking tickers, close >= $5): up-volume ratio UVR = volume of up
   stocks / volume of up + down stocks, advance ratio = advancers / (advancers + decliners).
   - Lowry 90% days (Paul Desmond, "Identifying Bear Market Bottoms and New Bull Markets"): UVR <= 0.10 / >= 0.90.
   - Zweig breadth thrust: 10-day EMA of the advance ratio from < 0.40 to > 0.615 within 10 sessions.
   - UVR 10-day mean quintiles.
   Forward SPY / QQQ returns 5 / 20 / 60 sessions after the signal close vs all days (t on non-overlapping events).
B. Cross-section, top 500 by dollar volume each January (stock_factors.py universe), weekly / monthly rebalanced decile
   books, 10 bp a side, excess Sharpe over the equal-weight universe, IS 2017-2021 | OOS 2022+:
   - hvp: high-volume return premium (Gervais, Kaniel & Mingelgrin 2001): 5-day volume / prior 50-day average.
   - hvp_quiet: hvp among stocks whose 5-day move is under 2% (attention without news-sized moves).
   - pvcorr: minus the 10-day correlation of close and volume (Kakushadze "101 Formulaic Alphas" #6).
   - obv63: 63-day OBV change / (63 x average volume).
   - amihud: 21-day mean |return| / dollar volume (illiquidity premium).
   - lowturn_mom: 12-1 momentum among the half with falling volume (21d / 252d), Lee & Swaminathan 2000.
   - dryup: Minervini VCP: close > SMA50 > SMA200, within 10% of the 52w high, 10d volume < 60% of the 50d average.
   - rev5 split by 5d volume growth vs the cross-sectional median (Cooper 1999; Conrad, Hameed & Niden 1994);
     VB_ONLY=rev5 runs only those factors.
   - FINRA daily short volume ratio (svr5, svr5_abn) and a DIX proxy for SPY/QQQ timing; VB_ONLY=svr VB_IS_START=2018-09.
   - spread estimators (Corwin & Schultz 2012, Abdi & Ranaldo 2017, Roll 1984), VB_ONLY=spread.
  - tug of war (Lou, Polk & Skouras 2019): overnight momentum and intraday reversal, VB_ONLY=tow.
   - CV of volume (Chordia, Subrahmanyam & Anshuman 2001) and volume-return dynamics (Llorente et al. 2002),
     VB_ONLY=cvvol,llorente.
   - liquidity shock (Bali, Peng, Shen & Tang 2014), VB_ONLY=liqu.
   - Pastor & Stambaugh 2003 per-stock gamma and liquidity beta, VB_ONLY=ps_.
   - MAX (Bali et al. 2011) split by volume, realized skewness (Amaya et al. 2015), VB_ONLY=max,rskew.
   - industry momentum (Moskowitz & Grinblatt 1999), VB_ONLY=indmom.
   - frog in the pan (Da, Gurun & Warachka 2014): 12-1 momentum split by information discreteness, VB_ONLY=fip,mom.
   - breakout: O'Neil / CAN SLIM: close at a new 52w high on > 2x the 50d average volume, held 20 sessions.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/volume_batch.py"""
import os
import warnings
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.auditor_scan import prices

warnings.filterwarnings('ignore')
TOP, COST = 500, 1e-3


def shp(x):
    return x.mean() / x.std() * np.sqrt(252) if x.std() > 0 else np.nan


def cagr(x):
    return (1 + x).prod() ** (252 / len(x)) - 1


# ---------- A. market breadth ----------
def breadth_day(d):
    g = data._polygon(f"/v2/aggs/grouped/locale/us/market/stocks/{d:%Y-%m-%d}", adjusted="true")
    g = pd.DataFrame([r for r in g if r['T'].isalpha() and r.get('c', 0) >= 5])
    return d, g


def build_breadth():
    spy = data.bars('SPY', start='2016-06-01')
    days = spy.index
    prev, rows = None, []
    with ThreadPoolExecutor(8) as ex:
        for d, g in ex.map(breadth_day, days):
            if g.empty:
                continue
            g = g.set_index('T')
            if prev is not None:
                ch = (g.c - prev.reindex(g.index).c).dropna()
                v = g.v.reindex(ch.index)
                rows.append(dict(d=d, uvr=v[ch > 0].sum() / v[ch != 0].sum(),
                                 adv=(ch > 0).sum() / (ch != 0).sum()))
            prev = g
    return pd.DataFrame(rows).set_index('d')


br = data._cached('breadth_uvr_202612', lambda: build_breadth().reset_index()).set_index('d')
br.index = pd.DatetimeIndex(br.index)
print(f"breadth days {len(br)}, UVR mean {br.uvr.mean():.2f}, 90% down days {(br.uvr <= .1).sum()}, 90% up {(br.uvr >= .9).sum()}")
zema = br.adv.ewm(span=10).mean()
thrust = (zema > .615) & (zema.rolling(10).min() < .40)
thrust &= ~thrust.shift(1, fill_value=False).rolling(20, min_periods=1).max().astype(bool)   # first day only
uq = pd.qcut(br.uvr.rolling(10).mean(), 5, labels=False)
SIG = {'90% down day': br.uvr <= .10, '90% up day': br.uvr >= .90,
       '2nd 90% up within 3m of a 90% down': (br.uvr >= .90) & (br.uvr <= .10).rolling(63, min_periods=1).max().astype(bool),
       'Zweig thrust': thrust}
SIG |= {f'UVR10 Q{q + 1}': uq == q for q in range(5)}
for tk in ('SPY', 'QQQ'):
    c = data.bars(tk, start='2016-06-01')['adj_close'].reindex(br.index)
    fwd = {h: c.shift(-h) / c - 1 for h in (5, 20, 60)}
    print(f"\n{tk} forward return % after the signal close, mean (t, n non-overlapping) vs all days")
    print('all days            ' + '  '.join(f"{h}d {fwd[h].mean() * 100:+5.2f}" for h in fwd))
    for k, s in SIG.items():
        line = f"{k:36s}"
        for h, f in fwd.items():
            ev = f[s.reindex(f.index).fillna(False)].dropna()
            sp = ev[~(ev.index.to_series().diff().dt.days < h * 1.4)] if 'Q' not in k else ev.iloc[::h]
            ex = sp - f.mean()
            t = ex.mean() / ex.std() * np.sqrt(len(ex)) if len(ex) > 2 else np.nan
            line += f" | {h}d {ev.mean() * 100:+6.2f} (t {t:+.1f}, n {len(sp)})"
        print(line, flush=True)


# ---------- B. cross-section ----------
def members(year):
    for day in range(2, 12):
        g = data._polygon(f"/v2/aggs/grouped/locale/us/market/stocks/{year}-01-{day:02d}", adjusted="false")
        if g:
            break
    g = [r for r in g if r['T'].isalpha() and r['c'] >= 5]
    return [r['T'] for r in sorted(g, key=lambda r: -r['c'] * r['v'])[:TOP]]


cols = {}
for y in range(2017, 2027):
    for tk in members(y):
        try:
            b = prices(tk, y - 1)
        except Exception:
            continue
        b = b[b.index < f'{y + 1}-01-01']
        if len(b) < 260 or b.index[-1] < pd.Timestamp(f'{y}-01-31'):
            continue
        for k, s in (('c', b.adj_close), ('o', b.adj_open), ('h', b.adj_high), ('l', b.adj_low), ('v', b.volume * b.close / b.adj_close)):   # split-adjusted share volume
            cols.setdefault(k, {}).setdefault(tk, []).append(s)
        cols.setdefault('live', {}).setdefault(tk, []).append(pd.Series(True, b[f'{y}':].index))
P = {k: pd.DataFrame({tk: pd.concat(v).groupby(level=0).last() for tk, v in d.items()}).sort_index() for k, d in cols.items()}
c, v = P['c']['2016':], P['v'].reindex(P['c']['2016':].index)
r = c.pct_change(fill_method=None).shift(-1)
live = P['live'].reindex(c.index).fillna(False).astype(bool) & r.notna()
print('\nloaded', c.shape[1], 'tickers')
ret1, lr = c.pct_change(fill_method=None), np.log(c)
dv = c * v
v50 = v.rolling(50).mean()
hvp = v.rolling(5).mean() / v.shift(5).rolling(50).mean()
mom = lr.shift(21) - lr.shift(252)
F = {
    'hvp': hvp,
    'hvp_quiet': hvp.where((c / c.shift(5) - 1).abs() < .02),
    'pvcorr': -c.rolling(10).corr(v),
    'obv63': (np.sign(ret1) * v).rolling(63).sum() / (v.rolling(63).mean() * 63),
    'amihud': (ret1.abs() / dv).rolling(21).mean(),
    'lowturn_mom': mom.where(v.rolling(21).mean() / v.rolling(252).mean() < (v.rolling(21).mean() / v.rolling(252).mean()).median(axis=1).values[:, None]),
    'mom12-1 (ref)': mom,
}
# Cooper (1999), Conrad, Hameed & Niden (1994): weekly reversal is stronger on low volume growth, weak/continuation on high
ret5 = c / c.shift(5) - 1
# Da, Gurun & Warachka 2014 "Frog in the pan": momentum built from many small moves (continuous information) persists,
# momentum from a few jumps reverses. ID = sign(12-1 return) x (% negative days - % positive days), low = continuous.
up_, dn_ = (ret1 > 0).astype(float).where(c.notna()), (ret1 < 0).astype(float).where(c.notna())
idisc = np.sign(mom) * (dn_.shift(21).rolling(231).mean() - up_.shift(21).rolling(231).mean())
icut = idisc.where(live).median(axis=1).values[:, None]
F |= {'fip_mom_continuous': mom.where(idisc < icut), 'fip_mom_discrete': mom.where(idisc >= icut), 'fip_neg_id': -idisc}
# Chordia, Subrahmanyam & Anshuman 2001: stocks with volatile trading activity (high CV of volume) earn less.
vcv = (v.rolling(252).std() / v.rolling(252).mean()).shift(21)
# Llorente, Michaely, Saar & Wang 2002: return x volume predicts next return; the per-stock sign (continuation for
# speculative / informed trading, reversal for hedging) is the rolling slope of r(t+1) on r(t) x log(v(t) / v50).
lx = ret1 * np.log(v / v50.shift())
lb = (ret1 * lx.shift()).rolling(252).mean() / (lx.shift() ** 2).rolling(252).mean()
F |= {'cvvol_neg': -vcv, 'llorente_pred': lb * ret5 * np.log(v.rolling(5).mean() / v50.shift(5)), 'llorente_b': lb}
# Bali, Peng, Shen & Tang 2014 (RFS): liquidity shock LIQU = -(this month's Amihud ILLIQ - its past-12-month mean) / sd;
# investors underreact, so stocks whose liquidity just improved keep rising next month.
am = (ret1.abs() / dv).rolling(21).mean()
F |= {'liqu_shock': -(am - am.shift(21).rolling(231).mean()) / am.shift(21).rolling(231).std()}
# Pastor & Stambaugh 2003: per stock-month gamma in re(t+1) = a + b r(t) + g sign(re(t)) dollar volume(t) (order-flow
# reversal, more negative = less liquid); market liquidity L = cross-section median gamma, its monthly change the shock,
# and each stock's 24-month beta to it (high liquidity beta earns more). Excess returns over the equal-weight universe.
# shortcut: median not cap-weighted gamma, and the shock is the raw change, not the paper's AR(2) residual.
re_ = ret1.sub(ret1.where(live).mean(axis=1), axis=0)
sdv = (np.sign(re_) * dv / 1e8).values
mon = c.index.to_period('M')
G = {}
for m in mon.unique():
    ix = np.where(mon == m)[0]
    if len(ix) < 15:
        continue
    y, x1, x2 = re_.values[ix[1:]], ret1.values[ix[:-1]], sdv[ix[:-1]]
    ok = ~(np.isnan(y) | np.isnan(x1) | np.isnan(x2))
    X = np.stack([np.ones_like(y), x1, x2], -1) * ok[..., None]
    y = np.where(ok, y, 0)
    A, b = np.einsum('tni,tnj->nij', X, X), np.einsum('tni,tn->ni', X, y)
    g = np.full(y.shape[1], np.nan)
    good = (ok.sum(0) >= 12) & (np.abs(np.linalg.det(A)) > 1e-12)
    g[good] = np.linalg.solve(A[good], b[good][..., None])[:, 2, 0]
    G[c.index[ix[-1]]] = g
G = pd.DataFrame(G, index=c.columns).T
Lm = G.where(live.reindex(G.index)).median(axis=1)
shock = Lm.diff()
Rm = (1 + re_).groupby(mon).prod().set_axis(c.index.to_series().groupby(mon).last().values) - 1
Rm = Rm.reindex(G.index)
bL = Rm.mul(shock, axis=0).rolling(24, min_periods=18).mean() / (shock ** 2).rolling(24, min_periods=18).mean().values[:, None]
F |= {'ps_gamma_illiq': (-G).reindex(c.index).ffill(limit=25), 'ps_liq_beta': bL.reindex(c.index).ffill(limit=25)}
# Bali, Cakici & Whitelaw 2011 MAX (lottery stocks with a big max daily return last month underperform) and Amaya,
# Christoffersen, Jacobs & Vasquez 2015 realized skewness (high skew underperforms). Volume twist: MAX split by
# whether the month's volume was above its 1-year level (attention-driven lottery buying).
mx = ret1.rolling(21).max()
rsk = ret1.rolling(21).skew()
vhi = v.rolling(21).mean() > v.rolling(252).mean()
F |= {'max_neg': -mx, 'max_neg_high_vol': -mx.where(vhi), 'max_neg_low_vol': -mx.where(~vhi & mx.notna()), 'rskew_neg': -rsk}
# Moskowitz & Grinblatt 1999 industry momentum: each stock gets its industry's mean past return (6 months, and 12-1).
# shortcut: industry labels from the 2026-07 fundamentals snapshot (565 tickers, copied to engine/.cache), not point-in-time.
import json
ind = pd.Series({k: t.get('industry') for k, t in json.loads((Path(__file__).parents[1] / '.cache/all_fundamentals.json').read_text())['tickers'].items()})
ind = ind.reindex(c.columns)
for lab, past in (('6m', lr - lr.shift(126)), ('12_1', mom)):
    im = past.where(live).T.groupby(ind).transform('mean').T.where(ind.notna().values[None, :] & live)
    F[f'indmom_{lab}'] = im
labd = live & ind.notna().values[None, :]
F['indmom_ctrl_stock_mom'] = mom.where(labd)   # survivorship control: same labelled stocks
vg = v.rolling(5).sum() / v.shift(5).rolling(5).sum()
vlow = vg.lt(vg.where(live).median(axis=1), axis=0)
F |= {'rev5 (ref)': -ret5, 'rev5_low_vol_growth': -ret5.where(vlow), 'rev5_high_vol_growth': -ret5.where(~vlow & vg.notna())}
# Lou, Polk & Skouras 2019 "A tug of war": overnight returns persist (overnight momentum), intraday returns reverse
o = P['o'].reindex(c.index)
ovn, intra = np.log(o / c.shift()), np.log(c / o)
F |= {'tow_ovn21': ovn.rolling(21).sum(), 'tow_ovn252': ovn.rolling(252).sum(), 'tow_intra21_rev': -intra.rolling(21).sum(),
      'tow_ovn_minus_intra21': ovn.rolling(21).sum() - intra.rolling(21).sum()}
# FINRA Reg SHO daily short volume (off-exchange TRF prints, 2018-08+, files in engine/.cache/finra): Boehmer, Jones &
# Zhang / Wang, Yan & Zheng 2020 (high short share -> lower returns) vs SqueezeMetrics DIX (high short share = MM selling
# into buyers -> bullish). Ratio = short / total off-exchange volume, 5d sums; abnormal = minus its 60d mean.
def finra():
    fs = sorted(Path('/app/engine/.cache/finra').glob('CNMSshvol*.txt'))
    with ThreadPoolExecutor(8) as ex:
        t = pd.concat(ex.map(lambda f: pd.read_csv(f, sep='|', usecols=[0, 1, 2, 4], dtype={'Date': str}).dropna(), fs))
    t = t[t.Symbol.isin(set(c.columns) | {'SPY', 'QQQ'})]
    return t.assign(Date=pd.to_datetime(t.Date, format='%Y%m%d'))


SV = data._cached('finra_shvol_202612', finra)
sh = SV.pivot_table('ShortVolume', 'Date', 'Symbol').reindex(c.index)
tot = SV.pivot_table('TotalVolume', 'Date', 'Symbol').reindex(c.index)
svr = sh.rolling(5).sum() / tot.rolling(5).sum()
F |= {'svr5': svr.reindex(columns=c.columns), 'svr5_abn': (svr - svr.rolling(60).mean()).reindex(columns=c.columns)}
dix = sh.reindex(columns=c.columns).where(live).sum(axis=1) / tot.reindex(columns=c.columns).where(live).sum(axis=1)
for name, sig in (('DIX proxy (top 500, 1d)', dix), ('DIX proxy 5d mean', dix.rolling(5).mean()),
                  ('QQQ own ratio 5d', svr['QQQ']), ('SPY own ratio 5d', svr['SPY'])):
    sig = sig['2018-09':].dropna()
    qs = pd.qcut(sig, 5, labels=False)
    for tk in ('SPY', 'QQQ'):
        px = data.bars(tk, '2018-01-01').adj_close
        out = []
        for h in (5, 20, 60):
            f = (px.shift(-h) / px - 1).reindex(sig.index)
            out.append(f"{h}d " + ' '.join(f"Q{q + 1} {f[qs == q][::h].mean() * 100:+.2f}" for q in range(5)))
        print(f"{name:26s} -> {tk}: " + ' | '.join(out))
# spread estimators from daily bars, 21-day means, high = illiquid (liquidity premium = long the top):
# Corwin & Schultz 2012 high-low, Abdi & Ranaldo 2017 close-high-low, Roll 1984 serial covariance
h, l = np.log(P['h'].reindex(c.index)), np.log(P['l'].reindex(c.index))
bcs = (h - l) ** 2 + (h - l).shift() ** 2
gcs = (np.maximum(h, h.shift()) - np.minimum(l, l.shift())) ** 2
acs = (np.sqrt(2 * bcs) - np.sqrt(bcs)) / (3 - 2 * 2 ** .5) - np.sqrt(gcs / (3 - 2 * 2 ** .5))
eta, cl = (h + l) / 2, np.log(P['c'].reindex(c.index))
dcl = cl.diff()
F |= {'spread_cs': (2 * (np.exp(acs) - 1) / (1 + np.exp(acs))).clip(lower=0).rolling(21).mean(),
      'spread_ar': np.sqrt((4 * (cl.shift() - eta.shift()) * (cl.shift() - eta)).rolling(21).mean().clip(lower=0)),
      'spread_roll': 2 * np.sqrt((-(dcl * dcl.shift()).rolling(21).mean() + dcl.rolling(21).mean() ** 2).clip(lower=0))}
if os.environ.get('VB_ONLY'):
    F = {k: f for k, f in F.items() if k.startswith(tuple(os.environ['VB_ONLY'].split(',')))}
hi52 = c.rolling(252).max()
EV = {
    'dryup': (c > c.rolling(50).mean()) & (c.rolling(50).mean() > c.rolling(200).mean()) & (c >= .9 * hi52)
             & (v.rolling(10).mean() < .6 * v50),
    'breakout': ((c >= hi52) & (v > 2 * v50.shift())).astype(float).replace(0, np.nan).ffill(limit=19).fillna(0).astype(bool),
}
ew = r.where(live).mean(axis=1)


def weights(w, every):
    w = w.div(w.sum(axis=1), axis=0)
    w = w.iloc[::every].reindex(w.index).ffill().where(live, 0)
    return w.div(w.sum(axis=1), axis=0).fillna(0)


def run(w):
    return (w * r.fillna(0)).sum(axis=1) - w.diff().abs().sum(axis=1) * COST


rows = []
for name, f in F.items():
    rk = f.where(live).rank(axis=1, pct=True)
    for q in (.1, .2):
        for every in (5, 21):
            hi, lo = run(weights((rk >= 1 - q).astype(float), every))['2017':], run(weights((rk <= q).astype(float), every))['2017':]
            for leg, x in (('top', hi), ('bottom', lo), ('spread', hi - lo)):
                rows.append(dict(f=name, q=q, every=every, leg=leg, x=x))
for name, m in EV.items():
    w = weights((m & live).astype(float), 1)
    n = (m & live).sum(axis=1)
    rows.append(dict(f=name, q=np.nan, every=1, leg=f'event (avg {n["2017":].mean():.0f} names)', x=run(w)['2017':].where(n['2017':] > 0, 0)))
out = []
for row in rows:
    x = row.pop('x')
    for per, sl in (('IS', slice(os.environ.get('VB_IS_START', '2017'), '2021')), ('OOS', slice('2022', None))):
        xs = x[sl]
        ex = xs if row['leg'] == 'spread' else xs - ew[sl]
        row |= {f'{per}_shp': shp(xs), f'{per}_cagr': cagr(xs), f'{per}_xs': shp(ex)}
    out.append(row)
df = pd.DataFrame(out)
e = ew[os.environ.get('VB_IS_START', '2017'):]
print(f"EW universe: IS Shp {shp(e[:'2021']):.2f} CAGR {cagr(e[:'2021']) * 100:.1f}% | OOS Shp {shp(e['2022':]):.2f} CAGR {cagr(e['2022':]) * 100:.1f}%")
pd.set_option('display.width', 220)
print(df.round(3).to_string(index=False))
print(f"IS vs OOS excess-Sharpe rank corr {df.IS_xs.rank().corr(df.OOS_xs.rank()):+.2f}")
