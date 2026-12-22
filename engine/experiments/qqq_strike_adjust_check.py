"""QQQ strike adjustment 2023-12-27 (report engine/reports/qqq_strike_adjust_2023.md): from that day the cached EOD chains list
every pre-existing QQQ strike 0.22 lower (400 -> 399.78). backtest.STRIKE_ADJ keeps a held contract marked from its adjusted
series and keeps the adjusted series out of new picks. This script
1 confirms the data: off-grid rows by year, and whether standard and adjusted strikes coexist per (date, expiration);
2 reruns ttt_stack_legs.py before (STRIKE_ADJ = {}) and after (the fix), nothing else changed, and prints stack CAGR / Sharpe /
  Omega / max DD (all, IS 2020-23, OOS 2024+), daily-return tails and the D leg's worst days, the two side by side.
No fetch (cached chains via _run_cached's year key). Run from the worktree root:
  deck-stack exec backend -- timeout 1500 env PYTHONPATH=/app:/tmp/pydeps python -u -W ignore engine/experiments/qqq_strike_adjust_check.py"""
import runpy, shutil, numpy as np, pandas as pd
import engine.data as D
from engine import backtest

def yk(kind, tk, year):                                   # _run_cached.py: newest cached running-year file, no refetch
    c = sorted((D.ROOT / kind / tk).glob(f"{year}_*.parquet"))
    return f"{kind}/{tk}/{c[-1].stem}" if c else f"{kind}/{tk}/{year}"
D._year_key = yk

# 1 data
grid = lambda k: (k * 2).round(6) % 1 == 0
for y in range(2023, 2027):
    p = sorted((D.ROOT / "chain_eod" / "QQQ").glob(f"{y}*.parquet"))
    if not p:
        continue
    ch = pd.read_parquet(p[-1]); off = ~grid(ch.strike)
    k0 = (ch.strike + 0.22).round(2)
    print(f"{y}: rows {len(ch)}, off-grid {off.mean():.2%}, offsets {sorted((ch.strike[off] - (ch.strike[off] * 2).round() / 2).round(2).unique())[:5]}, "
          f"first {ch.date[off].min():%Y-%m-%d}" if off.any() else f"{y}: rows {len(ch)}, off-grid 0")
    if off.any():
        g = ch.assign(off=off).groupby(["date", "expiration"]).off.agg(["any", "all"])
        both = ch[off].assign(k0=k0[off]).merge(ch[~off][["date", "expiration", "right", "strike"]].rename(columns={"strike": "k0"}),
                                                on=["date", "expiration", "right", "k0"], how="left", indicator=True)
        print(f"   (date, exp) with adjusted rows {int(g['any'].sum())}, of which also standard rows {int((g['any'] & ~g['all']).sum())}; "
              f"adjusted K-0.22 rows whose original K is also listed that day: {(both._merge == 'both').mean():.1%}; "
              f"adjusted expirations listed before 2023-12-27: {(ch.expiration[off].drop_duplicates() >= '2023-12-27').mean():.0%} expire after it")

# 2 before / after
def run(tag, adj):
    backtest.STRIKE_ADJ = adj
    runpy.run_path("engine/experiments/ttt_stack_legs.py", run_name="__main__")
    f = D.ROOT / "studies" / "ttt_stack_legs.parquet"
    shutil.copy(f, f.with_name(f"ttt_stack_legs_{tag}.parquet"))
    return pd.read_parquet(f)

def stats(r):
    if len(r) < 2:
        return dict(CAGR=np.nan, Sharpe=np.nan, Omega=np.nan, maxDD=np.nan, q10=np.nan, q50=np.nan, q90=np.nan, worst=np.nan)
    eq = (1 + r).cumprod(); yrs = (r.index[-1] - r.index[0]).days / 365.25
    return dict(CAGR=100 * (eq.iloc[-1] ** (1 / yrs) - 1), Sharpe=r.mean() / r.std() * 252 ** 0.5,
                Omega=r.clip(lower=0).sum() / -r.clip(upper=0).sum(), maxDD=100 * (eq / eq.cummax().clip(lower=1) - 1).min(),
                q10=100 * r.quantile(0.1), q50=100 * r.quantile(0.5), q90=100 * r.quantile(0.9), worst=100 * r.min())

saved = dict(backtest.STRIKE_ADJ)
R = {"before": run("before", {}), "after": run("after", saved)}
backtest.STRIKE_ADJ = saved
rows = []
for tag, df in R.items():
    for leg in ("tot", "D", "A", "H", "wheel"):
        for per, sl in (("all", slice(None)), ("IS", slice("2020", "2023")), ("OOS", slice("2024", None))):
            rows.append(dict(run=tag, leg=leg, per=per, **stats(df[leg][sl])))
T = pd.DataFrame(rows)
print("\nstack and legs (leg rows: return on wheel-alone equity, CAGR / DD of that leg alone compounded; % except Sharpe/Omega)")
print(T.round(3).to_string(index=False))
b, a = R["before"], R["after"]
print("\nD leg worst 10 days, before vs after (%), QQQ day return")
w = b.D.nsmallest(10).index.union(a.D.nsmallest(10).index)
print(pd.DataFrame({"QQQ": 100 * b.S.pct_change()[w], "D_before": 100 * b.D[w], "D_after": 100 * a.D[w],
                    "tot_before": 100 * b.tot[w], "tot_after": 100 * a.tot[w]}).round(3).sort_values("D_before").to_string())
d = (a.tot - b.tot).abs()
print("\ndays where tot changed > 1bp:", int((d > 1e-4).sum()), "first", d[d > 1e-4].index.min(), "last", d[d > 1e-4].index.max())
print("2023-12-15..2024-01-31 daily tot / D, before vs after (%)")
z = slice("2023-12-15", "2024-01-31")
print(pd.DataFrame({"QQQ": 100 * b.S.pct_change()[z], "D_b": 100 * b.D[z], "D_a": 100 * a.D[z], "tot_b": 100 * b.tot[z], "tot_a": 100 * a.tot[z]}).round(3).to_string())
