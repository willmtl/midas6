"""Ideas 1, 10, 12, 15, 30, 31 (engine/reports/new_ideas_2026-12-26b.md), 2026-12-26: extra QQQ put books and shares-leg changes
as overlay columns of the main strategy (bh.py: main weights w0 + new column at a fixed weight, no refit; the stack takes the
rest, so a new column's capital use comes out of the stack). Trades of the live stack's wheel from stack_var.py VAR=base
(engine/.cache/studies/n100c_diag_base.json wlog; wheel equity / shares held in n100c_wheel_base.csv).
QQQ puts: chain_1550 (15:50 NBBO), Black-Scholes IV / delta at the 15:50 spot (bars1m_m), sold at the bid / bought at the ask,
marked daily at the 15:50 mid, settled on the unadjusted close at expiry, $0.65 a contract a side.
Short put column: per $1 of cash collateral (strike), excess over bills = P&L / strike; activity = open collateral.
  1  second 0.20-delta put on Tuesday / Wednesday 15:50, same expiry as the wheel's Friday put, when QQQ is >= 1 / 1.5 / 2%
     under the Friday 15:50 sale spot (wheel's put still open); one a week. Size: the wheel's put notional share of the main
     strategy (wheel equity / stack equity x stack share, median), i.e. "same size as the first put", capped at the free
     capital (1 - overlays' use at the main weights, prior day, - 10%) so the mix never needs margin. Control row: the same
     capital taken from the stack with zero P&L (separates the put from the stack cut it implies).
  10 while the wheel holds assigned QQQ: at each covered-call sale, also sell the 0.15-delta put on the call's expiry; same
     size and cap, same control.
  ONLY=1,10 stops after idea 10 (first full run had uncapped sizes: max use 134% / 148%, margin, so 1 and 10 were rerun).
  12 while the wheel holds assigned QQQ (prior day): no new shares-leg trade in the top-10 QQQ names (static list, shortcut:
     today's top 10, not point-in-time; skip the entry rather than cut by dollar beta); freed slots stay in the stack.
  15 put spread take-profit cash (take x / stack equity x stack share) into the shares leg (its per-$1 stream) for 20 sessions.
  30 at each shares/bull-call swing entry day (pullback10, TT.d_in), sell one 0.10-delta ~30 DTE QQQ put (activity = open
     puts / 20, as the shares leg's slots); fixed weights 0.1 and 0.3.
  31 VIX / VIX3M > 1.05 (prior close): spend 0.1% of equity on 21-DTE 0.10-delta QQQ puts (ask), sold at the bid on the first
     day the gate is off (prior close), or settled at expiry (re-bought next day if the gate is still on)."""
import os, json, glob as _gl
exec(open('engine/experiments/ideas100c/bh.py').read())
base_rows()
Cc = 'engine/.cache/'
D = json.load(open(Cc + 'studies/n100c_diag_base.json'))
L = pd.DataFrame([(pd.Timestamp(r[0]), r[1], *(r[2:] + [None] * 3)[:3]) for r in D['wlog']], columns=['d', 'ev', 'K', 'bid', 'exp'])
L['K'] = pd.to_numeric(L.K, errors='coerce'); L['exp'] = pd.to_datetime(L.exp, errors='coerce')
WQ = pd.read_csv(Cc + 'studies/n100c_wheel_base.csv', index_col=0, parse_dates=True)
SE = pd.read_csv(Cc + 'studies/n0102_stack_base.csv', index_col=0, parse_dates=True)[K_]
SHARE = pd.Series(np.clip(1 - A0.to_numpy() @ w0, 0, 1), ix).shift(1).fillna(1.)
WSZ = float(((WQ.wheel_eq / SE).reindex(ix) * SHARE).median())
print(f"\nwheel notional share of the main strategy (median): {WSZ:.1%}")

