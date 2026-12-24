"""Two flagship lessons applied to the live stack (user: "yes", 2026-12-22).
1 Honest walk-forward over the stack's selection: every variant trace of the lineage scripts (stack_wf_dump.py ->
  engine/.cache/stack_wf/*.csv) is ranked by IS (2020-23) Sharpe and read on OOS (2024+). How much of the live stack's
  Sharpe is selection luck? (flagship: rank 10/90 IS, honest pick OOS 1.3-1.7 vs reported 1.82)
2 Flagship's SPY pullback half-size (SPY < SMA50 but >= SMA200: half exposure) on the stack, month-end signal for the
  next month (flagship rule) and prior-close daily signal; also the QQQ version.
  shortcut: scales the stack's daily return (legs resized at once, idle half earns 0); fine for the 7d puts and weekly
  calendar at a monthly signal, optimistic for held shares and the monthly put spread.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_frozen.py engine/experiments/_run_cached.py engine/experiments/swing_wheel/stack_wf.py"""
import glob, os
import numpy as np, pandas as pd
import engine.data as data

LIVE = 'A+3D take 4x, wait'
IS, OOS = slice('2020-01-01', '2023-12-31'), slice('2024-01-01', None)

def st(e):
    r = e.pct_change().dropna()
    yrs = (e.index[-1] - e.index[0]).days / 365.25
    return (e.iloc[-1] / e.iloc[0]) ** (1 / yrs) - 1, r.mean() / r.std() * np.sqrt(252), (e / e.cummax() - 1).min()

def fs(e):
    c, s, d = st(e)
    return f"{100 * c:6.2f}/{s:4.2f}/{100 * d:6.2f}"

def sh(e):
    return st(e)[1]

def ex_top(e, k=5):  # total return without the k best months
    m = e.resample('ME').last().pct_change().dropna()
    return 100 * ((1 + m.drop(m.nlargest(k).index)).prod() - 1)

out = ["# Stack walk-forward and SPY pullback half-size", ""]
cols = {}
for f in sorted(glob.glob('engine/.cache/stack_wf/*.csv')):
    df = pd.read_csv(f, index_col=0, parse_dates=True)
    src = os.path.basename(f)[:-4]
    for c in df:
        e = df[c].dropna()
        if len(e) > 500 and e.iloc[-1] != e.iloc[0] and c != 'wheel alone':
            cols[f'{src}: {c}'] = e
# identical traces from different scripts count once
uniq = {}
for k, e in cols.items():
    uniq.setdefault(round(float(e.iloc[-1] / e.iloc[0]), 6), (k, e))
V = dict(uniq.values())
live = next(k for k in V if k.endswith(LIVE) and k.startswith('stack_iter_check'))
T = pd.DataFrame({k: (sh(e[IS]), sh(e[OOS]), ex_top(e[OOS])) for k, e in V.items()}, index=['is', 'oos', 'oos_ex5']).T
T['is_rank'] = T['is'].rank(ascending=False).astype(int)
T['oos_rank'] = T['oos'].rank(ascending=False).astype(int)
T = T.sort_values('is', ascending=False)
best = T.index[0]
out += ["## 1 Walk-forward over the stack lineage", "",
        f"{len(V)} distinct variant traces ({len(cols)} before dedupe) from {', '.join(sorted({k.split(':')[0] for k in V}))}.",
        f"Pick on IS (2020-23) Sharpe, score on OOS (2024+). corr(IS, OOS) Spearman {T['is'].rank().corr(T['oos'].rank()):.2f}.", "",
        "| variant | IS Sharpe | OOS Sharpe | IS rank | OOS rank | OOS total ex top-5 months |", "|---|---|---|---|---|---|"]
for k in list(T.index[:10]) + ([live] if live not in T.index[:10] else []):
    r = T.loc[k]
    out.append(f"| {'**live** ' if k == live else ''}{k} | {r['is']:.2f} | {r.oos:.2f} | {r.is_rank:.0f} | {r.oos_rank:.0f} | {r.oos_ex5:+.1f}% |")
out += ["", f"- IS-best ({best}): OOS {T.loc[best, 'oos']:.2f}. Top-5 by IS: OOS {T['oos'].iloc[:5].min():.2f}-{T['oos'].iloc[:5].max():.2f}."
        f" Median OOS of all variants {T['oos'].median():.2f}, of the IS top decile {T['oos'].iloc[:max(1, len(T) // 10)].median():.2f}.",
        f"- Live stack: IS {T.loc[live, 'is']:.2f} (rank {T.loc[live, 'is_rank']}/{len(T)}), OOS {T.loc[live, 'oos']:.2f}"
        f" (rank {T.loc[live, 'oos_rank']}/{len(T)}); all {fs(V[live])}, IS {fs(V[live][IS])}, OOS {fs(V[live][OOS])}.", ""]

# 2 pullback half-size
e = V[live]
r = e.pct_change().fillna(0)
def sig(tk, monthly):
    c = data.bars(tk)['close'].reindex(e.index).ffill()
    on = (c < c.rolling(50).mean()) & (c >= c.rolling(200).mean())
    if monthly:  # month-end signal held through the next month
        m = on.resample('ME').last()
        m.index = m.index + pd.Timedelta(days=1)  # applies from the day after the calendar month end
        on = m.reindex(e.index, method='ffill')
    else:
        on = on.shift(1)
    return on.fillna(False).astype(bool)
def scaled(on, lo=0.5):
    return (1 + r * np.where(on, lo, 1.0)).cumprod() * e.iloc[0]
def row(nm, g, on=None):
    m = g.resample('ME').last().pct_change().dropna()
    tail = f"{100 * m.quantile(.05):+.2f}% / {100 * m.min():+.2f}%"
    return f"| {nm} | {fs(g)} | {fs(g[IS])} | {fs(g[OOS])} | {'' if on is None else f'{on.mean():.0%}'} | {tail} |"
out += ["## 2 SPY pullback half-size on the stack", "",
        "CAGR / Sharpe / DD (daily marks). Constant exposure at the same average has the base's Sharpe by construction; DD shown for it.", "",
        "| variant | all | IS 2020-23 | OOS 2024+ | days on | month p5 / worst |", "|---|---|---|---|---|---|", row('stack (base)', e)]
for tk in ('SPY', 'QQQ'):
    for monthly in (True, False):
        on = sig(tk, monthly)
        g = scaled(on)
        avg = 1 - 0.5 * on.mean()
        out.append(row(f"{tk} pullback half, {'month-end' if monthly else 'daily'}", g, on))
        out.append(row(f"  constant {avg:.2f}x (same avg exposure)", (1 + r * avg).cumprod() * e.iloc[0]))
        if tk == 'SPY' and monthly:
            ron, roff = r[on], r[~on]
            out.append(f"|   stack on signal days: mean {1e4 * ron.mean():.1f} bp, median {1e4 * ron.median():.1f} bp, p5 {1e4 * ron.quantile(.05):.0f} bp;"
                       f" off: mean {1e4 * roff.mean():.1f}, median {1e4 * roff.median():.1f}, p5 {1e4 * roff.quantile(.05):.0f} | | | | | |")
print('\n'.join(out))
open('engine/reports/stack_wf.md', 'w').write('\n'.join(out) + '\n')
