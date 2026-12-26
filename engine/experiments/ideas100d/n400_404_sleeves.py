"""Global ideas 400-404 (engine/reports/new_ideas_2026-12-27.md, new buy-only sleeves for idle capital), 2026-12-27.
Frame: main strategy at the main weights w0 on the rerun live stack (dh.py; baseline EB 60.3 / 2.66 / -12.4). A new sleeve is an
extra column funded from the stack (idle-capital-to-stack: s = 1 - overlay use), so the baseline itself is the "same capital without
the new leg" control; gross <= 100% checked.
  400 pullback swing trades on 20 sector / country ETFs: the shares leg's 2nd-dip + up-day rules with a 2.5% up day (and the 1.5x
      60-day std floor), entry after a 2% pullback within 10 sessions at the next open, +20% / 21 sessions, 2 bp per side;
      drawdown bands as the stock rule (-20..-50%) and halved (-10..-50%, ETFs fall less); own 20-slot cap, shares-leg size
  401 buyback day trade, $1-5B names: already inside (filter mcap >= $1B); variants at 0.5x unit and with 20 bp cost
  402 PSQ (1x inverse QQQ) 15:30 -> next open when QQQ opened > +1% and trades below its open at 15:30 (QQQ 5m bars; PSQ 5m
      bars exist for 7 days only, so PSQ = -1 x QQQ's 15:30 -> next open move, 4 bp round trip + PSQ fee)
  403 new Nasdaq-100 members: membership history not on disk (see report)
  404 SGOV total return (BIL before SGOV listed) in place of DTB3 on the idle cash, 1 bp per resize
Usage: deck-stack exec backend -- timeout 3000 env PYTHONPATH=/app python -W ignore engine/experiments/ideas100d/n400_404_sleeves.py"""
import os, sys, glob
exec(open('engine/experiments/ideas100d/dh.py').read())
SEC = os.environ.get('SEC', '400,401,402,404').split(',')
sys.path.insert(0, 'backend')
from swing_scanner import rsi, div2, within, up  # noqa: E402
Ov0, Av0, Gv0 = O0.to_numpy(float), A0.to_numpy(float), np.asarray(G0, float)
billv = bill.to_numpy(float)


def qx(Ox=None, Ax=None, wx=0.):
    """main weights plus one extra column (per-$1 stream Ox, capital use Ax) at weight wx; returns (e, max use)."""
    use = Av0 @ w0 + (wx * np.asarray(Ax, float) if Ax is not None else 0)
    s = np.clip(1 - use, 0, 1)
    e = Ov0 @ w0 + (wx * np.asarray(Ox, float) if Ox is not None else 0) + s * Gv0 - np.abs(np.diff(s, prepend=s[0])) * 2e-4
    return pd.Series(e, ix), float(use.max())


print(f"quiet evaluator vs EB: max abs diff {(qx()[0] - EB).abs().max():.1e}")


def cbars(t):
    fs = [f for f in glob.glob(f'engine/.cache/bars/{t}_*_*.parquet') if os.path.basename(f)[len(t) + 1:].split('_')[0] <= '2018-01-01']
    df = pd.read_parquet(max(fs, key=lambda f: f.rsplit('_', 1)[1]))
    df.index = pd.to_datetime(df.index).normalize()
    return df[~df.index.duplicated()].sort_index()


def yrs(d):
    d = pd.DatetimeIndex(d); return f"IS {(d < '2024').sum()}, OOS {(d >= '2024').sum()}"