# ---------------------------------------------------------------- QQQ put chain and spots
CH = P.load('QQQ', 'chain_1550'); CH = CH[CH.right == 'P'].copy()
CH['date'] = pd.to_datetime(CH.date).dt.normalize(); CH['expiration'] = pd.to_datetime(CH.expiration).dt.normalize()
CH = CH[(CH.bid >= 0) & (CH.ask > 0)].drop_duplicates(['date', 'expiration', 'strike']).reset_index(drop=True)
CH['mid'] = (CH.bid + CH.ask) / 2
BYD = CH.groupby('date').indices; BYK = CH.groupby(['expiration', 'strike']).indices
CL = P.px('QQQ', 'close'); CL.index = pd.to_datetime(CL.index)
_mm = {}


def s1550(d):
    k = f"{d:%Y-%m}"
    if k not in _mm:
        f_ = Cc + f'bars1m_m/QQQ/{k}.parquet'
        _mm[k] = pd.read_parquet(f_).close if os.path.exists(f_) else None
    x = _mm[k]
    if x is None:
        return float(CL.asof(d))
    x = x[x.index.date == d.date()].between_time('09:30', '15:50')
    return float(x.iloc[-1]) if len(x) else float(CL.asof(d))


def pickp(d0, delta, x=None, dte=None):
    """put on d0 nearest |delta|: expiry x, or expiry nearest dte (dte - 7 .. dte + 7)."""
    if d0 not in BYD:
        return None
    g = CH.iloc[BYD[d0]]; g = g.assign(dte=(g.expiration - d0).dt.days)
    if x is not None:
        g = g[g.expiration == x]
    else:
        g = g[(g.dte >= dte - 7) & (g.dte <= dte + 7)]
        if len(g):
            g = g[g.dte == g.dte.iloc[(g.dte - dte).abs().argmin()]]
    S0 = s1550(d0); g = g[(g.mid > .02) & (g.bid > 0) & (g.strike < S0) & (g.strike > .7 * S0) & (g.dte > 0)]
    if not len(g):
        return None
    T = g.dte.values / 365; r = np.full(len(g), float(P.TB.asof(d0)) * 252 if d0 >= P.TB.index[0] else 0.)
    iv = P.iv(g.mid.values, S0, g.strike.values, T, r); dl = P.bsp(S0, g.strike.values, T, iv, r)[1]
    ok = (iv > .02) & (iv < 3.9)
    if not ok.any():
        return None
    g = g[ok].assign(delta=dl[ok]); return g.loc[(g.delta.abs() - delta).abs().idxmin()].copy().rename(None).to_dict() | {'S0': S0}


def book(trades, long=False):
    """trades: list of (row from pickp, d0, d_exit or None, units). Returns (P&L per $1 of equity of the column, activity, per-trade frame).
    short: units = collateral share (P&L / strike x units); long: units = premium share of equity (P&L / ask x units)."""
    pnl, act, R = pd.Series(0., ix), pd.Series(0., ix), []
    for x, d0, dx, u in trades:
        idx = BYK.get((x['expiration'], x['strike']))
        q = CH.iloc[idx].set_index('date').sort_index() if idx is not None else pd.DataFrame(columns=['bid', 'ask', 'mid'])
        end = min(dx, x['expiration']) if dx is not None else x['expiration']
        days = ix[(ix >= d0) & (ix <= end)]
        if not len(days):
            continue
        mk = q.mid.reindex(days).ffill().fillna(x['mid'])
        if long:
            n = u / x['ask']; v0 = x['ask'] + .0065
        else:
            n = u / x['strike']; v0 = -(x['bid'] - .0065)
        sg = 1 if long else -1
        val = sg * mk                                                   # position value per share of underlying
        last = days[-1]
        if last == x['expiration'] or last >= x['expiration']:
            fin = sg * max(x['strike'] - float(CL.asof(last)), 0)
        else:
            qb = q.reindex([last])
            fin = sg * (float(qb.bid.iloc[0]) if long else float(qb.ask.iloc[0])) if len(qb.dropna()) else val.iloc[-1]
            fin -= .0065
        val.iloc[-1] = fin
        dv = val.diff(); dv.iloc[0] = val.iloc[0] - v0
        pnl[days] += n * dv.values; act[days] += u
        R.append((d0, last, x['strike'], x['S0'], x['delta'], x['bid'], x['ask'], n * (val.iloc[-1] - v0), u))
    return pnl, act, pd.DataFrame(R, columns=['d0', 'd1', 'K', 'S0', 'delta', 'bid', 'ask', 'pnl', 'u'])


