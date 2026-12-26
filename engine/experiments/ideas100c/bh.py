"""Shared harness for new ideas batch 2026-12-26b (ideas100c), 2026-12-26. exec() this file (not import).
Runs ideas100b/mixh.py + xh.py, fits the main weights w0 on the logged stack (67.3 / 2.97, as mix_sweep), then swaps the
stack stream for the rerun live stack (n01_02_stack.py VAR=base, engine/.cache/studies/n0102_stack_base.csv; post
2026-12-23 15:50 fix) exactly as n01_02_stack.py does: G0 <- G0 + gg (1 - .3 N) (rerun - logged). Baseline = main weights
w0 with the rerun stack (63.2 / 2.77 / -13.0, IS 75.0 / 2.95, OOS 49.2 / 2.51).
Adds:
  swap_stack(csv)        the main strategy's stack stream S.G with another stack variant's equity (same swap)
  SHIS                   IS Sharpe of the rerun baseline at w0; obj (refits) = max IS CAGR s.t. IS Sharpe >= SHIS
  base_rows()            prints the rerun baseline at w0 and its refit under obj (both are comparators)
  judge(lbl, e, b)       goal test vs a baseline series: CAGR and Sharpe higher in IS 2020-23 and OOS 2024+, and higher
                         CAGR and Sharpe once each series' own 10 best days are dropped
  stats(e)               dict of those numbers
  ccbook(...)            covered-call book on IBIT 15:50 calls for a position series (ideas 47 / 17 / 20)
  ext(cols, wx)          main weights + extra overlay columns at fixed weights wx (no refit) -> series; refit too"""
exec(open('engine/experiments/ideas100b/mixh.py').read())
exec(open('engine/experiments/ideas100b/xh.py').read())
import io as _io, contextlib as _cl
with _cl.redirect_stdout(_io.StringIO()):
    w0 = main()
K_ = 'A+3D take 4x, wait'
_ns = {}
exec(open('engine/experiments/swing_wheel/swing_sleeve.py').read().split('print(')[0].rsplit('\n', 1)[0], _ns)
_Rs, _Ns = _ns['sleeve'](_ns['T'][_ns['T'].entry == 'pullback10'], 5)
_v5 = _ns['q'].pct_change().rolling(5).std() * 252 ** .5
_gg = pd.Series(np.where((_v5 > .35).shift(1).fillna(False), .5, 1.), _v5.index).reindex(ix).fillna(1.)
_Ns = _Ns.reindex(ix).fillna(0)
CC_ = _gg * (1 - .3 * _Ns)
_E0 = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)[K_]
SR0 = _E0.pct_change().fillna(0).reindex(ix).fillna(0)
GLOG = G0.copy()                                                   # logged-stack S.G


def stack_ret(csv):
    return pd.read_csv('engine/.cache/studies/' + csv, index_col=0, parse_dates=True)[K_].pct_change().dropna()


def swap_stack(csv):
    return GLOG + CC_ * (stack_ret(csv).reindex(ix).fillna(0) - SR0)


G0 = swap_stack('n0102_stack_base.csv'); setG(G0); S.G = G0      # rerun baseline from here on
x_ = G0 + bill
SHIS = sh(pd.Series(ev(w0), ix)[IS])
obj = lambda e: ocg(e) if osh(e) * 252 ** .5 >= SHIS - 1e-9 else -1e9


def stats(e):
    x = e + bill; t = e.drop(e.nlargest(10).index)
    return dict(c=cagr(x), s=sh(e), dd=mdd(x), ci=cagr(x[IS]), si=sh(e[IS]), co=cagr(x[~IS]), so=sh(e[~IS]),
                ct=cagr(t + bill.drop(e.nlargest(10).index)), st=sh(t))