# ---------------------------------------------------------------- 400
if '400' in SEC:
    print("\n== 400 pullback swing trades on 20 sector / country ETFs (sleeve funded from the stack)")
    ETF = 'XLK XLF XLE XLV XLI XLY XLP XLU XLB SMH XBI KRE XOP GDX ITB EWZ FXI EWJ EEM IWM'.split()
    from exits import days as xdays  # noqa: E402

    def trades(k=1., day=.025, pb=.02, tp=.2):
        rows = []
        for t in ETF:
            b = cbars(t); b = b[b.index >= '2016-01-01']
            C = b.adj_close.astype(float).reset_index(drop=True); c = C.values
            o, h, l = (b[x].astype(float).values for x in ('adj_open', 'adj_high', 'adj_low'))
            rs = rsi(C); dd = c / C.rolling(252, min_periods=1).max().values - 1
            ret = c / np.r_[np.nan, c[:-1]] - 1
            vol = 1.5 * pd.Series(ret).rolling(60).std().shift().values; dy = np.fmax(day, vol)
            d35, d30 = div2(c, rs, 35), div2(c, rs, 30)
            sig = (((dd <= -.2 * k) & (dd > -.4) & within(d35, 10) & up(rs, 35)) |
                   ((dd <= -.4) & (dd > -.5) & within(d30, 10) & up(rs, 30))) & (ret >= dy)
            for s in np.flatnonzero(sig):
                if s < 252: continue
                i = next((j for j in range(s + 1, s + 11) if j + 22 <= len(c) and c[j] <= (1 - pb) * c[s]), None)
                if i is None or i + 1 >= len(c): continue
                n = xdays(o, h, l, i, 21, tp, -9)
                path = c[i + 1:i + n + 1] / o[i + 1]
                rows.append((t, b.index[s], b.index[i + 1], b.index[i + n], path[-1] - 1 - 4e-4, path))
        T = pd.DataFrame(rows, columns=['t', 'd_sig', 'd_in', 'd_out', 'r', 'path']).sort_values('d_in').reset_index(drop=True)
        return T[T.d_in >= ix[0]].reset_index(drop=True)

    def column(T, cap=20):
        O = pd.Series(0., ix); A = pd.Series(0., ix); open_, taken = [], []
        for r in T.itertuples():
            open_ = [d for d in open_ if d >= r.d_in]
            if len(open_) >= cap: continue
            open_.append(r.d_out); taken.append(r.Index)
            d = ix[(ix >= r.d_in)][:len(r.path)]; p = np.r_[1., r.path[:len(d)]]
            st = pd.Series(np.diff(p), d); st.iloc[0] -= 2e-4; st.iloc[-1] -= 2e-4
            O = O.add(.05 * st, fill_value=0); A[d] += 1 / 20
        O = O - A * bill
        return O.reindex(ix).fillna(0), A, T.loc[taken]

    for k, lbl in ((1., 'drawdown bands as stocks'), (.5, 'drawdown bands halved')):
        T = trades(k)
        if not len(T):
            print(f"  {lbl}: 0 trades"); continue
        O, A, Tk = column(T)
        print(f"  {lbl}: {len(T)} trades ({yrs(T.d_in)}), {T.t.nunique()} ETFs, episodes (distinct signal weeks) "
              f"{T.d_sig.dt.to_period('W').nunique()}; mean {T.r.mean():+.2%}, median {T.r.median():+.2%}, win {(T.r > 0).mean():.0%}; "
              f"top 5 {', '.join(f'{a} {b.date()} {c:+.1%}' for a, b, c in T.nlargest(5, 'r')[['t', 'd_in', 'r']].itertuples(index=False))}")
        print(f"    by ETF: {T.groupby('t').r.agg(['size', 'mean']).sort_values('size', ascending=False).head(8).round(3).to_dict('index')}")
        print(f"    by year: {T.groupby(T.d_in.dt.year).r.agg(['size', 'mean']).round(3).to_dict('index')}")
        print(f"    leg alone (excess over bills) Sharpe IS {sh(O[IS]):.2f} OOS {sh(O[~IS]):.2f}; max open {int((A * 20).max())}; "
              f"corr with shares leg {np.corrcoef(O, O0['shares'])[0, 1]:.2f}, with stack {np.corrcoef(O, G0)[0, 1]:.2f}")
        for wx in (.36, .72, 1.44):
            e, mu = qx(O, A, wx)
            dsum(f"400 {lbl[:18]} w {wx:.2f}{' (max use %.0f%%)' % (100 * mu)}", e)
        e, mu = qx(O, A, .72)
        x = e - EB; tdays = x[x.abs() > 1e-7]
        print(f"    w .72 diff without its 10 best diff days {x.drop(x.nlargest(10).index).sum():+.2%}; without the 10 best trades: ", end='')
        O2, A2, _ = column(T.drop(T.nlargest(10, 'r').index)); dsum("400   minus 10 best trades", qx(O2, A2, .72)[0])
        if k == .5:
            for tp in (.1,):
                T2 = trades(k, tp=tp); O2, A2, _ = column(T2)
                dsum(f"400 halved bands, +{tp:.0%} target w .72 ({len(T2)} tr)", qx(O2, A2, .72)[0])
            for day, pb in ((.02, .02), (.03, .02), (.025, .015), (.025, .03)):
                T2 = trades(k, day, pb); O2, A2, _ = column(T2)
                dsum(f"400 halved, day {day:.1%} pb {pb:.1%} w .72 ({len(T2)} tr)", qx(O2, A2, .72)[0])
    print("  gross capped at 100%: the ETF sleeve is cut to the capital the main leaves free each day (10 bp per unit resized)")
    use0 = Av0 @ w0
    for k, lbl in ((1., 'bands as stocks'), (.5, 'bands halved')):
        O, A, _ = column(trades(k))
        for wx in (.36, .72, 1.44):
            need = wx * A.to_numpy(); f = pd.Series(np.clip(np.where(need > 0, (1 - use0) / np.maximum(need, 1e-12), 1.), 0, 1), ix)
            Oc = O * f - f.diff().abs().fillna(0) * A * 1e-3; Ac = A * f
            e, mu = qx(Oc, Ac, wx)
            dsum(f"400 capped {lbl} w {wx:.2f} (max use {100 * mu:.0f}%, cut days {int((f < 1).sum())})", e)