def wk_worst(e, n=5):
    w = (1 + e + bill).groupby(pd.Grouper(freq='W-FRI')).prod() - 1
    return w.nsmallest(n)


def dd_episodes(e, n=5):
    q = (1 + e + bill).cumprod(); out, used = [], pd.Series(False, ix)
    dd = q / q.cummax() - 1
    for _ in range(n):
        t = dd[~used].idxmin(); pk = q[:t].idxmax(); rec = q[t:][q[t:] >= q[pk]]
        end = rec.index[0] if len(rec) else ix[-1]; used[(ix >= pk) & (ix <= end)] = True; out.append((pk, t, float(dd[t])))
    return out


def col(lbl, nm, pnl, act, wx):
    e, _ = ext(lbl, {nm: (pnl, act)}, [wx], refit=False)
    x = e - EB
    print(f"    diff vs baseline: IS sum {x[IS].sum() * 100:+.2f}%, OOS sum {x[~IS].sum() * 100:+.2f}%, without its 10 best diff days "
          f"{x.drop(x.nlargest(10).index).sum() * 100:+.2f}%")
    return e


SP = L[L.ev == 'sold P'].reset_index(drop=True); SC = L[L.ev == 'sold C'].reset_index(drop=True)
EVX = L[L.ev.isin(['rolled', 'assigned', 'rolled out'])]
USE = pd.Series(A0.to_numpy() @ w0, ix).shift(1).fillna(0)          # overlays' capital use at the main weights, prior day
usz = lambda d: float(np.clip(1 - USE.asof(d) - .10, 0, WSZ))      # no margin: size = wheel's size, capped at free capital - 10%


def col_ctl(lbl, nm, pnl, act):
    """the column at weight 1, and the control: same capital taken from the stack, zero P&L (stack cut only)."""
    e = col(lbl, nm, pnl, act, 1.)
    c = col(lbl + " CONTROL (stack cut only, no put)", nm, pnl * 0, act, 1.)
    x = e - c
    print(f"    put alone (with - control): IS sum {x[IS].sum() * 100:+.2f}%, OOS sum {x[~IS].sum() * 100:+.2f}%")
    return e

# ---------------------------------------------------------------- 1
print("\n=== 1: second 0.20-delta put on Tuesday / Wednesday after a dip, same expiry ===")
E1 = {}
for trig in (.01, .015, .02):
    TR = []
    for s in SP.itertuples():
        S0 = s1550(s.d)
        for d in ix[(ix > s.d) & (ix < s.exp) & ix.weekday.isin([1, 2])]:
            if len(EVX[(EVX.d > s.d) & (EVX.d <= d)]):
                break
            if s1550(d) <= (1 - trig) * S0:
                x = pickp(d, .20, x=s.exp)
                if x is not None:
                    TR.append((x, d, None, usz(d)))
                break
    pn, ac, R = book(TR)
    R['k'] = R.pnl / R.u.where(R.u > 0)                                 # per $1 of collateral
    print(f"  trigger {trig:.1%}: {len(R)} second puts ({len(R) / 6.8:.1f} a year), size median {R.u.median():.0%} of equity (0 on {(R.u == 0).sum()}); "
          f"per put P&L/strike median {R.k.median() * 1e4:+.0f} bp, hit {(R.k > 0).mean():.0%}, worst {R.k.min() * 1e4:+.0f} bp, sum {R.k.sum() * 100:+.1f}%; "
          f"IS {R[R.d0.dt.year <= 2023].k.sum() * 100:+.1f}% OOS {R[R.d0.dt.year >= 2024].k.sum() * 100:+.1f}%; in equity: sum {R.pnl.sum() * 100:+.2f}%, "
          f"worst {R.pnl.min() * 100:+.2f}%")
    E1[trig] = col_ctl(f"1 second put, dip {trig:.1%}", 'second put', pn, ac)
    wb, wn = wk_worst(EB), wk_worst(E1[trig])
    print(f"    worst 5 weeks: base {' '.join(f'{v:+.1%}' for v in wb)} | with {' '.join(f'{v:+.1%}' for v in wn)} "
          f"(sum deeper by {(wb.sum() - wn.sum()) * 100:+.2f} pt; kill > 1 pt)")

