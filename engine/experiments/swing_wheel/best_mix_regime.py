# Best allocation across every positive stream, static and by market regime (2026-12-23).
# Base = no-margin stack + 4% sleeve + RSI(2) (stack_rsi2_mix.py). Overlays = 17 combo_all_X excess streams, BTC 20d trend,
# shell shorts (fee 20%). Overlay weight costs 1.5%/yr over bills (margin). Weights fit on IS 2020-23 only, scored OOS 2024+.
# Regimes use the prior close: calm = QQQ > 200d and VIX < 20, stress = otherwise; also VIX < 15 / 15-25 / > 25.
import numpy as np, pandas as pd
src = open('engine/experiments/swing_wheel/stack_rsi2_mix.py').read()
exec(src[:src.index("print(f\"{'':44s}")])
base = mix['+ 4% sleeve + RSI(2)']
bil = yf.download('BIL', start='2018-01-01', progress=False, auto_adjust=True)['Close'].squeeze().pct_change().reindex(sess).fillna(0)
btc = yf.download('BTC-USD', start='2018-01-01', progress=False, auto_adjust=True)['Close'].squeeze()
bt = (btc.pct_change().where((btc > btc.shift(20)).shift(fill_value=False), 0) + 1).cumprod().reindex(sess).ffill().pct_change().fillna(0)
X = pd.read_parquet('engine/.cache/combo_all_X.parquet').reindex(sess).fillna(0)
X['btc 20d trend'] = bt - bil
X['shells 20%'] = SH - bil
Z = pd.concat([base - bil, X], axis=1).rename(columns={0: 'base'})
Z = Z[Z.index >= X.index[X.abs().sum(1) > 0][0]]
qc = C['QQQ']; vix = yf.download('^VIX', start='2018-01-01', progress=False, auto_adjust=True)['Close'].squeeze()
qa = (qc > qc.rolling(200).mean()).shift().reindex(Z.index).fillna(True)
vx = vix.shift().reindex(Z.index).ffill()
REG = {'calm/stress': np.where(qa & (vx < 20), 'calm', 'stress'),
       'VIX 3 bands': np.where(vx < 15, 'v<15', np.where(vx < 25, 'v15-25', 'v>25'))}
IS, OOS = Z.index < '2024-01-01', Z.index >= '2024-01-01'
SP = 0.015 / 252
sh = lambda r: r.mean() / r.std() * 252 ** .5
def port(w, Zs):  # base fixed at 1; overlays w >= 0, margin spread on their gross weight
    return Zs['base'] + Zs.iloc[:, 1:] @ w - SP * np.sum(w)
def fit(Zs, cap=0.5, gross=1.5, step=0.05):  # coordinate ascent on a 0.05 grid (no scipy in the image)
    O = Zs.iloc[:, 1:].values; b = Zs['base'].values; w = np.zeros(O.shape[1]); best = sh(pd.Series(b))
    while True:
        cands = [(sh(pd.Series(b + O @ (w + d * np.eye(len(w))[i]) - SP * (w.sum() + d))), i, d)
                 for i in range(len(w)) for d in (step, -step)
                 if 0 <= w[i] + d <= cap + 1e-9 and w.sum() + d <= gross + 1e-9]
        s_, i, d = max(cands)
        if s_ <= best + 1e-4: return pd.Series(w, Zs.columns[1:]).round(3)
        best = s_; w[i] += d
def stats(ex):
    t = ex + bil.reindex(ex.index); e = (1 + t).cumprod()
    cg = e.iloc[-1] ** (252 / len(e)) - 1; dd = (e / e.cummax() - 1).min()
    yr = (1 + t).groupby(t.index.year).prod() - 1; mo = (1 + t).groupby(t.index.to_period('M')).prod() - 1
    return f"{cg*100:5.1f}/{sh(ex):4.2f}/{dd*100:5.1f} wy {yr.min()*100:5.1f} wm {mo.min()*100:5.1f}"
RES = {}
def show(name, ex, w=None):
    RES[name] = (ex, w)
    print(f"{name:34s} all {stats(ex)} | IS {stats(ex[IS])} | OOS {stats(ex[OOS])}"
          + ('' if w is None else f" | gross {w.sum():.2f}: " + ', '.join(f"{k} {v:.2f}" for k, v in w[w > .01].items())))
