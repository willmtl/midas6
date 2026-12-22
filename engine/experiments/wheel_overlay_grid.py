"""Every option structure in every wheel situation, under extra entry rules: back-to-back structures (7 or 30 days, picked
at the close by delta, bought at ask / sold at bid, settled at intrinsic on expiry) sold only on days where the final
wheel is in `situation` and the `gate` rule is true, P&L compounded into the final wheel's equity at expiry
(wheel_held_spread.overlay, k structures per 100 shares of equity). Each variant is compared with the final wheel at the
constant leverage (0.5..2.5) giving the same max drawdown. The top variants get a placebo: same situation, the gate
replaced by random days at the same rate (200 draws), so the edge can be told from the luck of picking the best of many.
IS <= 2023, OOS 2024+."""
import os, pickle, sys, time, zlib
import numpy as np
import pandas as pd
from engine.backtest import pick

T0 = time.time()


def cached(name, fn):
    """Pickled in engine/live/state/overlay_cache: deck-stack exec drops after ~1 hour, so the run is resumed in pieces."""
    f = f"engine/live/state/overlay_cache{os.environ.get('QUOTE', '').replace(':', '')}/{name}.pkl"  # 15:50 runs get their own cache
    if os.path.exists(f):
        return pickle.load(open(f, 'rb'))
    if time.time() - T0 > 2400:
        print(f"time budget used, rerun to continue (next: {name})", flush=True); sys.exit(3)
    os.makedirs(os.path.dirname(f), exist_ok=True)
    v = fn(); pickle.dump(v, open(f + '.tmp', 'wb')); os.replace(f + '.tmp', f)
    return v
from engine.experiments.wheel import stats, earnings_block, rules
from engine.experiments.wheel_held_spread import bt, sess, t, S, x, held, opt, log, overlay, lev, IS, OOS

STRUCT = {                                   # legs: (right, delta, qty), qty > 0 bought at ask, < 0 sold at bid
    'short put 0.20': [('P', 0.20, -1)], 'short put 0.30': [('P', 0.30, -1)], 'short call 0.20': [('C', 0.20, -1)],
    'long call 0.50': [('C', 0.50, 1)], 'long put 0.20': [('P', 0.20, 1)],
    'bull put 0.20/0.05': [('P', 0.20, -1), ('P', 0.05, 1)], 'bull put 0.30/0.10': [('P', 0.30, -1), ('P', 0.10, 1)],
    'bull call 0.50/0.25': [('C', 0.50, 1), ('C', 0.25, -1)], 'bear call 0.20/0.05': [('C', 0.20, -1), ('C', 0.05, 1)],
    'bear put 0.40/0.15': [('P', 0.40, 1), ('P', 0.15, -1)], 'collar 0.20/0.20': [('P', 0.20, 1), ('C', 0.20, -1)],
    'risk reversal 0.20/0.20': [('P', 0.20, -1), ('C', 0.20, 1)],
    'short strangle 0.20': [('P', 0.20, -1), ('C', 0.20, -1)], 'long straddle 0.50': [('P', 0.50, 1), ('C', 0.50, 1)],
    'iron condor 0.20/0.05': [('P', 0.20, -1), ('P', 0.05, 1), ('C', 0.20, -1), ('C', 0.05, 1)],
    'call fly 0.50/0.30/0.15': [('C', 0.50, 1), ('C', 0.30, -2), ('C', 0.15, 1)],
    'call ratio 1x0.30/2x0.10': [('C', 0.30, 1), ('C', 0.10, -2)], 'put ratio 1x0.50/2x0.25': [('P', 0.50, 1), ('P', 0.25, -2)],
}


