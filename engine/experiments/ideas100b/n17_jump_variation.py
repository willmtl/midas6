"""New idea 17 (engine/reports/new_ideas_2026-12-26.md), 2026-12-26: jump-variation gate for the stack.
From 5m QQQ regular-session bars (engine/.cache/bars5m_q/QQQ, 09:30-16:00, overnight return excluded), daily realized
variance RV = sum r^2 and bipower variation BV = (pi/2) sum |r_i||r_i-1|; jump share = max(RV10 - BV10, 0) / RV10 over the
trailing 10 sessions. Known after the close of day t, used from t+1.
Screen: stack next-5-day P&L by tercile (IS cut-offs and trailing-252d rank). Gate: when jumps dominate (top tercile)
stack -> 50% / 0% (rest in bills), 20 bp per unit change (2 bp check), mix refit (max CAGR, IS Sharpe >= 3.1).
The idea names the calendar leg; the stack stream S.G carries it but not separately, so the gate applies to the whole stack."""
exec(open('engine/experiments/ideas100b/mixh.py').read())
import glob
b = pd.concat(pd.read_parquet(p) for p in sorted(glob.glob('engine/.cache/bars5m_q/QQQ/*.parquet')))
b = b[~b.index.duplicated()].sort_index().between_time('09:30', '15:55')
c = b['close'].astype(float); d = c.index.normalize() if c.index.tz is None else c.index.tz_localize(None).normalize()
r = np.log(c).groupby(d).diff()                                      # intraday 5m log returns (first bar of the day dropped)
r = pd.Series(r.values, index=d)
rv = (r ** 2).groupby(level=0).sum()
bv = (np.pi / 2) * (r.abs() * r.abs().groupby(level=0).shift(1)).groupby(level=0).sum()
n = r.groupby(level=0).count(); rv, bv = rv[n >= 60], bv[n >= 60]
js = ((rv.rolling(10).sum() - bv.rolling(10).sum()).clip(lower=0) / rv.rolling(10).sum()).dropna()
print(f"5m bars: {len(rv)} full sessions {rv.index[0].date()}..{rv.index[-1].date()}; 10d jump share: "
      f"median {js.median():.2f}, p10 {js.quantile(.1):.2f}, p90 {js.quantile(.9):.2f}")
w0 = main()
import puts as P
qq = P.px('QQQ').pct_change().reindex(ix).fillna(0)
sig = pv(js).where(lambda v: v > 0)
for roll in (None, 252):
    tag = 'IS cut-offs' if roll is None else 'trailing-252d rank'
    t = fwd(f"jump share ({tag})", sig, roll=roll)
    fwd(f"jump share ({tag}) vs QQQ next 5d", sig, r=qq, roll=roll)
    for lvl in (.5, 0.):
        gate(f"17 jump share top tercile ({tag}) -> stack {lvl:.0%}", pd.Series(np.where(t == 2, lvl, 1.), ix))
