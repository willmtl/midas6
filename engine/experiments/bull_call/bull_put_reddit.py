"""Reddit r/options 1kw98a4 '30-45 days bull put spread at 10 delta for 90% avg ...' (post text not fetchable; title only):
sell a ~0.10 delta put 30-45 DTE, buy a further-OTM put, same expiry. QQQ and SPY at the QUOTE time (15:50) quote:
short at the bid, long at the ask; early exits buy the short back at the ask and sell the long at the bid; held spreads
settle at intrinsic on the expiry close. Return = P&L / max loss (width - credit). Same back-to-back chaining, gates, row
stats (IS/OOS, trimmed, top5 share, excess over the entry net delta in shares) and placebo as bull_call_all.
Usage: QUOTE=15:50 python -m engine.experiments.bull_call.bull_put_reddit"""
import numpy as np
import pandas as pd
from engine.backtest import pick
from engine.experiments.bull_call.bull_call_all import bt, sess, gates, chain, row, cached

PAIRS = [(0.10, 0.05), (0.10, 0.03), (0.16, 0.08), (0.20, 0.10)]     # (short delta, long delta)
DTES = (30, 45)
EXITS = ('hold', 'tp50', 'tp50+21dte', 'sl2x', 'tp50+sl2x', 'tp50+21dte+sl2x')


def trades(tk, sd, ld, dte, M):
    t = bt.t[tk]; S = t.close.reindex(sess)
    out = {}
    for i, d in enumerate(sess):
        surf = t.surface(d, 'P', bt.rate.get(d, 0))
        so = pick(surf, sd, dte, (sd - 0.04, sd + 0.04), bt.cfg.costs)
        lo = pick(surf, ld, dte, (max(ld - 0.03, 0.005), ld + 0.03), bt.cfg.costs)
        if lo is None or so is None or lo.expiration != so.expiration or lo.strike >= so.strike:
            continue
        exp = pd.Timestamp(so.expiration)
        if exp > sess[-1]:
            continue
        credit, width, s0, nd = so.bid - lo.ask, so.strike - lo.strike, so.spot, abs(so.delta) - abs(lo.delta)
        if credit <= 0.01 or credit >= width:
            continue
        risk, j = width - credit, sess.searchsorted(exp); xs = sess[min(j, len(sess) - 1)]
        path = []                                           # (day, cost to close: short at ask, long at bid)
        for dd in sess[i + 1:j]:
            q = M.get(dd, {})
            a, b = q.get((so.strike, so.expiration)), q.get((lo.strike, lo.expiration))
            if a and b:
                path.append((dd, a[1] - b[0]))
        res = lambda dd, c: (dd, (credit - c) / risk, (credit - c - nd * (S[dd] - s0)) / risk)
        held, d21 = res(xs, min(max(so.strike - S[xs], 0), width)), exp - pd.Timedelta(days=21)
        tp, sl = (lambda c: c <= 0.5 * credit), (lambda c: c >= 3 * credit)
        r = {'hold': held}
        for name, hit in (('tp50', lambda dd, c: tp(c)), ('tp50+21dte', lambda dd, c: tp(c) or dd >= d21),
                          ('sl2x', lambda dd, c: sl(c)), ('tp50+sl2x', lambda dd, c: tp(c) or sl(c)),
                          ('tp50+21dte+sl2x', lambda dd, c: tp(c) or sl(c) or dd >= d21)):
            r[name] = next((res(dd, c) for dd, c in path if hit(dd, c)), held)
        out[d] = r
    return out


if __name__ == "__main__":
    pd.set_option('display.width', 250); pd.set_option('display.max_rows', 400)
    rows, TRS, GS = [], {}, {}
    for tk in ('QQQ', 'SPY'):
        t = bt.t[tk]; GS[tk] = G = gates(tk)
        M = {d: {(k, e): (b, a) for k, e, b, a in zip(g.strike, g.expiration, g.bid, g.ask)}
             for d, g in ((d, g[g.right == 'P']) for d, g in t.chain.items())}
        for sd, ld in PAIRS:
            for dte in DTES:
                tr = TRS[tk, sd, ld, dte] = cached(f"put {tk} {sd}-{ld} {dte}", lambda: trades(tk, sd, ld, dte, M))
                for ex in EXITS:
                    for gn, gm in G.items():
                        r = row(chain(tr, gm, ex))
                        if r:
                            rows.append(dict(tk=tk, pair=f"{sd:.2f}/{ld:.2f}", dte=dte, exit=ex, gate=gn, **r))
    df = pd.DataFrame(rows)
    df.to_csv(f"engine/live/state/bull_call_cache1550/put_grid.csv", index=False)
    print("ungated (all days):")
    print(df[df.gate == 'all'].drop(columns='gate').round(3).to_string(index=False))
    big = df[df.n >= 20]
    ok = big[(big.IS > 0) & (big.OOS > 0) & (big.trim > 0) & (big.exc > 0)].sort_values('t', ascending=False)
    print(f"\n{len(big)} variants n>=20, {(big['mean'] > 0).sum()} mean>0, {len(ok)} pass IS/OOS/trim/excess")
    print(ok.head(25).round(3).to_string(index=False))
    rng = np.random.default_rng(0)
    for _, r in ok.drop_duplicates(['tk', 'gate']).head(8).iterrows():
        sd, ld = map(float, r.pair.split('/')); tr = TRS[r.tk, sd, ld, r.dte]; gm = GS[r.tk][r.gate]
        pl = [row(chain(tr, pd.Series(rng.random(len(sess)) < gm.mean(), sess), r.exit)) for _ in range(200)]
        pl = [p['mean'] for p in pl if p]
        o = 'SPY' if r.tk == 'QQQ' else 'QQQ'
        ot = df[(df.tk == o) & (df.pair == r.pair) & (df.dte == r.dte) & (df.exit == r.exit) & (df.gate == r.gate)]
        ot = ot.iloc[0] if len(ot) else dict(mean=np.nan, IS=np.nan, OOS=np.nan)
        print(f"  {r.tk} {r.pair} {r.dte}d {r.exit} | {r.gate}: mean {r['mean']:+.3f} (n {r.n}), placebo mean {np.mean(pl):+.3f} "
              f"p95 {np.percentile(pl, 95):+.3f}, p {np.mean(np.array(pl) >= r['mean']):.3f}; {o} same rule "
              f"{ot['mean']:+.3f} IS {ot['IS']:+.3f} OOS {ot['OOS']:+.3f}", flush=True)
