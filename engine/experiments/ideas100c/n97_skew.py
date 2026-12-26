"""Idea 97 (engine/reports/new_ideas_2026-12-26b.md), 2026-12-26: Cboe SKEW index as the timer of idea 37's tail put.
Idea 37 bought a 180-DTE 0.05-delta QQQ put (0.25% of equity, sold 30 days before expiry, >= 21 sessions apart) when the QQQ
25-delta put skew was in its flattest trailing-year decile; killed (58.9 / 2.63). Here the same put and book (n33_39_hedges.py
gbook / report, CONTROL row with the same capital cut, chain_eod like idea 37 because chain_1550 lacks 180-DTE strikes) with the
timer swapped for the prior-day Cboe SKEW index (engine/.cache/cboe_skew/SKEW_History.csv):
  97a SKEW in its lowest trailing-year decile (tail protection cheap)
  97b SKEW in its highest trailing-year decile (market paying up for tails: warning)
  97c SKEW lowest quintile."""
import glob as _gl
_src = open('engine/experiments/ideas100c/n33_39_hedges.py').read()
exec(_src[:_src.index("# ---------------------------------------------------------------- 33\n")])

_fs = [sorted(f for f in _gl.glob(f'engine/.cache/chain_eod/QQQ/{y}*.parquet') if 'dte' not in f)[-1] for y in range(2020, 2027)]
_fl = sorted(_gl.glob('engine/.cache/chain_eod/QQQ/*_dte450.parquet'))
QE = pd.concat([pd.read_parquet(f) for f in _fs + _fl]); QE = QE[QE.right == 'P']
QEc = mkchain(QE)
CLq = CL

SK = pd.read_csv('engine/.cache/cboe_skew/SKEW_History.csv')
SK = pd.Series(SK.SKEW.values, pd.to_datetime(SK.DATE, format='%m/%d/%Y')).sort_index()
SK = SK[SK > 0]
print(f"SKEW rows {len(SK)}, {SK.index[0].date()} .. {SK.index[-1].date()}, median since 2019 {SK['2019':].median():.1f}")


def gate_of(cond):
    return cond.reindex(ix.union(cond.index)).ffill().reindex(ix).shift(1).fillna(False).astype(bool)


lo10 = gate_of(SK < SK.rolling(252, min_periods=120).quantile(.1))
hi10 = gate_of(SK > SK.rolling(252, min_periods=120).quantile(.9))
lo20 = gate_of(SK < SK.rolling(252, min_periods=120).quantile(.2))
qn = r_('QQQ') if 'r_' in dir() else qq
for lbl, g in (('97a 180-DTE tail put, SKEW lowest decile', lo10), ('97b 180-DTE tail put, SKEW highest decile', hi10),
               ('97c 180-DTE tail put, SKEW lowest quintile', lo20)):
    print(f"\n=== {lbl}: gate on {g.mean():.0%} of days (IS {g[IS].mean():.0%}, OOS {g[~IS].mean():.0%}), "
          f"{int((g & ~g.shift(1, fill_value=False)).sum())} episodes; QQQ next 60 sessions after gate days "
          f"{(qq[::-1].rolling(60).sum()[::-1].shift(-1))[g].mean():+.2%} vs all {(qq[::-1].rolling(60).sum()[::-1].shift(-1)).mean():+.2%}")
    TR, last = [], None
    for d0 in ix[g.to_numpy()]:
        if last is not None and ix.get_loc(d0) - ix.get_loc(last) < 21: continue
        x = gpick(QEc, d0, .05, 'P', float(CLq.asof(d0)), dte=180, win=30)
        if x is None: continue
        sell = x['expiration'] - pd.Timedelta(days=30)
        TR.append((d0, ix[ix >= sell][0] if (ix >= sell).any() else None, [(x, 1)], .0025)); last = d0
    pn, ac, R = gbook(QEc, CLq, TR)
    report(lbl, 'tail put', pn, ac, R)