# ---------------------------------------------------------------- 10
print("\n=== 10: covered strangle while assigned (0.15-delta put on the call's expiry) ===")
TR = [(x, s.d, None, usz(s.d)) for s in SC.itertuples() for x in [pickp(s.d, .15, x=s.exp)] if x is not None]
pn, ac, R = book(TR); R['k'] = R.pnl / R.u.where(R.u > 0)
print(f"  {len(R)} puts (of {len(SC)} call sales), size median {R.u.median():.0%} of equity; per put median {R.k.median() * 1e4:+.0f} bp, hit "
      f"{(R.k > 0).mean():.0%}, worst {R.k.min() * 1e4:+.0f} bp of strike (= {R.pnl.min() * 100:+.2f}% of equity at the capped size, "
      f"{R.k.min() * WSZ * 100:+.2f}% at the wheel's size; kill > 0.5%), sum {R.k.sum() * 100:+.1f}%")
print("  by year: " + ", ".join(f"{y} {g.k.sum() * 100:+.1f}% ({len(g)})" for y, g in R.groupby(R.d0.dt.year)))
col_ctl("10 covered strangle", 'strangle put', pn, ac)
if os.environ.get('ONLY') == '1,10':
    raise SystemExit

# ---------------------------------------------------------------- 12
print("\n=== 12: no top-10 QQQ name shares-leg entry while the wheel holds assigned QQQ ===")
TOP10 = {'AAPL', 'MSFT', 'NVDA', 'AMZN', 'META', 'GOOGL', 'GOOG', 'AVGO', 'TSLA', 'COST', 'NFLX'}
tcol = 'tk' if 'tk' in TT.columns else 't'
held = (WQ.held.reindex(ix).fillna(0) > 0).shift(1).fillna(False)
kk = capped(20)
din = pd.to_datetime(TT.d_in).dt.normalize()
skip = (TT[tcol].isin(TOP10) & din.map(lambda d: bool(held.asof(d)) if d >= ix[0] else False)).to_numpy() & kk
print(f"  held days {held.mean():.0%}; shares-leg trades taken {kk.sum()}, in top-10 names {(TT[tcol].isin(TOP10).to_numpy() & kk).sum()}, skipped {skip.sum()}")
M2 = M[kk & ~skip]; n2 = pd.Series((M2 != 0).sum(0), ix)
chk = pd.Series(M[kk].sum(0), ix) * .5 - pd.Series((M[kk] != 0).sum(0), ix) / 20 * bill
print(f"  rebuild check: |shares - O0| max {np.abs(chk - O0['shares']).max():.2e}")
e12, _ = ext("12 top-10 skip while assigned", {}, [], refit=False, Omod={'shares': pd.Series(M2.sum(0), ix) * .5 - n2 / 20 * bill},
             Amod={'shares': (n2 / 20).clip(upper=1)})
for nm, e in (('base', EB), ('12', e12)):
    print(f"  top-5 drawdowns {nm}: " + ", ".join(f"{a:%Y-%m-%d}->{b:%Y-%m-%d} {c:+.1%}" for a, b, c in dd_episodes(e)))

# ---------------------------------------------------------------- 15
print("\n=== 15: put spread take-profit cash into the shares leg for 20 sessions ===")
X = pd.DataFrame(D['spx'], columns=['d', 'kind', 'usd', 'eq']); X['d'] = pd.to_datetime(X.d)
rsh = (O0['shares'] / A0['shares'].where(A0['shares'] > 0)).fillna(0)
a15 = pd.Series(0., ix)
for r in X.itertuples():
    nx = ix[ix > r.d][:20]
    a15[nx] += r.usd / r.eq * SHARE.asof(r.d)