def trades(legs, dte):
    """{entry day: (expiry session, P&L per share)} for the structure entered at every session's close."""
    out, cache = {}, {}
    for d in sess:
        q = []
        for r, de, n in legs:
            if (d, r) not in cache:
                cache[(d, r)] = t.surface(d, r, bt.rate.get(d, 0))
            q.append(pick(cache[(d, r)], de, dte, (max(de - 0.05, 0.01), de + 0.05), bt.cfg.costs))
        if any(o is None for o in q) or len({o.expiration for o in q}) > 1 or pd.Timestamp(q[0].expiration) > sess[-1]:
            continue
        xs = sess[sess.searchsorted(pd.Timestamp(q[0].expiration))]; sx = S[xs]
        out[d] = (xs, sum(n * ((max(sx - o.strike, 0) if r == 'C' else max(o.strike - sx, 0)) - (o.ask if n > 0 else o.bid))
                          for (r, _, n), o in zip(legs, q)))
        cache = {k: v for k, v in cache.items() if k[0] == d}
    return out


def chain(tr, mask):
    out, busy = [], None
    for d in sess[mask.values]:
        if (busy is None or d > busy) and d in tr:
            busy = tr[d][0]; out.append((d, *tr[d]))
    return out


putopen, callopen = pd.Series(False, sess), pd.Series(False, sess)
last = None
for l in log:
    if l[1] in ('sold P', 'sold C'):
        last = (putopen if l[1] == 'sold P' else callopen, pd.Timestamp(l[4])); last[0][l[0]:last[1]] = True
    elif l[1] in ('rolled', 'rolled C', 'took', 'stopped P', 'stopped') and last:   # closed early: not open to its expiry
        last[0][pd.Timestamp(l[0]) + pd.Timedelta(days=1):last[1]] = False
earn = pd.Series(earnings_block(bt.sessions), sess)
SIT = {'held no call': held & ~opt, 'put open': putopen, 'call open': callopen, 'cash no option': ~held & ~opt,
       'earnings skip': earn & ~opt, 'every day': pd.Series(True, sess)}
b = bt.t['QQQ'].bars
g = lambda s: s.reindex(sess).fillna(False).astype(bool)
rv = x.adj.pct_change().rolling(20).std()
GATE = {'all': pd.Series(True, sess), 'EMA50 up': g(x.adj > x.ema50), 'EMA50 down': g(x.adj < x.ema50),
        'isortino<0': g(x.isortino < 0), 'down+intra': g(rules(bt, 'QQQ')['down+intra']), 'up day': g(x.adj > b.adj_open),
        'down day': g(x.adj < b.adj_open), 'RSI<30': g(x.rsi < 30), 'RSI>70': g(x.rsi > 70), 'RV high': g(rv > rv.rolling(252).median())}


def iv_at(d, r, de):
    o = pick(t.surface(d, r, bt.rate.get(d, 0)), de, 7, (de - 0.05, de + 0.05), bt.cfg.costs)
    return o.iv if o is not None else np.nan


# put vs call implied vol at the close, ~7-day expiry: wing skew (0.20 put - 0.20 call) and the ATM gap (0.50 put - 0.50 call)
IVS = cached('ivs', lambda: pd.DataFrame([(iv_at(d, 'P', 0.20) - iv_at(d, 'C', 0.20), iv_at(d, 'P', 0.50) - iv_at(d, 'C', 0.50), iv_at(d, 'P', 0.50))
                    for d in sess], sess, ['wing', 'atm', 'iv']).ffill())
med = IVS.wing.rolling(252, min_periods=60).median()
GATE |= {'skew > median': IVS.wing > med, 'skew < median': IVS.wing <= med,
         'ATM put IV > call IV': IVS.atm > 0, 'ATM call IV > put IV': IVS.atm <= 0}

