"""Ideas 18, 19, 21, 23, 24 (engine/reports/new_ideas_2026-12-26b.md), 2026-12-26: IBIT covered-call variants on the BTC sleeve
legs ('btc sleeve gated', 'btc sleeve'), on top of the rerun main strategy (bh.py). Comparator besides the baseline: the
covered-call lead (idea 47: 0.20-delta ~7 DTE IBIT call every Friday the leg is held, ccbook in bh.py).
  18  skip the call when BTC (prior day's close) is within 3% of its 20-day high, or after a +8% week
  19  monthly 0.15-delta call (expiry nearest 28 days, 21-30 DTE; ICALLS stops at 30 DTE) vs weekly 0.20
  21  overwrite only the gated sleeve / only the ungated sleeve / both (= lead)
  23  sell only when the 0.20-delta call's IV >= prior-day DVOL + 3 vol points. shortcut: else skip the week (not "wait a day")
  24  weekend in the call's life: Friday-sold ~7 DTE vs Monday-sold call expiring the same Friday (no weekend), same 0.20 delta
IBIT options from 2024-11 only: every variant changes OOS only (IS 2020-23 identical by construction)."""
exec(open('engine/experiments/ideas100c/bh.py').read())
base_rows()
bd = btc.resample('D').last().dropna()
pv1 = lambda d: bd[bd.index < d.normalize()]                     # BTC daily closes before the Friday (known at 15:50)


def ccbook2(pos, delta=lambda d: .20, dte=(5, 9, 7), skip=lambda d, x: False):
    """ccbook with a skip(d0, chosen row) hook (skipped Friday: no call that week)."""
    book = pd.Series(0., ix); rows = []; busy = pd.Timestamp('1900-01-01'); ns = 0
    for d0, g in ICALLS.groupby('date'):
        if d0 not in ix or pos.get(d0, 0) <= 0 or d0 < busy:
            continue
        g = g[(g.dte >= dte[0]) & (g.dte <= dte[1])]
        if not len(g):
            continue
        g = g[g.dte == g.dte.iloc[(g.dte - dte[2]).abs().argmin()]]
        x = g.loc[(g.delta - delta(d0)).abs().idxmin()]
        if skip(d0, x):
            ns += 1; continue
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
    print(f"    skipped Fridays {ns}")
    return book, pd.DataFrame(rows, columns=['d0', 'd1', 'how', 'ret', 'und', 'pos', 'delta', 'dte'])


def with_cc(D):                                                   # main weights, sleeve legs + their call books
    return ext_q(Omod={k: O0[k] + D[k][0] for k in D})


def ext_q(Omod):
    global O, A, Ov, Av
    O = O0.copy()
    for k, r in Omod.items(): O[k] = r
    Ov, Av = O.to_numpy(), A0.to_numpy(); e = pd.Series(ev(w0), ix); O = O0.copy(); Ov = O.to_numpy()
    return e


def show(lbl, e, e47):
    row(lbl, e); judge('rerun main', e, EB); judge('covered-call lead (47)', e, e47)
    oo = ix >= '2024-11'
    for y in (2024, 2025, 2026):
        m = oo & (ix.year == y)
        print(f"      {y} (IBIT options era) CAGR {cagr((e + bill)[m]):6.1%} vs lead {cagr((e47 + bill)[m]):6.1%}")


print("\n=== comparator: covered-call lead (idea 47) ===")
CC = {k: ccbook(B['pos ' + k]) for k in SLV}
for k in SLV: ccsum(k, CC[k][1])
e47 = with_cc(CC); row("47 lead: weekly 0.20 call on both sleeve legs", e47); judge('rerun main', e47, EB)

print("\n=== 18: no call near a breakout (BTC within 3% of its 20-day high, or +8% week) ===")
def brk(d, x):
    p = pv1(d)
    if len(p) < 21:
        return False
    return bool(p.iloc[-1] >= .97 * p.iloc[-20:].max() or p.iloc[-1] / p.iloc[-8] - 1 > .08)
C18 = {k: ccbook2(B['pos ' + k], skip=brk) for k in SLV}
for k in SLV: ccsum(k + ' no-breakout', C18[k][1])
R47 = pd.concat([CC[k][1].assign(leg=k) for k in SLV]); R47['brk'] = [brk(d, None) for d in R47.d0]
print("  lead's calls on breakout Fridays: " + R47.groupby('brk').ret.agg(['count', 'median', 'sum', 'min']).to_string().replace('\n', ' | '))
show("18 no call near a breakout", with_cc(C18), e47)

print("\n=== 19: monthly 0.15-delta (21-30 DTE) vs weekly 0.20 ===")
C19 = {k: ccbook(B['pos ' + k], delta=lambda d: .15, dte=(21, 30, 28)) for k in SLV}
for k in SLV: ccsum(k + ' monthly 0.15', C19[k][1])
for k in SLV:
    a, b = C19[k][1], CC[k][1]
    print(f"  {k}: per year of calls, monthly sum {a.ret.sum() * 100:+.1f}% vs weekly {b.ret.sum() * 100:+.1f}%; capped upside (und > ret) "
          f"monthly {a[a.ret < 0].ret.sum() * 100:+.1f}% weekly {b[b.ret < 0].ret.sum() * 100:+.1f}%")
