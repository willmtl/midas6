"""Bull call spread (buy call at delta `ld`, sell call at delta `sd`, same expiry ~dte days) on QQQ and SPY, run through
every entry gate, exit rule and strike choice this project has used. Entered at the QUOTE time (15:50) quote, long leg at
the ask, short leg at the bid; early exits sell the long at the bid and buy the short back at the ask on that session's
quote; held spreads settle at intrinsic on the expiry close. Trades are taken back to back (one open at a time) on the
gate's days, so n counts independent trades.

Per variant: n, mean / median return on the debit, win %, t, mean without the best 5% of trades, share of the total
P&L from the top 5 trades, IS (<= 2023) / OOS (2024+) means, and 'excess' = return on debit minus what the spread's
entry net delta in shares made over the same holding (is it edge or just leveraged beta?). A variant is a
candidate only if IS, OOS, the trimmed mean and the excess are all > 0 with n >= 20; the best get a 200-draw placebo
(same rate of random entry days). Usage: QUOTE=15:50 python -m engine.experiments.bull_call.bull_call_all"""
import dataclasses, os, pickle, sys, time
import numpy as np
import pandas as pd
from engine import data, indicators as ind
from engine.backtest import Backtest, pick
from engine.config import Config
from engine.experiments.wheel import rules, earnings_block

T0 = time.time()
TKS = tuple(os.environ.get('TK', 'QQQ,SPY').split(','))          # e.g. TK=AAPL,MSFT,NVDA END=2025-12-31 (15:50 chains end 2025)
CACHE = f"engine/live/state/bull_call_cache{os.environ.get('QUOTE', '').replace(':', '')}" + ('' if TKS == ('QQQ', 'SPY') else '_' + '_'.join(TKS))


def cached(name, fn):
    """deck-stack exec drops after ~1 hour: results are pickled (written only by this script) so a rerun resumes."""
    f = f"{CACHE}/{name}.pkl"
    if os.path.exists(f):
        return pickle.load(open(f, 'rb'))
    if time.time() - T0 > 2700:
        print(f"time budget used, rerun to continue (next: {name})", flush=True); sys.exit(3)
    os.makedirs(CACHE, exist_ok=True)
    v = fn(); pickle.dump(v, open(f, 'wb'))
    return v


bt = Backtest(dataclasses.replace(Config(), universe=tuple(dict.fromkeys(('SPY',) + TKS))), '2020-03-02', os.environ.get('END'))
sess = pd.DatetimeIndex(bt.sessions)
OOS0 = pd.Timestamp('2024-01-01')
PAIRS = [(0.70, 0.50), (0.60, 0.40), (0.60, 0.30), (0.50, 0.25), (0.50, 0.15), (0.40, 0.20), (0.30, 0.10)]
DTES = (7, 14, 30)
EXITS = ('hold', 'tp50', 'tp100', 'w80', 'sl50', 'tp50+sl50', 'half time')


def marks(t):
    """{day: {(strike, expiry): (bid, ask)}} for calls, built once per ticker."""
    return {d: {(k, e): (b, a) for k, e, b, a in zip(g.strike, g.expiration, g.bid, g.ask)}
            for d, g in ((d, g[g.right == 'C']) for d, g in t.chain.items())}


