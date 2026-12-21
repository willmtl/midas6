"""Trend/DD gates on three regime-dependent wheel ideas (final wheel, 2020-03+):
(a) earnings-window 0.40/0.20 bear put spread (event_trades.py) only when QQQ < 200d / < 50d SMA: standalone per trade
    and as an overlay (debit = w x equity, P&L booked at expiry) on the final wheel; placebo = random same-size subsets.
(b) 1.5x put leverage when 20d RV / expanding median > thr (wheel_lev_rv.py) AND QQQ > 200d SMA, or AND DD from the 252d
    high > -10%; thr walk-forward (each year the thr with the best Sharpe so far); vs the constant-leverage frontier at the
    same average; placebo = the walk-forward lev series circularly shifted.
(c) IV spike-then-crush roll (wheel_ivcrush_roll.py) only when QQQ > 200d SMA; placebo = same count of random up-trend days.
Gates read the signal-day close.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/wheel_gate_misc.py [a|b|c] [draws]"""
import dataclasses, sys
import numpy as np
import pandas as pd
from engine.backtest import Backtest, pick
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

PARTS = sys.argv[1] if len(sys.argv) > 1 else 'abc'
DRAWS = int(sys.argv[2]) if len(sys.argv) > 2 else 200
rng = np.random.default_rng(0)
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2024-01-01', None)
OOSE = slice('2023-12-29', None)   # from the 2023 year-end close (equity levels; OOS stays for per-trade means)
t = bt.t['QQQ']; S = t.close; a0 = t.ind.adj
skip = pd.Series(earnings_block(bt.sessions), sess)
base = dict(calls=rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=208_627, puts=~skip)
run = lambda **k: wheel(bt, 'QQQ', **(base | k))[0].reindex(sess).ffill()
g = lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}"
yrs = lambda e: " ".join(f"{y % 100:02d} {v * 100:+.0f}" for y, v in (lambda a: a.div(a.shift(1).fillna(e.iloc[0])).sub(1))(
    e.groupby(e.index.year).last()).items())   # from the prior year-end close
line = lambda e: f"{g(stats(e))} | {g(stats(e[IS]))} | {g(stats(e[OOSE]))} | yr {yrs(e)}"
on = lambda x: x.reindex(sess).ffill().fillna(False).astype(bool)
up200, up50 = on(a0 > a0.rolling(200).mean()), on(a0 > a0.rolling(50).mean())
dd_ok = on(a0 / a0.rolling(252, min_periods=1).max() - 1 > -0.10)
print(f'QQQ adj history from {a0.index[0].date()}; days above 200d {up200.mean():.0%}, above 50d {up50.mean():.0%}')
E0 = run(); F0 = stats(E0)
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd | calendar-year %')
print(f"{'final wheel':40s} {line(E0)}", flush=True)

if 'a' in PARTS:   # ---- (a) earnings-window bear put spread, trades as in event_trades.py
    w = skip & ~skip.shift(1, fill_value=False)
    rows = []
    for d in sess[w.values]:
        legs = ((0.40, 1), (0.20, -1))
        o = [pick(t.surface(d, 'P', bt.rate.get(d, 0)), dl, 7, (dl - 0.1, dl + 0.1), bt.cfg.costs) for dl, _ in legs]
        if any(x is None for x in o) or len({x.expiration for x in o}) > 1 or pd.Timestamp(o[0].expiration) > sess[-1]:
            continue
        x = pd.Timestamp(o[0].expiration)
        cost = sum(n * (r.ask if n > 0 else r.bid) for r, (_, n) in zip(o, legs))
        pay = sum(n * max(r.strike - S[x], 0) for r, (_, n) in zip(o, legs))
        rows.append(dict(d=d, x=x, ret=(pay - cost) / cost, dn200=not up200[d], dn50=not up50[d]))
    P = pd.DataFrame(rows)
    print(f'\n(a) bear put 0.40/0.20 at earnings-window start, % of debit; placebo = {DRAWS * 10} random same-n subsets of all trades')
    for nm, m in (('all', P.ret.notna()), ('QQQ < 200d', P.dn200), ('QQQ < 50d', P.dn50), ('QQQ > 200d', ~P.dn200)):
        z = P[m]; n = len(z)
        tt = z.ret.mean() / z.ret.std() * np.sqrt(n) if n > 1 else np.nan
        pl = np.mean([P.ret.sample(n, random_state=int(rng.integers(1e9))).mean() >= z.ret.mean() for _ in range(DRAWS * 10)]) if nm != 'all' else np.nan
        h = lambda s: f"{z.set_index('d').ret[s].mean():+.0%} n {len(z.set_index('d').ret[s])}"
        by = ", ".join(f"{y % 100:02d} {v:+.0%}/{c}" for (y, v), c in zip(z.groupby(z.d.dt.year).ret.mean().items(), z.groupby(z.d.dt.year).size()))
        print(f"  {nm:12s} n {n:3d} mean {z.ret.mean():+.1%} t {tt:+.2f} win {(z.ret > 0).mean():.0%} placebo p {pl:.3f} | IS {h(IS)} OOS {h(OOS)} | {by}", flush=True)
        r0 = E0.pct_change().fillna(0)
        for wt in (0.01, 0.02):
            add = z.groupby('x').ret.sum().reindex(sess).fillna(0) * wt
            e = (1 + r0 + add).cumprod()
            print(f"    overlay {wt:.0%} debit {line(e)} | edge {(stats(e)['cagr'] - F0['cagr']) * 100:+.2f}", flush=True)

