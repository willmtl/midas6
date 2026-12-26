"""New ideas 1 and 2 inside the live stack and the main strategy, 2026-12-26.
Lead 1 (n01_expiry.py): theta-per-day expiry picker, sell the 0.20-delta put in the 4-10 DTE expiry with the highest
bid / strike / DTE. Lead 2 (n02_ivspike.py control): sell the Friday put at 11:00 instead of 15:50.
The stack's put leg is not the standalone one: it is the wheel of wheel_all_leads.py (QQQ 0.20-delta ~7 DTE put sold
whenever flat, at the expiry close when the old put expires out of the money (exp_same), else at the next session;
+roll, earnings block, calls on down+intra days after assignment), cash-secured on the whole account, puts marked at
intrinsic. So each rule is put on the wheel's own put sales through wheel(choose=...), the rest of the stack unchanged:
  base     the live stack (check: reproduces engine/.cache/stack_equity.csv 'A+3D take 4x, wait')
  pick     expiry picker at every put sale (the wheel is never idle, so entries drift to Tue/Wed expiries)
  pickfri  expiry picker only on Friday sales, the rest nearest 7 DTE
  t11      Friday put sales at the 11:00 quote (chain5m/QQQ, spot = open of the 11:00 QQQ 5-minute bar, Black-Scholes
           delta from the mid as the engine's surface), same expiry as the 15:50 pick; Fridays without a cached 11:00
           chain for that expiry stay at 15:50. No look-ahead on assignment: at 11:00 the old put has not settled; on a
           Friday whose old put is then assigned, the 11:00 put is still sold and bought back at the 15:50 ask (P&L booked
           that day, n = the assigned put's contracts), as the wheel holds shares then.
  both     Fridays with 11:00 chains: picker over the 4-10 DTE expiries cached at 11:00 (mostly only 7 DTE); other sales:
           picker at 15:50.
shortcuts: the 11:00 put and the expiring put overlap for ~5 hours on Fridays (two strike notionals: margin account, as
the stack already needs); the assigned-Friday round trip is added to the wheel's equity after the run (not re-sized).
Main strategy: S.G (combo_longonly3_S) = g * ((1 - .3 N) * stack + .3 R) - g * bill; the variant swaps the stack daily
return (G + g (1 - .3 N) (new - old)), then mixh main weights and a refit (max CAGR s.t. IS Sharpe >= 3.1).
  MODE=run VAR=<v>: QUOTE=15:50 TK=QQQ THREADS=1 python -W ignore engine/experiments/_run_cached.py <this>
  MODE=report:      python -W ignore <this>  -> engine/reports/ideas100b_01_02_stack.md"""
import os, sys, json, glob
import numpy as np
import pandas as pd
C = 'engine/.cache/'
OD = C + 'studies/'
MODE = os.environ.get('MODE', 'run')
VARS = ('base', 'pick', 'pickfri', 't11', 'both')
NAMES = {'base': 'live stack (7 DTE at 15:50)', 'pick': 'expiry picker, every put sale', 'pickfri': 'expiry picker, Friday sales only',
         't11': 'Friday put at 11:00', 'both': 'expiry picker + Friday put at 11:00'}