def trades(tk, ld, sd, dte, M):
    """{entry day: {exit rule: (exit day, return on debit, excess return on debit)}} for a spread entered every session."""
    t = bt.t[tk]; S = t.close.reindex(sess)
    out = {}
    for i, d in enumerate(sess):
        surf = t.surface(d, 'C', bt.rate.get(d, 0))
        lo = pick(surf, ld, dte, (ld - 0.05, ld + 0.05), bt.cfg.costs)
        so = pick(surf, sd, dte, (max(sd - 0.05, 0.01), sd + 0.05), bt.cfg.costs)
        if lo is None or so is None or lo.expiration != so.expiration or lo.strike >= so.strike:
            continue
        exp = pd.Timestamp(lo.expiration)
        if exp > sess[-1]:
            continue
        debit, width, s0, nd = lo.ask - so.bid, so.strike - lo.strike, lo.spot, lo.delta - so.delta
        if debit <= 0.01 or debit >= width:
            continue
        j = sess.searchsorted(exp); xs = sess[min(j, len(sess) - 1)]
        path = []                                           # (day, spread value sold at bid/ask) on the days in between
        for dd in sess[i + 1:j]:
            q = M.get(dd, {})
            a, b = q.get((lo.strike, lo.expiration)), q.get((so.strike, so.expiration))
            if a and b:
                path.append((dd, a[0] - b[1]))
        settle = min(max(S[xs] - lo.strike, 0), width)
        res = lambda dd, v: (dd, v / debit - 1, (v - debit - nd * (S[dd] - s0)) / debit)
        held, half = res(xs, settle), sess[i + max(1, (j - i) // 2)]
        r = {'hold': held}
        for name, hit in (('tp50', lambda v: v >= 1.5 * debit), ('tp100', lambda v: v >= 2 * debit),
                          ('w80', lambda v: v >= 0.8 * width), ('sl50', lambda v: v <= 0.5 * debit),
                          ('tp50+sl50', lambda v: v >= 1.5 * debit or v <= 0.5 * debit)):
            r[name] = next((res(dd, v) for dd, v in path if hit(v)), held)
        r['half time'] = next((res(dd, v) for dd, v in path if dd >= half), held)
        out[d] = r
    return out


def gates(tk):
    t = bt.t[tk]; x = t.ind; b = t.bars
    g = lambda s: s.reindex(sess).fillna(False).astype(bool)
    C = x.adj; r1 = C.pct_change()
    rv = r1.rolling(20).std()
    def atm_iv(d, right):
        o = pick(t.surface(d, right, bt.rate.get(d, 0)), 0.50, 7, (0.45, 0.55), bt.cfg.costs)
        return o.iv if o is not None else np.nan
    iv = cached(f'iv {tk}', lambda: pd.DataFrame([(atm_iv(d, 'C'), atm_iv(d, 'P')) for d in sess], sess, ['c', 'p']).ffill())
    ivr = (iv.c - iv.c.rolling(252, 60).min()) / (iv.c.rolling(252, 60).max() - iv.c.rolling(252, 60).min())
    vrp = iv.c - (rv.reindex(sess) * 252 ** .5)              # implied minus 20d realized: cheap options when < 0
    vix, vix3m = (data.fred(k).reindex(sess).ffill() for k in ('VIXCLS', 'VXVCLS'))
    mid, sd = C.rolling(20).mean(), C.rolling(20).std()
    G = {'all': g(C > 0), 'EMA50 up': g(C > x.ema50), 'EMA50 down': g(C < x.ema50), 'EMA200 up': g(C > x.ema200),
         'EMA50 up & EMA200 up': g((C > x.ema50) & (C > x.ema200)), 'RSI<30': g(x.rsi < 30), 'RSI<40': g(x.rsi < 40),
         'RSI>70': g(x.rsi > 70), 'down day': g(C < b.adj_open), 'up day': g(C > b.adj_open),
         'down+intra (wheel put signal)': g(rules(bt, tk)['down+intra']), 'day <= -1.5%': g(r1 <= -0.015),
         '5d <= -4% (dip)': g(C.pct_change(5) <= -0.04), '2 down closes': g((r1 < 0) & (r1.shift() < 0)),
         'isortino<0': g(x.isortino < 0), 'RV high': g(rv > rv.rolling(252).median()), 'RV low': g(rv <= rv.rolling(252).median()),
         'IV rank < 0.3': g(ivr < 0.3), 'IV rank > 0.5': g(ivr > 0.5), 'IV < RV (cheap)': g(vrp < 0),
         'ATM put IV > call IV': g(iv.p > iv.c), 'ATM call IV > put IV': g(iv.c >= iv.p),
         'VIX contango': g(vix <= vix3m), 'VIX backwardation': g(vix > vix3m),
         'MACD hist > 0': g(ind.macd_hist(C) > 0), 'MACD hist < 0': g(ind.macd_hist(C) < 0),
         'below lower Bollinger': g(C < mid - 2 * sd), 'weekly HA green': g(x.wha_w > 0), 'weekly HA red': g(x.wha_w <= 0),
         'no earnings window': ~pd.Series(earnings_block(bt.sessions), sess)}
    G['EMA50 up & dip'] = G['EMA50 up'] & G['5d <= -4% (dip)']
    G['EMA200 up & RSI<40'] = G['EMA200 up'] & G['RSI<40']
    G['VIX contango & EMA50 up'] = G['VIX contango'] & G['EMA50 up']
    return G


def chain(tr, mask, ex):
    """Back to back on the gate's days: [(entry, exit, ret, excess)]."""
    out, busy = [], None
    for d in sess[mask.values]:
        if (busy is None or d > busy) and d in tr:
            xd, r, e = tr[d][ex]; busy = xd; out.append((d, xd, r, e))
    return out


def row(sp):
    if len(sp) < 2:
        return None
    d = pd.DataFrame(sp, columns=['d', 'x', 'r', 'e'])
    r = d.r.to_numpy(); k = max(1, int(round(0.05 * len(r))))
    tot = r.sum()
    return dict(n=len(r), mean=r.mean(), med=np.median(r), win=(r > 0).mean(), t=r.mean() / (r.std() + 1e-12) * len(r) ** .5,
                trim=np.sort(r)[:-k].mean(), top5=np.sort(r)[-5:].sum() / tot if tot > 0 else np.nan, exc=d.e.mean(),
                IS=d.r[d.d < OOS0].mean(), OOS=d.r[d.d >= OOS0].mean(), worst=r.min())


if __name__ == "__main__":
    pd.set_option('display.width', 250); pd.set_option('display.max_rows', 400)
    rows, TRS, GS = [], {}, {}
    for tk in TKS:
        M = marks(bt.t[tk]); GS[tk] = G = gates(tk)
        print(f"{tk} gate share: " + ", ".join(f"{k} {v.mean():.0%}" for k, v in G.items()), flush=True)
        for ld, sd in PAIRS:
            for dte in DTES:
                tr = TRS[tk, ld, sd, dte] = cached(f"tr {tk} {ld}-{sd} {dte}", lambda: trades(tk, ld, sd, dte, M))
                for ex in EXITS:
                    for gn, gm in G.items():
                        r = row(chain(tr, gm, ex))
                        if r:
                            rows.append(dict(tk=tk, pair=f"{ld:.2f}/{sd:.2f}", dte=dte, exit=ex, gate=gn) | r)
                print(f"done {tk} {ld}/{sd} {dte}d ({time.time() - T0:.0f}s)", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(f"{CACHE}/grid.csv", index=False)
    f = lambda z: z.round(3).to_string(index=False)
    base = df[df.gate == 'all']
    print("\n== ungated, every strike pair x DTE x exit (mean return on debit per trade)")
    for tk in TKS:
        print(f"\n{tk}\n" + f(base[base.tk == tk].pivot_table(index=['pair', 'dte'], columns='exit', values='mean')[list(EXITS)].reset_index()))
    print("\n== ungated excess over delta-equivalent shares, hold to expiry")
    print(f(base[base.exit == 'hold'].pivot_table(index=['pair', 'dte'], columns='tk', values='exc').reset_index()))
    big = df[df.n >= 20]
    ok = big[(big.IS > 0) & (big.OOS > 0) & (big.trim > 0) & (big.exc > 0)]
    print(f"\n{len(df)} variants, {len(big)} with n >= 20, {(big['mean'] > 0).sum()} mean > 0, {len(ok)} pass IS/OOS/trimmed/excess")
    P = big.assign(p=big.index.isin(ok.index))
    print("share passing per gate (all pairs x DTE x exits, both tickers):")
    print(f(P.groupby('gate').p.agg(['mean', 'sum']).sort_values('mean', ascending=False).reset_index()))
    print("share passing per exit:"); print(f(P.groupby('exit').p.agg(['mean', 'sum']).reset_index()))
    print("share passing per pair x dte:"); print(f(P.groupby(['pair', 'dte']).p.mean().unstack().reset_index()))
    top = ok.sort_values('t', ascending=False).head(25)
    print("\n== top 25 passing by t"); print(f(top))
    rng = np.random.default_rng(0)
    print("\nplacebo (200 draws: same pair/DTE/exit, random entry days at the gate's rate); p = share of draws with mean >= real")
    for _, r in top.drop_duplicates(['tk', 'gate']).head(12).iterrows():
        ld, sd = map(float, r.pair.split('/')); gm = GS[r.tk][r.gate]; o = TKS[(TKS.index(r.tk) + 1) % len(TKS)]
        tr = TRS[r.tk, ld, sd, r.dte]
        pl = [np.mean([z[2] for z in chain(tr, pd.Series(rng.random(len(sess)) < gm.mean(), sess), r.exit)] or [0]) for _ in range(200)]
        ot = row(chain(TRS[o, ld, sd, r.dte], GS[o][r.gate], r.exit)) or dict(mean=np.nan, IS=np.nan, OOS=np.nan)
        print(f"  {r.tk} {r.pair} {r.dte}d {r.exit} | {r.gate}: mean {r['mean']:+.3f} (n {r.n}), placebo mean {np.mean(pl):+.3f} "
              f"p95 {np.percentile(pl, 95):+.3f}, p {np.mean(np.array(pl) >= r['mean']):.3f}; {o} same rule "
              f"{ot['mean']:+.3f} IS {ot['IS']:+.3f} OOS {ot['OOS']:+.3f}", flush=True)