print("CAGR/Sharpe(excess)/maxDD, worst year, worst month")
show('base (no margin)', Z['base'])
show('stack alone', (sr - bil).reindex(Z.index))
pos = [c for c in Z.columns[1:] if sh(Z.loc[IS, c]) > 0]
print("overlays with IS Sharpe > 0:", ', '.join(pos))
iv = 1 / Z.loc[IS, pos].std(); iv = iv / iv.sum() * 0.5
show('base + inv-vol overlays (gross .5)', port(iv, Z[['base'] + pos]), iv)
for cap, g in [(0.25, 1.0), (0.5, 1.5), (1.0, 3.0)]:
    for nm, cols in [('no shells', [c for c in pos if c != 'shells 20%']), ('all', pos)]:
        w = fit(Z.loc[IS, ['base'] + cols], cap, g)
        show(f"IS-fit {nm} cap {cap} gross {g}", port(w, Z[['base'] + cols]), w)
print("\nRegime weights (each regime fit on its IS days only, cap 0.5, gross 1.5, all positive overlays)")
for rn, lab in REG.items():
    out = pd.Series(0.0, Z.index); Ws = {}
    for g_ in np.unique(lab):
        m = lab == g_; w = fit(Z.loc[IS & m, ['base'] + pos]); Ws[g_] = w
        out[m] = port(w, Z.loc[m, ['base'] + pos])
    show(f"regime {rn}", out); RES[f"regime {rn}"] = (out, (lab, Ws))
    for g_, w in Ws.items():
        print(f"   {g_:7s} days IS {(IS & (lab == g_)).sum():4d} OOS {(OOS & (lab == g_)).sum():3d} gross {w.sum():.2f}: "
              + ', '.join(f"{k} {v:.2f}" for k, v in w[w > .01].items()))
print("\nOverlay Sharpe by regime (IS / OOS)")
for rn, lab in REG.items():
    for g_ in np.unique(lab):
        m = lab == g_
        print(f"  {g_:7s} " + ' '.join(f"{c[:12]} {sh(Z.loc[IS & m, c]):.1f}/{sh(Z.loc[OOS & m, c]):.1f}" for c in ['base'] + pos))

# Margin usage and liquidation risk. shortcut: requirement = fixed maintenance rate x notional, notionals fixed through
# the shock, base sized at its peak cash need 1.20x (stack_strategy.html sec 2); house margin increases not modelled.
MR = {'shells 20%': 1.0, "atm short ('small', 21)": 1.0, 'vix short filt': 1.0, 'btc 20d trend': 0.5}  # rest 0.30
BASE_NEED, BASE_RATE, BASE_GAP = 1.20, 0.25, 0.25   # base loss in a -20% QQQ gap: 23.3% stack (sec 4), rounded up
beta = {c: Z[c].cov(qc.pct_change().reindex(Z.index)) / qc.pct_change().reindex(Z.index).var() for c in Z.columns[1:]}
print("\nMargin / liquidation (gross = exposure / NAV, req = maintenance % NAV, liq loss = NAV loss that triggers liquidation)")
for name, (ex, w) in RES.items():
    if name == 'stack alone': continue
    ws = [pd.Series(dtype=float)] if w is None else [w] if not isinstance(w, tuple) else list(w[1].values())
    rows = []
    for v in ws:
        g = BASE_NEED + v.sum(); req = BASE_RATE * BASE_NEED + sum(MR.get(k, .3) * x for k, x in v.items())
        gap = BASE_GAP + sum(x * beta[k] * .20 for k, x in v.items())   # beta < 0 legs gain in the gap
        rows.append((g, req, 1 - req, gap, (1 - gap) / req))
    g, req, liq, gap, cov = max(r[0] for r in rows), max(r[1] for r in rows), min(r[2] for r in rows), max(r[3] for r in rows), min(r[4] for r in rows)
    l1, l5, l21 = ex.min(), ex.rolling(5).sum().min(), ex.rolling(21).sum().min()
    print(f"  {name:34s} gross {g:.2f}x req {req*100:4.0f}% liq loss {liq*100:4.0f}% | worst 1d {l1*100:5.1f} 5d {l5*100:5.1f} 21d {l21*100:5.1f}"
          f" | -20% QQQ gap loss {gap*100:4.1f}% equity/req after {cov:.2f}x")
print("  betas to QQQ: " + ', '.join(f"{k[:14]} {b:.2f}" for k, b in beta.items()))