a15 = a15.where(A0['shares'] > 0, 0)
print(f"  {len(X)} take-profits; moved share of equity median {(X.usd / X["eq"]).median():.1%} of the stack; " +
      ", ".join(f"{r.d:%Y-%m-%d}" for r in X.itertuples()))
e15 = col("15 take-profit cash to shares leg", 'tp to shares', a15 * rsh, a15, 1.)
x = e15 - EB
for a, b in (('2020-03-01', '2020-06-30'), ('2022-01-01', '2022-12-31'), ('2025-04-01', '2025-06-30')):
    print(f"    rebound {a}..{b}: diff sum {x[a:b].sum() * 100:+.2f}%")

# ---------------------------------------------------------------- 30
print("\n=== 30: 0.10-delta ~30 DTE QQQ put at each swing (bull call) entry day ===")
TR = [(x, d, None, 1 / 20) for d in sorted(set(din[(din >= ix[0])])) if d in ix for x in [pickp(d, .10, dte=30)] if x is not None]
pn, ac, R = book(TR)
print(f"  {len(R)} puts; per put median {R.pnl.median() / R.u.median() * 1e4:+.0f} bp of strike, hit {(R.pnl > 0).mean():.0%}, worst "
      f"{R.pnl.min() / R.u.median() * 1e4:+.0f} bp; open puts max {ac.max() * 20:.0f}, median while any {ac[ac > 0].median() * 20:.0f}")
for wx in (.1, .3):
    col(f"30 entry-day put x{wx}", 'entry put', pn, ac, wx)

# ---------------------------------------------------------------- 31
print("\n=== 31: 0.1% of equity in 21-DTE 0.10-delta QQQ puts while VIX / VIX3M > 1.05 ===")
def _fr(sid):
    v = pd.read_parquet(sorted(_gl.glob(f'{Cc}fred/{sid}_*.parquet'))[-1])
    return (v.set_index(pd.to_datetime(v['date']))['value'] if 'date' in v else v.iloc[:, 0]).astype(float)
rt = (_fr('VIXCLS') / _fr('VXVCLS')).dropna(); gate = (rt > 1.05).reindex(ix.union(rt.index)).ffill().reindex(ix).shift(1).fillna(False).astype(bool)
print(f"  gate on {gate.mean():.1%} of days, {int((gate & ~gate.shift(1).fillna(False)).sum())} episodes")
TR, d = [], ix[0]
while True:
    on = ix[(ix >= d) & gate.to_numpy()]
    if not len(on):
        break
    d0 = on[0]; x = pickp(d0, .10, dte=21)
    if x is None:
        d = ix[ix > d0][0] if (ix > d0).any() else None
        if d is None: break
        continue
    off = ix[(ix > d0) & ~gate.to_numpy()]; dx = off[0] if len(off) else None
    TR.append((x, d0, dx, .001)); end = min(dx, x['expiration']) if dx is not None else x['expiration']
    nxt = ix[ix > end]
    if not len(nxt): break
    d = nxt[0]
pn, ac, R = book(TR, long=True)
print(f"  {len(R)} hedges; per hedge P&L median {R.pnl.median() * 1e4:+.1f} bp of equity, sum {R.pnl.sum() * 100:+.2f}%, best {R.pnl.max() * 1e4:+.1f} bp; "
      f"years: " + ", ".join(f"{y} {g.pnl.sum() * 1e4:+.1f} bp" for y, g in R.groupby(R.d0.dt.year)))
e31 = col("31 VIX-gate put hedge", 'vix hedge', pn, ac, 1.)
for a, b, c in dd_episodes(EB):
    print(f"    top drawdown {a:%Y-%m-%d}->{b:%Y-%m-%d} {c:+.1%}: hedge P&L {pn[a:b].sum() * 1e4:+.1f} bp of equity")