# more indicators: MACD, Bollinger, VXN, VIX term structure, IV rank, weekly Heikin-Ashi, daily floor pivot, Chaikin A/D
# accumulation, QQQ beta to SPY and its asymmetry (beta on SPY up days minus beta on SPY down days), each split both ways
H, Lo, C, V = b.adj_high, b.adj_low, x.adj, b.volume
mid, sd = C.rolling(20).mean(), C.rolling(20).std()
from engine import data, indicators as ind
vix, vix3m = (data.fred(k).reindex(sess).ffill() for k in ('VIXCLS', 'VXVCLS'))
import yfinance as yf                                            # FRED's VXNCLS download times out
vxn = yf.download('^VXN', start='2019-01-01', auto_adjust=True, progress=False)['Close'].squeeze()
vxn = vxn.set_axis(pd.DatetimeIndex(vxn.index).tz_localize(None).normalize()).reindex(sess).ffill()
ivr = (IVS.iv - IVS.iv.rolling(252, 60).min()) / (IVS.iv.rolling(252, 60).max() - IVS.iv.rolling(252, 60).min())
piv = ((H + Lo + C) / 3).shift(1)
ad = (((C - Lo) - (H - C)) / (H - Lo).replace(0, np.nan) * V).fillna(0).cumsum()
rq, rm = C.pct_change(), bt.spy_close.pct_change().reindex(C.index)
beta = ind.rolling_beta(rq, rm, 60)
ub, db = ((rq.where(m).rolling(120, min_periods=30).cov(rm.where(m)) / rm.where(m).rolling(120, min_periods=30).var()).shift(1)
          for m in (rm > 0, rm < 0))                  # 120 sessions: ~60 up and ~60 down days each
asym = ub - db
hi = lambda v: g(v > v.rolling(252, min_periods=60).median())
GATE |= {'MACD hist > 0': g(ind.macd_hist(C) > 0), 'MACD hist < 0': g(ind.macd_hist(C) < 0),
         'below lower Bollinger': g(C < mid - 2 * sd), 'above upper Bollinger': g(C > mid + 2 * sd),
         'VXN > 1y median': g(vxn > vxn.rolling(252, 60).median()), 'VXN < 1y median': g(vxn <= vxn.rolling(252, 60).median()),
         'VIX backwardation': g(vix > vix3m), 'VIX contango': g(vix <= vix3m),
         'IV rank > 0.5': g(ivr > 0.5), 'IV rank < 0.5': g(ivr <= 0.5),
         'weekly HA green': g(x.wha_w > 0), 'weekly HA red': g(x.wha_w <= 0),
         'above daily pivot': g(C > piv), 'below daily pivot': g(C < piv),
         'A/D accumulation': g(ad > ind.ema(ad, 20)), 'A/D distribution': g(ad < ind.ema(ad, 20)),
         'beta high': hi(beta), 'beta low': ~hi(beta) & g(beta.notna()),
         'asym beta high': hi(asym), 'asym beta low': ~hi(asym) & g(asym.notna())}
print("gate share of sessions: " + ", ".join(f"{k} {v.mean():.0%}" for k, v in GATE.items()), flush=True)
print(f"wing skew mean {IVS.wing.mean() * 100:.2f} vol pts, ATM put-call gap mean {IVS.atm.mean() * 100:.2f}, put > call on {(IVS.atm > 0).mean():.0%}", flush=True)

fs = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f}/{s['sharpe']:.2f}/{s['max_dd'] * 100:6.2f}")(stats(v))
EQ = cached('eq', lambda: {L: lev(L)[0].reindex(sess).ffill() for L in np.round(np.arange(0.5, 2.51, 0.1), 2)})
grid = {L: stats(v) for L, v in EQ.items()}


def frontier(per):
    s = [stats(v[per]) for v in EQ.values()]
    d, c = np.array([-z['max_dd'] for z in s]), np.array([z['cagr'] for z in s])
    o = np.argsort(d)
    return d[o], c[o]


FR = {'all': frontier(slice(None)), 'oos': frontier(OOS)}
edge = lambda v, per='all': (stats(v)['cagr'] - np.interp(-stats(v)['max_dd'], *FR[per])) * 100
print("leverage frontier: " + "  ".join(f"{L} {grid[L]['cagr'] * 100:.2f}/{grid[L]['max_dd'] * 100:.2f}" for L in grid), flush=True)

