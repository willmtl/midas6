"""Best unlevered mix of every technique (goal 2026-12-25: "mix and match our technique to create the best possible sharpe and
cagr, no leverage, no shorting. But also show us what the shorting version looks like").
Each technique is a sleeve per $1 of its own capital that never holds more than that $1 (excess over bills, daily):
  stack     guarded stack + pullback10 swing sleeve (the swing sleeve takes its 30% from the stack; stack 50% when QQQ 5d vol > 35%)
  shares    shares on every pullback10 swing entry, at most 20 open trades, 5% each (combo58_shares_cap.py)
  buyback   big buyback authorization day trade (open to close; capital held all day)
  noise     QQQ noise band intraday, long side
  bull call, rsi2, cef cheap   the other long-only streams of combo_longonly3.py
  BTC       saved sleeve (/1.5: max position 1.5 near cost) with or without the QQQ > 200d gate, capitulation buying; realistic
            version (+1 day lag, 30 bp per change) from btc_mix58.py
Intraday legs use capital too (no intraday leverage). Weights >= 0, sum <= 1, the rest in bills. Weights picked on IS 2020-23
only (pairwise 2% moves to a local best, from equal weights), then OOS 2024+ read once.
Shorting version adds: shell shorts (per $1 of peak gross), noise band short side, short QQQ, ATM short book, CEF long/short,
ETF residual, FX carry, short VXX (filtered), ETF trend; gross <= 1 the same way (each sleeve per $1 gross).
Shortcut: the combo_all_X streams are taken as per $1 as they were built (not re-audited for gross); bull call as built (f per trade).
Usage: python -m engine.experiments.swing_wheel.mix_unlevered > engine/reports/mix_unlevered.txt"""
import numpy as np
import pandas as pd
src = open('engine/experiments/swing_wheel/combo58_shares_cap.py').read()
exec(src[:src.index("x20 = ")])
import engine.data as D_
_b = D_.bars; D_.bars = lambda tk, start="2019-01-01", end=None: _b(tk, start, end or "2026-12-20")   # shortcut: EODHD quota, as stack_mix_mr_btc.py
from engine.experiments import auditor_scan as A
from engine.experiments.noise_band_perfect import frame, run as nb_run
from engine.experiments.vwap_fade import bars1

k = capped(20); Mk = M[k]
nopen = pd.Series((Mk != 0).sum(0), ix)
B = pd.read_parquet('engine/.cache/btc_legs.parquet').reindex(ix).fillna(0)
LONG = pd.DataFrame({'stack': S.G, 'shares': pd.Series(Mk.sum(0), ix) * .5 - nopen / 20 * bill, 'buyback': S.bb, 'noise long': S.nb,
                     'bull call': S.bcs, 'rsi2': S.rsi2, 'cef cheap': S.cef})
for c in ('btc sleeve gated', 'btc sleeve', 'btc capitulation'): LONG[c] = B[c] - B['pos ' + c] * bill

X = pd.read_parquet('engine/.cache/combo_all_X.parquet').reindex(ix).fillna(0)
df = pd.read_csv('engine/.cache/shell_shorts.csv', dtype={'filed': str}); clean = df[(df.entry_px >= 5) & df.short_5.notna()]
cv, gr = A.book(clean, 2015, fee=0.20)
gr = gr.reindex(ix).ffill(); print(f"shell shorts book: peak gross {gr.max():.2f} since 2020 (sleeve scaled to 1 at that peak)")
nb = nb_run(frame(bars1('QQQ')), freq=60, side='short', cost=.3e-4); nb.index = pd.to_datetime(nb.index)
c = D_.bars('QQQ').close.astype(float); c.index = pd.to_datetime(c.index).normalize()
z = (np.log(c).diff().abs() / np.log(c).diff().rolling(60).std()).shift().reindex(nb.index)
SHORT = pd.DataFrame({'shell shorts': cv.pct_change().reindex(ix).fillna(0) / gr.max(),
                      'noise short': nb.where(~(z > z[:'2023'].quantile(.8)), 0).reindex(ix).fillna(0),
                      'short QQQ': X['short QQQ'], 'atm short': X["atm short ('all', 21)"], 'cef long/short': X['cef L/S quintile'],
                      'etf resid': X['etf resid L10'], 'fx carry': X['fx carry'], 'short VXX': X['vix short filt'],
                      'etf trend': X['etf trend 126']})
ALL = pd.concat([LONG, SHORT], axis=1)

x20 = ix.year != 2020