def judge(lbl, e, b):
    a, z = stats(e), stats(b)
    ok = {'IS': a['ci'] > z['ci'] and a['si'] > z['si'], 'OOS': a['co'] > z['co'] and a['so'] > z['so'],
          'ex-top10': a['ct'] > z['ct'] and a['st'] > z['st']}
    print(f"    goal vs {lbl}: IS CAGR {100 * (a['ci'] - z['ci']):+.1f} Sharpe {a['si'] - z['si']:+.2f} | OOS CAGR {100 * (a['co'] - z['co']):+.1f} "
          f"Sharpe {a['so'] - z['so']:+.2f} | ex-top10 CAGR {100 * (a['ct'] - z['ct']):+.1f} Sharpe {a['st'] - z['st']:+.2f} | "
          f"{'PASS' if all(ok.values()) else 'FAIL (' + ', '.join(k for k, v in ok.items() if not v) + ')'}")
    return all(ok.values())


def base_rows():
    global WB, EB, EBR
    print(HDR)
    EB = pd.Series(ev(w0), ix); row("RERUN MAIN (main weights w0)", EB)
    w, nt = fitw([w0]); WB = w; EBR = pd.Series(ev(w), ix); row("RERUN MAIN refit (IS Sharpe >= w0's)" + nt, EBR)
    print(f"    w0: " + ", ".join(f"{c} {v:.0%}" for c, v in zip(O.columns, w0) if v > .005) + f"; IS Sharpe floor {SHIS:.3f}")
    print(f"    refit: " + ", ".join(f"{c} {v:.0%}" for c, v in zip(O.columns, w) if v > .005))


def ext(lbl, cols, wx, refit=True, Omod=None, Amod=None):
    """cols {name: (excess-over-bills series per $1 of activity... already multiplied), activity}: O[k] = r, A[k] = a.
    Omod {existing col: new O series}. Fixed: w0 + wx. Refit from there under obj. Returns (fixed series, refit series)."""
    global O, A, Ov, Av
    O, A = O0.copy(), A0.copy()
    for k, (r, a) in cols.items(): O[k] = r; A[k] = a
    for k, r in (Omod or {}).items(): O[k] = r
    for k, r in (Amod or {}).items(): A[k] = r
    Ov, Av = O.to_numpy(), A.to_numpy(); setG(G0)
    w1 = np.r_[w0, np.atleast_1d(wx)] if len(cols) else w0.copy(); e1 = pd.Series(ev(w1), ix); row(lbl + " (main weights + fixed)", e1)
    print(f"    max use {(Av @ w1).max():.0%} (IS {(Av[IS] @ w1).max():.0%})")
    judge('rerun main', e1, EB)
    e2 = None
    if refit:
        w2, nt = fitw([w1, np.r_[WB, np.zeros(len(cols))]]); e2 = pd.Series(ev(w2), ix); row(lbl + " (refit)" + nt, e2)
        print("    refit: " + ", ".join(f"{c} {v:.0%}" for c, v in zip(O.columns, w2) if v > .005) + f"; max use {(Av @ w2).max():.0%}")
        judge('rerun main refit', e2, EBR)
    O, A = O0.copy(), A0.copy(); Ov, Av = O.to_numpy(), A.to_numpy()
    return e1, e2