show("19 monthly 0.15 call", with_cc(C19), e47)

print("\n=== 21: which slice to overwrite ===")
for k in SLV:
    show(f"21 call on {k} only", with_cc({k: CC[k]}), e47)

print("\n=== 23: sell only when IBIT call IV >= DVOL + 3 ===")
dv = pd.read_parquet(sorted(_g.glob('engine/.cache/deribit/dvol_btc_1d_*.parquet'))[-1]).c; dv.index = pd.to_datetime(dv.index).rename(None)
dv.index = dv.index.tz_localize(None) if dv.index.tz is not None else dv.index
rich = lambda d, x: not (x.iv * 100 >= dv[dv.index < d.normalize()].iloc[-1] + 3)
spr = pd.Series({d: g.loc[(g[(g.dte >= 5) & (g.dte <= 9)].delta - .2).abs().idxmin()].iv * 100 - dv[dv.index < d].iloc[-1]
                 for d, g in ICALLS.groupby('date') if len(g[(g.dte >= 5) & (g.dte <= 9)])})
print(f"  0.20 call IV - DVOL on {len(spr)} Fridays: median {spr.median():+.1f} pts, >= +3 on {(spr >= 3).mean():.0%}")
C23 = {k: ccbook2(B['pos ' + k], skip=rich) for k in SLV}
for k in SLV: ccsum(k + ' IV rich', C23[k][1])
show("23 call only when IV >= DVOL + 3", with_cc(C23), e47)

print("\n=== 24: weekend inside the call's life (Friday 7 DTE) vs Monday-sold call to the same Friday ===")
ex = pd.to_datetime(_ch.expiration.drop_duplicates())
print("  IBIT expiry weekdays: " + ex.dt.day_name().value_counts().to_string().replace('\n', ', '))
m = _ch[_ch.date.dt.weekday == 0].copy(); m['dte'] = (m.expiration - m.date).dt.days; m = m[(m.dte >= 3) & (m.dte <= 5)]
m['S'] = ICL.reindex(m.date).values; m['mid'] = (m.bid + m.ask) / 2
m = m[(m.mid > .02) & (m.bid > 0) & (m.strike > m.S) & (m.strike < 1.4 * m.S)].dropna(subset=['S'])
T = m.dte.values / 365; r = P.TB.reindex(m.date, method='ffill').fillna(0).values * 252
lo_, hi_ = np.full(len(m), 1e-3), np.full(len(m), 4.)               # call IV (bisection on the call price, as bh.py)
for _ in range(40):
    mid_ = (lo_ + hi_) / 2; fz = _bsc(m.S.values, m.strike.values, T, mid_, r) - m.mid.values
    hi_ = np.where(fz > 0, mid_, hi_); lo_ = np.where(fz > 0, lo_, mid_)
m['iv'] = (lo_ + hi_) / 2; m['delta'] = P.bsp(m.S.values, m.strike.values, T, m.iv.values, r)[1] + 1
m = m[(m.iv > .05) & (m.iv < 3.9)]
R = []
for d0, g in ICALLS[(ICALLS.dte >= 5) & (ICALLS.dte <= 9)].groupby('date'):
    g = g[g.dte == g.dte.min()]; x = g.loc[(g.delta - .2).abs().idxmin()]
    mm = m[(m.expiration == x.expiration) & (m.date > d0)]
    if not len(mm):
        continue
    y = mm.loc[(mm.delta - .2).abs().idxmin()]; st = ICL.asof(x.expiration)
    R.append((d0, x.bid / x.S, (x.bid - max(st - x.strike, 0)) / x.S, y.bid / y.S, (y.bid - max(st - y.strike, 0)) / y.S,
              (x.ask - x.bid) / ((x.ask + x.bid) / 2), (y.ask - y.bid) / ((y.ask + y.bid) / 2), ICL.asof(y.date) / x.S - 1))
R = pd.DataFrame(R, columns=['fri', 'cr_fri', 'pnl_fri', 'cr_mon', 'pnl_mon', 'spr_fri', 'spr_mon', 'wkend'])
print(f"  {len(R)} weeks with both: credit/spot median Friday {R.cr_fri.median() * 1e4:.0f} bp vs Monday {R.cr_mon.median() * 1e4:.0f} bp; "
      f"P&L/spot median Friday {R.pnl_fri.median() * 1e4:+.0f} bp vs Monday {R.pnl_mon.median() * 1e4:+.0f} bp, sum {R.pnl_fri.sum() * 100:+.1f}% vs "
      f"{R.pnl_mon.sum() * 100:+.1f}%; worst {R.pnl_fri.min() * 1e4:+.0f} vs {R.pnl_mon.min() * 1e4:+.0f} bp")
print(f"  median bid-ask/mid Friday {R.spr_fri.median():.1%} Monday {R.spr_mon.median():.1%}; weekend IBIT move median {R.wkend.median():+.2%}, "
      f"|move| > 5% in {(R.wkend.abs() > .05).sum()} weeks; Friday minus Monday per week: median {(R.pnl_fri - R.pnl_mon).median() * 1e4:+.0f} bp, "
      f"by year " + ", ".join(f"{y} {((R.pnl_fri - R.pnl_mon)[R.fri.dt.year == y]).sum() * 100:+.1f}%" for y in sorted(set(R.fri.dt.year))))