TR = {(n, d): cached(f"{n.replace('/', '-')} {d}d", lambda: trades(l, d)) for n, l in STRUCT.items() for d in (7, 30)}
E0 = EQ[1.0]


def overlay(sp, k):
    """wheel_held_spread.overlay, vectorised: each P&L compounded into the base equity from its expiry on."""
    lf = pd.Series(0.0, sess)
    for d, xs, p in sp:
        lf[xs] += np.log1p(k * p * (E0[d] / S[d]) / E0[xs])
    return E0 * np.exp(lf.cumsum())


def grid_rows(name, dte):
    rows, tr = [], TR[name, dte]
    if True:
        for sn, sm in SIT.items():
            for gn, gm in GATE.items():
                sp = chain(tr, sm & gm)
                if len(sp) < 10:
                    continue
                for k in (1, 2):
                    v = overlay(sp, k)
                    rows.append(dict(struct=name, dte=dte, sit=sn, gate=gn, k=k, n=len(sp), edge=edge(v), all=fs(v),
                                     oos=fs(v[OOS]), oos_edge=edge(v[OOS], 'oos')))
    print(f"done {name} {dte}d: best {max((r['edge'] for r in rows), default=np.nan):+.2f}", flush=True)
    return rows


df = pd.DataFrame([r for n in STRUCT for d in (7, 30) for r in cached(f"rows {n.replace('/', '-')} {d}d {zlib.crc32('|'.join([*SIT, *GATE]).encode()):x}", lambda: grid_rows(n, d))])
if __name__ == "__main__":
    _tmp = str("engine/live/state/overlay_grid.csv") + ".tmp"
    df.to_csv(_tmp, index=False)
    os.replace(_tmp, "engine/live/state/overlay_grid.csv")
    print(f"\n{len(df)} variants, {(df.edge > 0).sum()} with edge > 0, {((df.edge > 0) & (df.oos_edge > 0)).sum()} also > 0 in OOS")
    pd.set_option('display.width', 250)
    print("\nbest per structure (edge = CAGR points vs leverage at same max DD; all and OOS 2024+ cagr/sharpe/dd)")
    print(df.loc[df.groupby('struct').edge.idxmax()].sort_values('edge', ascending=False).to_string(index=False))
    print("\nbest per situation")
    print(df.loc[df.groupby('sit').edge.idxmax()].sort_values('edge', ascending=False).to_string(index=False))
    print("\nbest per gate")
    print(df.loc[df.groupby('gate').edge.idxmax()].sort_values('edge', ascending=False).to_string(index=False))
    print("\nmean edge by structure x situation (best gate, k)")
    print(df.groupby(['struct', 'sit']).edge.max().unstack().round(2).to_string())

    rng = np.random.default_rng(0)
    top = df[df.oos_edge > 0].sort_values('edge', ascending=False).drop_duplicates(['struct', 'sit']).head(10)
    print("\nplacebo: same situation, gate replaced by random days at the gate's rate (200 draws); p = share of draws >= real edge")
    for _, r in top.iterrows():
        sm, gm = SIT[r.sit], GATE[r.gate]
        rate = (sm & gm).sum() / sm.sum()
        pl = [edge(overlay(chain(TR[r.struct, r.dte], sm & pd.Series(rng.random(len(sess)) < rate, sess)), r.k)) for _ in range(200)]
        print(f"  {r.struct} {r.dte}d | {r.sit} | {r.gate} x{r.k}: edge {r.edge:+.2f}, placebo mean {np.mean(pl):+.2f} "
              f"p95 {np.percentile(pl, 95):+.2f}, p {np.mean(np.array(pl) >= r.edge):.3f}", flush=True)