# IBIT 15:50 call chain with Black-Scholes IV / delta (as n46_52_crypto.py idea 47)
_ch = P.load('IBIT', 'chain_1550'); _ch = _ch[_ch.right == 'C'].copy()
_ch['date'] = pd.to_datetime(_ch.date).dt.normalize(); _ch['expiration'] = pd.to_datetime(_ch.expiration).dt.normalize()
ICL = P.px('IBIT', 'close'); ICL.index = pd.to_datetime(ICL.index)
_q = _ch.set_index(['date', 'expiration', 'strike'])[['bid', 'ask']].sort_index(); IQ = _q[~_q.index.duplicated()]
_e = _ch[_ch.date.dt.weekday == 4].copy(); _e['dte'] = (_e.expiration - _e.date).dt.days
_e = _e[(_e.dte >= 5) & (_e.dte <= 30)]
_e['S'] = ICL.reindex(_e.date).values; _e['mid'] = (_e.bid + _e.ask) / 2
_e = _e[(_e.mid > .02) & (_e.bid > 0) & (_e.strike > _e.S) & (_e.strike < 1.4 * _e.S)].dropna(subset=['S'])
_T = _e.dte.values / 365; _r = P.TB.reindex(_e.date, method='ffill').fillna(0).values * 252
_bsc = lambda S, K, T, v, r: P.bsp(S, K, T, v, r)[0] + S - K * np.exp(-r * T)
_lo, _hi = np.full(len(_e), 1e-3), np.full(len(_e), 4.)
for _ in range(40):
    _m = (_lo + _hi) / 2; _fz = _bsc(_e.S.values, _e.strike.values, _T, _m, _r) - _e.mid.values
    _hi = np.where(_fz > 0, _m, _hi); _lo = np.where(_fz > 0, _lo, _m)
_e['iv'] = (_lo + _hi) / 2; _e['delta'] = P.bsp(_e.S.values, _e.strike.values, _T, _e.iv.values, _r)[1] + 1
ICALLS = _e[(_e.iv > .05) & (_e.iv < 3.9)]


def ccbook(pos, delta=lambda d: .20, dte=(5, 9, 7)):
    """Each Friday the leg is held (pos > 0) and no call is open: sell the IBIT call nearest delta(d) in the expiry nearest
    dte[2] days (dte[0]..dte[1]) at the bid; settle at intrinsic at expiry, or buy back at the 15:50 ask on the first session
    the leg is flat. P&L per $1 of IBIT x pos at the sale, booked on the close day. Returns (book, rows)."""
    book = pd.Series(0., ix); rows = []; busy = pd.Timestamp('1900-01-01')
    for d0, g in ICALLS.groupby('date'):
        if d0 not in ix or pos.get(d0, 0) <= 0 or d0 < busy:
            continue
        g = g[(g.dte >= dte[0]) & (g.dte <= dte[1])]
        if not len(g):
            continue
        g = g[g.dte == g.dte.iloc[(g.dte - dte[2]).abs().argmin()]]
        x = g.loc[(g.delta - delta(d0)).abs().idxmin()]
        span = ix[(ix > d0) & (ix <= x.expiration)]
        flat = span[(pos.reindex(span) <= 0).to_numpy()]
        if len(flat):
            d1 = flat[0]; a = IQ.ask.get((d1, x.expiration, x.strike), np.nan)
            if not a > 0:
                a = max(ICL.asof(d1) - x.strike, 0) + .5 * x.bid
            how = 'bought back'
        else:
            d1 = span[-1] if len(span) else d0; a = max(ICL.asof(x.expiration) - x.strike, 0); how = 'expired'
        ret = (x.bid - a) / x.S; book[d1] += pos[d0] * ret; busy = d1 + pd.Timedelta(days=1) if how == 'bought back' else x.expiration
        rows.append((d0, d1, how, ret, ICL.asof(x.expiration) / x.S - 1, pos[d0], x.delta, x.dte))
    return book, pd.DataFrame(rows, columns=['d0', 'd1', 'how', 'ret', 'und', 'pos', 'delta', 'dte'])


def ccsum(lbl, R):
    print(f"  {lbl}: {len(R)} calls ({R.d0.min():%Y-%m-%d}..{R.d0.max():%Y-%m-%d}), {(R.how == 'bought back').sum()} bought back; "
          f"per call median {R.ret.median() * 1e4:+.0f} bp, hit {(R.ret > 0).mean():.0%}, worst {R.ret.min() * 1e4:+.0f} bp, "
          f"sum {R.ret.sum() * 100:+.1f}% per $1; median delta {R.delta.median():.2f}, DTE {R.dte.median():.0f}")