# ---------------------------------------------------------------- 401
if '401' in SEC:
    print("\n== 401 buyback day trade, $1-5B names")
    from engine import data
    E = pd.read_csv('engine/reports/buyback_authsize_rows.csv', parse_dates=['filed'])
    print(f"  all rows {len(E)}; mcap buckets (sz >= .05): " + ", ".join(
        f"{a}: {n}" for a, n in pd.cut(E[E.sz >= .05].mcap, [0, 3e8, 1e9, 5e9, 2e10, 1e15], labels=['<300M', '300M-1B', '1-5B', '5-20B', '>20B']).value_counts(sort=False).items()))
    E = E[(E.sz >= .05) & (E.mcap >= 1e9)].dropna(subset=['oc']).reset_index(drop=True)
    spy = data.bars('SPY'); spy.index = pd.to_datetime(spy.index).normalize()
    E['td'] = ix[np.minimum(ix.searchsorted(E.filed) + 1, len(ix) - 1)]
    E = E[E.filed >= ix[0] - pd.Timedelta(days=5)].reset_index(drop=True)
    E['x'] = E.oc + (spy.close / spy.open - 1).reindex(E.td).values - .001 - bill.reindex(E.td).values
    mid = (E.mcap < 5e9).to_numpy()
    print(f"  main's buyback events {len(E)} ({yrs(E.td)}); $1-5B {mid.sum()} ({yrs(E.td[mid])}) -> already in the main at full size")
    for nm, m in (('$1-5B', mid), ('>= $5B', ~mid)):
        x = E.x[m]
        print(f"    {nm}: mean {x.mean():+.2%} median {x.median():+.2%} win {(x > 0).mean():.0%}; IS mean {x[E.td[m] < '2024'].mean():+.2%}, OOS {x[E.td[m] >= '2024'].mean():+.2%}")

    def bbmod(mult, extra=0.):
        d = E.assign(m=mult, xx=E.x - extra).groupby('td')
        o = O0['buyback'] + d.apply(lambda g: (g.m * g.xx - g.x).sum() / len(g)).reindex(ix).fillna(0)
        a = A0['buyback'] * d.m.mean().reindex(ix).fillna(1.)
        return o, a
    for lbl, mult, extra in (('$1-5B at 0.5x', np.where(mid, .5, 1.), 0.), ('$1-5B with 20 bp more cost', np.ones(len(E)), np.where(mid, .002, 0.)),
                             ('$1-5B at 0.5x and 20 bp more cost', np.where(mid, .5, 1.), np.where(mid, .002, 0.)), ('$1-5B dropped', np.where(mid, 0., 1.), 0.)):
        o, a = bbmod(mult, extra); e, mu = qx(o - O0['buyback'], a - A0['buyback'], W['buyback'])
        dsum(f"401 {lbl}", e)