if MODE == 'run':
    VAR = os.environ['VAR']
    import engine.experiments.wheel as WH
    from engine.backtest import pick
    from engine import vol
    _wheel = WH.wheel
    DG = dict(t11=0, t11_fallback=0, fri_sales=0, adj=[])

    def surf11(f, exps, rate):
        """11:00 put surface of day f for the given expiries (only those with a cached 5-minute chain)."""
        bf = f'{C}bars5m/QQQ/{f:%Y-%m-%d}.parquet'
        if not os.path.exists(bf):
            return None
        bar = pd.read_parquet(bf).open; bar.index = bar.index.strftime('%H:%M')
        if '11:00' not in bar.index:
            return None
        S, out = float(bar['11:00']), []
        for x in exps:
            fn = f'{C}chain5m/QQQ/{f:%Y%m%d}_{pd.Timestamp(x):%Y%m%d}.parquet'
            if not os.path.exists(fn):
                continue
            q = pd.read_parquet(fn)
            q = q[(q.right == 'P') & (q.timestamp.dt.strftime('%H:%M') == '11:00') & (q.bid > 0) & (q.ask >= q.bid)].copy()
            if q.empty:
                continue
            xt = pd.Timestamp(pd.Timestamp(x).date()).tz_localize('America/New_York') + pd.Timedelta(hours=16)
            q['T'] = ((xt - q.timestamp).dt.total_seconds() / vol.YEAR_SECONDS).to_numpy()
            q['expiration'] = pd.Timestamp(x); q['dte'] = (pd.Timestamp(x) - f).days
            out.append(q)
        if not out:
            return None
        g = pd.concat(out, ignore_index=True)
        mid = (g.bid + g.ask) / 2
        g['iv'] = vol.implied_vol(mid, S, g.strike, g['T'], 'P', rate)
        g['delta'] = vol.bs_delta(S, g.strike, g['T'], g['iv'].fillna(0.3), 'P', rate)
        g['spot'] = S
        return g.dropna(subset=['iv'])

    def best_cpd(surf, costs, lo=4, hi=10):
        best = None
        for x in sorted(surf.dte.unique()):
            if lo <= x <= hi:
                r = pick(surf[surf.dte == x], .20, x, (.1, .3), costs)
                if r is not None and (best is None or r.bid / r.strike / x > best.bid / best.strike / best.dte):
                    best = r
        return best

    def row11(bt, f, surf):
        """the 11:00 row for a Friday sale, or None (no cached 11:00 chain: stay at 15:50)."""
        costs, rate = bt.cfg.costs, bt.rate[f]
        if VAR == 't11':
            r0 = pick(surf, .20, 7, (.1, .3), costs)
            if r0 is None:
                return None
            s = surf11(f, [r0.expiration], rate)
            return pick(s, .20, 7, (.1, .3), costs) if s is not None else None
        exps = sorted({x for x, d in zip(surf.expiration, surf.dte) if 4 <= d <= 10})
        s = surf11(f, exps, rate)
        return best_cpd(s, costs) if s is not None else None

    def make_choose(bt):
        costs = bt.cfg.costs

        def ch(f, right, surf, sh, cash):
            if right != 'P' or surf is None or surf.empty:
                return None
            fri = f.weekday() == 4
            DG['fri_sales'] += fri
            r = None
            if VAR in ('t11', 'both') and fri:
                r = row11(bt, f, surf)
                DG['t11' if r is not None else 't11_fallback'] += 1
            if r is None and (VAR in ('pick', 'both') or (VAR == 'pickfri' and fri)):
                r = best_cpd(surf, costs)
            if r is None:
                return None
            n = int(cash // (r.strike * 100))
            return (r, n) if n else None
        return ch

    def wrap(bt, tk, *a, **k):
        if not (tk == 'QQQ' and k.get('cap') == 208_627 and k.get('dte') == 7 and k.get('exp_same')):
            return _wheel(bt, tk, *a, **k)
        if VAR != 'base':
            k['choose'] = make_choose(bt)
        eq, log = _wheel(bt, tk, *a, **k)
        if VAR in ('t11', 'both'):                  # assigned Fridays: the 11:00 put was sold before the settle was known
            t, puts, adj = bt.t['QQQ'], k.get('puts'), pd.Series(0.0, eq.index)
            for j, l in enumerate(log):
                d = pd.Timestamp(l[0])
                if l[1] != 'assigned' or d.weekday() != 4 or (puts is not None and not puts.get(d, True)):
                    continue
                sold = [m for m in log[:j] if m[1] == 'sold P']
                n = eq.attrs['n'].get(sold[-1][0]) if sold else None
                surf = t.surface(d, 'P', bt.rate[d])
                r = row11(bt, d, surf) if n and surf is not None and not surf.empty else None
                if r is None:
                    continue
                z = t.quote(d, 'P', r.strike, r.expiration)
                ask = z[1] if z else max(r.strike - t.close[d], 0)
                adj[d] += (r.bid - ask) * 100 * n
                DG['adj'].append((f'{d:%Y-%m-%d}', float(r.strike), float(r.bid), float(ask), int(n), float((r.bid - ask) * 100 * n), float(eq[d])))
            at = eq.attrs; eq = eq + adj.cumsum(); eq.attrs = at
        sp = [(pd.Timestamp(l[0]), pd.Timestamp(l[4])) for l in log if l[1] == 'sold P']
        DG['dte'] = pd.Series([(x - f).days for f, x in sp]).value_counts().sort_index().to_dict()
        DG['entry_wd'] = pd.Series([f.weekday() for f, _ in sp]).value_counts().sort_index().to_dict()
        DG['exp_wd'] = pd.Series([x.weekday() for _, x in sp]).value_counts().sort_index().to_dict()
        DG['n_puts'] = len(sp)
        DG['wheel'] = [float(v) for v in (eq.iloc[0], eq.iloc[-1])]
        return eq, log

    wrap.__wrapped__ = _wheel                  # wheel_ideas_batch6 rebuilds from inspect.getsource(WH.wheel)
    WH.wheel = wrap
    s = open('engine/experiments/stack_iter_check.py').read()
    s = s[:s.index('W20 = []')]
    s = s.replace('"reports/stack_realism.txt", "reports/stack_iter_check.txt"', '"engine/reports/stack_realism.txt", "/tmp/n0102_realism.txt"')
    s = s.replace("for k in (3, 4, 5, 6):", "for k in (4,):").replace("for a_ in (0.5, 1.5):", "for a_ in ():")
    assert '/tmp/n0102_realism.txt' in s and 'for k in (4,):' in s
    exec(s)
    pd.DataFrame({k: v for k, v in G.items()}).to_csv(f'{OD}n0102_stack_{VAR}.csv')
    json.dump({k: ({str(a): b for a, b in v.items()} if isinstance(v, dict) else v) for k, v in DG.items()},
              open(f'{OD}n0102_diag_{VAR}.json', 'w'), indent=1, default=str)
    print('saved', VAR, {k: v for k, v in DG.items() if k != 'adj'}, 'assigned-Friday adjustments', len(DG['adj']))

else:                                                     # MODE=report
    import io, contextlib
    LOG = io.StringIO()

    class Tee:
        def write(self, s):
            sys.__stdout__.write(s); LOG.write(s)

        def flush(self):
            sys.__stdout__.flush()
    sys.stdout = Tee()
    K = 'A+3D take 4x, wait'
    V = {v: pd.read_csv(f'{OD}n0102_stack_{v}.csv', index_col=0, parse_dates=True)[K] for v in VARS
         if os.path.exists(f'{OD}n0102_stack_{v}.csv')}
    DGS = {v: json.load(open(f'{OD}n0102_diag_{v}.json')) for v in V}
    E0 = pd.read_csv(C + 'stack_equity.csv', index_col=0, parse_dates=True)[K]
    RV = {v: e.pct_change().dropna() for v, e in V.items()}

    def stx(r):
        e = (1 + r).cumprod()
        return (((e.iloc[-1]) ** (252 / len(r)) - 1) * 100, r.mean() / r.std() * 252 ** .5, (e / e.cummax() - 1).min() * 100)

    def wk(r):
        return (1 + r).groupby(pd.Grouper(freq='W-FRI')).prod() - 1

    def srow(nm, r, b=None):
        a, i, o = stx(r), stx(r[:'2023']), stx(r['2024':])
        top = r.drop(r.nlargest(10).index); w = wk(r)
        s = (f"{nm:40s} {a[0]:6.2f} / {a[1]:4.2f} / {a[2]:6.2f} | IS {i[0]:6.2f} / {i[1]:4.2f} | OOS {o[0]:6.2f} / {o[1]:4.2f} / {o[2]:6.2f}"
             f" | -top10d Sharpe {top.mean() / top.std() * 252 ** .5:4.2f} | worst day {r.min() * 100:5.2f} week {w.min() * 100:6.2f} ({w.idxmin():%Y-%m-%d})")
        if b is not None:
            d = (r - b).dropna(); dd = d.drop(d.nlargest(10).index)
            s += (f"\n{'':40s} vs live: daily diff sum {d.sum() * 100:+6.2f} pp (IS {d[:'2023'].sum() * 100:+6.2f}, OOS {d['2024':].sum() * 100:+6.2f}),"
                  f" without its 10 best diff days {dd.sum() * 100:+6.2f} pp; diff-day median {d[d != 0].median() * 1e4:+5.1f} bp, worst {d.min() * 100:+5.2f}%")
        print(s)

    print("== stack alone ('A+3D take 4x, wait', all-in), full CAGR / Sharpe / DD | IS 2020-23 | OOS 2024+")
    rc = E0.pct_change().dropna().reindex(RV['base'].index)
    print(f"check: rerun base vs stack_equity.csv: max |daily return diff| {(RV['base'] - rc).abs().max():.2e}, last {V['base'].index[-1]:%Y-%m-%d} vs {E0.index[-1]:%Y-%m-%d}")
    srow('stack_equity.csv (logged live stack)', E0.pct_change().dropna())
    for v in V:
        srow(NAMES[v], RV[v], None if v == 'base' else RV['base'])
    print("\nCAGR by year (stack): " + " | ".join(f"{NAMES[v]}: " + " ".join(f"{y}:{((1 + g).prod() - 1) * 100:.1f}" for y, g in RV[v].groupby(RV[v].index.year)) for v in V))
    print("\nput sales per variant (wheel): count, DTE used, entry weekday (0=Mon), 11:00 fills / Friday sales without an 11:00 chain (both summed over the two wheel runs), assigned-Friday round trips")
    for v, g in DGS.items():
        adj = list({a[0]: a for a in g.get('adj', [])}.values())   # wheel() runs twice per stack (held-spread import + stack)
        print(f"  {NAMES[v]:40s} n {g['n_puts']} | DTE {g['dte']} | entry wd {g['entry_wd']} | 11:00 {g['t11']} fallback {g['t11_fallback']}"
              f" | assigned-Friday buybacks {len(adj)} sum ${sum(a[5] for a in adj):,.0f}")
        for a in adj:
            print(f"      {a[0]} K {a[1]:.0f} sold 11:00 {a[2]:.2f} bought 15:50 {a[3]:.2f} x{a[4]}: {a[5]:+,.0f} ({a[5] / a[6] * 100:+.2f}% of wheel equity)")

    # main strategy: swap the stack stream inside S.G
    X0102 = dict(V=V, RV=RV, E0=E0, NAMES=NAMES, wk=wk)
    exec(open('engine/experiments/ideas100b/mixh.py').read())
    V, RV, E0, NAMES, wk = (X0102[k] for k in ('V', 'RV', 'E0', 'NAMES', 'wk'))
    ns = {}
    exec(open('engine/experiments/swing_wheel/swing_sleeve.py').read().split('print(')[0].rsplit('\n', 1)[0], ns)
    Rs, Ns = ns['sleeve'](ns['T'][ns['T'].entry == 'pullback10'], 5)
    qq = ns['q']; v5 = qq.pct_change().rolling(5).std() * 252 ** .5
    gg = pd.Series(np.where((v5 > .35).shift(1).fillna(False), .5, 1.), v5.index).reindex(ix).fillna(1.)
    Ns, Rs = Ns.reindex(ix).fillna(0), Rs.reindex(ix).fillna(0)
    sr0 = E0.pct_change().fillna(0).reindex(ix).fillna(0)
    rec = gg * ((1 - .3 * Ns) * sr0 + .3 * Rs) - gg * bill
    print(f"\ncheck: S.G rebuilt from stack_equity.csv, max |diff| {(rec - G0).abs().max():.2e}, mean |diff| {(rec - G0).abs().mean():.2e}")
    cc = gg * (1 - .3 * Ns)
    print("\n== main strategy (unlevered idle-capital-to-stack mix)")
    w0 = main()
    srb = RV['base'].reindex(ix).fillna(0)

    def wkm(e):
        w = wk(pd.Series(e, ix) + bill); return f"worst week {w.min() * 100:.2f} ({w.idxmin():%Y-%m-%d})"
    print(f"    MAIN {wkm(ev(w0))}")
    print("    (stack_equity.csv predates the 2026-12-23 15:50 bug-fix reruns; the rerun live stack below is the like-for-like baseline)")
    for v in V:
        Gx = G0 + cc * (RV[v].reindex(ix).fillna(0) - sr0)
        print(f"\n-- {NAMES[v]}")
        setG(Gx)
        row("  stack stream alone", Gx)
        e = pd.Series(ev(w0), ix); row("  main weights", e); print(f"    {wkm(e)}")
        w, nt = fitw([w0]); e = pd.Series(ev(w), ix); row("  refit" + nt, e); print(f"    {wkm(e)}")
        print("    refit overlays: " + ", ".join(f"{c} {x:.0%}" for c, x in zip(O.columns, w) if x > .005)
              + f" | stack weight mean {np.clip(1 - Av @ w, 0, 1).mean():.0%} (main {np.clip(1 - Av @ w0, 0, 1).mean():.0%})")
        setG(G0)
    sys.stdout = sys.__stdout__
    title = 'New ideas 1 and 2 inside the live stack and the main strategy: expiry picker and 11:00 Friday put (2026-12-26)'
    open('engine/reports/ideas100b_01_02_stack.md', 'w').write(f"# {title}\n\nVERDICT\n\n```\n{LOG.getvalue()}```\n")