def fit(E, obj, w=None, cap=1.):                                     # pairwise moves of 2% (or the rest of a weight), incl. bills, until none helps
    E = E[IS].to_numpy(); n = E.shape[1]; w = np.full(n, 1 / n) if w is None else w.copy()
    ev = lambda v: E @ v - max(v.sum() - 1, 0) * .01 / 252            # sum of weights > 1 = margin loan, 1% a year over bills
    best = obj(ev(w))
    while True:
        moved = False
        for i in range(n):
            for j in range(-1, n):                                  # j = -1: from bills
                d = min(.02, w[j]) if j >= 0 else .02
                if i == j or d < 1e-9 or (j < 0 and w.sum() > cap - .02): continue
                v = w.copy(); v[i] += d
                if j >= 0: v[j] -= d
                f = obj(ev(v))
                if f > best + 1e-9: w, best, moved = v, f, True
        for i in range(n):                                          # to bills
            if w[i] > 1e-9:
                v = w.copy(); v[i] -= min(.02, w[i]); f = obj(ev(v))
                if f > best + 1e-9: w, best, moved = v, f, True
        if not moved: return w


osh = lambda e: e.mean() / e.std()
ocg = lambda e: np.log1p(e + bill[IS].to_numpy()).sum()
odd = lambda e: (lambda v: (v / np.maximum.accumulate(v)).min() - 1)(np.cumprod(1 + e + bill[IS].to_numpy()))


def row(lbl, e):
    x = e + bill; t = e.drop(e.nlargest(10).index); yr = " ".join(f"{cagr(x[ix.year == y]):+.0%}" for y in sorted(set(ix.year)))
    print(f"{lbl:34s} {cagr(x):6.1%} {sh(e):4.2f} {mdd(x):6.1%} | IS {cagr(x[IS]):6.1%} {sh(e[IS]):4.2f} {mdd(x[IS]):6.1%} | OOS {cagr(x[~IS]):6.1%} "
          f"{sh(e[~IS]):4.2f} {mdd(x[~IS]):6.1%} | ex-2020 {cagr(x[x20]):6.1%} {sh(e[x20]):4.2f} | ex best 10 days {cagr(t + bill.drop(e.nlargest(10).index)):6.1%} {sh(t):4.2f} | {yr}")


print(f"\nrow                                full CAGR / Sharpe / DD | IS | OOS | ex-2020 | ex best 10 days of the mix | CAGR by year {sorted(set(ix.year))}")
print("each sleeve alone (100%):")
for col in ALL: row(f"  {col}", ALL[col])
print(f"  shares sleeve max open {nopen.max()} of 20; BTC sleeve max position {B['pos btc sleeve'].max():.2f}")
row("58.1% mix (live, levered)", S.G + .2 * S.P + .1 * S.bb + .4 * S.nb - .7 * .005 / 252)
print(f"  live mix gross: stack 1 + shares up to {.2 * .1 * (M != 0).sum(0).max():.0%} + buyback 10% + noise 40% (intraday)")

for name, E in (('LONG ONLY, NO LEVERAGE', LONG), ('WITH SHORTING, GROSS <= 1', ALL)):
    print(f"\n=== {name} ===")
    row("equal weight, all sleeves", E.mean(axis=1))
    ws = fit(E, osh); ws = ws / ws.sum()                            # Sharpe is scale-free: fully invest at the best direction
    wc = fit(E, ocg)
    m = osh(E[IS].to_numpy() @ ws); W = [('max Sharpe (IS-picked)', ws), ('max CAGR (IS-picked)', wc)]
    for p in (.9, .8, .7): W.append((f'max CAGR, IS Sharpe >= {p:.0%} of max', fit(E, lambda e, p=p: ocg(e) if osh(e) >= p * m else -1e9, ws)))
    W.append(('max CAGR, IS max DD >= -12%', fit(E, lambda e: ocg(e) if odd(e) >= -.12 else -1e9, ws)))
    for lbl, w in W:
        e = pd.Series(E.to_numpy() @ w, ix); row(lbl, e)
        print("    weights: " + ", ".join(f"{c} {v:.0%}" for c, v in zip(E.columns, w) if v > .005) + f"; bills {1 - w.sum():.0%}")
    print("  weights fit on 2024+ only (hindsight check of stability):")
    IS_ = IS; IS = ~IS_
    for lbl, w in (('max Sharpe', (lambda v: v / v.sum())(fit(E, osh))), ('max CAGR', fit(E, lambda e: np.log1p(e + bill[IS].to_numpy()).sum()))):
        print(f"    {lbl}: " + ", ".join(f"{c} {v:.0%}" for c, v in zip(E.columns, w) if v > .005))
    IS = IS_