# ---------------------------------------------------------------- 402
if '402' in SEC:
    print("\n== 402 PSQ 15:30 -> next open after a failed QQQ rally (open > +1% vs prior close, 15:30 below the open)")
    q = cbars('QQQ'); qc = q.close.astype(float); qo = q.open.astype(float)
    rows = []
    for f in sorted(glob.glob('engine/.cache/bars5m/QQQ/*.parquet')):
        d = pd.Timestamp(os.path.basename(f)[:10])
        if d not in ix or d not in qc.index: continue
        b = pd.read_parquet(f)
        if b.empty: continue
        b.index = pd.to_datetime(b.index); tt = b.index.strftime('%H:%M')
        if '09:30' not in tt or '15:25' not in tt: continue
        o = float(b.open[tt == '09:30'].iloc[0]); p = float(b.close[tt == '15:25'].iloc[0])
        k = qc.index.get_loc(d)
        if k == 0 or k + 1 >= len(qc): continue
        pc, no = float(qc.iloc[k - 1]), float(qo.iloc[k + 1])
        rows.append((d, o / pc - 1, p / o - 1, -(no / p - 1)))
    R = pd.DataFrame(rows, columns=['d', 'gap', 'intra', 'r']).set_index('d')
    print(f"  sessions with 5m bars {len(R)}")
    for g in (.01, .0075, .015):
        m = (R.gap > g) & (R.intra < 0); x = R.r[m] - 4e-4 - .0095 / 252
        print(f"  open > +{g:.2%} and below open at 15:30: {m.sum()} days ({yrs(x.index)}); PSQ 15:30 -> next open mean {x.mean():+.3%}, "
              f"median {x.median():+.3%}, win {(x > 0).mean():.0%}; IS mean {x[x.index < '2024'].mean():+.3%}, OOS {x[x.index >= '2024'].mean():+.3%}")
        if g == .01:
            print(f"    control: all days QQQ opened > +1% (any 15:30): {((R.gap > g)).sum()} days, PSQ mean {(R.r[R.gap > g] - 4e-4).mean():+.3%}; "
                  f"all days: {(R.r - 4e-4).mean():+.3%}")
        Ox = pd.Series(0., ix); Ax = pd.Series(0., ix)
        Ox[x.index] = x - bill.reindex(x.index); Ax[x.index] = 1.
        for wx in (.1, .2):
            e, mu = qx(Ox, Ax, wx)
            dsum(f"402 gap > {g:.2%}, w {wx:.1f} (max use {100 * mu:.0f}%)", e)

# ---------------------------------------------------------------- 404
if '404' in SEC:
    print("\n== 404 SGOV total return (BIL before SGOV) vs DTB3 on idle cash, 1 bp per resize")
    def tr(t, fdiv):
        b = cbars(t); c = b.close.astype(float)
        dv = pd.read_parquet(fdiv); dv = dv.groupby(pd.to_datetime(dv.ex_dividend_date)).cash_amount.sum()
        return ((c + dv.reindex(c.index).fillna(0)) / c.shift() - 1).dropna()
    sg = tr('SGOV', 'engine/.cache/dividends/SGOV_202612.parquet'); bl = tr('BIL', 'engine/.cache/dividends/BIL_20261223.parquet')
    s0 = sg.index[0] + pd.Timedelta(days=30)                         # SGOV's first month is thin
    cash = pd.concat([bl[bl.index < s0], sg[sg.index >= s0]]).reindex(ix).fillna(0)
    for y in sorted(set(ix.year)):
        m = ix.year == y
        print(f"  {y}: DTB3 bills {(1 + bill[m]).prod() - 1:+.2%}, ETF total return {(1 + cash[m]).prod() - 1:+.2%} "
              f"({'BIL' if pd.Timestamp(f'{y}-12-31') < s0 else 'SGOV'}), daily std ETF {cash[m].std() * 252 ** .5:.2%}")
    use = pd.Series(Av0 @ w0, ix); idle = (1 - use).clip(0, 1)
    e = EB + idle * (cash - bill) - idle.diff().abs().fillna(0) * 1e-4
    print(f"  idle cash: mean {idle.mean():.0%}")
    dsum("404 SGOV / BIL total return on idle cash", e)
    e2 = EB + (cash - bill) - 0.
    dsum("404 all capital in SGOV / BIL (upper bound)", e2)