if 'b' in PARTS:   # ---- (b) 1.5x puts on high RV, gated
    print('\n(b) 1.5x puts when RV20 / expanding median > thr and gate, else 1.0x')
    K = {L: stats(run(lev=L)) for L in (1.0, 1.1, 1.2, 1.3, 1.5)}
    fr = lambda a, k: np.interp(a, sorted(K), [K[x][k] for x in sorted(K)])
    rv = a0.pct_change().rolling(20).std()
    r = (rv / rv.expanding(60).median()).reindex(sess).ffill().fillna(1)

    def show(nm, lev, e):
        a = lev.mean(); s = stats(e)
        print(f"  {nm:34s} avg {a:.2f}x {line(e)} | frontier {fr(a, 'cagr') * 100:6.2f} / {fr(a, 'sharpe'):.2f}"
              f" | edge {(s['cagr'] - fr(a, 'cagr')) * 100:+.2f} dSharpe {s['sharpe'] - fr(a, 'sharpe'):+.2f}", flush=True)
        return s
    for gn, gate in (('none', pd.Series(True, sess)), ('QQQ > 200d', up200), ('DD > -10%', dd_ok)):
        E = {}
        for thr in (1.0, 1.25, 1.5):
            lev = pd.Series(np.where((r > thr) & gate, 1.5, 1.0), sess); E[thr] = run(lev=lev)
            show(f'{gn}, thr {thr}', lev, E[thr])
        if gn == 'none':
            continue
        pick_thr = {y: 1.0 if y == sess[0].year else max(E, key=lambda th: stats(E[th][:str(y - 1)])['sharpe']) for y in sess.year.unique()}
        thr_s = pd.Series(sess.year.map(pick_thr), sess)
        lev = pd.Series(np.where((r > thr_s) & gate, 1.5, 1.0), sess); e = run(lev=lev); s = show(f'{gn}, walk-forward thr', lev, e)
        print(f"    thr by year {pick_thr}", flush=True)
        ed = lambda e2, l2: stats(e2)['cagr'] - fr(l2.mean(), 'cagr')
        e_obs = s['cagr'] - fr(lev.mean(), 'cagr')
        pe = [ed(run(lev=l2), l2) for l2 in (pd.Series(np.roll(lev.values, int(rng.integers(60, len(sess) - 60))), sess) for _ in range(DRAWS))]
        print(f"    placebo (lev series shifted, {DRAWS}): edge {e_obs * 100:+.2f} vs median {np.median(pe) * 100:+.2f}, p {np.mean(np.array(pe) >= e_obs):.3f}", flush=True)

if 'c' in PARTS:   # ---- (c) IV spike then crush roll, only above the 200d SMA
    iv = pd.Series({d: getattr(pick(t.surface(d, 'P', bt.rate[d]), 0.5, 7, (0.4, 0.6), bt.cfg.costs), 'iv', np.nan) for d in bt.sessions}).ffill()
    med = iv.rolling(20).median().shift(1)
    print('\n(c) spike-crush roll at the same close; gate = QQQ > 200d SMA on the crush day')
    best = None
    for s_ in (1.0, 1.15):
        for k in (0.10, 0.15, 0.25):
            sig = (iv.shift(1) >= s_ * med) & (iv <= (1 - k) * iv.shift(1))
            for gn, gate in (('ungated', True), ('QQQ > 200d', up200)):
                sg = sig & gate; e = run(roll_sig=sg, sig_same=True)
                print(f"  spike {s_:.2f}x crush {k:.0%} {gn:11s} {int(sg.sum()):3d}d {line(e)} | edge {(stats(e)['cagr'] - F0['cagr']) * 100:+.2f}", flush=True)
                if gn != 'ungated' and (best is None or stats(e[IS])['sharpe'] > best[0]):
                    best = (stats(e[IS])['sharpe'], s_, k, sg, stats(e)['cagr'])
    _, s_, k, sg, c_obs = best
    pool = sess[up200.values]
    pe = [stats(run(roll_sig=pd.Series(sess.isin(rng.choice(pool, int(sg.sum()), replace=False)), sess), sig_same=True))['cagr'] for _ in range(DRAWS)]
    print(f"  placebo (best gated by IS Sharpe: spike {s_}x crush {k:.0%}; {DRAWS} random up-trend day sets): "
          f"cagr {c_obs * 100:.2f} vs median {np.median(pe) * 100:.2f}, p {np.mean(np.array(pe) >= c_obs):.3f}", flush=True)
